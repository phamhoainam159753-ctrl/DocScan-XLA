from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np

from app.core.io_utils import encode_image_b64
from app.errors import AppError, ErrorCode


def order_points(pts: np.ndarray) -> np.ndarray:
    pts_arr = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    rect = np.zeros((4, 2), dtype=np.float32)

    s = pts_arr.sum(axis=1)
    rect[0] = pts_arr[np.argmin(s)]
    rect[2] = pts_arr[np.argmax(s)]

    diff = np.diff(pts_arr, axis=1)
    rect[1] = pts_arr[np.argmin(diff)]
    rect[3] = pts_arr[np.argmax(diff)]
    return rect


def _angle_deg(p1: np.ndarray, p2: np.ndarray, p3: np.ndarray) -> float:
    v1 = p1 - p2
    v2 = p3 - p2
    denom = float(np.linalg.norm(v1) * np.linalg.norm(v2))
    if denom < 1e-6:
        return 0.0
    cosine = float(np.clip(np.dot(v1, v2) / denom, -1.0, 1.0))
    return math.degrees(math.acos(cosine))


def validate_quad(quad: np.ndarray, img_w: int, img_h: int) -> tuple[bool, float]:
    pts = order_points(quad)
    pts_i32 = pts.astype(np.int32).reshape(4, 1, 2)

    if not cv2.isContourConvex(pts_i32):
        return False, 0.0

    img_area = float(img_w * img_h)
    area = float(cv2.contourArea(pts_i32))
    area_ratio = area / img_area if img_area > 0 else 0.0
    if area_ratio < 0.10 or area_ratio > 0.985:
        return False, area_ratio

    for i in range(4):
        p_prev = pts[(i - 1) % 4]
        p_curr = pts[i]
        p_next = pts[(i + 1) % 4]
        ang = _angle_deg(p_prev, p_curr, p_next)
        if ang < 35.0 or ang > 145.0:
            return False, area_ratio

    return True, area_ratio


def _score_quad(
    quad: np.ndarray,
    gray: np.ndarray,
    img_w: int,
    img_h: int,
    ratio: float,
    is_inverted: bool = False,
) -> float:
    pts = order_points(quad)

    # 1. Angle regularity: ideal rectangle has all 4 corners near 90°
    angle_err = 0.0
    for i in range(4):
        ang = _angle_deg(pts[(i - 1) % 4], pts[i], pts[(i + 1) % 4])
        angle_err += abs(ang - 90.0)
    angle_score = max(0.0, 1.0 - angle_err / 180.0)

    # 2. Area score: prefer substantial documents (20%-85% of frame)
    if 0.18 <= ratio <= 0.88:
        area_score = 1.0
    elif ratio < 0.18:
        area_score = ratio / 0.18
    else:
        area_score = max(0.3, 1.0 - (ratio - 0.88) / 0.15)

    # 3. Border-hugging penalty: avoids locking onto shirts/walls/desk corners
    margin_x = img_w * 0.025
    margin_y = img_h * 0.025
    border_hits = 0
    for x, y in pts:
        if x <= margin_x or x >= img_w - 1 - margin_x:
            border_hits += 1
        if y <= margin_y or y >= img_h - 1 - margin_y:
            border_hits += 1
    border_penalty = 0.18 * border_hits

    # 4. Luminance contrast: documents are usually brighter than their surround
    mask = np.zeros((img_h, img_w), dtype=np.uint8)
    cv2.fillConvexPoly(mask, pts.astype(np.int32), 255)
    inside_mean = float(cv2.mean(gray, mask=mask)[0])
    outside_mask = cv2.bitwise_not(mask)
    outside_pixels = int(cv2.countNonZero(outside_mask))
    outside_mean = float(cv2.mean(gray, mask=outside_mask)[0]) if outside_pixels > 0 else inside_mean
    brightness_diff = (inside_mean - outside_mean) / 255.0

    brightness_score = 0.5 + np.clip(brightness_diff * 1.6, -0.5, 0.5)
    if is_inverted:
        # Strongly discourage inverted dark-blob detections unless very clean
        # and isolated (e.g. genuine dark document card on bright table)
        if border_hits >= 2 or inside_mean < 55.0:
            return -1.0
        brightness_score *= 0.45

    return 0.40 * angle_score + 0.25 * area_score + 0.35 * brightness_score - border_penalty


