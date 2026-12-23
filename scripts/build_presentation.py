from __future__ import annotations

import base64
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.detector import detect_document, warp_perspective
from app.core.enhancer import enhance_document
from tests.conftest import place_document_on_bg, render_document_page

# Visual palette
NAVY = RGBColor(0x0F, 0x27, 0x44)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
BLUE_SOFT = RGBColor(0xEF, 0xF6, 0xFF)
BLUE_BORDER = RGBColor(0xBF, 0xDB, 0xFE)
GREEN = RGBColor(0x15, 0x80, 0x3D)
GREEN_SOFT = RGBColor(0xE7, 0xF6, 0xEC)
AMBER = RGBColor(0xB4, 0x53, 0x09)
AMBER_SOFT = RGBColor(0xFE, 0xF3, 0xC7)
RED = RGBColor(0xB9, 0x1C, 0x1C)
RED_SOFT = RGBColor(0xFE, 0xE2, 0xE2)
BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CARD_BORDER = RGBColor(0xCB, 0xD5, 0xE1)
TEXT_DARK = RGBColor(0x1E, 0x29, 0x3B)
TEXT_MUTED = RGBColor(0x47, 0x55, 0x69)

FONT_NAME = "Segoe UI"
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
TOTAL_SLIDES = 8


def _decode_b64_to_file(data_url: str, path: Path) -> None:
    raw = data_url.split(",", 1)[1] if "," in data_url else data_url
    path.write_bytes(base64.b64decode(raw))


def _save_bgr(img: np.ndarray, path: Path) -> None:
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        raise RuntimeError(f"Cannot encode {path}")
    path.write_bytes(buf.tobytes())


def generate_demo_images(out_dir: Path) -> dict[str, Path]:
    base_doc = render_document_page()
    paths: dict[str, Path] = {}

    # 1. Perspective scene
    gt_persp = np.array([[150, 140], [690, 95], [735, 860], [85, 895]], dtype=np.float32)
    persp_scene = place_document_on_bg(base_doc, gt_persp, bg_color=(48, 58, 74))
    det_p = detect_document(persp_scene, include_steps=True)
    warped_p = warp_perspective(persp_scene, det_p["corners"])

    paths["orig_persp"] = out_dir / "orig_persp.png"
    paths["persp_warped"] = out_dir / "persp_warped.png"
    _save_bgr(persp_scene, paths["orig_persp"])
    _save_bgr(warped_p, paths["persp_warped"])

    for key in ("morphology", "canny", "detected"):
        p = out_dir / f"step_{key}.png"
        _decode_b64_to_file(det_p["steps"][key], p)
        paths[f"step_{key}"] = p

    # 2. Shadow scene
    gt_shadow = np.array([[120, 120], [680, 115], [690, 890], [110, 885]], dtype=np.float32)
    shadow_base = place_document_on_bg(base_doc, gt_shadow, bg_color=(46, 52, 62))
    h, w = shadow_base.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    grad = np.clip(0.40 + 0.60 * (xx / w * 0.72 + yy / h * 0.28), 0.36, 1.0)
    shadow_scene = np.clip(shadow_base.astype(np.float32) * grad[:, :, None], 0, 255).astype(np.uint8)
    det_s = detect_document(shadow_scene, include_steps=True)
    warped_s = warp_perspective(shadow_scene, det_s["corners"])
    color_s = enhance_document(warped_s, mode="color_enhance", sharpen=True)
    bw_s = enhance_document(warped_s, mode="bw_adaptive", sharpen=True)

    paths["shadow_orig"] = out_dir / "shadow_orig.png"
    paths["shadow_warped"] = out_dir / "shadow_warped.png"
    paths["shadow_color"] = out_dir / "shadow_color.png"
    paths["shadow_bw"] = out_dir / "shadow_bw.png"
    paths["cond_shadow"] = out_dir / "cond_shadow.png"
    _save_bgr(shadow_scene, paths["shadow_orig"])
    _save_bgr(warped_s, paths["shadow_warped"])
    _save_bgr(color_s, paths["shadow_color"])
    _save_bgr(bw_s, paths["shadow_bw"])
    _decode_b64_to_file(det_s["steps"]["detected"], paths["cond_shadow"])

    # 3. Low light scene
    gt_low = np.array([[125, 115], [675, 115], [675, 885], [125, 885]], dtype=np.float32)
    low_base = place_document_on_bg(base_doc, gt_low, bg_color=(35, 38, 44))
    low_scene = np.clip(low_base.astype(np.float32) * 0.28, 0, 255).astype(np.uint8)
    det_l = detect_document(low_scene, include_steps=True)
    paths["cond_lowlight"] = out_dir / "cond_lowlight.png"
    _decode_b64_to_file(det_l["steps"]["detected"], paths["cond_lowlight"])

    # 4. Noisy background scene
    rng = np.random.default_rng(42)
    bg = rng.integers(35, 95, size=(1000, 800, 3), dtype=np.uint8)
    bg = cv2.GaussianBlur(bg, (5, 5), 0)
    gt_noisy = np.array([[120, 120], [685, 130], [675, 880], [115, 875]], dtype=np.float32)
    noisy_scene = place_document_on_bg(base_doc, gt_noisy, bg_img=bg)
    det_n = detect_document(noisy_scene, include_steps=True)
    paths["cond_noisy"] = out_dir / "cond_noisy.png"
    _decode_b64_to_file(det_n["steps"]["detected"], paths["cond_noisy"])

    return paths


