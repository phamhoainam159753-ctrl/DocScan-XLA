from __future__ import annotations

import cv2
import numpy as np

VALID_MODES = {"original", "color_enhance", "grayscale", "bw_adaptive", "bw_otsu"}


def _rotate_image(img: np.ndarray, angle: int) -> np.ndarray:
    norm = int(angle) % 360
    if norm == 0:
        return img
    if norm == 90:
        return cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    if norm == 180:
        return cv2.rotate(img, cv2.ROTATE_180)
    if norm == 270:
        return cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)

    h, w = img.shape[:2]
    center = (w / 2.0, h / 2.0)
    mat = cv2.getRotationMatrix2D(center, -float(norm), 1.0)
    cos_v = abs(mat[0, 0])
    sin_v = abs(mat[0, 1])
    new_w = int(h * sin_v + w * cos_v)
    new_h = int(h * cos_v + w * sin_v)
    mat[0, 2] += (new_w / 2.0) - center[0]
    mat[1, 2] += (new_h / 2.0) - center[1]
    return cv2.warpAffine(
        img,
        mat,
        (new_w, new_h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(255, 255, 255),
    )


def _gray_world_white_balance(bgr: np.ndarray) -> np.ndarray:
    img_f = bgr.astype(np.float32)
    b_mean, g_mean, r_mean = (
        float(np.mean(img_f[:, :, 0])),
        float(np.mean(img_f[:, :, 1])),
        float(np.mean(img_f[:, :, 2])),
    )
    gray_mean = (b_mean + g_mean + r_mean) / 3.0
    if gray_mean < 1e-3:
        return bgr
    for ch, ch_mean in enumerate((b_mean, g_mean, r_mean)):
        if ch_mean > 1e-3:
            img_f[:, :, ch] *= gray_mean / ch_mean
    return np.clip(img_f, 0, 255).astype(np.uint8)


def _apply_clahe_lab(bgr: np.ndarray, clip_limit: float = 2.0) -> np.ndarray:
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8))
    l_eq = clahe.apply(l_ch)
    merged = cv2.merge((l_eq, a_ch, b_ch))
    return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)


def enhance_document(
    bgr_img: np.ndarray,
    rotate: int = 0,
    brightness: float = 0.0,
    contrast: float = 1.0,
    mode: str = "original",
    sharpen: bool = False,
) -> np.ndarray:
    img = bgr_img.copy()

    if rotate:
        img = _rotate_image(img, int(rotate))

    selected_mode = mode if mode in VALID_MODES else "original"

    if selected_mode == "color_enhance":
        img = _gray_world_white_balance(img)
        img = _apply_clahe_lab(img, clip_limit=2.2)
    elif selected_mode == "grayscale":
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        gray_eq = clahe.apply(gray)
        img = cv2.cvtColor(gray_eq, cv2.COLOR_GRAY2BGR)
    elif selected_mode == "bw_adaptive":
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))
        bg = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel)
        normalized = cv2.divide(gray, bg, scale=255)
        bw = cv2.adaptiveThreshold(
            normalized,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            21,
            10,
        )
        img = cv2.cvtColor(bw, cv2.COLOR_GRAY2BGR)
    elif selected_mode == "bw_otsu":
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        _, bw = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        img = cv2.cvtColor(bw, cv2.COLOR_GRAY2BGR)

    b_val = float(np.clip(brightness, -100.0, 100.0))
    c_val = float(np.clip(contrast, 0.5, 2.0))
    if abs(b_val) > 1e-3 or abs(c_val - 1.0) > 1e-3:
        adjusted = img.astype(np.float32) * c_val + b_val
        img = np.clip(adjusted, 0, 255).astype(np.uint8)

    if sharpen:
        blurred = cv2.GaussianBlur(img, (0, 0), 2.0)
        img = cv2.addWeighted(img, 1.5, blurred, -0.5, 0)

    return img
