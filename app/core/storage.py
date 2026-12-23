from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from app.core.io_utils import write_image_unicode
from app.errors import AppError, ErrorCode


def _sanitize_name(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", (name or "").strip())
    cleaned = re.sub(r"\s+", "_", cleaned).strip("._")
    return cleaned[:60] if cleaned else "tai_lieu_quet"


def verify_output_dir(output_dir: Path) -> Path:
    try:
        resolved = output_dir.expanduser().resolve()
        if resolved.exists() and not resolved.is_dir():
            raise OSError(f"Đường dẫn '{resolved}' là tệp tin, không phải thư mục.")
        resolved.mkdir(parents=True, exist_ok=True)
        probe = resolved / ".write_probe.tmp"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return resolved
    except (OSError, ValueError) as exc:
        raise AppError(
            code=ErrorCode.STORAGE_WRITE_FAILED,
            title="Không thể ghi vào thư mục lưu trữ cố định",
            detail=f"Đường dẫn '{output_dir}' không hợp lệ hoặc thiếu quyền ghi ({exc}).",
            suggestion="Mở mục Cài đặt và chọn một thư mục có quyền ghi trên máy tính.",
            status_code=500,
        ) from exc


def save_document_bundle(
    output_dir: Path,
    doc_name: str,
    pages_bgr: list[np.ndarray],
    pdf_bytes: bytes,
    ocr_text: str = "",
) -> dict[str, Any]:
    target_root = verify_output_dir(output_dir)
    safe_name = _sanitize_name(doc_name)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    bundle_id = f"{safe_name}_{timestamp}"
    bundle_dir = target_root / bundle_id

    counter = 1
    while bundle_dir.exists():
        bundle_id = f"{safe_name}_{timestamp}_{counter}"
        bundle_dir = target_root / bundle_id
        counter += 1

    try:
        bundle_dir.mkdir(parents=True, exist_ok=True)

        pdf_filename = f"{safe_name}.pdf"
        pdf_path = bundle_dir / pdf_filename
        pdf_path.write_bytes(pdf_bytes)

        image_files: list[str] = []
        for idx, page in enumerate(pages_bgr, start=1):
            img_name = f"page_{idx:02d}.png"
            write_image_unicode(bundle_dir / img_name, page, ext=".png")
            image_files.append(img_name)

        ocr_filename: str | None = None
        if ocr_text.strip():
            ocr_filename = f"{safe_name}_ocr.txt"
            (bundle_dir / ocr_filename).write_text(ocr_text, encoding="utf-8")

        meta: dict[str, Any] = {
            "bundle_id": bundle_id,
            "doc_name": doc_name.strip() or safe_name,
            "safe_name": safe_name,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "page_count": len(pages_bgr),
            "pdf_file": pdf_filename,
            "pdf_size_bytes": len(pdf_bytes),
            "image_files": image_files,
            "ocr_file": ocr_filename,
            "folder_path": str(bundle_dir),
        }
        (bundle_dir / "metadata.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return meta
    except AppError:
        raise
    except (OSError, ValueError) as exc:
        raise AppError(
            code=ErrorCode.STORAGE_WRITE_FAILED,
            title="Lưu tài liệu thất bại",
            detail=f"Lỗi khi lưu tệp vào '{bundle_dir}': {exc}",
            suggestion="Kiểm tra dung lượng ổ đĩa trống và quyền ghi của thư mục lưu.",
            status_code=500,
        ) from exc


def list_saved_documents(output_dir: Path) -> list[dict[str, Any]]:
    if not output_dir.exists() or not output_dir.is_dir():
        return []

    items: list[dict[str, Any]] = []
    for meta_file in output_dir.glob("*/metadata.json"):
        try:
            data = json.loads(meta_file.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("bundle_id"):
                items.append(data)
        except (OSError, json.JSONDecodeError):
            continue

    items.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return items
