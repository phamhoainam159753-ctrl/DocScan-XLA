from __future__ import annotations

from typing import Any

import cv2
import numpy as np

from app.errors import ErrorCode


def _fft_high_freq_ratio(gray: np.ndarray) -> float:
    h, w = gray.shape
    if h < 16 or w < 16:
        return 0.0
    scale = min(1.0, 512.0 / float(max(h, w)))
    if scale < 1.0:
        small = cv2.resize(
            gray,
            (max(16, int(w * scale)), max(16, int(h * scale))),
            interpolation=cv2.INTER_AREA,
        )
    else:
        small = gray

    sh, sw = small.shape
    f = np.fft.fft2(small.astype(np.float32))
    fshift = np.fft.fftshift(f)
    magnitude = np.abs(fshift)

    cy, cx = sh // 2, sw // 2
    radius = max(4, int(min(sh, sw) * 0.10))
    yy, xx = np.ogrid[:sh, :sw]
    low_mask = (yy - cy) ** 2 + (xx - cx) ** 2 <= radius ** 2

    total_energy = float(np.sum(magnitude)) + 1e-9
    high_energy = float(np.sum(magnitude[~low_mask]))
    return high_energy / total_energy


def analyze_image_quality(bgr_img: np.ndarray) -> dict[str, Any]:
    gray = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY)

    mean_brightness = float(np.mean(gray))
    contrast_std = float(np.std(gray))
    dark_ratio = float(np.mean(gray < 30))
    bright_ratio = float(np.mean(gray > 235))

    laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    fft_hf_ratio = _fft_high_freq_ratio(gray)

    warnings: list[dict[str, str]] = []

    if (laplacian_var < 35.0 and fft_hf_ratio < 0.08) or laplacian_var < 20.0:
        warnings.append(
            {
                "code": ErrorCode.IMAGE_QUALITY_WARNING,
                "title": "Ảnh có dấu hiệu bị mờ",
                "detail": (
                    f"Chỉ số nét Laplacian = {laplacian_var:.1f}, "
                    f"tỷ lệ năng lượng tần số cao (FFT) = {fft_hf_ratio:.3f}."
                ),
                "suggestion": (
                    "Nên giữ chắc tay khi chụp hoặc bật tùy chọn 'Làm sắc nét'. "
                    "Ảnh mờ có thể làm giảm độ chính xác phát hiện biên và OCR."
                ),
            }
        )

    if mean_brightness < 55.0:
        warnings.append(
            {
                "code": ErrorCode.IMAGE_QUALITY_WARNING,
                "title": "Ảnh thiếu sáng",
                "detail": (
                    f"Độ sáng trung bình = {mean_brightness:.1f}/255 "
                    f"(tỷ lệ vùng tối = {dark_ratio * 100:.1f}%)."
                ),
                "suggestion": (
                    "Nên chụp ở nơi đủ sáng hoặc tăng thanh trượt Độ sáng và chọn "
                    "bộ lọc 'Tăng nét màu' / 'Scan Đen-Trắng'."
                ),
            }
        )
    elif mean_brightness > 225.0 and contrast_std < 30.0:
        warnings.append(
            {
                "code": ErrorCode.IMAGE_QUALITY_WARNING,
                "title": "Ảnh quá sáng hoặc độ tương phản thấp",
                "detail": (
                    f"Độ sáng trung bình = {mean_brightness:.1f}/255, "
                    f"độ lệch chuẩn tương phản = {contrast_std:.1f}."
                ),
                "suggestion": (
                    "Tránh ánh đèn chiếu trực tiếp gây lóa trang giấy; "
                    "có thể giảm Độ sáng và tăng Tương phản."
                ),
            }
        )

    return {
        "metrics": {
            "mean_brightness": round(mean_brightness, 2),
            "contrast_std": round(contrast_std, 2),
            "dark_ratio": round(dark_ratio, 4),
            "bright_ratio": round(bright_ratio, 4),
            "laplacian_var": round(laplacian_var, 2),
            "fft_hf_ratio": round(fft_hf_ratio, 4),
        },
        "warnings": warnings,
    }
