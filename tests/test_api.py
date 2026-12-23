from __future__ import annotations

import io
from pathlib import Path

import cv2
import numpy as np

from app import create_app, routes
from app.errors import ErrorCode


def _png_bytes(bgr_img: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", bgr_img)
    assert ok
    return buf.tobytes()


def test_api_end_to_end_flow(
    tmp_path: Path,
    monkeypatch,
    uniform_doc_scene: tuple[np.ndarray, np.ndarray],
    no_doc_img: np.ndarray,
) -> None:
    routes.PAGES.clear()
    monkeypatch.setattr(routes, "get_output_dir", lambda *args, **kwargs: tmp_path)

    app = create_app()
    client = app.test_client()

    # Home page
    home = client.get("/")
    assert home.status_code == 200

    # In-app user guide (separate from standalone mechanism doc)
    guide = client.get("/guide")
    assert guide.status_code == 200
    guide_html = guide.get_data(as_text=True)
    assert "Hướng dẫn sử dụng" in guide_html
    assert "Pipeline Xử lý ảnh" not in guide_html

    # Invalid file upload
    bad = client.post(
        "/api/scan",
        data={"file": (io.BytesIO(b"not an image"), "fake.txt")},
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400
    assert bad.get_json()["error"]["code"] == ErrorCode.INVALID_FILE_FORMAT

    # No-document image returns fallback corners + DOCUMENT_NOT_FOUND warning
    img_bytes_no = _png_bytes(no_doc_img)
    nodoc = client.post(
        "/api/scan",
        data={"file": (io.BytesIO(img_bytes_no), "empty.png")},
        content_type="multipart/form-data",
    )
    assert nodoc.status_code == 200
    nodoc_data = nodoc.get_json()
    assert nodoc_data["page"]["detected"] is False
    assert nodoc_data["error"]["code"] == ErrorCode.DOCUMENT_NOT_FOUND

    # Valid document upload
    doc_img, _ = uniform_doc_scene
    scan = client.post(
        "/api/scan",
        data={"file": (io.BytesIO(_png_bytes(doc_img)), "doc.png")},
        content_type="multipart/form-data",
    )
    assert scan.status_code == 200
    page = scan.get_json()["page"]
    assert page["detected"] is True
    page_id = page["page_id"]

    # Transform
    tr = client.post(
        f"/api/pages/{page_id}/transform",
        json={"rotate": 90, "brightness": 10, "contrast": 1.15, "mode": "color_enhance", "sharpen": True},
    )
    assert tr.status_code == 200
    assert tr.get_json()["ok"] is True

    # Rotate back for OCR & export
    client.post(f"/api/pages/{page_id}/transform", json={"rotate": 0, "mode": "original"})
    ocr_resp = client.post(f"/api/pages/{page_id}/ocr", json={"lang": "vie+eng"})
    assert ocr_resp.status_code == 200
    assert ocr_resp.get_json()["ocr"]["char_count"] > 20

    # Export PDF & save into fixed dir
    exp = client.post("/api/export", json={"page_ids": [page_id], "doc_name": "test_bundle"})
    assert exp.status_code == 200
    bundle = exp.get_json()["bundle"]
    assert (tmp_path / bundle["bundle_id"] / bundle["pdf_file"]).is_file()

    # History & download
    hist = client.get("/api/history")
    assert hist.status_code == 200
    assert len(hist.get_json()["items"]) == 1

    dl = client.get(bundle["pdf_url"])
    assert dl.status_code == 200
    assert dl.data.startswith(b"%PDF-")

    # Delete page
    dele = client.delete(f"/api/pages/{page_id}")
    assert dele.status_code == 200
