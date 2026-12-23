from __future__ import annotations

import importlib.util
import threading
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytesseract
from pytesseract import Output, TesseractError, TesseractNotFoundError

from app.config import TESSDATA_DIR, find_tesseract_cmd
from app.errors import AppError, ErrorCode

_EASYOCR_READERS: dict[tuple[str, ...], Any] = {}
_EASYOCR_LOCK = threading.Lock()
_VIETOCR_PREDICTOR: Any = None
_VIETOCR_LOCK = threading.Lock()
_LANG_MAP = {"vie": "vi", "eng": "en"}


def _tessdata_config_dir(cmd: str | None = None) -> Path | None:
    if cmd:
        exe_tessdata = Path(cmd).resolve().parent / "tessdata"
        if exe_tessdata.is_dir() and any(exe_tessdata.glob("*.traineddata")):
            return exe_tessdata
    if TESSDATA_DIR.is_dir() and any(TESSDATA_DIR.glob("*.traineddata")):
        return TESSDATA_DIR
    return None


def _list_available_langs(cmd: str, td: Path | None) -> list[str]:
    if td is not None and td.is_dir():
        return sorted(p.stem for p in td.glob("*.traineddata"))
    return sorted(pytesseract.get_languages(config=""))


def _is_easyocr_available() -> bool:
    return importlib.util.find_spec("easyocr") is not None


def _is_vietocr_available() -> bool:
    return importlib.util.find_spec("vietocr") is not None and _is_easyocr_available()


def _get_vietocr_predictor() -> Any:
    global _VIETOCR_PREDICTOR
    with _VIETOCR_LOCK:
        if _VIETOCR_PREDICTOR is not None:
            return _VIETOCR_PREDICTOR
        from vietocr.tool.config import Cfg
        from vietocr.tool.predictor import Predictor

        gpu_ok, _ = _get_gpu_info()
        config = Cfg.load_config_from_name("vgg_transformer")
        config["cnn"]["pretrained"] = False
        config["device"] = "cuda:0" if gpu_ok else "cpu"
        _VIETOCR_PREDICTOR = Predictor(config)
        return _VIETOCR_PREDICTOR


def _detect_line_boxes(rgb: np.ndarray, langs: list[str]) -> list[tuple[int, int, int, int]]:
    reader = _get_easyocr_reader(langs)
    h, w = rgb.shape[:2]
    horiz_list, _ = reader.detect(rgb, width_ths=0.9, mag_ratio=1.5)
    raw_boxes = horiz_list[0] if horiz_list else []
    if not raw_boxes:
        return []

    items: list[tuple[float, float, int, int, int, int]] = []
    for box in raw_boxes:
        if len(box) < 4:
            continue
        x1, x2, y1, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
        if x2 - x1 < 8 or y2 - y1 < 8:
            continue
        items.append(((y1 + y2) * 0.5, float(y2 - y1), x1, y1, x2, y2))

    if not items:
        return []

    items.sort(key=lambda t: (t[0], t[2]))
    groups: list[list[tuple[float, float, int, int, int, int]]] = []
    for item in items:
        y_mid, box_h = item[0], item[1]
        if not groups:
            groups.append([item])
            continue
        last = groups[-1]
        ref_y = sum(it[0] for it in last) / len(last)
        ref_h = max(box_h, sum(it[1] for it in last) / len(last))
        if abs(y_mid - ref_y) <= ref_h * 0.55:
            last.append(item)
        else:
            groups.append([item])

    merged: list[tuple[int, int, int, int]] = []
    for grp in groups:
        x1 = min(it[2] for it in grp)
        y1 = min(it[3] for it in grp)
        x2 = max(it[4] for it in grp)
        y2 = max(it[5] for it in grp)
        line_h = max(12, y2 - y1)
        pad_x = max(8, int(line_h * 0.22))
        pad_y = max(6, int(line_h * 0.22))
        merged.append((max(0, x1 - pad_x), max(0, y1 - pad_y), min(w, x2 + pad_x), min(h, y2 + pad_y)))

    merged.sort(key=lambda b: b[1])
    return merged


