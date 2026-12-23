from __future__ import annotations

from typing import Any


class ErrorCode:
    INVALID_FILE_FORMAT = "INVALID_FILE_FORMAT"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    IMAGE_QUALITY_WARNING = "IMAGE_QUALITY_WARNING"
    DOCUMENT_NOT_FOUND = "DOCUMENT_NOT_FOUND"
    INVALID_CORNERS = "INVALID_CORNERS"
    PDF_EXPORT_FAILED = "PDF_EXPORT_FAILED"
    STORAGE_WRITE_FAILED = "STORAGE_WRITE_FAILED"
    OCR_ENGINE_UNAVAILABLE = "OCR_ENGINE_UNAVAILABLE"
    OCR_FAILED = "OCR_FAILED"
    PAGE_NOT_FOUND = "PAGE_NOT_FOUND"


class AppError(Exception):
    def __init__(
        self,
        code: str,
        title: str,
        detail: str,
        suggestion: str,
        status_code: int = 400,
        meta: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(detail)
        self.code = code
        self.title = title
        self.detail = detail
        self.suggestion = suggestion
        self.status_code = status_code
        self.meta = meta or {}

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "code": self.code,
            "title": self.title,
            "detail": self.detail,
            "suggestion": self.suggestion,
        }
        if self.meta:
            payload["meta"] = self.meta
        return {"ok": False, "error": payload}
