from __future__ import annotations

import numpy as np
import pytest

from app.core.detector import detect_document, warp_perspective
from app.core.quality import analyze_image_quality
from app.errors import AppError, ErrorCode
from tests.conftest import quad_iou


@pytest.mark.parametrize(
    "fixture_name",
    [
        "uniform_doc_scene",
        "perspective_doc_scene",
        "shadow_doc_scene",
        "low_light_doc_scene",
        "noisy_bg_doc_scene",
    ],
)
def test_detect_and_warp_various_conditions(request, fixture_name: str) -> None:
    img, gt = request.getfixturevalue(fixture_name)
    result = detect_document(img, include_steps=True)

    assert len(result["corners"]) == 4
    assert result["area_ratio"] >= 0.10
    assert {"clahe", "morphology", "canny", "detected"} <= set(result["steps"].keys())

    iou = quad_iou(np.array(result["corners"], dtype=np.float32), gt, img.shape[1], img.shape[0])
    assert iou >= 0.85, f"{fixture_name}: expected IoU >= 0.85, got {iou:.3f} via {result['method']}"

    warped = warp_perspective(img, result["corners"])
    assert warped.ndim == 3
    assert warped.shape[0] > 400 and warped.shape[1] > 300


def test_detect_no_document_raises_standard_error(no_doc_img: np.ndarray) -> None:
    with pytest.raises(AppError) as exc_info:
        detect_document(no_doc_img, include_steps=True)

    err = exc_info.value
    assert err.code == ErrorCode.DOCUMENT_NOT_FOUND
    assert len(err.meta.get("fallback_corners", [])) == 4


def test_quality_warnings_blurry_and_low_light(
    blurry_doc_img: np.ndarray, low_light_doc_scene: tuple[np.ndarray, np.ndarray]
) -> None:
    blur_report = analyze_image_quality(blurry_doc_img)
    assert any(w["code"] == ErrorCode.IMAGE_QUALITY_WARNING for w in blur_report["warnings"])
    assert any("mờ" in w["title"].lower() for w in blur_report["warnings"])

    low_img, _ = low_light_doc_scene
    low_report = analyze_image_quality(low_img)
    assert any(w["code"] == ErrorCode.IMAGE_QUALITY_WARNING for w in low_report["warnings"])
    assert any("thiếu sáng" in w["title"].lower() for w in low_report["warnings"])


def test_detector_ignores_dark_edge_hugging_blob() -> None:
    # Simulate a webcam frame with a dark shirt touching the left/bottom borders
    # and no real document rectangle — should fall back instead of locking onto the shirt.
    scene = np.full((720, 1280, 3), (185, 190, 182), dtype=np.uint8)
    shirt_poly = np.array([[0, 260], [210, 160], [340, 719], [0, 719]], dtype=np.int32)
    cv2_ok = __import__("cv2")
    cv2_ok.fillPoly(scene, [shirt_poly], (28, 28, 32))

    with pytest.raises(AppError) as exc_info:
        detect_document(scene, include_steps=False)
    assert exc_info.value.code == ErrorCode.DOCUMENT_NOT_FOUND
