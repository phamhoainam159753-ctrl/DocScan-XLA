from __future__ import annotations

import numpy as np
import pytest

from app.core.enhancer import enhance_document


def test_rotation_dimensions(base_doc_img: np.ndarray) -> None:
    h, w = base_doc_img.shape[:2]

    r90 = enhance_document(base_doc_img, rotate=90)
    assert r90.shape[:2] == (w, h)

    r180 = enhance_document(base_doc_img, rotate=180)
    assert r180.shape[:2] == (h, w)

    r270 = enhance_document(base_doc_img, rotate=270)
    assert r270.shape[:2] == (w, h)


def test_brightness_contrast_no_overflow(base_doc_img: np.ndarray) -> None:
    bright = enhance_document(base_doc_img, brightness=100, contrast=2.0)
    dark = enhance_document(base_doc_img, brightness=-100, contrast=0.5)

    assert bright.dtype == np.uint8 and dark.dtype == np.uint8
    assert np.mean(bright) > np.mean(base_doc_img)
    assert np.mean(dark) < np.mean(base_doc_img)


@pytest.mark.parametrize(
    "mode",
    ["original", "color_enhance", "grayscale", "bw_adaptive", "bw_otsu"],
)
def test_enhance_modes_and_sharpen(base_doc_img: np.ndarray, mode: str) -> None:
    out = enhance_document(base_doc_img, mode=mode, sharpen=True)
    assert out.shape == base_doc_img.shape
    assert out.dtype == np.uint8
    if mode in ("bw_adaptive", "bw_otsu"):
        unique_vals = set(np.unique(out))
        assert unique_vals <= {0, 255}