def _run_vietocr(bgr_img: np.ndarray, requested_lang: str) -> dict[str, Any]:
    from PIL import Image

    langs = _map_easyocr_langs(requested_lang)
    try:
        rgb = _prepare_for_easyocr(bgr_img)
        boxes = _detect_line_boxes(rgb, langs)
        predictor = _get_vietocr_predictor()

        if not boxes:
            boxes = [(0, 0, rgb.shape[1], rgb.shape[0])]

        lines: list[str] = []
        probs: list[float] = []
        for x1, y1, x2, y2 in boxes:
            crop = rgb[y1:y2, x1:x2]
            if crop.size == 0:
                continue
            pil_crop = Image.fromarray(crop)
            text, prob = predictor.predict(pil_crop, return_prob=True)
            cleaned = str(text or "").strip()
            if cleaned:
                lines.append(cleaned)
                probs.append(float(prob))
    except Exception as exc:
        raise AppError(
            code=ErrorCode.OCR_FAILED,
            title="Nhận diện chữ viết tay (VietOCR) thất bại",
            detail=f"Lỗi khi chạy mô hình VietOCR: {exc}",
            suggestion="Thử chuyển sang engine EasyOCR hoặc kiểm tra lại ảnh đầu vào.",
            status_code=500,
        ) from exc

    joined = "\n".join(lines).strip()
    avg_conf = round((sum(probs) / len(probs)) * 100.0, 1) if probs else 0.0
    gpu_ok, gpu_name = _get_gpu_info()
    return {
        "text": joined,
        "lang": requested_lang,
        "char_count": len(joined),
        "line_count": len([line for line in joined.splitlines() if line.strip()]),
        "confidence": avg_conf,
        "method": f"vietocr({'cuda' if gpu_ok else 'cpu'})",
        "engine": "vietocr",
        "device": gpu_name if gpu_ok else "CPU",
        "low_confidence": (not joined) or avg_conf < 45.0,
    }


def _get_gpu_info() -> tuple[bool, str | None]:
    if importlib.util.find_spec("torch") is None:
        return False, None
    try:
        import torch

        if torch.cuda.is_available():
            return True, str(torch.cuda.get_device_name(0))
        return False, None
    except Exception:
        return False, None


def _map_easyocr_langs(requested_lang: str) -> list[str]:
    parts = [p.strip().lower() for p in (requested_lang or "vie+eng").split("+") if p.strip()]
    mapped: list[str] = []
    for p in parts:
        code = _LANG_MAP.get(p, p)
        if code not in mapped:
            mapped.append(code)
    return mapped or ["vi", "en"]


def _get_easyocr_reader(langs: list[str]) -> Any:
    key = tuple(sorted(langs))
    with _EASYOCR_LOCK:
        reader = _EASYOCR_READERS.get(key)
        if reader is not None:
            return reader
        import easyocr

        gpu_ok, _ = _get_gpu_info()
        reader = easyocr.Reader(list(key), gpu=gpu_ok, verbose=False)
        _EASYOCR_READERS[key] = reader
        return reader