def set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def set_notes(slide, text: str) -> None:
    notes_tf = slide.notes_slide.notes_text_frame
    notes_tf.text = text


def add_rect(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor = WHITE,
    line_color: RGBColor | None = CARD_BORDER,
    line_width: float = 1.0,
    rounded: bool = True,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    if rounded:
        shape.adjustments[0] = 0.05
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if line_color is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(line_width)
    return shape


def add_text(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    size: int = 14,
    bold: bool = False,
    color: RGBColor = TEXT_DARK,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.03)
    tf.margin_right = Inches(0.03)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_NAME
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_pill(slide, left: float, top: float, width: float, height: float, text: str, bg: RGBColor, fg: RGBColor, size: int = 12):
    add_rect(slide, left, top, width, height, fill_color=bg, line_color=fg, line_width=1.0)
    add_text(slide, left + 0.05, top + 0.02, width - 0.10, height - 0.04, text, size=size, bold=True, color=fg, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def add_header_and_footer(slide, title: str, slide_num: int) -> None:
    set_bg(slide, BG_LIGHT)
    add_rect(slide, 0, 0, 13.333, 0.12, fill_color=BLUE, line_color=None, rounded=False)
    add_rect(slide, 0, 0.12, 13.333, 0.90, fill_color=WHITE, line_color=CARD_BORDER, line_width=0.75, rounded=False)
    add_text(slide, 0.65, 0.27, 11.8, 0.56, title, size=26, bold=True, color=NAVY, valign=MSO_ANCHOR.MIDDLE)

    add_rect(slide, 0.65, 7.04, 12.03, 0.01, fill_color=CARD_BORDER, line_color=None, rounded=False)
    add_text(slide, 0.65, 7.09, 9.0, 0.28, "DocScan XLA · Đề 4 Xử lý ảnh số · FIT.HNUE", size=9.5, color=TEXT_MUTED)
    add_text(slide, 11.2, 7.09, 1.48, 0.28, f"{slide_num} / {TOTAL_SLIDES}", size=9.5, bold=True, color=NAVY, align=PP_ALIGN.RIGHT)


def add_picture_fit(slide, img_path: Path, left: float, top: float, box_w: float, box_h: float) -> None:
    raw = np.fromfile(str(img_path), dtype=np.uint8)
    img = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    h, w = img.shape[:2]
    scale = min(box_w / w, box_h / h)
    dw = w * scale
    dh = h * scale
    x = left + (box_w - dw) / 2.0
    y = top + (box_h - dh) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(dw), height=Inches(dh))


def build_presentation(output_path: Path) -> None:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    with tempfile.TemporaryDirectory() as tmp_str:
        imgs = generate_demo_images(Path(tmp_str))

        # --------------------------------------------------------------
        # Slide 1: Visual Cover (Before -> After)
        # --------------------------------------------------------------
        s1 = prs.slides.add_slide(blank)
        set_bg(s1, NAVY)
        add_rect(s1, 0, 0, 0.26, 7.5, fill_color=BLUE, line_color=None, rounded=False)

        add_text(s1, 0.85, 1.55, 6.2, 0.38, "FIT.HNUE · XỬ LÝ ẢNH SỐ (2025.2)", size=13, bold=True, color=RGBColor(0x93, 0xC5, 0xFD))
        add_text(s1, 0.85, 2.15, 6.3, 1.75, "ĐỀ 4:\nQUÉT TÀI LIỆU\nTỰ ĐỘNG", size=44, bold=True, color=WHITE)
        add_text(s1, 0.85, 4.25, 6.0, 0.45, "DocScan XLA — Từ ảnh chụp thành bản scan PDF & chữ OCR", size=15, color=RGBColor(0xE2, 0xE8, 0xF0))
        add_rect(s1, 0.85, 4.95, 2.4, 0.06, fill_color=RGBColor(0x22, 0xC5, 0x5E), line_color=None, rounded=False)
        add_text(s1, 0.85, 5.28, 5.8, 0.42, "Phạm Hoài Nam", size=18, bold=True, color=WHITE)
        add_text(s1, 0.85, 5.72, 5.8, 0.35, "Sư phạm Tin học · Khoa CNTT", size=13, color=RGBColor(0xCB, 0xD5, 0xE1))

        # Right side visual Before -> After
        add_rect(s1, 7.15, 1.45, 2.55, 4.35, fill_color=RGBColor(0x17, 0x35, 0x5A), line_color=RGBColor(0x3B, 0x6A, 0xA4))
        add_picture_fit(s1, imgs["orig_persp"], 7.28, 1.62, 2.29, 3.60)
        add_text(s1, 7.20, 5.32, 2.45, 0.34, "Ảnh chụp nghiêng", size=11, bold=True, color=RGBColor(0xCB, 0xD5, 0xE1), align=PP_ALIGN.CENTER)

        add_text(s1, 9.72, 3.30, 0.46, 0.60, "→", size=30, bold=True, color=RGBColor(0x4A, 0xDE, 0x80), align=PP_ALIGN.CENTER)

        add_rect(s1, 10.20, 1.45, 2.55, 4.35, fill_color=RGBColor(0x17, 0x35, 0x5A), line_color=RGBColor(0x22, 0xC5, 0x5E), line_width=2.0)
        add_picture_fit(s1, imgs["persp_warped"], 10.33, 1.62, 2.29, 3.60)
        add_text(s1, 10.25, 5.32, 2.45, 0.34, "Bản quét phẳng", size=11, bold=True, color=RGBColor(0x86, 0xEF, 0xAC), align=PP_ALIGN.CENTER)

        set_notes(s1, "Chào thầy/cô và các bạn. Hôm nay em xin trình bày ngắn gọn Đề 4: Ứng dụng quét tài liệu tự động DocScan XLA — biến ảnh chụp nghiêng, thiếu sáng thành bản scan phẳng, xuất PDF và nhận diện văn bản tiếng Việt + Anh.")

        # --------------------------------------------------------------
        # Slide 2: 4 Core Features (Ultra clean cards)
        # --------------------------------------------------------------
        s2 = prs.slides.add_slide(blank)
        add_header_and_footer(s2, "Ứng dụng giải quyết đúng 4 bài toán của Đề 4", 2)

        cards2 = [
            ("1", "Tự động cắt", "Tìm 4 góc & làm phẳng\ntrang giấy tự động", BLUE, BLUE_SOFT),
            ("2", "Chỉnh sửa ảnh", "Kéo 4 góc, xoay ±90°,\nsáng, tương phản, lọc Scan", GREEN, GREEN_SOFT),
            ("3", "Xuất PDF", "Gộp 1 hoặc nhiều trang\nthành file PDF chuẩn A4", RED, RED_SOFT),
            ("4", "OCR Việt + Anh", "Trích xuất, sao chép &\nlưu văn bản (.txt)", AMBER, AMBER_SOFT),
        ]
        cx = 0.65
        for num, head, desc, acc, soft in cards2:
            add_rect(s2, cx, 1.75, 2.82, 3.45, fill_color=WHITE, line_color=acc, line_width=1.5)
            circ = s2.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx + 0.99), Inches(2.15), Inches(0.84), Inches(0.84))
            circ.fill.solid()
            circ.fill.fore_color.rgb = acc
            circ.line.fill.background()
            add_text(s2, cx + 0.99, 2.20, 0.84, 0.74, num, size=28, bold=True, color=WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
            add_text(s2, cx + 0.14, 3.25, 2.54, 0.48, head, size=19, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
            add_text(s2, cx + 0.14, 3.85, 2.54, 0.95, desc, size=14, color=TEXT_MUTED, align=PP_ALIGN.CENTER)
            cx += 3.07

        # Bottom 3 compact pills
        add_pill(s2, 0.65, 5.75, 3.82, 0.68, "⚡  Mở 1-Click bằng start.bat", BLUE_SOFT, BLUE, size=13.5)
        add_pill(s2, 4.75, 5.75, 3.82, 0.68, "📁  Lưu cố định: scanned_documents/", GREEN_SOFT, GREEN, size=13.5)
        add_pill(s2, 8.86, 5.75, 3.82, 0.68, "⚠  Cảnh báo lỗi chi tiết, dễ sửa", AMBER_SOFT, AMBER, size=13.5)

        set_notes(s2, "Ứng dụng bám sát 100% Đề 4 với 4 chức năng cốt lõi: tự động cắt làm phẳng, chỉnh sửa trực quan, xuất PDF nhiều trang và OCR tiếng Việt + Anh. Ngoài ra hỗ trợ mở 1-click bằng start.bat, lưu vào thư mục cố định và báo lỗi rõ ràng.")

        # --------------------------------------------------------------
        # Slide 3: Simple 5-Step Pipeline (Ch 1–7)
        # --------------------------------------------------------------
        s3 = prs.slides.add_slide(blank)
        add_header_and_footer(s3, "Quy trình Xử lý ảnh theo Giáo trình (Chương 1–7)", 3)

        pblocks = [
            ("1", "Đầu vào &\nĐo độ mờ", "Ch. 1, 2, 4", "EXIF, Histogram\nFFT 2D"),
            ("2", "Tiền xử lý\n& Khử nhiễu", "Ch. 2, 3, 5, 6", "Lab + CLAHE\nMorph + Bilateral"),
            ("3", "Dò 4 góc\ntài liệu", "Ch. 6 & 7", "Canny, Otsu\nHough fallback"),
            ("4", "Làm phẳng\n& Lọc Scan", "Ch. 2, 3, 5, 6", "Perspective\nAdaptive / Otsu"),
            ("5", "OCR, PDF &\nLưu trữ", "Đầu ra Đề 4", "Tesseract vie+eng\nReportLab PDF"),
        ]
        px = 0.65
        for idx, (num, title_p, ch, tag) in enumerate(pblocks):
            add_rect(s3, px, 1.95, 2.12, 2.85, fill_color=WHITE, line_color=BLUE_BORDER, line_width=1.6)
            add_rect(s3, px, 1.95, 2.12, 0.56, fill_color=BLUE_SOFT, line_color=None, rounded=False)
            add_text(s3, px + 0.08, 2.04, 1.96, 0.36, f"Bước {num} · {ch}", size=11, bold=True, color=BLUE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
            add_text(s3, px + 0.10, 2.75, 1.92, 0.85, title_p, size=16.5, bold=True, color=NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
            add_rect(s3, px + 0.18, 3.85, 1.76, 0.66, fill_color=RGBColor(0xF1, 0xF5, 0xF9), line_color=None)
            add_text(s3, px + 0.22, 3.92, 1.68, 0.52, tag, size=11, color=TEXT_MUTED, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
            if idx < len(pblocks) - 1:
                add_text(s3, px + 2.12, 3.10, 0.36, 0.50, "→", size=22, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
            px += 2.48

        # Compact tech stack row
        add_pill(s3, 0.65, 5.55, 3.82, 0.72, "Core:  Python 3.11 + OpenCV + NumPy", WHITE, NAVY, size=13)
        add_pill(s3, 4.75, 5.55, 3.82, 0.72, "Web:  Flask + HTML / CSS / Vanilla JS", WHITE, BLUE, size=13)
        add_pill(s3, 8.86, 5.55, 3.82, 0.72, "OCR & PDF:  Tesseract + ReportLab", WHITE, GREEN, size=13)

        set_notes(s3, "Toàn bộ pipeline đi gọn qua 5 cụm bước ánh xạ trực tiếp từ Chương 1 đến Chương 7: kiểm tra chất lượng bằng Histogram và FFT, tiền xử lý bằng Lab + CLAHE + Morphology, dò 4 góc bằng Canny/Otsu/Hough, làm phẳng phối cảnh rồi xuất OCR và PDF.")

        # --------------------------------------------------------------
        # Slide 4: Auto Corner Detection (4 BIG real images)
        # --------------------------------------------------------------
        s4 = prs.slides.add_slide(blank)
        add_header_and_footer(s4, "Tự động phát hiện 4 góc — Hình ảnh thực tế", 4)

        d4 = [
            ("1. Ảnh gốc (nghiêng)", imgs["orig_persp"]),
            ("2. CLAHE + Morph Close", imgs["step_morphology"]),
            ("3. Biên Canny + Dilate", imgs["step_canny"]),
            ("4. 4 góc tự động", imgs["step_detected"]),
        ]
        dx = 0.65
        for cap, p_img in d4:
            add_rect(s4, dx, 1.35, 2.82, 4.45, fill_color=WHITE, line_color=CARD_BORDER)
            add_picture_fit(s4, p_img, dx + 0.12, 1.48, 2.58, 3.75)
            add_text(s4, dx + 0.08, 5.34, 2.66, 0.34, cap, size=12, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
            dx += 3.07

        # Visual cascade bar
        cascade = [
            ("Canny + Contours", BLUE_SOFT, BLUE),
            ("Otsu + Morph", BLUE_SOFT, BLUE),
            ("Hough Lines", AMBER_SOFT, AMBER),
            ("Kéo 4 góc tay", GREEN_SOFT, GREEN),
        ]
        add_text(s4, 0.65, 6.08, 1.85, 0.48, "3 lớp dự phòng:", size=13, bold=True, color=NAVY, valign=MSO_ANCHOR.MIDDLE)
        cx4 = 2.48
        for i, (lbl, bg, fg) in enumerate(cascade):
            add_pill(s4, cx4, 6.08, 2.22, 0.52, lbl, bg, fg, size=12)
            if i < len(cascade) - 1:
                add_text(s4, cx4 + 2.22, 6.14, 0.36, 0.40, "→", size=18, bold=True, color=TEXT_MUTED, align=PP_ALIGN.CENTER)
            cx4 += 2.58

        set_notes(s4, "Đây là 4 ảnh thật từ code detector.py: ảnh gốc bị chụp nghiêng, sau đó CLAHE và Morphology Close xóa bớt nét chữ bên trong, Canny trích biên rõ khung giấy, và cuối cùng tìm đúng 4 góc. Nếu trường hợp khó, hệ thống tự chuyển sang Otsu, rồi Hough Lines, và cuối cùng mở kéo tay 4 góc.")

        # --------------------------------------------------------------
        # Slide 5: Warp & Shadow Removal (4 BIG real images)
        # --------------------------------------------------------------
        s5 = prs.slides.add_slide(blank)
        add_header_and_footer(s5, "Làm phẳng phối cảnh & Khử bóng đổ thực tế", 5)

        d5 = [
            ("1. Ảnh có bóng đổ", imgs["shadow_orig"]),
            ("2. Làm phẳng phối cảnh", imgs["shadow_warped"]),
            ("3. Tăng nét màu", imgs["shadow_color"]),
            ("4. Scan Đen-Trắng", imgs["shadow_bw"]),
        ]
        dx = 0.65
        for cap, p_img in d5:
            add_rect(s5, dx, 1.35, 2.82, 4.45, fill_color=WHITE, line_color=CARD_BORDER)
            add_picture_fit(s5, p_img, dx + 0.12, 1.48, 2.58, 3.75)
            add_text(s5, dx + 0.08, 5.34, 2.66, 0.34, cap, size=12, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
            dx += 3.07

        pills5 = [
            "Kéo 4 góc thủ công",
            "Xoay -90° / +90°",
            "Sáng & Tương phản",
            "Làm sắc nét (Unsharp)",
        ]
        p5x = 0.65
        for lbl in pills5:
            add_pill(s5, p5x, 6.08, 2.82, 0.52, lbl, WHITE, NAVY, size=12.5)
            p5x += 3.07

        set_notes(s5, "Với ảnh bị bóng đổ chéo không đều, sau khi làm phẳng phối cảnh, chế độ Tăng nét màu cân bằng trắng lại nền giấy, còn chế độ Scan Đen-Trắng dùng phép chia nền hình thái học + Adaptive Threshold để loại bỏ hoàn toàn bóng đổ.")

        # --------------------------------------------------------------
        # Slide 6: OCR -> PDF -> Fixed Storage (Visual Flow)
        # --------------------------------------------------------------
        s6 = prs.slides.add_slide(blank)
        add_header_and_footer(s6, "OCR (Việt + Anh), Xuất PDF & Lưu thư mục cố định", 6)

        # Box 1: Flattened image
        add_rect(s6, 0.65, 1.55, 3.35, 4.90, fill_color=WHITE, line_color=CARD_BORDER)
        add_picture_fit(s6, imgs["shadow_bw"], 0.85, 1.75, 2.95, 4.05)
        add_text(s6, 0.80, 5.95, 3.05, 0.34, "Ảnh sau xử lý XLA", size=13, bold=True, color=NAVY, align=PP_ALIGN.CENTER)

        add_text(s6, 4.05, 3.65, 0.60, 0.60, "→", size=34, bold=True, color=BLUE, align=PP_ALIGN.CENTER)

        # Box 2: OCR text preview
        add_rect(s6, 4.70, 1.55, 3.80, 4.90, fill_color=WHITE, line_color=BLUE, line_width=1.6)
        add_rect(s6, 4.70, 1.55, 3.80, 0.62, fill_color=BLUE_SOFT, line_color=None, rounded=False)
        add_text(s6, 4.88, 1.68, 3.44, 0.36, "Tesseract OCR (vie + eng)", size=14, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
        add_rect(s6, 4.95, 2.40, 3.30, 3.15, fill_color=RGBColor(0xF8, 0xFA, 0xFC), line_color=CARD_BORDER)
        add_text(
            s6,
            5.12,
            2.60,
            2.96,
            2.80,
            "BÁO CÁO XỬ LÝ ẢNH SỐ\nDocument Scanner Demo\n\n"
            "1. Tự động phát hiện biên.\n"
            "2. Làm phẳng phối cảnh.\n"
            "3. Xuất tài liệu PDF.\n"
            "4. OCR Vietnamese & English.\n\n"
            "FIT.HNUE - 2025",
            size=12,
            color=TEXT_DARK,
        )
        add_text(s6, 4.85, 5.78, 3.50, 0.42, "Sửa trực tiếp · Sao chép · Lưu .txt", size=12, bold=True, color=BLUE, align=PP_ALIGN.CENTER)

        add_text(s6, 8.55, 3.65, 0.60, 0.60, "→", size=34, bold=True, color=GREEN, align=PP_ALIGN.CENTER)

        # Box 3: Fixed folder bundle
        add_rect(s6, 9.20, 1.55, 3.48, 4.90, fill_color=WHITE, line_color=GREEN, line_width=1.6)
        add_rect(s6, 9.20, 1.55, 3.48, 0.62, fill_color=GREEN_SOFT, line_color=None, rounded=False)
        add_text(s6, 9.36, 1.68, 3.16, 0.36, "scanned_documents/", size=14, bold=True, color=GREEN, align=PP_ALIGN.CENTER)

        bundle_files = [
            ("tai_lieu.pdf", "PDF chuẩn A4 (1 / nhiều trang)", RED_SOFT, RED),
            ("page_01.png", "Ảnh đã cắt & chỉnh sửa", BLUE_SOFT, BLUE),
            ("tai_lieu_ocr.txt", "Văn bản OCR UTF-8", GREEN_SOFT, GREEN),
            ("metadata.json", "Thông tin & lịch sử lưu", AMBER_SOFT, AMBER),
        ]
        by = 2.45
        for fname, fdesc, bg, fg in bundle_files:
            add_rect(s6, 9.44, by, 3.00, 0.78, fill_color=bg, line_color=fg, line_width=0.9)
            add_text(s6, 9.60, by + 0.08, 2.70, 0.30, fname, size=12.5, bold=True, color=fg)
            add_text(s6, 9.60, by + 0.40, 2.70, 0.28, fdesc, size=10.5, color=TEXT_DARK)
            by += 0.92

        set_notes(s6, "Sau khi làm phẳng và lọc ảnh, Tesseract OCR trích xuất văn bản tiếng Việt + Anh. ReportLab đóng gói 1 hoặc nhiều trang thành file PDF chuẩn A4 và tự lưu trọn bộ PDF, ảnh PNG, file TXT OCR vào thư mục cố định scanned_documents/.")

        # --------------------------------------------------------------
        # Slide 7: Real Test Results (KPIs + 4 real scene images)
        # --------------------------------------------------------------
        s7 = prs.slides.add_slide(blank)
        add_header_and_footer(s7, "Kết quả kiểm thử thực tế & Xử lý lỗi", 7)

        kpis = [
            ("21 / 21", "Pytest PASSED", GREEN, GREEN_SOFT),
            ("IoU ≥ 0.85", "5 điều kiện ánh sáng", BLUE, BLUE_SOFT),
            ("0 lỗi", "Console trình duyệt", NAVY, RGBColor(0xE2, 0xE8, 0xF0)),
            ("1440 & 375px", "Không tràn ngang", AMBER, AMBER_SOFT),
        ]
        kx = 0.65
        for big, lbl, acc, soft in kpis:
            add_rect(s7, kx, 1.32, 2.82, 1.18, fill_color=soft, line_color=acc, line_width=1.3)
            add_text(s7, kx + 0.10, 1.46, 2.62, 0.52, big, size=26, bold=True, color=acc, align=PP_ALIGN.CENTER)
            add_text(s7, kx + 0.10, 2.02, 2.62, 0.32, lbl, size=12, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
            kx += 3.07

        conds = [
            ("Nghiêng phối cảnh", imgs["step_detected"]),
            ("Bóng đổ không đều", imgs["cond_shadow"]),
            ("Thiếu sáng", imgs["cond_lowlight"]),
            ("Nền nhiễu phức tạp", imgs["cond_noisy"]),
        ]
        cx7 = 0.65
        for cap, p_img in conds:
            add_rect(s7, cx7, 2.75, 2.82, 3.05, fill_color=WHITE, line_color=CARD_BORDER)
            add_picture_fit(s7, p_img, cx7 + 0.12, 2.86, 2.58, 2.46)
            add_text(s7, cx7 + 0.08, 5.40, 2.66, 0.30, cap, size=11.5, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
            cx7 += 3.07

        add_pill(s7, 0.65, 6.08, 3.82, 0.56, "Sai định dạng  →  Chặn sớm", RED_SOFT, RED, size=12)
        add_pill(s7, 4.75, 6.08, 3.82, 0.56, "Ảnh mờ / tối  →  Cảnh báo FFT", AMBER_SOFT, AMBER, size=12)
        add_pill(s7, 8.86, 6.08, 3.82, 0.56, "Không thấy giấy  →  Kéo 4 góc tay", BLUE_SOFT, BLUE, size=12)

        set_notes(s7, "Hệ thống đạt 21/21 test pytest với IoU trên 0.85 ở cả 4 điều kiện khó minh họa ở giữa (nghiêng, bóng đổ, thiếu sáng, nền nhiễu) và ảnh sáng đều. Giao diện kiểm thử thật trên cả desktop 1440px và mobile 375px không lỗi console, không tràn ngang.")

        # --------------------------------------------------------------
        # Slide 8: Live Demo & Thank You
        # --------------------------------------------------------------
        s8 = prs.slides.add_slide(blank)
        set_bg(s8, NAVY)
        add_rect(s8, 0, 0, 0.26, 7.5, fill_color=BLUE, line_color=None, rounded=False)

        add_text(s8, 1.0, 1.75, 11.33, 0.50, "DEMO TRỰC TIẾP", size=16, bold=True, color=RGBColor(0x93, 0xC5, 0xFD), align=PP_ALIGN.CENTER)
        add_text(s8, 1.0, 2.35, 11.33, 1.05, "Nhấp đúp  start.bat  →  Quét tài liệu ngay", size=34, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

        takeaways = [
            "Đủ 8/8 yêu cầu Đề 4",
            "Chạy 1-Click Offline",
            "Có hướng dẫn /guide & cơ chế riêng",
        ]
        tx = 1.65
        for t in takeaways:
            add_rect(s8, tx, 3.80, 3.15, 0.68, fill_color=RGBColor(0x1E, 0x42, 0x6E), line_color=RGBColor(0x60, 0xA5, 0xFA), line_width=1.2)
            add_text(s8, tx + 0.10, 3.92, 2.95, 0.44, t, size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
            tx += 3.45

        add_rect(s8, 4.95, 4.95, 3.43, 0.05, fill_color=RGBColor(0x22, 0xC5, 0x5E), line_color=None, rounded=False)
        add_text(s8, 1.0, 5.30, 11.33, 0.65, "Cảm ơn thầy/cô và các bạn đã lắng nghe!", size=26, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_text(s8, 1.0, 6.02, 11.33, 0.36, "Phạm Hoài Nam · FIT.HNUE · DocScan XLA", size=13, color=RGBColor(0xCB, 0xD5, 0xE1), align=PP_ALIGN.CENTER)

        set_notes(s8, "Bây giờ em xin mở ứng dụng bằng start.bat để demo trực tiếp một lượt quét tài liệu, chỉnh sửa, OCR và xuất PDF lưu vào thư mục cố định. Cảm ơn thầy/cô và các bạn đã lắng nghe!")

    prs.save(str(output_path))
    print(f"Saved visual presentation: {output_path} ({output_path.stat().st_size} bytes)")


if __name__ == "__main__":
    build_presentation(ROOT / "Bao_cao_De4_DocScan_XLA.pptx")