def _find_quad_from_contours(
    binary_img: np.ndarray,
    gray: np.ndarray,
    img_w: int,
    img_h: int,
    is_inverted: bool = False,
) -> tuple[np.ndarray | None, float, float]:
    contours, _ = cv2.findContours(
        binary_img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    if not contours:
        return None, 0.0, -1.0

    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:10]
    img_area = float(img_w * img_h)

    best_quad: np.ndarray | None = None
    best_ratio = 0.0
    best_score = -1.0

    for cnt in contours:
        area = float(cv2.contourArea(cnt))
        if area < 0.10 * img_area:
            continue
        peri = cv2.arcLength(cnt, True)
        for eps in (0.02, 0.03, 0.04, 0.05):
            approx = cv2.approxPolyDP(cnt, eps * peri, True)
            if len(approx) == 4:
                ok, ratio = validate_quad(approx, img_w, img_h)
                if ok:
                    quad = order_points(approx)
                    score = _score_quad(quad, gray, img_w, img_h, ratio, is_inverted=is_inverted)
                    if score > best_score:
                        best_quad, best_ratio, best_score = quad, ratio, score
                    break
    return best_quad, best_ratio, best_score


def _line_intersection(
    l1: tuple[float, float, float], l2: tuple[float, float, float]
) -> np.ndarray | None:
    a1, b1, c1 = l1
    a2, b2, c2 = l2
    det = a1 * b2 - a2 * b1
    if abs(det) < 1e-6:
        return None
    x = (c1 * b2 - c2 * b1) / det
    y = (a1 * c2 - a2 * c1) / det
    return np.array([x, y], dtype=np.float32)


def _segment_to_line(x1: float, y1: float, x2: float, y2: float) -> tuple[float, float, float]:
    a = y2 - y1
    b = x1 - x2
    c = a * x1 + b * y1
    return (a, b, c)


def _find_quad_from_hough(
    edges: np.ndarray, img_w: int, img_h: int
) -> tuple[np.ndarray | None, float]:
    min_len = int(min(img_w, img_h) * 0.22)
    lines = cv2.HoughLinesP(
        edges,
        rho=1,
        theta=np.pi / 180.0,
        threshold=70,
        minLineLength=max(40, min_len),
        maxLineGap=25,
    )
    if lines is None or len(lines) < 4:
        return None, 0.0

    horiz: list[tuple[float, tuple[float, float, float]]] = []
    vert: list[tuple[float, tuple[float, float, float]]] = []

    for seg in lines.reshape(-1, 4):
        x1, y1, x2, y2 = [float(v) for v in seg]
        dx = x2 - x1
        dy = y2 - y1
        angle = abs(math.degrees(math.atan2(dy, dx)))
        if angle > 90.0:
            angle = 180.0 - angle
        line = _segment_to_line(x1, y1, x2, y2)
        if angle <= 35.0:
            horiz.append(((y1 + y2) * 0.5, line))
        elif angle >= 55.0:
            vert.append(((x1 + x2) * 0.5, line))

    if len(horiz) < 2 or len(vert) < 2:
        return None, 0.0

    horiz.sort(key=lambda item: item[0])
    vert.sort(key=lambda item: item[0])

    top_line = horiz[0][1]
    bottom_line = horiz[-1][1]
    left_line = vert[0][1]
    right_line = vert[-1][1]

    corners: list[np.ndarray] = []
    for h_line, v_line in (
        (top_line, left_line),
        (top_line, right_line),
        (bottom_line, right_line),
        (bottom_line, left_line),
    ):
        pt = _line_intersection(h_line, v_line)
        if pt is None:
            return None, 0.0
        if (
            pt[0] < -img_w * 0.08
            or pt[0] > img_w * 1.08
            or pt[1] < -img_h * 0.08
            or pt[1] > img_h * 1.08
        ):
            return None, 0.0
        pt[0] = float(np.clip(pt[0], 0, img_w - 1))
        pt[1] = float(np.clip(pt[1], 0, img_h - 1))
        corners.append(pt)

    quad = np.array(corners, dtype=np.float32)
    ok, ratio = validate_quad(quad, img_w, img_h)
    if ok:
        return order_points(quad), ratio
    return None, 0.0


def _draw_quad_overlay(bgr: np.ndarray, quad: np.ndarray) -> np.ndarray:
    canvas = bgr.copy()
    pts = quad.astype(np.int32).reshape(4, 1, 2)
    cv2.polylines(canvas, [pts], True, (22, 163, 74), 4)
    for x, y in quad.astype(np.int32):
        cv2.circle(canvas, (int(x), int(y)), 10, (220, 38, 38), -1)
        cv2.circle(canvas, (int(x), int(y)), 12, (255, 255, 255), 2)
    return canvas