def _prepare_for_easyocr(bgr_img: np.ndarray) -> np.ndarray:
    h, w = bgr_img.shape[:2]
    min_side = min(h, w)
    max_side = max(h, w)
    img = bgr_img
    if min_side < 480:
        scale = min(2.5, 720.0 / float(max(1, min_side)))
        img = cv2.resize(
            img,
            (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
            interpolation=cv2.INTER_CUBIC,
        )
    elif max_side > 2200:
        scale = 2200.0 / float(max_side)
        img = cv2.resize(
            img,
            (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
            interpolation=cv2.INTER_AREA,
        )
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def _group_easyocr_lines(results: list[Any]) -> tuple[str, float]:
    items: list[tuple[float, float, float, str, float]] = []
    for entry in results:
        if len(entry) < 3:
            continue
        bbox, text, conf = entry[0], str(entry[1] or "").strip(), float(entry[2])
        if not text or conf < 0.15:
            continue
        xs = [float(pt[0]) for pt in bbox]
        ys = [float(pt[1]) for pt in bbox]
        x_min = min(xs)
        y_mid = (min(ys) + max(ys)) * 0.5
        box_h = max(1.0, max(ys) - min(ys))
        items.append((y_mid, x_min, box_h, text, conf))

    if not items:
        return "", 0.0

    # Sort top-to-bottom first, then group detections sharing the same text line
    items.sort(key=lambda t: (t[0], t[1]))
    lines: list[list[tuple[float, float, float, str, float]]] = []
    for item in items:
        y_mid, _, box_h, _, _ = item
        if not lines:
            lines.append([item])
            continue
        last_line = lines[-1]
        ref_y = sum(it[0] for it in last_line) / len(last_line)
        ref_h = max(box_h, sum(it[2] for it in last_line) / len(last_line))
        if abs(y_mid - ref_y) <= ref_h * 0.55:
            last_line.append(item)
        else:
            lines.append([item])

    output_lines: list[str] = []
    confs: list[float] = []
    for line in lines:
        line.sort(key=lambda t: t[1])
        output_lines.append(" ".join(it[3] for it in line))
        confs.extend(it[4] for it in line)

    joined = "\n".join(output_lines).strip()
    avg_conf = (sum(confs) / len(confs) * 100.0) if confs else 0.0
    return joined, round(avg_conf, 1)


def _run_easyocr(bgr_img: np.ndarray, requested_lang: str) -> dict[str, Any]:
    langs = _map_easyocr_langs(requested_lang)
    try:
        reader = _get_easyocr_reader(langs)
        rgb = _prepare_for_easyocr(bgr_img)
        raw_results = reader.readtext(rgb, detail=1, paragraph=False)
    except Exception as exc:
        raise AppError(
            code=ErrorCode.OCR_FAILED,
            title="Nhận diện văn bản bằng EasyOCR thất bại",
            detail=f"Lỗi khi chạy mô hình EasyOCR: {exc}",
            suggestion="Thử chuyển sang engine Tesseract hoặc kiểm tra lại ảnh đầu vào.",
            status_code=500,
        ) from exc

    text, avg_conf = _group_easyocr_lines(raw_results)
    gpu_ok, gpu_name = _get_gpu_info()
    device_tag = "cuda" if gpu_ok else "cpu"
    return {
        "text": text,
        "lang": requested_lang,
        "char_count": len(text),
        "line_count": len([line for line in text.splitlines() if line.strip()]),
        "confidence": avg_conf,
        "method": f"easyocr({device_tag})",
        "engine": "easyocr",
        "device": gpu_name if gpu_ok else "CPU",
        "low_confidence": (not text) or avg_conf < 45.0,
    }


def get_ocr_status() -> dict[str, Any]:
    easy_ok = _is_easyocr_available()
    viet_ok = _is_vietocr_available()
    gpu_ok, gpu_name = _get_gpu_info() if easy_ok else (False, None)
    cmd = find_tesseract_cmd()
    tess_ok = False
    langs: list[str] = []
    has_vie = False
    has_eng = False

    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
        td = _tessdata_config_dir(cmd)
        try:
            langs = _list_available_langs(cmd, td)
            tess_ok = True
            has_vie = "vie" in langs
            has_eng = "eng" in langs
        except (TesseractError, TesseractNotFoundError, OSError, UnicodeDecodeError):
            tess_ok = False

    if easy_ok:
        dev_label = f"GPU: {gpu_name}" if gpu_ok and gpu_name else "CPU"
        msg = f"Sẵn sàng — EasyOCR AI ({dev_label})"
        if viet_ok:
            msg += " + VietOCR (viết tay)"
        if tess_ok:
            msg += " + Tesseract"
        return {
            "available": True,
            "easyocr_available": True,
            "vietocr_available": viet_ok,
            "tesseract_available": tess_ok,
            "gpu_available": gpu_ok,
            "gpu_name": gpu_name,
            "default_engine": "easyocr",
            "cmd": cmd,
            "languages": sorted(set(langs + ["vie", "eng"])),
            "has_vie": True,
            "has_eng": True,
            "message": msg,
        }

    if not cmd or not tess_ok:
        return {
            "available": False,
            "easyocr_available": False,
            "tesseract_available": False,
            "gpu_available": False,
            "gpu_name": None,
            "default_engine": "tesseract",
            "cmd": cmd,
            "languages": [],
            "has_vie": False,
            "has_eng": False,
            "message": "Chưa tìm thấy Tesseract-OCR hoặc EasyOCR trên hệ thống.",
        }

    return {
        "available": True,
        "easyocr_available": False,
        "tesseract_available": True,
        "gpu_available": False,
        "gpu_name": None,
        "default_engine": "tesseract",
        "cmd": cmd,
        "languages": sorted(langs),
        "has_vie": has_vie,
        "has_eng": has_eng,
        "message": (
            "Sẵn sàng — Tesseract (Tiếng Việt + Tiếng Anh)"
            if has_vie and has_eng
            else "Thiếu gói ngôn ngữ "
            + ", ".join([k for k, ok in (("vie", has_vie), ("eng", has_eng)) if not ok])
        ),
    }


VALID_PSM = {"auto", "3", "4", "6", "11", "12"}


def _upscale_gray(gray: np.ndarray) -> np.ndarray:
    h, w = gray.shape
    min_side = min(h, w)
    if min_side < 600:
        scale = min(2.5, 800.0 / float(max(1, min_side)))
        gray = cv2.resize(
            gray,
            (int(round(w * scale)), int(round(h * scale))),
            interpolation=cv2.INTER_CUBIC,
        )
    elif max(h, w) > 2600:
        scale = 2600.0 / float(max(h, w))
        gray = cv2.resize(
            gray,
            (int(round(w * scale)), int(round(h * scale))),
            interpolation=cv2.INTER_AREA,
        )
    return gray


def _build_ocr_variants(bgr_img: np.ndarray) -> dict[str, np.ndarray]:
    gray = _upscale_gray(cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY))
    variants: dict[str, np.ndarray] = {"gray_plain": gray}

    # Skip heavy CLAHE if image is already near-binary
    unique_approx = int(np.count_nonzero(np.histogram(gray, bins=16, range=(0, 256))[0]))
    if unique_approx > 4 and np.std(gray) > 5:
        clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
        variants["gray_clahe"] = clahe.apply(gray)
    else:
        variants["gray_clahe"] = gray

    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    _, otsu = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    variants["gray_otsu"] = otsu

    if float(np.median(gray)) < 95.0:
        variants["inverted"] = cv2.bitwise_not(variants["gray_clahe"])
    return variants


def _extract_and_score(data: dict[str, list[Any]]) -> tuple[str, float, float]:
    """Reconstruct lines from image_to_data and score output quality."""
    n = len(data.get("text", []))
    lines: dict[tuple[int, int, int], list[str]] = {}
    confs: list[float] = []
    good_chars = 0
    total_chars = 0

    for i in range(n):
        token = str(data["text"][i] or "").strip()
        if not token:
            continue
        try:
            conf = float(data["conf"][i])
        except (TypeError, ValueError):
            conf = -1.0
        if conf < 0:
            continue

        alnum_count = sum(1 for ch in token if ch.isalnum())
        tok_len = len(token)
        # Drop very low-confidence single-symbol hallucinations
        if conf < 30.0 and (alnum_count == 0 or tok_len == 1):
            continue

        confs.append(conf)
        good_chars += alnum_count
        total_chars += tok_len
        key = (
            int(data.get("block_num", [0] * n)[i]),
            int(data.get("par_num", [0] * n)[i]),
            int(data.get("line_num", [0] * n)[i]),
        )
        lines.setdefault(key, []).append(token)

    text = "\n".join(" ".join(words) for _, words in sorted(lines.items())).strip()
    if not confs or not text:
        return "", 0.0, 0.0

    avg_conf = sum(confs) / len(confs)
    high_conf_tokens = sum(1 for c in confs if c >= 60.0)
    alnum_ratio = (good_chars / total_chars) if total_chars > 0 else 0.0

    # Weighted quality score: rewards confident alphanumeric text over noisy scatter
    score = avg_conf * (0.45 + 0.55 * alnum_ratio) + min(25.0, high_conf_tokens * 1.2)
    return text, round(avg_conf, 1), round(score, 2)


def _preprocess_for_ocr(bgr_img: np.ndarray) -> np.ndarray:
    return _build_ocr_variants(bgr_img)["gray_clahe"]


def run_ocr(
    bgr_img: np.ndarray,
    lang: str = "vie+eng",
    psm: str = "auto",
    engine: str = "auto",
) -> dict[str, Any]:
    requested_lang = (lang or "vie+eng").strip()
    selected_engine = str(engine or "auto").strip().lower()
    if selected_engine not in {"auto", "easyocr", "vietocr", "tesseract"}:
        selected_engine = "auto"

    if selected_engine == "vietocr":
        if not _is_vietocr_available():
            raise AppError(
                code=ErrorCode.OCR_ENGINE_UNAVAILABLE,
                title="Chưa cài đặt VietOCR",
                detail="Thư viện vietocr hoặc easyocr chưa sẵn sàng trong môi trường Python hiện tại.",
                suggestion="Cài đặt vietocr hoặc chuyển engine sang EasyOCR / Tesseract.",
                status_code=503,
            )
        return _run_vietocr(bgr_img, requested_lang)

    if selected_engine == "easyocr":
        if not _is_easyocr_available():
            raise AppError(
                code=ErrorCode.OCR_ENGINE_UNAVAILABLE,
                title="Chưa cài đặt EasyOCR",
                detail="Thư viện easyocr chưa được cài trong môi trường Python hiện tại.",
                suggestion="Chạy 'pip install easyocr' hoặc chuyển engine sang Tesseract.",
                status_code=503,
            )
        return _run_easyocr(bgr_img, requested_lang)

    if selected_engine == "auto" and _is_easyocr_available():
        try:
            easy_res = _run_easyocr(bgr_img, requested_lang)
            if (
                _is_vietocr_available()
                and (not easy_res["text"] or easy_res["confidence"] < 55.0)
            ):
                try:
                    viet_res = _run_vietocr(bgr_img, requested_lang)
                    if viet_res["text"] and viet_res["confidence"] > easy_res["confidence"]:
                        return viet_res
                except AppError:
                    pass
            return easy_res
        except AppError:
            if not find_tesseract_cmd():
                raise

    cmd = find_tesseract_cmd()
    if not cmd:
        raise AppError(
            code=ErrorCode.OCR_ENGINE_UNAVAILABLE,
            title="Chưa cài đặt Tesseract OCR",
            detail="Không tìm thấy tệp thực thi tesseract.exe trên máy.",
            suggestion=(
                "Cài đặt UB-Mannheim Tesseract OCR (xem hướng dẫn trong README.md) "
                "hoặc khai báo đường dẫn tesseract_cmd trong config.json."
            ),
            status_code=503,
        )

    pytesseract.pytesseract.tesseract_cmd = cmd
    td = _tessdata_config_dir(cmd)
    use_explicit_td = td is not None and td != (Path(cmd).resolve().parent / "tessdata")
    base_cfg = f'--tessdata-dir "{td}" ' if use_explicit_td else ""
    required_langs = [part.strip() for part in requested_lang.split("+") if part.strip()]

    try:
        available_langs = set(_list_available_langs(cmd, td))
    except (TesseractError, TesseractNotFoundError, OSError, UnicodeDecodeError) as exc:
        raise AppError(
            code=ErrorCode.OCR_ENGINE_UNAVAILABLE,
            title="Không thể khởi chạy Tesseract OCR",
            detail=str(exc),
            suggestion="Kiểm tra lại cài đặt Tesseract OCR và quyền truy cập thư mục tessdata.",
            status_code=503,
        ) from exc

    missing = [code for code in required_langs if code not in available_langs]
    if missing:
        raise AppError(
            code=ErrorCode.OCR_ENGINE_UNAVAILABLE,
            title="Thiếu gói ngôn ngữ OCR",
            detail=f"Chưa có dữ liệu ngôn ngữ: {', '.join(missing)}.",
            suggestion=(
                "Tải các tệp *.traineddata tương ứng (ví dụ vie.traineddata, eng.traineddata) "
                "vào thư mục tessdata/ của dự án."
            ),
            status_code=503,
        )

    selected_psm = str(psm or "auto").strip()
    if selected_psm not in VALID_PSM:
        selected_psm = "auto"

    variants = _build_ocr_variants(bgr_img)
    if selected_psm == "auto":
        plan: list[tuple[str, str]] = [
            ("gray_clahe", "3"),
            ("gray_clahe", "6"),
            ("gray_plain", "11"),
            ("gray_otsu", "3"),
        ]
        if "inverted" in variants:
            plan.append(("inverted", "11"))
    else:
        plan = [
            ("gray_clahe", selected_psm),
            ("gray_otsu", selected_psm),
        ]

    best_text = ""
    best_conf = 0.0
    best_score = -1.0
    best_method = ""

    try:
        for variant_name, psm_mode in plan:
            ocr_config = f"{base_cfg}--oem 3 --psm {psm_mode}".strip()
            data = pytesseract.image_to_data(
                variants[variant_name],
                lang=requested_lang,
                config=ocr_config,
                output_type=Output.DICT,
            )
            text, avg_conf, score = _extract_and_score(data)
            if score > best_score:
                best_text, best_conf, best_score = text, avg_conf, score
                best_method = f"{variant_name}+psm{psm_mode}"
    except (TesseractError, TesseractNotFoundError, OSError, RuntimeError) as exc:
        raise AppError(
            code=ErrorCode.OCR_FAILED,
            title="Nhận diện văn bản (OCR) thất bại",
            detail=f"Lỗi khi xử lý OCR: {exc}",
            suggestion="Hãy thử chọn bộ lọc 'Scan Đen-Trắng' hoặc làm sắc nét ảnh rồi chạy lại.",
            status_code=500,
        ) from exc

    return {
        "text": best_text,
        "lang": requested_lang,
        "char_count": len(best_text),
        "line_count": len([line for line in best_text.splitlines() if line.strip()]),
        "confidence": best_conf,
        "method": best_method,
        "engine": "tesseract",
        "low_confidence": (not best_text) or best_conf < 45.0,
    }
