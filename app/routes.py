from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from flask import Blueprint, Flask, jsonify, render_template, request, send_file

from app.config import get_output_dir, load_config, save_config
from app.core.detector import detect_document, warp_perspective
from app.core.enhancer import enhance_document
from app.core.io_utils import (
    decode_data_url_image,
    encode_image_b64,
    load_image_from_bytes,
)
from app.core.ocr_engine import get_ocr_status, run_ocr
from app.core.pdf_exporter import images_to_pdf_bytes, text_to_pdf_bytes
from app.core.quality import analyze_image_quality
from app.core.storage import (
    list_saved_documents,
    save_document_bundle,
    verify_output_dir,
)
from app.errors import AppError, ErrorCode

api_bp = Blueprint("api", __name__)

PAGES: dict[str, dict[str, Any]] = {}


def _get_page(page_id: str) -> dict[str, Any]:
    page = PAGES.get(page_id)
    if page is None:
        raise AppError(
            code=ErrorCode.PAGE_NOT_FOUND,
            title="Không tìm thấy trang tài liệu",
            detail=f"Trang '{page_id}' không còn tồn tại trong phiên làm việc.",
            suggestion="Vui lòng tải lại ảnh tài liệu này.",
            status_code=404,
        )
    return page


def _serialize_page(page_id: str, page: dict[str, Any]) -> dict[str, Any]:
    orig_h, orig_w = page["original_bgr"].shape[:2]
    proc_h, proc_w = page["processed_bgr"].shape[:2]
    return {
        "page_id": page_id,
        "filename": page["filename"],
        "detected": page["detected"],
        "method": page["method"],
        "area_ratio": page["area_ratio"],
        "corners": page["corners"],
        "original_size": {"width": orig_w, "height": orig_h},
        "processed_size": {"width": proc_w, "height": proc_h},
        "original_b64": page["original_b64"],
        "processed_b64": encode_image_b64(page["processed_bgr"], max_dim=1400, quality=88),
        "thumb_b64": encode_image_b64(page["processed_bgr"], max_dim=180, quality=78),
        "params": page["params"],
        "quality": page["quality"],
        "steps": page["steps"],
        "ocr_text": page["ocr_text"],
    }


def register_routes(app: Flask) -> None:
    app.register_blueprint(api_bp)

    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        return jsonify(err.to_dict()), err.status_code


@api_bp.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@api_bp.route("/guide", methods=["GET"])
def guide():
    return render_template("guide.html")


@api_bp.route("/api/scan", methods=["POST"])
def api_scan():
    filename = "camera.jpg"
    if request.is_json:
        body = request.get_json(silent=True) or {}
        image_b64 = body.get("image_b64", "")
        filename = str(body.get("filename") or "camera.jpg")
        bgr = decode_data_url_image(image_b64)
    else:
        if "file" not in request.files:
            raise AppError(
                code=ErrorCode.INVALID_FILE_FORMAT,
                title="Chưa có tệp ảnh",
                detail="Không tìm thấy dữ liệu tệp trong yêu cầu tải lên.",
                suggestion="Vui lòng chọn hoặc kéo thả ít nhất một ảnh tài liệu.",
            )
        uploaded = request.files["file"]
        filename = uploaded.filename or "document.jpg"
        raw = uploaded.read()
        bgr = load_image_from_bytes(raw, filename=filename)

    quality = analyze_image_quality(bgr)
    orig_b64 = encode_image_b64(bgr, max_dim=1400, quality=86)

    detected = True
    method = ""
    area_ratio = 0.0
    steps: dict[str, str] = {}
    detect_error: dict[str, Any] | None = None

    try:
        det = detect_document(bgr, include_steps=True)
        corners = det["corners"]
        method = det["method"]
        area_ratio = det["area_ratio"]
        steps = det["steps"]
    except AppError as exc:
        if exc.code != ErrorCode.DOCUMENT_NOT_FOUND:
            raise
        detected = False
        method = "manual_fallback"
        corners = exc.meta.get("fallback_corners", [])
        steps = exc.meta.get("steps", {})
        detect_error = exc.to_dict()["error"]

    default_params = {
        "rotate": 0,
        "brightness": 0.0,
        "contrast": 1.0,
        "mode": "original",
        "sharpen": False,
    }

    warped = warp_perspective(bgr, corners)
    processed = enhance_document(warped, **default_params)

    page_id = uuid.uuid4().hex[:12]
    page = {
        "filename": filename,
        "original_bgr": bgr,
        "original_b64": orig_b64,
        "processed_bgr": processed,
        "detected": detected,
        "method": method,
        "area_ratio": area_ratio,
        "corners": corners,
        "params": default_params,
        "quality": quality,
        "steps": steps,
        "ocr_text": "",
    }
    PAGES[page_id] = page

    payload: dict[str, Any] = {"ok": True, "page": _serialize_page(page_id, page)}
    if detect_error is not None:
        payload["error"] = detect_error
    return jsonify(payload), 200