def _default_fallback_corners(img_w: int, img_h: int) -> list[list[float]]:
    mx = round(img_w * 0.05, 1)
    my = round(img_h * 0.05, 1)
    return [
        [mx, my],
        [round(img_w - 1 - mx, 1), my],
        [round(img_w - 1 - mx, 1), round(img_h - 1 - my, 1)],
        [mx, round(img_h - 1 - my, 1)],
    ]


def detect_document(bgr_img: np.ndarray, include_steps: bool = True) -> dict[str, Any]:
    orig_h, orig_w = bgr_img.shape[:2]
    max_dim = 900
    longest = max(orig_h, orig_w)
    if longest > max_dim:
        scale = max_dim / float(longest)
        work = cv2.resize(
            bgr_img,
            (max(1, int(round(orig_w * scale))), max(1, int(round(orig_h * scale)))),
            interpolation=cv2.INTER_AREA,
        )
    else:
        work = bgr_img.copy()

    wh, ww = work.shape[:2]
    scale_x = orig_w / float(ww)
    scale_y = orig_h / float(wh)

    # Ch.5 Lab color space + Ch.2 CLAHE on luminance channel
    lab = cv2.cvtColor(work, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    l_clahe = clahe.apply(l_ch)
    clahe_bgr = cv2.cvtColor(cv2.merge((l_clahe, a_ch, b_ch)), cv2.COLOR_LAB2BGR)

    # Ch.6 Morphological closing removes text strokes inside the page
    close_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    morph_l = cv2.morphologyEx(l_clahe, cv2.MORPH_CLOSE, close_kernel, iterations=2)

    # Ch.3 Bilateral + Gaussian smoothing keeps page edges sharp
    filtered = cv2.bilateralFilter(morph_l, d=9, sigmaColor=75, sigmaSpace=75)
    blurred = cv2.GaussianBlur(filtered, (5, 5), 0)

    # Ch.7 Auto-Canny edge detection
    median_val = float(np.median(blurred))
    lower = max(10, int(0.66 * median_val))
    upper = min(255, int(1.33 * median_val))
    if upper <= lower:
        lower, upper = 30, 120
    edges = cv2.Canny(blurred, lower, upper)
    dilate_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    edges_dilated = cv2.dilate(edges, dilate_kernel, iterations=1)

    # Collect scored candidates across strategies so a noisy dark blob never wins blindly
    candidates: list[tuple[float, np.ndarray, float, str]] = []

    def _add_candidate(q: np.ndarray | None, r: float, s: float, m: str) -> None:
        if q is not None and s >= 0.15:
            candidates.append((s, q, r, m))

    # Strategy A: Contour on Canny edges
    q_a, r_a, s_a = _find_quad_from_contours(edges_dilated, l_clahe, ww, wh)
    _add_candidate(q_a, r_a, s_a, "contour_canny")

    # Strategy B: Contour on Otsu thresholded morphology image (bright doc on darker bg)
    _, otsu = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    clean_k = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
    otsu_clean = cv2.morphologyEx(otsu, cv2.MORPH_CLOSE, clean_k, iterations=2)
    otsu_clean = cv2.morphologyEx(otsu_clean, cv2.MORPH_OPEN, clean_k, iterations=1)
    q_b, r_b, s_b = _find_quad_from_contours(otsu_clean, l_clahe, ww, wh)
    _add_candidate(q_b, r_b, s_b, "contour_otsu")

    # Strategy B2: Edge-closed contour using LAB luminance gradient
    if not candidates:
        l_blur = cv2.GaussianBlur(cv2.cvtColor(clahe_bgr, cv2.COLOR_BGR2GRAY), (5, 5), 0)
        med2 = float(np.median(l_blur))
        e2 = cv2.Canny(l_blur, max(10, int(0.5 * med2)), min(255, int(1.2 * med2)))
        e2_closed = cv2.morphologyEx(
            e2,
            cv2.MORPH_CLOSE,
            cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9)),
            iterations=2,
        )
        q_b2, r_b2, s_b2 = _find_quad_from_contours(e2_closed, l_clahe, ww, wh)
        _add_candidate(q_b2, r_b2, s_b2, "contour_canny_closed")

    # Strategy B3: Inverted Otsu (only for genuine dark card on bright table, heavily penalized if dark/edge-hugging)
    if not candidates:
        _, otsu_inv = cv2.threshold(
            blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
        )
        otsu_inv = cv2.morphologyEx(otsu_inv, cv2.MORPH_CLOSE, clean_k, iterations=2)
        q_b3, r_b3, s_b3 = _find_quad_from_contours(
            otsu_inv, l_clahe, ww, wh, is_inverted=True
        )
        _add_candidate(q_b3, r_b3, s_b3, "contour_otsu_inv")

    # Strategy C: Hough Line Transform fallback (Ch. 7.4)
    if not candidates:
        q_c, r_c = _find_quad_from_hough(edges_dilated, ww, wh)
        if q_c is not None:
            s_c = _score_quad(q_c, l_clahe, ww, wh, r_c)
            _add_candidate(q_c, r_c, s_c, "hough_lines")

    if candidates:
        candidates.sort(key=lambda item: item[0], reverse=True)
        _, quad, ratio, method = candidates[0]
    else:
        quad, ratio, method = None, 0.0, ""

    steps_b64: dict[str, str] = {}
    if include_steps:
        steps_b64["clahe"] = encode_image_b64(clahe_bgr, max_dim=480, quality=80)
        steps_b64["morphology"] = encode_image_b64(
            cv2.cvtColor(morph_l, cv2.COLOR_GRAY2BGR), max_dim=480, quality=80
        )
        steps_b64["canny"] = encode_image_b64(
            cv2.cvtColor(edges_dilated, cv2.COLOR_GRAY2BGR), max_dim=480, quality=80
        )

    if quad is None:
        fallback = _default_fallback_corners(orig_w, orig_h)
        if include_steps:
            steps_b64["detected"] = encode_image_b64(work, max_dim=480, quality=80)
        raise AppError(
            code=ErrorCode.DOCUMENT_NOT_FOUND,
            title="Không tự động phát hiện được biên tài liệu",
            detail=(
                "Hệ thống không tìm thấy khung tứ giác hợp lệ (diện tích >= 10% ảnh) "
                "sau khi thử Canny, phân ngưỡng Otsu/hình thái học và biến đổi Hough."
            ),
            suggestion=(
                "Hãy kéo chỉnh 4 góc thủ công trên ảnh gốc bên trái, hoặc chụp lại "
                "tài liệu trên nền tương phản rõ ràng hơn và đủ ánh sáng."
            ),
            status_code=422,
            meta={"fallback_corners": fallback, "steps": steps_b64},
        )

    if include_steps:
        overlay = _draw_quad_overlay(work, quad)
        steps_b64["detected"] = encode_image_b64(overlay, max_dim=480, quality=82)

    orig_quad = quad.copy()
    orig_quad[:, 0] *= scale_x
    orig_quad[:, 1] *= scale_y
    orig_quad[:, 0] = np.clip(orig_quad[:, 0], 0, orig_w - 1)
    orig_quad[:, 1] = np.clip(orig_quad[:, 1], 0, orig_h - 1)
    ordered = order_points(orig_quad)

    return {
        "corners": [[round(float(x), 1), round(float(y), 1)] for x, y in ordered],
        "method": method,
        "area_ratio": round(float(ratio), 4),
        "steps": steps_b64,
    }


