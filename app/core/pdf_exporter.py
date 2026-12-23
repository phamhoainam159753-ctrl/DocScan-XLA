from __future__ import annotations

import io
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from app.errors import AppError, ErrorCode

_UNICODE_FONT_CACHE: tuple[str, str] | None = None
_FONT_CANDIDATES = (
    ("DocScanArial", r"C:\Windows\Fonts\arial.ttf", "DocScanArialBold", r"C:\Windows\Fonts\arialbd.ttf"),
    ("DocScanSegoe", r"C:\Windows\Fonts\segoeui.ttf", "DocScanSegoeBold", r"C:\Windows\Fonts\segoeuib.ttf"),
    ("DocScanTahoma", r"C:\Windows\Fonts\tahoma.ttf", "DocScanTahomaBold", r"C:\Windows\Fonts\tahomabd.ttf"),
    ("DocScanDejaVu", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DocScanDejaVuBold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
)


def _get_unicode_fonts() -> tuple[str, str]:
    global _UNICODE_FONT_CACHE
    if _UNICODE_FONT_CACHE is not None:
        return _UNICODE_FONT_CACHE

    registered = set(pdfmetrics.getRegisteredFontNames())
    for reg_name, reg_path, bold_name, bold_path in _FONT_CANDIDATES:
        if Path(reg_path).is_file():
            if reg_name not in registered:
                pdfmetrics.registerFont(TTFont(reg_name, reg_path))
            if Path(bold_path).is_file():
                if bold_name not in registered:
                    pdfmetrics.registerFont(TTFont(bold_name, bold_path))
                _UNICODE_FONT_CACHE = (reg_name, bold_name)
            else:
                _UNICODE_FONT_CACHE = (reg_name, reg_name)
            return _UNICODE_FONT_CACHE

    return ("Helvetica", "Helvetica-Bold")


def _wrap_text_line(text: str, font_name: str, font_size: float, max_width: float) -> list[str]:
    if not text:
        return [""]
    words = text.split(" ")
    wrapped: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if pdfmetrics.stringWidth(candidate, font_name, font_size) <= max_width:
            current = candidate
            continue
        if current:
            wrapped.append(current)
            current = ""
        # Handle very long single token without spaces
        if pdfmetrics.stringWidth(word, font_name, font_size) <= max_width:
            current = word
        else:
            chunk = ""
            for ch in word:
                if pdfmetrics.stringWidth(chunk + ch, font_name, font_size) <= max_width:
                    chunk += ch
                else:
                    if chunk:
                        wrapped.append(chunk)
                    chunk = ch
            current = chunk
    if current:
        wrapped.append(current)
    return wrapped or [""]


def text_to_pdf_bytes(page_texts: list[str], title: str = "") -> bytes:
    cleaned_pages = [str(t or "").strip() for t in page_texts]
    if not any(cleaned_pages):
        raise AppError(
            code=ErrorCode.PDF_EXPORT_FAILED,
            title="Chưa có nội dung văn bản để xuất PDF",
            detail="Không tìm thấy văn bản OCR nào trên các trang đã chọn.",
            suggestion="Hãy bấm 'Chạy OCR trang này' trước khi xuất PDF văn bản, hoặc chọn chế độ 'Hình ảnh tài liệu quét'.",
        )

    buf = io.BytesIO()
    try:
        font_regular, font_bold = _get_unicode_fonts()
        page_w, page_h = A4
        margin_x = 48.0
        margin_top = 52.0
        margin_bottom = 48.0
        max_width = page_w - 2 * margin_x
        body_size = 11.5
        line_height = 17.5

        pdf = canvas.Canvas(buf, pagesize=A4)
        if title:
            pdf.setTitle(title)

        total_pages = len(cleaned_pages)
        for idx, page_text in enumerate(cleaned_pages, start=1):
            y = page_h - margin_top

            if total_pages > 1:
                pdf.setFont(font_bold, 12.0)
                pdf.setFillColorRGB(0.15, 0.25, 0.45)
                pdf.drawString(margin_x, y, f"Trang {idx}")
                y -= 24.0
                pdf.setStrokeColorRGB(0.82, 0.85, 0.90)
                pdf.line(margin_x, y + 10.0, page_w - margin_x, y + 10.0)
                pdf.setFillColorRGB(0.08, 0.08, 0.08)

            pdf.setFont(font_regular, body_size)
            pdf.setFillColorRGB(0.08, 0.08, 0.08)

            for raw_line in (page_text or "").splitlines():
                wrapped = _wrap_text_line(raw_line, font_regular, body_size, max_width)
                for line in wrapped:
                    if y < margin_bottom:
                        pdf.showPage()
                        y = page_h - margin_top
                        pdf.setFont(font_regular, body_size)
                        pdf.setFillColorRGB(0.08, 0.08, 0.08)
                    if line:
                        pdf.drawString(margin_x, y, line)
                    y -= line_height

            pdf.showPage()

        pdf.save()
    except AppError:
        raise
    except Exception as exc:
        raise AppError(
            code=ErrorCode.PDF_EXPORT_FAILED,
            title="Xuất PDF văn bản thất bại",
            detail=f"Không thể tạo tệp PDF từ văn bản: {exc}",
            suggestion="Kiểm tra nội dung OCR và thử xuất lại.",
            status_code=500,
        ) from exc

    pdf_bytes = buf.getvalue()
    if not pdf_bytes.startswith(b"%PDF-") or len(pdf_bytes) < 100:
        raise AppError(
            code=ErrorCode.PDF_EXPORT_FAILED,
            title="Tệp PDF tạo ra không hợp lệ",
            detail="Dữ liệu PDF xuất ra bị thiếu header hoặc quá ngắn.",
            suggestion="Vui lòng thử xuất PDF một lần nữa.",
            status_code=500,
        )
    return pdf_bytes


def images_to_pdf_bytes(bgr_images: list[np.ndarray]) -> bytes:
    if not bgr_images:
        raise AppError(
            code=ErrorCode.PDF_EXPORT_FAILED,
            title="Không có trang nào để xuất PDF",
            detail="Danh sách trang tài liệu rỗng.",
            suggestion="Hãy tải lên và quét ít nhất một trang tài liệu trước khi xuất PDF.",
        )

    buf = io.BytesIO()
    try:
        pdf = canvas.Canvas(buf)
        margin = 18.0
        for idx, bgr in enumerate(bgr_images, start=1):
            if bgr is None or not isinstance(bgr, np.ndarray) or bgr.size == 0:
                raise ValueError(f"Trang {idx} không có dữ liệu ảnh hợp lệ.")

            if bgr.ndim == 2:
                rgb = cv2.cvtColor(bgr, cv2.COLOR_GRAY2RGB)
            else:
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

            pil_img = Image.fromarray(rgb)
            img_w, img_h = pil_img.size
            if img_w <= 0 or img_h <= 0:
                raise ValueError(f"Trang {idx} có kích thước không hợp lệ.")

            page_size = landscape(A4) if img_w > img_h * 1.1 else A4
            page_w, page_h = page_size
            pdf.setPageSize(page_size)

            avail_w = page_w - 2 * margin
            avail_h = page_h - 2 * margin
            scale = min(avail_w / float(img_w), avail_h / float(img_h))
            draw_w = img_w * scale
            draw_h = img_h * scale
            x = (page_w - draw_w) / 2.0
            y = (page_h - draw_h) / 2.0

            img_buf = io.BytesIO()
            pil_img.save(img_buf, format="JPEG", quality=92)
            img_buf.seek(0)

            pdf.drawImage(
                ImageReader(img_buf),
                x,
                y,
                width=draw_w,
                height=draw_h,
                preserveAspectRatio=True,
            )
            pdf.showPage()

        pdf.save()
    except AppError:
        raise
    except Exception as exc:
        raise AppError(
            code=ErrorCode.PDF_EXPORT_FAILED,
            title="Chuyển đổi sang PDF thất bại",
            detail=f"Không thể tạo tệp PDF: {exc}",
            suggestion="Kiểm tra lại các trang ảnh đã quét và thử xuất lại.",
            status_code=500,
        ) from exc

    pdf_bytes = buf.getvalue()
    if not pdf_bytes.startswith(b"%PDF-") or len(pdf_bytes) < 100:
        raise AppError(
            code=ErrorCode.PDF_EXPORT_FAILED,
            title="Tệp PDF tạo ra không hợp lệ",
            detail="Dữ liệu PDF xuất ra bị thiếu header hoặc quá ngắn.",
            suggestion="Vui lòng thử quét lại tài liệu và xuất PDF một lần nữa.",
            status_code=500,
        )
    return pdf_bytes