@api_bp.route("/api/pages/<page_id>/transform", methods=["POST"])
def api_transform(page_id: str):
    page = _get_page(page_id)
    body = request.get_json(silent=True) or {}

    corners = body.get("corners", page["corners"])
    params = {
        "rotate": int(body.get("rotate", page["params"]["rotate"])),
        "brightness": float(body.get("brightness", page["params"]["brightness"])),
        "contrast": float(body.get("contrast", page["params"]["contrast"])),
        "mode": str(body.get("mode", page["params"]["mode"])),
        "sharpen": bool(body.get("sharpen", page["params"]["sharpen"])),
    }

    warped = warp_perspective(page["original_bgr"], corners)
    processed = enhance_document(warped, **params)

    page["corners"] = [[round(float(x), 1), round(float(y), 1)] for x, y in corners]
    page["params"] = params
    page["processed_bgr"] = processed

    return jsonify(
        {
            "ok": True,
            "page_id": page_id,
            "corners": page["corners"],
            "params": page["params"],
            "processed_size": {
                "width": int(processed.shape[1]),
                "height": int(processed.shape[0]),
            },
            "processed_b64": encode_image_b64(processed, max_dim=1400, quality=88),
            "thumb_b64": encode_image_b64(processed, max_dim=180, quality=78),
        }
    )


@api_bp.route("/api/pages/<page_id>", methods=["DELETE"])
def api_delete_page(page_id: str):
    _get_page(page_id)
    PAGES.pop(page_id, None)
    return jsonify({"ok": True, "deleted": page_id})


@api_bp.route("/api/pages/<page_id>/ocr", methods=["POST"])
def api_ocr(page_id: str):
    page = _get_page(page_id)
    body = request.get_json(silent=True) or {}
    cfg = load_config()
    lang = str(body.get("lang") or cfg.get("default_ocr_lang") or "vie+eng")
    psm = str(body.get("psm") or "auto")
    engine = str(body.get("engine") or "auto")

    result = run_ocr(page["processed_bgr"], lang=lang, psm=psm, engine=engine)
    page["ocr_text"] = result["text"]
    return jsonify({"ok": True, "page_id": page_id, "ocr": result})


