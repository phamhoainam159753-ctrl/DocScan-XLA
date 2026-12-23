from __future__ import annotations

import numpy as np
import pytest

from app.core import ocr_engine
from app.errors import AppError, ErrorCode


def test_ocr_vietnamese_and_english(base_doc_img: np.ndarray) -> None:
    status = ocr_engine.get_ocr_status()
    assert status["available"], f"Tesseract unavailable: {status}"
    assert status["has_vie"] and status["has_eng"], f"Missing langs: {status}"

    result = ocr_engine.run_ocr(base_doc_img, lang="vie+eng")
    text = result["text"]
    assert result["char_count"] > 40
    lower = text.lower()
    assert "document scanner" in lower or "english" in lower
    assert "pdf" in lower or "hnue" in lower


def test_ocr_unavailable_raises_error(monkeypatch, base_doc_img: np.ndarray) -> None:
    monkeypatch.setattr(ocr_engine, "find_tesseract_cmd", lambda: None)
    with pytest.raises(AppError) as exc_info:
        ocr_engine.run_ocr(base_doc_img, lang="vie+eng", engine="tesseract")
    assert exc_info.value.code == ErrorCode.OCR_ENGINE_UNAVAILABLE


def test_ocr_sparse_colored_text_and_confidence_metadata() -> None:
    import cv2

    img = np.full((360, 640, 3), (210, 226, 212), dtype=np.uint8)
    cv2.putText(img, "MIXUE", (120, 190), cv2.FONT_HERSHEY_SIMPLEX, 3.6, (50, 75, 200), 12, cv2.LINE_AA)
    cv2.putText(img, "ICE CREAM & TEA", (125, 255), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (55, 75, 190), 3, cv2.LINE_AA)

    result = ocr_engine.run_ocr(img, lang="vie+eng", psm="auto")
    assert "confidence" in result and "method" in result and "low_confidence" in result
    assert "mixue" in result["text"].lower()
    assert result["confidence"] >= 50.0
    assert result["low_confidence"] is False
