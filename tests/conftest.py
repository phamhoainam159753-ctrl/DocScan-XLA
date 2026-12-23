from __future__ import annotations

import cv2
import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\times.ttf",
    ):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_document_page(width: int = 560, height: int = 760) -> np.ndarray:
    img = Image.new("RGB", (width, height), (250, 250, 248))
    draw = ImageDraw.Draw(img)

    title_font = _load_font(30)
    body_font = _load_font(22)

    draw.text((40, 50), "BÁO CÁO XỬ LÝ ẢNH SỐ", fill=(15, 23, 42), font=title_font)
    draw.text((40, 100), "Document Scanner Demo", fill=(30, 58, 138), font=body_font)
    draw.line([(40, 145), (width - 40, 145)], fill=(30, 41, 59), width=3)

    lines = [
        "1. Tự động phát hiện biên tài liệu.",
        "2. Biến đổi phối cảnh làm phẳng trang.",
        "3. Chỉnh độ sáng và tương phản ảnh.",
        "4. Xuất tài liệu sang định dạng PDF.",
        "5. OCR Vietnamese and English text.",
        "FIT.HNUE - 2025",
    ]
    y = 190
    for line in lines:
        draw.text((40, y), line, fill=(20, 20, 20), font=body_font)
        y += 62

    draw.rectangle([(40, 600), (width - 40, 700)], outline=(71, 85, 105), width=2)
    draw.text((60, 635), "Kiểm thử tự động thành công", fill=(15, 23, 42), font=body_font)

    rgb = np.asarray(img, dtype=np.uint8)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def place_document_on_bg(
    doc_bgr: np.ndarray,
    dst_corners: np.ndarray,
    canvas_w: int = 800,
    canvas_h: int = 1000,
    bg_color: tuple[int, int, int] = (55, 65, 81),
    bg_img: np.ndarray | None = None,
) -> np.ndarray:
    if bg_img is not None:
        canvas = cv2.resize(bg_img, (canvas_w, canvas_h))
    else:
        canvas = np.full((canvas_h, canvas_w, 3), bg_color, dtype=np.uint8)

    dh, dw = doc_bgr.shape[:2]
    src = np.array([[0, 0], [dw - 1, 0], [dw - 1, dh - 1], [0, dh - 1]], dtype=np.float32)
    dst = dst_corners.astype(np.float32)
    mat = cv2.getPerspectiveTransform(src, dst)
    warped = cv2.warpPerspective(doc_bgr, mat, (canvas_w, canvas_h))

    mask = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    cv2.fillConvexPoly(mask, dst.astype(np.int32), 255)
    canvas[mask == 255] = warped[mask == 255]
    return canvas


def quad_iou(quad_a: np.ndarray, quad_b: np.ndarray, w: int = 800, h: int = 1000) -> float:
    mask_a = np.zeros((h, w), dtype=np.uint8)
    mask_b = np.zeros((h, w), dtype=np.uint8)
    cv2.fillConvexPoly(mask_a, np.asarray(quad_a, dtype=np.int32), 1)
    cv2.fillConvexPoly(mask_b, np.asarray(quad_b, dtype=np.int32), 1)
    inter = float(np.sum((mask_a & mask_b) > 0))
    union = float(np.sum((mask_a | mask_b) > 0))
    return inter / union if union > 0 else 0.0


@pytest.fixture(scope="session")
def base_doc_img() -> np.ndarray:
    return render_document_page()


@pytest.fixture(scope="session")
def uniform_doc_scene(base_doc_img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    gt = np.array([[120, 110], [680, 110], [680, 880], [120, 880]], dtype=np.float32)
    img = place_document_on_bg(base_doc_img, gt, bg_color=(45, 55, 72))
    return img, gt


@pytest.fixture(scope="session")
def perspective_doc_scene(base_doc_img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    gt = np.array([[150, 140], [690, 95], [735, 860], [85, 895]], dtype=np.float32)
    img = place_document_on_bg(base_doc_img, gt, bg_color=(52, 62, 74))
    return img, gt


@pytest.fixture(scope="session")
def shadow_doc_scene(base_doc_img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    gt = np.array([[120, 120], [680, 115], [690, 890], [110, 885]], dtype=np.float32)
    img = place_document_on_bg(base_doc_img, gt, bg_color=(48, 52, 60))
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    grad = np.clip(0.42 + 0.58 * (xx / w * 0.7 + yy / h * 0.3), 0.38, 1.0)
    shaded = np.clip(img.astype(np.float32) * grad[:, :, None], 0, 255).astype(np.uint8)
    return shaded, gt


@pytest.fixture(scope="session")
def low_light_doc_scene(base_doc_img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    gt = np.array([[125, 115], [675, 115], [675, 885], [125, 885]], dtype=np.float32)
    img = place_document_on_bg(base_doc_img, gt, bg_color=(35, 38, 44))
    dark = np.clip(img.astype(np.float32) * 0.25, 0, 255).astype(np.uint8)
    return dark, gt


@pytest.fixture(scope="session")
def noisy_bg_doc_scene(base_doc_img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(42)
    bg = rng.integers(35, 95, size=(1000, 800, 3), dtype=np.uint8)
    bg = cv2.GaussianBlur(bg, (5, 5), 0)
    gt = np.array([[120, 120], [685, 130], [675, 880], [115, 875]], dtype=np.float32)
    img = place_document_on_bg(base_doc_img, gt, bg_img=bg)
    return img, gt


@pytest.fixture(scope="session")
def no_doc_img() -> np.ndarray:
    return np.full((800, 600, 3), 120, dtype=np.uint8)


@pytest.fixture(scope="session")
def blurry_doc_img(uniform_doc_scene: tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    img, _ = uniform_doc_scene
    return cv2.GaussianBlur(img, (31, 31), 9.0)
