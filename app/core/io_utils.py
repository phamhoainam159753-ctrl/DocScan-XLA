from __future__ import annotations

import base64
import io
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE_BYTES, MAX_FILE_SIZE_MB
from app.errors import AppError, ErrorCode


def load_image_from_bytes(raw_bytes: bytes, filename: str = "") -> np.ndarray:
    if not raw_bytes:
        raise AppError(
            code=ErrorCode.INVALID_FILE_FORMAT,
            title="Tệp ảnh rỗng",
            detail="Không có dữ liệu trong tệp tải lên.",
            suggestion="Vui lòng chọn một ảnh hợp lệ (.jpg, .jpeg, .png, .webp, .bmp, .tif).",
        )

    if len(raw_bytes) > MAX_FILE_SIZE_BYTES:
        raise AppError(
            code=ErrorCode.FILE_TOO_LARGE,
            title="Dung lượng ảnh quá lớn",
            detail=f"Kích thước tệp vượt quá giới hạn {MAX_FILE_SIZE_MB} MB.",
            suggestion="Vui lòng nén ảnh hoặc giảm độ phân giải trước khi tải lên.",
            status_code=413,
        )

    if filename:
        ext = Path(filename).suffix.lower()
        if ext and ext not in ALLOWED_EXTENSIONS:
            raise AppError(
                code=ErrorCode.INVALID_FILE_FORMAT,
                title="Định dạng tệp không được hỗ trợ",
                detail=f"Tệp '{filename}' có đuôi '{ext}' không nằm trong danh sách ảnh hợp lệ.",
                suggestion="Hỗ trợ các định dạng: .jpg, .jpeg, .png, .webp, .bmp, .tif, .tiff.",
            )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", img.size, (255, 255, 255))
                converted = img.convert("RGBA")
                background.paste(converted, mask=converted.split()[-1])
                rgb = np.asarray(background, dtype=np.uint8)
            else:
                rgb = np.asarray(img.convert("RGB"), dtype=np.uint8)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise AppError(
            code=ErrorCode.INVALID_FILE_FORMAT,
            title="Không thể đọc tệp ảnh",
            detail=f"Dữ liệu ảnh bị hỏng hoặc không đúng định dạng ({exc}).",
            suggestion="Hãy kiểm tra lại tệp ảnh hoặc xuất lại sang định dạng JPG/PNG.",
        ) from exc

    if rgb.ndim != 3 or rgb.shape[0] < 10 or rgb.shape[1] < 10:
        raise AppError(
            code=ErrorCode.INVALID_FILE_FORMAT,
            title="Kích thước ảnh không hợp lệ",
            detail="Ảnh quá nhỏ hoặc không có đủ dữ liệu điểm ảnh.",
            suggestion="Vui lòng sử dụng ảnh tài liệu có độ phân giải rõ nét hơn (tối thiểu 10x10 px).",
        )

    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def decode_data_url_image(data_url: str) -> np.ndarray:
    raw = (data_url or "").strip()
    if "," in raw and raw.startswith("data:"):
        raw = raw.split(",", 1)[1]
    try:
        img_bytes = base64.b64decode(raw, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise AppError(
            code=ErrorCode.INVALID_FILE_FORMAT,
            title="Dữ liệu ảnh camera không hợp lệ",
            detail="Không thể giải mã ảnh Base64 gửi từ trình duyệt.",
            suggestion="Vui lòng chụp lại ảnh từ camera hoặc tải ảnh từ máy tính.",
        ) from exc
    return load_image_from_bytes(img_bytes, filename="camera.jpg")


def read_image_unicode(path: Path) -> np.ndarray:
    raw = path.read_bytes()
    return load_image_from_bytes(raw, filename=path.name)


def write_image_unicode(path: Path, bgr_img: np.ndarray, ext: str = ".png") -> None:
    suffix = ext if ext.startswith(".") else f".{ext}"
    ok, buf = cv2.imencode(suffix, bgr_img)
    if not ok:
        raise ValueError(f"cv2.imencode thất bại cho định dạng {suffix}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(buf.tobytes())


def encode_image_b64(
    bgr_img: np.ndarray,
    max_dim: int | None = None,
    fmt: str = ".jpg",
    quality: int = 88,
) -> str:
    img = bgr_img
    if max_dim is not None:
        h, w = img.shape[:2]
        longest = max(h, w)
        if longest > max_dim:
            scale = max_dim / float(longest)
            img = cv2.resize(
                img,
                (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
                interpolation=cv2.INTER_AREA,
            )

    params: list[int] = []
    mime = "image/jpeg"
    if fmt.lower() == ".png":
        mime = "image/png"
    else:
        fmt = ".jpg"
        params = [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)]

    ok, buf = cv2.imencode(fmt, img, params)
    if not ok:
        raise ValueError("Không thể mã hóa ảnh sang Base64.")
    encoded = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"