def warp_perspective(bgr_img: np.ndarray, corners: list[list[float]]) -> np.ndarray:
    try:
        arr = np.asarray(corners, dtype=np.float32)
        if arr.shape != (4, 2) or not np.all(np.isfinite(arr)):
            raise ValueError("Cần đúng 4 tọa độ góc hữu hạn.")
    except (TypeError, ValueError) as exc:
        raise AppError(
            code=ErrorCode.INVALID_CORNERS,
            title="Tọa độ 4 góc không hợp lệ",
            detail=str(exc),
            suggestion="Vui lòng chọn đúng 4 góc tài liệu trên ảnh gốc.",
        ) from exc

    rect = order_points(arr)
    tl, tr, br, bl = rect

    width_a = float(np.linalg.norm(br - bl))
    width_b = float(np.linalg.norm(tr - tl))
    max_width = max(int(round(max(width_a, width_b))), 20)

    height_a = float(np.linalg.norm(tr - br))
    height_b = float(np.linalg.norm(tl - bl))
    max_height = max(int(round(max(height_a, height_b))), 20)

    dst = np.array(
        [
            [0, 0],
            [max_width - 1, 0],
            [max_width - 1, max_height - 1],
            [0, max_height - 1],
        ],
        dtype=np.float32,
    )

    matrix = cv2.getPerspectiveTransform(rect, dst)
    return cv2.warpPerspective(
        bgr_img,
        matrix,
        (max_width, max_height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