@api_bp.route("/api/export", methods=["POST"])
def api_export():
    body = request.get_json(silent=True) or {}
    page_ids = body.get("page_ids") or []
    doc_name = str(body.get("doc_name") or "tai_lieu_quet").strip()
    export_mode = str(body.get("export_mode") or "text").strip().lower()
    ocr_text = body.get("ocr_text")

    if not isinstance(page_ids, list) or not page_ids:
        raise AppError(
            code=ErrorCode.PDF_EXPORT_FAILED,
            title="Chưa chọn trang để xuất PDF",
            detail="Không có mã trang tài liệu nào được gửi lên.",
            suggestion="Hãy tải lên ít nhất một trang tài liệu trước khi xuất PDF.",
        )

    selected_pages = [_get_page(pid) for pid in page_ids]
    pages_bgr = [p["processed_bgr"] for p in selected_pages]

    if export_mode == "text":
        if ocr_text is not None:
            page_texts = [str(ocr_text)]
            ocr_text_final = str(ocr_text)
        else:
            page_texts = [p["ocr_text"].strip() for p in selected_pages]
            # Auto-run OCR if user clicked Export without running OCR first
            if not any(page_texts):
                cfg = load_config()
                default_lang = str(cfg.get("default_ocr_lang") or "vie+eng")
                page_texts = []
                for p in selected_pages:
                    ocr_res = run_ocr(p["processed_bgr"], lang=default_lang)
                    p["ocr_text"] = ocr_res["text"]
                    page_texts.append(ocr_res["text"].strip())
            ocr_text_final = "\n\n---\n\n".join(t for t in page_texts if t)

        pdf_bytes = text_to_pdf_bytes(page_texts, title=doc_name)
    else:
        if ocr_text is None:
            collected = [p["ocr_text"].strip() for p in selected_pages if p["ocr_text"].strip()]
            ocr_text_final = "\n\n---\n\n".join(collected)
        else:
            ocr_text_final = str(ocr_text)
        pdf_bytes = images_to_pdf_bytes(pages_bgr)
    output_dir = get_output_dir()
    meta = save_document_bundle(
        output_dir=output_dir,
        doc_name=doc_name,
        pages_bgr=pages_bgr,
        pdf_bytes=pdf_bytes,
        ocr_text=ocr_text_final,
    )

    bundle_id = meta["bundle_id"]
    meta["pdf_url"] = f"/api/download/{bundle_id}/{meta['pdf_file']}"
    if meta.get("ocr_file"):
        meta["ocr_url"] = f"/api/download/{bundle_id}/{meta['ocr_file']}"
    return jsonify({"ok": True, "bundle": meta})


@api_bp.route("/api/settings", methods=["GET"])
def api_get_settings():
    cfg = load_config()
    output_dir = get_output_dir(cfg)
    return jsonify(
        {
            "ok": True,
            "settings": {
                "output_dir": str(output_dir),
                "output_dir_config": cfg.get("output_dir", "scanned_documents"),
                "default_ocr_lang": cfg.get("default_ocr_lang", "vie+eng"),
            },
            "ocr_status": get_ocr_status(),
        }
    )


@api_bp.route("/api/settings", methods=["PUT"])
def api_update_settings():
    body = request.get_json(silent=True) or {}
    new_dir = str(body.get("output_dir") or "").strip()
    if not new_dir:
        raise AppError(
            code=ErrorCode.STORAGE_WRITE_FAILED,
            title="Đường dẫn thư mục trống",
            detail="Vui lòng nhập đường dẫn thư mục lưu trữ hợp lệ.",
            suggestion="Ví dụ: scanned_documents hoặc D:\\TaiLieuQuet",
        )

    resolved = verify_output_dir(Path(new_dir))
    updates: dict[str, Any] = {"output_dir": str(resolved)}
    if "default_ocr_lang" in body:
        updates["default_ocr_lang"] = str(body["default_ocr_lang"])

    cfg = save_config(updates)
    return jsonify(
        {
            "ok": True,
            "settings": {
                "output_dir": str(get_output_dir(cfg)),
                "output_dir_config": cfg["output_dir"],
                "default_ocr_lang": cfg["default_ocr_lang"],
            },
        }
    )


@api_bp.route("/api/history", methods=["GET"])
def api_history():
    output_dir = get_output_dir()
    items = list_saved_documents(output_dir)
    for item in items:
        bid = item["bundle_id"]
        if item.get("pdf_file"):
            item["pdf_url"] = f"/api/download/{bid}/{item['pdf_file']}"
        if item.get("ocr_file"):
            item["ocr_url"] = f"/api/download/{bid}/{item['ocr_file']}"
    return jsonify({"ok": True, "output_dir": str(output_dir), "items": items})


@api_bp.route("/api/download/<bundle_id>/<filename>", methods=["GET"])
def api_download(bundle_id: str, filename: str):
    output_dir = get_output_dir().resolve()
    target = (output_dir / bundle_id / filename).resolve()
    if output_dir not in target.parents or not target.is_file():
        raise AppError(
            code=ErrorCode.STORAGE_WRITE_FAILED,
            title="Không tìm thấy tệp",
            detail=f"Tệp '{filename}' không tồn tại trong thư mục lưu trữ.",
            suggestion="Hãy kiểm tra lại danh sách tài liệu đã lưu.",
            status_code=404,
        )
    return send_file(target, as_attachment=True, download_name=target.name)
