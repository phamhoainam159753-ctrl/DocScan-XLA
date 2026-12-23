from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pytest
from pypdf import PdfReader

from app.core.pdf_exporter import images_to_pdf_bytes, text_to_pdf_bytes
from app.core.storage import list_saved_documents, save_document_bundle, verify_output_dir
from app.errors import AppError, ErrorCode


def test_export_single_and_multipage_pdf(base_doc_img: np.ndarray) -> None:
    pdf_one = images_to_pdf_bytes([base_doc_img])
    assert pdf_one.startswith(b"%PDF-")
    assert len(PdfReader(io.BytesIO(pdf_one)).pages) == 1

    pdf_three = images_to_pdf_bytes([base_doc_img, base_doc_img, base_doc_img])
    assert pdf_three.startswith(b"%PDF-")
    assert len(PdfReader(io.BytesIO(pdf_three)).pages) == 3


def test_export_empty_pdf_raises_error() -> None:
    with pytest.raises(AppError) as exc_info:
        images_to_pdf_bytes([])
    assert exc_info.value.code == ErrorCode.PDF_EXPORT_FAILED


def test_save_and_list_document_bundle(tmp_path: Path, base_doc_img: np.ndarray) -> None:
    pdf_bytes = images_to_pdf_bytes([base_doc_img, base_doc_img])
    meta = save_document_bundle(
        output_dir=tmp_path,
        doc_name="Báo cáo Đề 4",
        pages_bgr=[base_doc_img, base_doc_img],
        pdf_bytes=pdf_bytes,
        ocr_text="Nội dung OCR tiếng Việt và English.",
    )

    folder = Path(meta["folder_path"])
    assert folder.is_dir()
    assert (folder / meta["pdf_file"]).is_file()
    assert (folder / meta["ocr_file"]).is_file()
    assert len(meta["image_files"]) == 2
    for img_name in meta["image_files"]:
        assert (folder / img_name).is_file()

    items = list_saved_documents(tmp_path)
    assert len(items) == 1
    assert items[0]["bundle_id"] == meta["bundle_id"]


def test_verify_output_dir_invalid_path_is_file(tmp_path: Path) -> None:
    file_path = tmp_path / "not_a_dir.txt"
    file_path.write_text("hello", encoding="utf-8")
    with pytest.raises(AppError) as exc_info:
        verify_output_dir(file_path)
    assert exc_info.value.code == ErrorCode.STORAGE_WRITE_FAILED


def test_export_text_pdf_vietnamese_selectable() -> None:
    sample_pages = [
        "GIẤY CHỨNG NHẬN\nTrường Đại học Sư phạm Hà Nội\nNội dung tiếng Việt đầy đủ dấu.",
        "Trang thứ hai có English text 12345.",
    ]
    pdf_bytes = text_to_pdf_bytes(sample_pages, title="Giấy chứng nhận")
    assert pdf_bytes.startswith(b"%PDF-")

    reader = PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) == 2
    p1 = reader.pages[0].extract_text() or ""
    p2 = reader.pages[1].extract_text() or ""
    assert "GIẤY CHỨNG NHẬN" in p1
    assert "Đại học Sư phạm Hà Nội" in p1
    assert "English text 12345" in p2


def test_export_empty_text_pdf_raises_error() -> None:
    with pytest.raises(AppError) as exc_info:
        text_to_pdf_bytes(["   ", ""])
    assert exc_info.value.code == ErrorCode.PDF_EXPORT_FAILED
