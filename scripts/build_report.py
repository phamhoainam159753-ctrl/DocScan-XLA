from __future__ import annotations

import math
import os
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DOCX = ROOT / "BAO_CAO_XLA_NHOM.docx"
OUT_PDF = ROOT / "BAO_CAO_XLA_NHOM.pdf"

FONT_FAMILY = "Times New Roman"
CONTENT_WIDTH_CM = 16.5
BLACK = RGBColor(0, 0, 0)
NAVY_RGB = (20, 72, 158)


def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _draw_arc_text(
    base_img: Image.Image,
    text: str,
    radius: float,
    start_deg: float,
    end_deg: float,
    font: ImageFont.FreeTypeFont,
    color: tuple[int, int, int],
    bottom: bool = False,
) -> None:
    cx, cy = base_img.width / 2.0, base_img.height / 2.0
    if not text:
        return
    step_count = len(text)
    if step_count == 1:
        angles = [(start_deg + end_deg) / 2.0]
    else:
        step = (end_deg - start_deg) / (step_count - 1)
        angles = [start_deg + i * step for i in range(step_count)]

    # Use width-weighted angles so letters are spaced naturally along the arc
    temp_draw = ImageDraw.Draw(base_img)
    widths = []
    for ch in text:
        bbox = temp_draw.textbbox((0, 0), ch, font=font)
        widths.append(max(8.0, float(bbox[2] - bbox[0]) + 5.0))
    total_w = sum(widths)
    span_deg = end_deg - start_deg
    angles = []
    acc = 0.0
    for w in widths:
        mid = acc + w / 2.0
        frac = mid / total_w
        angles.append(start_deg + frac * span_deg)
        acc += w

    for ch, ang_deg in zip(text, angles):
        rad = math.radians(ang_deg)
        x = cx + radius * math.cos(rad)
        y = cy + radius * math.sin(rad)

        glyph_size = int(font.size * 2.2)
        glyph = Image.new("RGBA", (glyph_size, glyph_size), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glyph)
        gd.text((glyph_size / 2, glyph_size / 2), ch, font=font, fill=(*color, 255), anchor="mm")

        if not bottom:
            rot = -(ang_deg + 90.0)
        else:
            rot = -(ang_deg - 90.0)
        rotated = glyph.rotate(rot, resample=Image.BICUBIC, expand=True)
        paste_x = int(round(x - rotated.width / 2.0))
        paste_y = int(round(y - rotated.height / 2.0))
        base_img.alpha_composite(rotated, (paste_x, paste_y))


def generate_fit_hnue_logo(output_path: Path) -> Path:
    size = 900
    ss = 2  # Supersampling for crisp anti-aliased curves
    canvas_size = size * ss
    img = Image.new("RGBA", (canvas_size, canvas_size), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)

    cx = cy = canvas_size / 2.0
    blue = NAVY_RGB

    # Outer and inner ring
    r_outer = 430 * ss
    r_inner = 320 * ss
    draw.ellipse((cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer), outline=blue, width=10 * ss)
    draw.ellipse((cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner), outline=blue, width=10 * ss)

    # Ring text
    arc_font_top = _load_font(
        [r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf"],
        size=58 * ss,
    )
    arc_font_bot = _load_font(
        [r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf"],
        size=60 * ss,
    )
    # In screen coords: -90 deg is top, 90 deg is bottom.
    # Top text reads left->right across the upper arc (~-205 deg to +25 deg)
    _draw_arc_text(
        img,
        "FACULTY OF INFORMATION TECHNOLOGY",
        radius=375 * ss,
        start_deg=-212.0,
        end_deg=32.0,
        font=arc_font_top,
        color=blue,
        bottom=False,
    )
    # Bottom text reads left->right across the lower arc (~148 deg down to 32 deg)
    _draw_arc_text(
        img,
        "• HNUE •",
        radius=376 * ss,
        start_deg=126.0,
        end_deg=54.0,
        font=arc_font_bot,
        color=blue,
        bottom=True,
    )

    # Stylized open book inside the inner circle
    book_top_y = cy - 135 * ss
    book_bot_y = cy + 125 * ss
    spine_top_y = cy - 92 * ss
    spine_bot_y = cy + 150 * ss
    left_x = cx - 220 * ss
    right_x = cx + 220 * ss

    # Outer cover border
    book_pts = [
        (left_x, book_top_y),
        (cx - 12 * ss, spine_top_y),
        (cx + 12 * ss, spine_top_y),
        (right_x, book_top_y),
        (right_x, book_bot_y),
        (cx + 12 * ss, spine_bot_y),
        (cx - 12 * ss, spine_bot_y),
        (left_x, book_bot_y),
    ]
    draw.polygon(book_pts, fill=(255, 255, 255, 255), outline=blue)
    draw.line(book_pts + [book_pts[0]], fill=blue, width=18 * ss, joint="curve")
    # Curved top accent pages
    draw.arc((left_x + 18 * ss, book_top_y - 46 * ss, cx - 2 * ss, book_top_y + 70 * ss), start=190, end=355, fill=blue, width=16 * ss)
    draw.arc((cx + 2 * ss, book_top_y - 46 * ss, right_x - 18 * ss, book_top_y + 70 * ss), start=185, end=350, fill=blue, width=16 * ss)
    # Center spine slight curve
    draw.rectangle((cx - 8 * ss, spine_top_y, cx + 8 * ss, spine_bot_y), fill=(255, 255, 255, 255))

    # Letters "F", circled italic "i", "T"
    ft_font = _load_font([r"C:\Windows\Fonts\arialbd.ttf"], size=136 * ss)
    i_font = _load_font([r"C:\Windows\Fonts\timesbi.ttf", r"C:\Windows\Fonts\arialbi.ttf"], size=110 * ss)
    est_font = _load_font([r"C:\Windows\Fonts\arial.ttf"], size=36 * ss)

    draw.text((cx - 122 * ss, cy + 4 * ss), "F", font=ft_font, fill=blue, anchor="mm")
    draw.text((cx + 122 * ss, cy + 4 * ss), "T", font=ft_font, fill=blue, anchor="mm")

    r_i = 68 * ss
    draw.ellipse((cx - r_i, cy - r_i + 4 * ss, cx + r_i, cy + r_i + 4 * ss), fill=(255, 255, 255, 255), outline=blue, width=10 * ss)
    draw.text((cx - 3 * ss, cy + 4 * ss), "i", font=i_font, fill=blue, anchor="mm")

    draw.text((cx, cy + 206 * ss), "EST 2003", font=est_font, fill=blue, anchor="mm")

    final = img.resize((size, size), resample=Image.LANCZOS).convert("RGB")
    final.save(output_path, format="PNG")
    return output_path


def _set_run_font(run, size_pt: float = 12, bold: bool = False, italic: bool = False, color: RGBColor = BLACK) -> None:
    run.font.name = FONT_FAMILY
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), FONT_FAMILY)
    rFonts.set(qn("w:hAnsi"), FONT_FAMILY)
    rFonts.set(qn("w:cs"), FONT_FAMILY)
    rFonts.set(qn("w:eastAsia"), FONT_FAMILY)


def _configure_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FONT_FAMILY
    normal.font.size = Pt(12)
    normal.font.color.rgb = BLACK
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), FONT_FAMILY)

    h1 = doc.styles["Heading 1"]
    h1.font.name = FONT_FAMILY
    h1.font.size = Pt(13)
    h1.font.bold = True
    h1.font.italic = False
    h1.font.color.rgb = BLACK
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)
    h1.paragraph_format.line_spacing = 1.15
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h1.paragraph_format.keep_with_next = True

    h2 = doc.styles["Heading 2"]
    h2.font.name = FONT_FAMILY
    h2.font.size = Pt(12)
    h2.font.bold = True
    h2.font.italic = False
    h2.font.color.rgb = BLACK
    h2.paragraph_format.space_before = Pt(8)
    h2.paragraph_format.space_after = Pt(4)
    h2.paragraph_format.line_spacing = 1.15
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.keep_with_next = True

    h3 = doc.styles["Heading 3"]
    h3.font.name = FONT_FAMILY
    h3.font.size = Pt(12)
    h3.font.bold = True
    h3.font.italic = True
    h3.font.color.rgb = BLACK
    h3.paragraph_format.space_before = Pt(6)
    h3.paragraph_format.space_after = Pt(3)
    h3.paragraph_format.line_spacing = 1.15
    h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h3.paragraph_format.keep_with_next = True

    for style_name in ("Heading 1", "Heading 2", "Heading 3"):
        srPr = doc.styles[style_name].element.get_or_add_rPr()
        srFonts = srPr.find(qn("w:rFonts"))
        if srFonts is None:
            srFonts = OxmlElement("w:rFonts")
            srPr.insert(0, srFonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            srFonts.set(qn(attr), FONT_FAMILY)

    # Enable updateFields in settings.xml so Word refreshes TOC on open if needed
    settings_el = doc.settings.element
    if settings_el.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings_el.append(uf)


def _set_a4_margins(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.0)
    section.header_distance = Cm(1.0)
    section.footer_distance = Cm(1.0)


def _add_page_number_field(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)

    run_begin = paragraph.add_run()
    _set_run_font(run_begin, size_pt=11)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run_begin._r.append(fld_begin)

    run_instr = paragraph.add_run()
    _set_run_font(run_instr, size_pt=11)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    run_instr._r.append(instr)

    run_sep = paragraph.add_run()
    _set_run_font(run_sep, size_pt=11)
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run_sep._r.append(fld_sep)

    run_val = paragraph.add_run("1")
    _set_run_font(run_val, size_pt=11)

    run_end = paragraph.add_run()
    _set_run_font(run_end, size_pt=11)
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run_end._r.append(fld_end)


def _set_section_start_page(section, start: int = 1) -> None:
    sectPr = section._sectPr
    pgNumType = sectPr.find(qn("w:pgNumType"))
    if pgNumType is None:
        pgNumType = OxmlElement("w:pgNumType")
        sectPr.append(pgNumType)
    pgNumType.set(qn("w:start"), str(start))


def _add_toc_field(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)

    r_begin = p.add_run()
    _set_run_font(r_begin, size_pt=12)
    fc_begin = OxmlElement("w:fldChar")
    fc_begin.set(qn("w:fldCharType"), "begin")
    r_begin._r.append(fc_begin)

    r_instr = p.add_run()
    _set_run_font(r_instr, size_pt=12)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-3" \\h \\z \\u '
    r_instr._r.append(instr)

    r_sep = p.add_run()
    _set_run_font(r_sep, size_pt=12)
    fc_sep = OxmlElement("w:fldChar")
    fc_sep.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fc_sep)

    r_placeholder = p.add_run("Mục lục sẽ được cập nhật tự động bằng Microsoft Word.")
    _set_run_font(r_placeholder, size_pt=12, italic=True)

    r_end = p.add_run()
    _set_run_font(r_end, size_pt=12)
    fc_end = OxmlElement("w:fldChar")
    fc_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fc_end)


def _set_cell_borders(cell, top=None, bottom=None, left=None, right=None) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for edge, spec in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        if spec is None:
            continue
        el = tcBorders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            tcBorders.append(el)
        val, sz, color = spec
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)


def _set_cell_margins(cell, top_dxa=90, bottom_dxa=90, left_dxa=120, right_dxa=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = tcPr.find(qn("w:tcMar"))
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for side, val in (("top", top_dxa), ("bottom", bottom_dxa), ("left", left_dxa), ("right", right_dxa)):
        node = tcMar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tcMar.append(node)
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")


def _set_table_borders_solid(table) -> None:
    tblPr = table._tbl.tblPr
    existing = tblPr.find(qn("w:tblBorders"))
    if existing is not None:
        tblPr.remove(existing)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def _set_table_borders_none(table) -> None:
    tblPr = table._tbl.tblPr
    existing = tblPr.find(qn("w:tblBorders"))
    if existing is not None:
        tblPr.remove(existing)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def _set_table_fixed_layout(table, col_widths_cm: list[float]) -> None:
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    total_dxa = int(round(sum(col_widths_cm) * 566.929))
    tblPr = table._tbl.tblPr
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")

    tblLayout = tblPr.find(qn("w:tblLayout"))
    if tblLayout is None:
        tblLayout = OxmlElement("w:tblLayout")
        tblPr.append(tblLayout)
    tblLayout.set(qn("w:type"), "fixed")

    # Set tblGrid column widths
    tblGrid = table._tbl.find(qn("w:tblGrid"))
    if tblGrid is not None:
        for child in list(tblGrid):
            tblGrid.remove(child)
        for w_cm in col_widths_cm:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(int(round(w_cm * 566.929))))
            tblGrid.append(gc)

    for row in table.rows:
        for idx, w_cm in enumerate(col_widths_cm):
            cell = row.cells[idx]
            dxa = int(round(w_cm * 566.929))
            tcPr = cell._tc.get_or_add_tcPr()
            tcW = tcPr.find(qn("w:tcW"))
            if tcW is None:
                tcW = OxmlElement("w:tcW")
                tcPr.append(tcW)
            tcW.set(qn("w:w"), str(dxa))
            tcW.set(qn("w:type"), "dxa")


def _mark_header_row(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))


def _mark_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:cantSplit")) is None:
        trPr.append(OxmlElement("w:cantSplit"))


def _add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    aligns: list[WD_ALIGN_PARAGRAPH] | None = None,
    font_size: float = 11.0,
    cell_pad_v: int = 80,
) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    _set_table_borders_solid(table)

    hdr_row = table.rows[0]
    _mark_header_row(hdr_row)
    _mark_cant_split(hdr_row)
    for c_idx, text in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_margins(cell, top_dxa=95, bottom_dxa=95, left_dxa=110, right_dxa=110)
        p = cell.paragraphs[0]
        p.alignment = aligns[c_idx] if aligns and aligns[c_idx] == WD_ALIGN_PARAGRAPH.CENTER else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.12
        r = p.add_run(text)
        _set_run_font(r, size_pt=font_size, bold=True)

    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx + 1]
        _mark_cant_split(row)
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            _set_cell_margins(cell, top_dxa=cell_pad_v, bottom_dxa=cell_pad_v, left_dxa=110, right_dxa=110)
            lines = str(val).split("\n")
            for l_idx, line in enumerate(lines):
                p = cell.paragraphs[0] if l_idx == 0 else cell.add_paragraph()
                p.alignment = aligns[c_idx] if aligns else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(2 if l_idx < len(lines) - 1 else 0)
                p.paragraph_format.line_spacing = 1.12
                r = p.add_run(line)
                _set_run_font(r, size_pt=font_size, bold=False)

    _set_table_fixed_layout(table, col_widths_cm)
    # Small trailing spacing after table
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
    spacer.paragraph_format.line_spacing = 1.0


def _p(doc: Document, text: str, first_line_cm: float = 0.0, space_after: float = 5.5, bold: bool = False) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(first_line_cm)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    r = p.add_run(text)
    _set_run_font(r, size_pt=12, bold=bold)


def _dash_item(doc: Document, text: str, space_after: float = 3.5, font_size: float = 12.0, line_spacing: float = 1.15) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Cm(0.8)
    p.paragraph_format.first_line_indent = Cm(-0.45)
    p.paragraph_format.line_spacing = line_spacing
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    r_mark = p.add_run("-  ")
    _set_run_font(r_mark, size_pt=font_size, bold=True)
    r = p.add_run(text)
    _set_run_font(r, size_pt=font_size)


def _h1(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="Heading 1")
    r = p.add_run(text)
    _set_run_font(r, size_pt=13, bold=True)


def _h2(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="Heading 2")
    r = p.add_run(text)
    _set_run_font(r, size_pt=12, bold=True)


def _h3(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="Heading 3")
    r = p.add_run(text)
    _set_run_font(r, size_pt=12, bold=True, italic=True)


def _code_block(doc: Document, lines: list[str]) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    _set_table_borders_solid(tbl)
    cell = tbl.rows[0].cells[0]
    _set_cell_margins(cell, top_dxa=90, bottom_dxa=90, left_dxa=140, right_dxa=140)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F5F7FA"/>'))
    _mark_cant_split(tbl.rows[0])
    for i, line in enumerate(lines):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.08
        r = p.add_run(line)
        r.font.name = "Consolas"
        r.font.size = Pt(9.5)
        r.font.color.rgb = BLACK
        rPr = r._r.get_or_add_rPr()
        rFonts = rPr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = OxmlElement("w:rFonts")
            rPr.insert(0, rFonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rFonts.set(qn(attr), "Consolas")
    _set_table_fixed_layout(tbl, [CONTENT_WIDTH_CM])
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
    spacer.paragraph_format.line_spacing = 1.0


def build_docx(output_docx: Path) -> None:
    doc = Document()
    _configure_styles(doc)

    # ===== SECTION 1: COVER PAGE (no page number) =====
    s1 = doc.sections[0]
    _set_a4_margins(s1)
    s1.different_first_page_header_footer = False

    def center_line(text: str, size_pt: float, bold: bool = True, before: float = 0, after: float = 4):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(text)
        _set_run_font(r, size_pt=size_pt, bold=bold)
        return p

    center_line("TRƯỜNG ĐẠI HỌC SƯ PHẠM HÀ NỘI", 13, bold=True, before=18, after=4)
    center_line("TRƯỜNG TOÁN HỌC VÀ CÔNG NGHỆ THÔNG TIN", 13, bold=True, after=4)
    center_line("KHOA CÔNG NGHỆ THÔNG TIN", 13, bold=True, after=28)

    with tempfile.TemporaryDirectory() as tmpdir:
        logo_path = Path(tmpdir) / "fit_hnue_logo.png"
        generate_fit_hnue_logo(logo_path)
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(12)
        p_logo.paragraph_format.space_after = Pt(34)
        p_logo.add_run().add_picture(str(logo_path), width=Cm(5.0))

    center_line("HỌC PHẦN: XỬ LÝ ẢNH SỐ", 15, bold=True, before=10, after=12)
    center_line("BÁO CÁO SẢN PHẨM CUỐI KỲ", 13.5, bold=True, after=12)
    center_line(
        "ĐỀ TÀI: ỨNG DỤNG QUÉT TÀI LIỆU TỰ ĐỘNG",
        13,
        bold=True,
        before=2,
        after=3,
    )
    center_line(
        "VÀ NHẬN DIỆN VĂN BẢN (DOCSCAN XLA)",
        13,
        bold=True,
        before=0,
        after=16,
    )
    center_line("Giảng viên hướng dẫn: Nguyễn Tiến Đạt", 12.5, bold=True, before=4, after=4)
    center_line("Nhóm thực hiện: Nhóm 10", 12.5, bold=False, before=0, after=18)
    center_line("SINH VIÊN THỰC HIỆN", 12.5, bold=True, before=10, after=12)

    # Borderless member table matching cover sample
    mem_tbl = doc.add_table(rows=3, cols=2)
    _set_table_borders_none(mem_tbl)
    mem_data = [
        ("Họ và tên", "Mã sinh viên", True),
        ("Phạm Hoài Nam", "745102068", False),
        ("Phạm Anh Quân", "745102085", False),
    ]
    for idx, (name, mssv, is_hdr) in enumerate(mem_data):
        row = mem_tbl.rows[idx]
        _mark_cant_split(row)
        for c_idx, val in enumerate((name, mssv)):
            cell = row.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_margins(cell, top_dxa=90, bottom_dxa=90, left_dxa=120, right_dxa=120)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            _set_run_font(r, size_pt=12.5, bold=is_hdr)
    _set_table_fixed_layout(mem_tbl, [6.2, 4.8])

    # Spacer down to year line at bottom of cover page
    center_line("Hà Nội, năm 2026", 12, bold=False, before=130, after=0)

    # ===== SECTION 2: CONTENT (page numbering starts at 1) =====
    s2 = doc.add_section(WD_SECTION.NEW_PAGE)
    _set_a4_margins(s2)
    s2.header.is_linked_to_previous = False
    s2.footer.is_linked_to_previous = False
    _set_section_start_page(s2, start=1)
    _add_page_number_field(s2.footer.paragraphs[0])

    # Table of Contents page
    p_toc_title = doc.add_paragraph()
    p_toc_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_toc_title.paragraph_format.space_before = Pt(6)
    p_toc_title.paragraph_format.space_after = Pt(14)
    r_toc = p_toc_title.add_run("MỤC LỤC")
    _set_run_font(r_toc, size_pt=14, bold=True)

    _add_toc_field(doc)
    doc.add_page_break()

    # ===== I. TỔNG QUAN DỰ ÁN =====
    _h1(doc, "I. TỔNG QUAN DỰ ÁN")

    _h2(doc, "1. Giới thiệu và mục tiêu sản phẩm")
    _p(
        doc,
        "Khi sinh viên chụp giáo trình, phiếu bài tập hay ghi chép tay bằng điện thoại, ảnh đầu vào thường bị nghiêng phối cảnh, dính bóng đổ, thiếu sáng hoặc lẫn nền bàn phía sau. Những ảnh như vậy khó in ấn, đọc lại mỏi mắt và làm giảm độ chính xác khi nhận diện chữ. Xuất phát từ nhu cầu đó, nhóm xây dựng ứng dụng web chạy cục bộ DocScan XLA bằng Python, Flask, OpenCV và JavaScript thuần để quét tài liệu tự động kết hợp nhận diện văn bản (OCR).",
        first_line_cm=0.8,
    )
    _p(doc, "Sản phẩm hướng tới các mục tiêu cụ thể sau:", first_line_cm=0.8, space_after=3.5)
    _dash_item(
        doc,
        "Tự động phát hiện biên trang giấy, tìm tọa độ 4 góc và biến đổi phối cảnh để làm phẳng tài liệu; hỗ trợ kéo thả chỉnh lại 4 góc trực tiếp trên thẻ <canvas> khi ảnh quá khó.",
    )
    _dash_item(
        doc,
        "Cung cấp các công cụ chỉnh sửa ảnh gồm xoay (-90°/+90°), chỉnh độ sáng, chỉnh độ tương phản, bật hoặc tắt làm sắc nét và chọn 5 chế độ lọc (Gốc, Tăng nét màu, Ảnh xám, Scan Đen-Trắng, Scan Otsu).",
    )
    _dash_item(
        doc,
        "Nhận diện văn bản tiếng Việt và tiếng Anh bằng ba chế độ OCR gồm Tự động (EasyOCR kết hợp VietOCR khi gặp chữ viết tay độ tin cậy thấp), VietOCR AI và Tesseract OCR 5.4.0.",
    )
    _dash_item(
        doc,
        "Xuất tài liệu sang định dạng PDF chuẩn A4. Mặc định ứng dụng xuất PDF văn bản OCR nhúng font Unicode tiếng Việt đầy đủ dấu (bôi đen và sao chép được); người dùng có thể chuyển sang chế độ xuất PDF hình ảnh tài liệu đã quét.",
    )
    _dash_item(
        doc,
        "Hỗ trợ đa nguồn ảnh (chọn file, kéo thả nhiều ảnh từ máy tính hoặc điện thoại có tự xoay theo EXIF, chụp trực tiếp từ Camera/Webcam), lưu trữ trọn bộ kết quả vào thư mục cố định và hiển thị rõ mã lỗi kèm hướng khắc phục.",
    )

    _h2(doc, "2. Công nghệ sử dụng và cấu trúc thư mục")
    _p(
        doc,
        "Hệ thống chạy hoàn toàn cục bộ trên máy tính cá nhân nên không gửi tài liệu nhạy cảm lên máy chủ bên ngoài. Các công nghệ và thư viện chính gồm:",
        first_line_cm=0.8,
        space_after=3.5,
    )
    _dash_item(doc, "Backend: Python 3.11 và Flask (>=3.0) phục vụ giao diện web cùng các REST API.")
    _dash_item(doc, "Xử lý ảnh số: OpenCV (>=4.9), NumPy (>=1.26) và Pillow (>=10.0) dùng cho tiền xử lý, phát hiện biên, làm phẳng phối cảnh, áp dụng bộ lọc và đọc thông tin EXIF.")
    _dash_item(doc, "Nhận diện văn bản (OCR): EasyOCR, VietOCR (mô hình vgg_transformer) và Tesseract OCR 5.4.0 (pytesseract>=0.3.10) kèm dữ liệu ngôn ngữ vie và eng.")
    _dash_item(doc, "Xuất PDF và kiểm thử: ReportLab (>=4.1) để tạo PDF A4 Unicode, pypdf (>=4.0) để kiểm tra số trang thực tế, pytest (>=8.0) để kiểm thử tự động.")
    _dash_item(doc, "Frontend và đóng gói: HTML5, CSS3, Vanilla JavaScript, Canvas API; bộ khởi chạy 1-click start.bat cùng scripts/launch.ps1 và bản đóng gói độc lập DocScan_XLA.exe bằng PyInstaller.")

    _p(doc, "Cấu trúc các tệp chính trong dự án được tổng hợp ở bảng dưới đây:", first_line_cm=0.8, space_after=4)
    _add_styled_table(
        doc,
        headers=["Đường dẫn tệp", "Chức năng chính"],
        rows=[
            ["run.py, app/__init__.py", "Điểm khởi chạy server Flask và hàm tạo ứng dụng create_app()."],
            ["app/config.py, config.json", "Đọc và lưu cấu hình thư mục xuất (output_dir), đường dẫn Tesseract và ngôn ngữ OCR mặc định."],
            ["app/errors.py", "Định nghĩa tập mã lỗi ErrorCode và lớp ngoại lệ AppError trả phản hồi JSON thống nhất."],
            ["app/routes.py", "Khai báo các REST API Flask và quản lý danh sách trang tài liệu trong phiên hiện tại (PAGES)."],
            ["app/core/io_utils.py", "Đọc/ghi ảnh hỗ trợ đường dẫn Unicode, xoay đúng hướng EXIF, ghép nền trắng cho ảnh có kênh alpha và mã hóa Base64."],
            ["app/core/quality.py", "Đánh giá chất lượng ảnh đầu vào bằng độ sáng, tương phản, phương sai Laplacian và phổ FFT 2D."],
            ["app/core/detector.py", "Phát hiện biên đa chiến lược (Canny, Otsu, HoughLinesP), chấm điểm tứ giác và biến đổi phối cảnh."],
            ["app/core/enhancer.py", "Xoay ảnh, chỉnh độ sáng/tương phản an toàn uint8, 5 bộ lọc tài liệu và làm sắc nét Unsharp Masking."],
            ["app/core/ocr_engine.py", "Điều phối nhận diện văn bản qua EasyOCR, VietOCR AI và Tesseract OCR (vie+eng)."],
            ["app/core/pdf_exporter.py", "Tạo PDF văn bản OCR nhúng font Unicode tiếng Việt hoặc PDF hình ảnh chuẩn A4."],
            ["app/core/storage.py", "Kiểm tra quyền ghi thư mục cố định, lưu bộ tệp kết quả và liệt kê lịch sử tài liệu."],
            ["templates/index.html, guide.html", "Giao diện quét tài liệu chính và trang giải thích cơ chế xử lý ảnh."],
            ["static/css/style.css, guide.css", "Định dạng bố cục, màu sắc và khả năng co giãn cho hai trang giao diện."],
            ["static/js/api.js, camera.js, canvas_editor.js, guide.js, main.js", "Gọi API, chụp Camera/Webcam, kéo thả 4 góc trên Canvas, quản lý danh sách trang và hiển thị trạng thái."],
            ["tessdata/", "Dữ liệu OCR offline gồm eng.traineddata và vie.traineddata."],
            ["start.bat, scripts/launch.ps1", "Khởi chạy 1-click trên Windows: tự tạo .venv, cài thư viện, cài Tesseract và mở trình duyệt."],
            ["tests/", "Bộ kiểm thử tự động pytest gồm 25 test cases cho lõi XLA, OCR, PDF, lưu trữ và API."],
        ],
        col_widths_cm=[6.0, 10.5],
        font_size=10.5,
    )

    # ===== II. CƠ SỞ LÝ THUYẾT VÀ THUẬT TOÁN XỬ LÝ ẢNH SỐ =====
    _h1(doc, "II. CƠ SỞ LÝ THUYẾT VÀ THUẬT TOÁN XỬ LÝ ẢNH SỐ")

    _h2(doc, "1. Ánh xạ kiến thức học phần (Chương 1 đến Chương 7)")
    _p(
        doc,
        "Dự án áp dụng trực tiếp các kỹ thuật từ Chương 1 đến Chương 7 của giáo trình Xử lý ảnh số vào từng mô-đun xử lý thực tế. Bảng sau liệt kê kỹ thuật, tham số cài đặt và tệp mã nguồn tương ứng:",
        first_line_cm=0.8,
        space_after=4,
    )
    _add_styled_table(
        doc,
        headers=["Chương", "Kỹ thuật áp dụng", "Tham số và cách cài đặt trong dự án", "Tệp mã nguồn"],
        rows=[
            [
                "Ch. 1",
                "Ma trận ảnh uint8, đổi hệ màu, chuẩn hóa EXIF",
                "Đọc qua PIL.ImageOps.exif_transpose(), ghép nền trắng cho ảnh RGBA/LA/P, yêu cầu tối thiểu 10x10 px, giới hạn 20 MB.",
                "app/core/io_utils.py",
            ],
            [
                "Ch. 2",
                "Histogram, biến đổi tuyến tính, CLAHE, phân ngưỡng Otsu",
                "Dùng công thức g = clip(alpha * f + beta, 0, 255) với alpha trong [0.5, 2.0], beta trong [-100, 100]; CLAHE lưới 8x8; ngưỡng tự động THRESH_OTSU.",
                "app/core/quality.py, enhancer.py",
            ],
            [
                "Ch. 3",
                "Lọc Gaussian, Bilateral giữ cạnh, Unsharp Masking",
                "bilateralFilter(d=9, sigmaColor=75, sigmaSpace=75) để giảm nhiễu nhưng giữ sắc cạnh giấy; GaussianBlur 5x5; làm nét bằng addWeighted(img, 1.5, blur, -0.5, 0).",
                "app/core/detector.py, enhancer.py",
            ],
            [
                "Ch. 4",
                "Phân tích miền tần số FFT 2D đo độ nét",
                "Thu cạnh dài tối đa 512 px, tính fft2 + fftshift, đo tỷ lệ năng lượng tần số cao ngoài bán kính 10% cạnh ngắn kết hợp phương sai Laplacian.",
                "app/core/quality.py",
            ],
            [
                "Ch. 5",
                "Không gian màu CIE Lab và cân bằng trắng Gray World",
                "Chuyển BGR sang Lab và chỉ áp CLAHE lên kênh L (clipLimit 2.2 hoặc 2.5) để tránh lệch màu; Gray World cân bằng trung bình 3 kênh B, G, R.",
                "app/core/detector.py, enhancer.py",
            ],
            [
                "Ch. 6",
                "Hình thái học, khử bóng đổ nền, ngưỡng thích nghi, Contours",
                "MORPH_CLOSE elip 15x15 (2 lượt) xóa nét chữ khi dò biên. Khử bóng bằng bg = MORPH_CLOSE(gray, elip 25x25), divide(gray, bg, scale=255) và ADAPTIVE_THRESH_GAUSSIAN_C (blockSize=21, C=10).",
                "app/core/detector.py, enhancer.py",
            ],
            [
                "Ch. 7",
                "Phát hiện biên Canny tự động và HoughLinesP dự phòng",
                "Ngưỡng Canny theo trung vị ảnh: T_low = max(10, 0.66 * median), T_high = min(255, 1.33 * median). Khi contours thất bại, tìm giao điểm 2 đường ngang và 2 đường dọc từ HoughLinesP.",
                "app/core/detector.py",
            ],
        ],
        col_widths_cm=[1.9, 3.7, 7.3, 3.6],
        aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
        font_size=10.0,
    )

    _h2(doc, "2. Quy trình tự động phát hiện biên và làm phẳng phối cảnh")
    _p(
        doc,
        "Mô-đun app/core/detector.py thực hiện việc tìm 4 góc trang tài liệu qua 6 bước tuần tự để giữ cân bằng giữa độ chính xác và thời gian phản hồi:",
        first_line_cm=0.8,
        space_after=3.5,
    )
    _dash_item(doc, "Bước 1 (Thu nhỏ ảnh xử lý): Đưa ảnh về kích thước có cạnh dài tối đa 900 px để tăng tốc độ dò biên. Khi tìm xong 4 góc, tọa độ được nhân ngược hệ số scale_x và scale_y về kích thước ảnh gốc.")
    _dash_item(doc, "Bước 2 (Tăng tương phản nền giấy): Chuyển ảnh từ BGR sang không gian màu Lab rồi áp dụng CLAHE (clipLimit=2.5, tileGridSize=(8, 8)) lên riêng kênh độ sáng L.")
    _dash_item(doc, "Bước 3 (Xóa nét chữ và làm mượt giữ biên): Chạy MORPH_CLOSE với nhân elip 15x15 lặp 2 lần để làm mờ các dòng chữ bên trong trang, tiếp theo lọc Bilateral và GaussianBlur 5x5.")
    _dash_item(doc, "Bước 4 (Dò biên đa chiến lược): Hệ thống thử lần lượt contour_canny (Canny tự động kèm giãn nở 3x3 và xấp xỉ đa giác approxPolyDP với epsilon thuộc {0.02, 0.03, 0.04, 0.05}), các biến thể ngưỡng Otsu (contour_otsu, contour_otsu_inv, contour_canny_closed) khi ảnh thiếu sáng hoặc bóng đổ nặng, và cuối cùng là hough_lines (lọc đoạn ngang góc <= 35°, đoạn dọc góc >= 55° rồi lấy giao điểm). Thuật toán kết hợp chấm điểm ưu tiên vùng sáng để tránh bắt nhầm các mảng tối bám viền ảnh.")
    _dash_item(doc, "Bước 5 (Kiểm tra tính hợp lệ tứ giác): Hàm validate_quad yêu cầu tứ giác phải lồi, diện tích nằm trong khoảng 10% đến 98.5% diện tích ảnh và cả 4 góc trong đều nằm trong [35°, 145°].")
    _dash_item(doc, "Bước 6 (Sắp xếp góc và làm phẳng): Hàm order_points sắp 4 đỉnh theo thứ tự [trên-trái, trên-phải, dưới-phải, dưới-trái] dựa trên tổng và hiệu tọa độ. Sau đó getPerspectiveTransform và warpPerspective với nội suy INTER_CUBIC tái tạo trang giấy phẳng. Nếu không có chiến lược nào tìm được tứ giác hợp lệ, hệ thống trả mã lỗi DOCUMENT_NOT_FOUND (HTTP 422) kèm 4 góc dự phòng cách biên 5% để người dùng kéo chỉnh thủ công.")

    _h2(doc, "3. Đánh giá chất lượng ảnh đầu vào và các bộ lọc nâng cao")
    _p(
        doc,
        "Ngay khi ảnh được tải lên, app/core/quality.py tính 6 chỉ số: độ sáng trung bình (mean_brightness), độ lệch chuẩn tương phản (contrast_std), tỷ lệ điểm ảnh tối dưới 30 (dark_ratio), tỷ lệ điểm ảnh sáng trên 235 (bright_ratio), phương sai Laplacian (laplacian_var) và tỷ lệ năng lượng tần số cao trong phổ FFT 2D (fft_hf_ratio). Hệ thống bật cảnh báo thiếu sáng khi mean_brightness < 55.0, cảnh báo quá sáng/tương phản thấp khi mean_brightness > 225.0 kèm contrast_std < 30.0, và cảnh báo ảnh mờ khi (laplacian_var < 35 và fft_hf_ratio < 0.08) hoặc laplacian_var < 20.",
        first_line_cm=0.8,
    )
    _p(
        doc,
        "Sau khi làm phẳng, app/core/enhancer.py cung cấp 5 chế độ lọc để người dùng chọn theo loại tài liệu:",
        first_line_cm=0.8,
        space_after=3.5,
    )
    _dash_item(doc, "original (Gốc): Giữ nguyên màu sắc tự nhiên sau bước biến đổi phối cảnh.")
    _dash_item(doc, "color_enhance (Tăng nét màu): Cân bằng trắng Gray World kết hợp CLAHE trên kênh L (clipLimit=2.2).")
    _dash_item(doc, "grayscale (Ảnh xám): Chuyển sang ảnh xám kèm CLAHE (clipLimit=2.0).")
    _dash_item(doc, "bw_adaptive (Scan Đen-Trắng): Khử bóng đổ bằng cách chia ảnh xám cho ảnh nền tạo từ MORPH_CLOSE elip 25x25 rồi phân ngưỡng thích nghi Gaussian (blockSize=21, C=10). Chế độ này phù hợp nhất với ảnh chụp bị bóng râm không đều.")
    _dash_item(doc, "bw_otsu (Scan Otsu): Lọc Gaussian 5x5 rồi phân ngưỡng tự động Otsu, thích hợp cho trang in có ánh sáng đều. Người dùng cũng có thể bật thêm làm sắc nét Unsharp Masking (addWeighted hệ số 1.5 và -0.5).")

    _h2(doc, "4. Nhận diện văn bản (OCR) đa engine")
    _p(
        doc,
        "Để xử lý tốt cả chữ in chuẩn, chữ màu lẫn chữ viết tay tiếng Việt, app/core/ocr_engine.py hỗ trợ 3 chế độ nhận diện:",
        first_line_cm=0.8,
        space_after=3.5,
    )
    _dash_item(doc, "Chế độ Tự động (EasyOCR + VietOCR): Dùng EasyOCR để dò và đọc văn bản in, chữ màu hoặc ảnh chụp webcam. Khi độ tin cậy giảm thấp trên vùng chữ viết tay, luồng xử lý chuyển sang VietOCR.")
    _dash_item(doc, "Chế độ VietOCR AI (vgg_transformer): Sử dụng bộ dò dòng chữ của EasyOCR để cắt từng dòng, sau đó đưa qua mô hình VietOCR vgg_transformer nhằm nhận diện chữ viết tay tiếng Việt có dấu và tiếng Anh (tự tận dụng GPU CUDA nếu có, ngược lại chạy trên CPU).")
    _dash_item(doc, "Chế độ Tesseract OCR 5.4.0 (vie+eng): Đóng vai trò engine nhẹ cho bản đóng gói .exe và tài liệu in chuẩn A4. Trước khi gọi Tesseract với tham số --oem 3 --psm 6, ảnh có cạnh ngắn nhỏ hơn 600 px được phóng to bằng INTER_CUBIC (tối đa 2.5 lần) rồi tăng nhẹ tương phản bằng CLAHE (clipLimit=1.8). Tệp vie.traineddata và eng.traineddata được đặt sẵn trong thư mục tessdata/ của dự án.")

    # ===== III. KIẾN TRÚC HỆ THỐNG, CHỨC NĂNG VÀ LƯU TRỮ DỮ LIỆU =====
    _h1(doc, "III. KIẾN TRÚC HỆ THỐNG, CHỨC NĂNG VÀ LƯU TRỮ DỮ LIỆU")

    _h2(doc, "1. Luồng xử lý tổng thể và danh sách REST API")
    _p(
        doc,
        "Người dùng thao tác trên giao diện web HTML/CSS/JS; mọi yêu cầu xử lý ảnh, OCR, xuất PDF và đọc/ghi thư mục đều đi qua REST API của Flask. Sơ đồ luồng dữ liệu tổng thể như sau:",
        first_line_cm=0.8,
        space_after=4,
    )
    _code_block(
        doc,
        [
            "[Người dùng: Tải file / Kéo thả / Chụp Camera]",
            "                     |",
            "                     v",
            "            POST /api/scan (Flask)",
            "      +--------------+--------------+",
            "      v              v              v",
            " io_utils.py    quality.py     detector.py",
            " (EXIF, size)  (FFT/Laplacian) (Lab+CLAHE -> Canny/Otsu/Hough)",
            "                     |",
            "                     v",
            "     warp_perspective() + enhance_document()",
            "                     |",
            "                     v",
            "[Giao diện Canvas: kéo 4 góc / xoay / lọc / làm nét]",
            "      |                                |",
            "      v                                v",
            "POST /api/pages/<id>/transform   POST /api/pages/<id>/ocr",
            "                                 (EasyOCR / VietOCR / Tesseract)",
            "      |",
            "      v",
            "POST /api/export  -->  text_to_pdf_bytes() / images_to_pdf_bytes()",
            "      |",
            "      v",
            "save_document_bundle() -> scanned_documents/<ten>_<timestamp>/",
        ],
    )

    _p(doc, "Danh sách các endpoint REST API trong app/routes.py:", first_line_cm=0.8, space_after=4)
    _add_styled_table(
        doc,
        headers=["Phương thức", "Đường dẫn", "Chức năng"],
        rows=[
            ["GET", "/", "Trả trang giao diện quét tài liệu chính (templates/index.html)."],
            ["GET", "/guide", "Trả trang hướng dẫn và giải thích trực quan cơ chế xử lý ảnh."],
            ["POST", "/api/scan", "Nhận ảnh (multipart/form-data hoặc image_b64 từ Camera), kiểm tra chất lượng, dò 4 góc và trả ảnh trung gian."],
            ["POST", "/api/pages/<page_id>/transform", "Cập nhật tọa độ 4 góc, góc xoay, độ sáng, tương phản, chế độ lọc và làm sắc nét cho một trang."],
            ["DELETE", "/api/pages/<page_id>", "Xóa trang khỏi phiên làm việc hiện tại."],
            ["POST", "/api/pages/<page_id>/ocr", "Chạy nhận diện văn bản OCR trên ảnh đã xử lý của trang."],
            ["POST", "/api/export", "Xuất 1 hoặc nhiều trang sang PDF A4 (văn bản OCR hoặc hình ảnh) và lưu trọn bộ vào thư mục cố định."],
            ["GET / PUT", "/api/settings", "Đọc và cập nhật thư mục lưu cố định, ngôn ngữ OCR mặc định cùng trạng thái engine."],
            ["GET", "/api/history", "Trả danh sách các bộ tài liệu đã lưu từ metadata.json."],
            ["GET", "/api/download/<bundle_id>/<filename>", "Tải tệp .pdf hoặc _ocr.txt đã xuất (có kiểm tra chống path traversal)."],
        ],
        col_widths_cm=[2.6, 5.8, 8.1],
        aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
        font_size=10.0,
    )

    _h2(doc, "2. Mô tả các chức năng chính theo giao diện")

    _h3(doc, "2.1. Tải ảnh đa nguồn và chụp Camera")
    _p(
        doc,
        "Người dùng có thể kéo thả hoặc chọn cùng lúc nhiều tệp ảnh (.jpg, .jpeg, .png, .webp, .bmp, .tif, .tiff, tối đa 20 MB mỗi ảnh). Tệp ảnh chụp từ điện thoại được tự động xoay đúng chiều dựa trên thẻ EXIF. Khi cần quét trực tiếp, nút Camera (static/js/camera.js) mở luồng hình từ webcam, chụp khung hình và gửi dưới dạng Base64 về POST /api/scan.",
        first_line_cm=0.8,
    )

    _h3(doc, "2.2. Căn chỉnh 4 góc trên Canvas và xem bước tiền xử lý XLA")
    _p(
        doc,
        "Tệp static/js/canvas_editor.js hiển thị ảnh gốc cùng 4 điểm neo màu đỏ để người dùng kéo chỉnh thủ công khi đường biên tự động chưa sát mép giấy. Giao diện có thêm nút Toàn ảnh để bỏ qua bước cắt nhanh khi ảnh vốn đã vuông vắn. Ngay bên cạnh là khung xem 4 ảnh trung gian (CLAHE, Hình thái học, Canny và Phát hiện 4 góc) phục vụ kiểm tra trực quan thuật toán.",
        first_line_cm=0.8,
    )

    _h3(doc, "2.3. Chỉnh sửa hình ảnh và bộ lọc tài liệu")
    _p(
        doc,
        "Mỗi khi người dùng xoay (-90°/+90°), kéo thanh độ sáng/tương phản, đổi bộ lọc hoặc bật Làm sắc nét, trình duyệt gọi POST /api/pages/<page_id>/transform. Phía backend xử lý lại từ ảnh gốc và trả ảnh xem trước Base64 mới để giữ chất lượng ảnh, tránh suy giảm do nén lặp lại nhiều lần.",
        first_line_cm=0.8,
    )

    _h3(doc, "2.4. Nhận diện văn bản OCR và xuất PDF")
    _p(
        doc,
        "Sau khi xử lý ảnh, người dùng chọn chế độ OCR phù hợp rồi bấm nhận diện để xem và sao chép văn bản trích xuất. Khi bấm Xuất PDF & Lưu tất cả trang, mặc định app/core/pdf_exporter.py gọi text_to_pdf_bytes() nhúng font Unicode Windows (Arial, Segoe UI, Tahoma hoặc DejaVu Sans) để tạo PDF chuẩn A4 có thể bôi đen, tìm kiếm và sao chép tiếng Việt đủ dấu. Nếu muốn giữ nguyên ảnh quét gốc, người dùng chọn chế độ xuất PDF hình ảnh (tự chọn khổ A4 dọc hoặc ngang theo tỷ lệ trang).",
        first_line_cm=0.8,
    )

    _h3(doc, "2.5. Quản lý thư mục lưu, lịch sử và trang hướng dẫn")
    _p(
        doc,
        "Nút Thư mục lưu cho phép đổi đường dẫn lưu mặc định trong config.json và kiểm tra quyền ghi ngay trên giao diện. Mục Lịch sử liệt kê lại các bộ tài liệu đã xuất cùng nút tải PDF hoặc TXT. Trang /guide trình bày ngắn gọn cách dùng ứng dụng và minh họa từng bước xử lý ảnh cho người mới.",
        first_line_cm=0.8,
    )

    _h2(doc, "3. Tổ chức lưu trữ dữ liệu và xử lý lỗi")
    _p(
        doc,
        "Mỗi lần xuất tài liệu, app/core/storage.py tạo một thư mục con có gắn dấu thời gian trong scanned_documents/ (hoặc thư mục do người dùng cấu hình) để tránh ghi đè dữ liệu cũ:",
        first_line_cm=0.8,
        space_after=4,
    )
    _code_block(
        doc,
        [
            "scanned_documents/",
            "+-- <ten_tai_lieu>_<YYYYMMDD_HHMMSS>/",
            "    +-- <ten_tai_lieu>.pdf        # PDF văn bản OCR hoặc PDF hình ảnh A4",
            "    +-- page_01.png, page_02.png  # Ảnh trang đã cắt và chỉnh sửa",
            "    +-- <ten_tai_lieu>_ocr.txt    # Nội dung văn bản thuần UTF-8",
            "    +-- metadata.json             # Thông tin quản lý cho mục Lịch sử",
        ],
    )
    _p(
        doc,
        "Endpoint tải tệp /api/download/<bundle_id>/<filename> kiểm tra đường dẫn hợp lệ để chặn tấn công path traversal. Mọi lỗi phát sinh trong quá trình quét, OCR, xuất PDF hoặc ghi đĩa đều được ánh xạ về tập mã lỗi chuẩn trong app/errors.py kèm gợi ý xử lý rõ ràng:",
        first_line_cm=0.8,
        space_after=4,
    )
    _add_styled_table(
        doc,
        headers=["Mã lỗi", "Ý nghĩa", "Hướng xử lý"],
        rows=[
            ["INVALID_FILE_FORMAT", "Tệp rỗng, sai đuôi hoặc dữ liệu ảnh hỏng.", "Dùng ảnh .jpg, .jpeg, .png, .webp, .bmp, .tif hoặc .tiff."],
            ["FILE_TOO_LARGE", "Dung lượng ảnh vượt quá 20 MB.", "Nén ảnh hoặc giảm độ phân giải trước khi tải lên."],
            ["IMAGE_QUALITY_WARNING", "Ảnh bị mờ, thiếu sáng hoặc quá sáng/lóa.", "Chụp lại đủ sáng, giữ chắc tay hoặc tăng tương phản và Làm sắc nét."],
            ["DOCUMENT_NOT_FOUND", "Không tìm thấy tứ giác tài liệu (>= 10% diện tích ảnh).", "Kéo chỉnh 4 điểm đỏ thủ công hoặc chụp trên nền tương phản hơn."],
            ["INVALID_CORNERS", "Tọa độ 4 góc gửi lên không hợp lệ.", "Chọn lại đúng 4 góc trên ảnh gốc hoặc bấm Toàn ảnh."],
            ["OCR_ENGINE_UNAVAILABLE", "Chưa có Tesseract hoặc thiếu tệp .traineddata.", "Chạy start.bat để tự cài hoặc kiểm tra tesseract_cmd trong config.json."],
            ["OCR_FAILED", "Engine OCR gặp lỗi khi trích xuất văn bản.", "Chuyển sang bộ lọc Scan Đen-Trắng, bật Làm sắc nét rồi thử lại."],
            ["PDF_EXPORT_FAILED", "Chưa có trang hợp lệ hoặc thiếu văn bản khi xuất PDF chữ.", "Thêm trang/chạy OCR trước, hoặc chọn chế độ xuất PDF hình ảnh."],
            ["STORAGE_WRITE_FAILED", "Thư mục lưu không tồn tại, là tệp tin hoặc thiếu quyền ghi.", "Chọn lại thư mục hợp lệ có quyền ghi ở nút Thư mục lưu."],
            ["PAGE_NOT_FOUND", "Không tìm thấy page_id trong phiên làm việc.", "Tải lại ảnh tài liệu cần xử lý."],
        ],
        col_widths_cm=[5.35, 5.25, 5.9],
        font_size=9.5,
    )

    # ===== IV. PHÂN CÔNG NHIỆM VỤ VÀ ĐÁNH GIÁ MỨC ĐỘ ĐÓNG GÓP =====
    doc.add_page_break()
    _h1(doc, "IV. PHÂN CÔNG NHIỆM VỤ VÀ ĐÁNH GIÁ MỨC ĐỘ ĐÓNG GÓP")

    _h2(doc, "1. Bảng phân công nhiệm vụ và mức độ đóng góp")
    _p(
        doc,
        "Nhóm gồm 2 thành viên, chia việc theo mô-đun backend/xử lý ảnh và giao diện/OCR/lưu trữ để làm song song rồi ghép nối qua chuẩn REST API JSON. Tỷ lệ đánh giá mức độ đóng góp của nhóm là 50/50 (Phạm Hoài Nam: 50%, Phạm Anh Quân: 50%):",
        first_line_cm=0.8,
        space_after=4,
    )
    _add_styled_table(
        doc,
        headers=["STT", "Họ và tên\n(MSV)", "Nhiệm vụ phụ trách", "Đóng góp"],
        rows=[
            [
                "1",
                "Phạm Hoài Nam\n(745102068)",
                "1. Thiết kế kiến trúc backend Flask, cấu hình hệ thống và chuẩn hóa mã lỗi (app/__init__.py, config.py, errors.py, routes.py).\n"
                "2. Xây dựng các mô-đun lõi xử lý ảnh số: đọc ảnh và chuẩn hóa EXIF (io_utils.py), phân tích chất lượng ảnh bằng FFT và Laplacian (quality.py), phát hiện 4 góc và làm phẳng phối cảnh đa chiến lược (detector.py), 5 chế độ lọc và làm sắc nét (enhancer.py).\n"
                "3. Thiết kế và thực thi bộ kiểm thử tự động bằng pytest (25 test cases).",
                "50%\n(5/10)",
            ],
            [
                "2",
                "Phạm Anh Quân\n(745102085)",
                "1. Xây dựng giao diện người dùng (index.html, guide.html, style.css, guide.css) và logic phía trình duyệt (api.js, camera.js, canvas_editor.js, guide.js, main.js) gồm kéo thả 4 góc trên <canvas>, chụp Camera và xem các bước xử lý ảnh.\n"
                "2. Tích hợp nhận diện văn bản OCR đa engine (ocr_engine.py), xuất PDF văn bản Unicode và PDF ảnh A4 (pdf_exporter.py), lưu trữ và lịch sử tài liệu (storage.py).\n"
                "3. Đóng gói triển khai (start.bat, scripts/launch.ps1, DocScan_XLA.exe), viết hướng dẫn sử dụng và tổng hợp báo cáo.",
                "50%\n(5/10)",
            ],
        ],
        col_widths_cm=[1.1, 3.6, 9.6, 2.2],
        aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER],
        font_size=10.5,
    )

    _h2(doc, "2. Quy trình phối hợp nhóm")
    _p(
        doc,
        "Ngay đầu kỳ, hai thành viên thống nhất cấu trúc JSON trả về cho từng API (/api/scan, /api/pages/<id>/transform, /api/pages/<id>/ocr, /api/export) và danh sách mã lỗi trong app/errors.py. Nhờ vậy phần thuật toán XLA phía backend và phần giao diện Canvas/Camera phía trình duyệt được phát triển độc lập mà ít bị chồng chéo. Khi ghép nối, cả nhóm kiểm thử trên các điều kiện ảnh chụp khác nhau (nghiêng phối cảnh, bóng đổ, thiếu sáng, chữ in và chữ viết tay), chỉnh lại ngưỡng phát hiện biên và hoàn thiện đóng gói trước khi tổng hợp báo cáo.",
        first_line_cm=0.8,
    )

    # ===== V. KIỂM THỬ, KẾT QUẢ ĐẠT ĐƯỢC VÀ HƯỚNG PHÁT TRIỂN =====
    doc.add_page_break()
    _h1(doc, "V. KIỂM THỬ, KẾT QUẢ ĐẠT ĐƯỢC VÀ HƯỚNG PHÁT TRIỂN")

    _h2(doc, "1. Kết quả kiểm thử tự động")
    _p(
        doc,
        "Toàn bộ bộ kiểm thử tự động bằng pytest trong thư mục tests/ đã được chạy kiểm chứng và đạt 25/25 test cases PASSED (100%). Thời gian thực thi toàn bộ bộ test (kể cả nạp mô hình EasyOCR ở lượt chạy đầu) là 80.66 giây. Các nhóm kịch bản kiểm thử gồm:",
        first_line_cm=0.8,
        space_after=4,
    )
    _add_styled_table(
        doc,
        headers=["Tệp kiểm thử", "Số test", "Kịch bản kiểm tra chính", "Kết quả"],
        rows=[
            [
                "tests/test_api.py",
                "1",
                "Kiểm thử luồng end-to-end REST API: quét ảnh, chỉnh tham số, chạy OCR, xuất PDF, đọc cài đặt và lịch sử.",
                "PASSED",
            ],
            [
                "tests/test_detector.py",
                "8",
                "Dò 4 góc trên 5 điều kiện ảnh (sáng đều, nghiêng phối cảnh mạnh, bóng đổ, thiếu sáng, nền nhiễu); kiểm tra bỏ qua mảng tối bám viền; trả mã DOCUMENT_NOT_FOUND khi không có giấy; cảnh báo mờ và thiếu sáng.",
                "PASSED",
            ],
            [
                "tests/test_enhancer.py",
                "7",
                "Đúng kích thước khi xoay ảnh; chỉnh độ sáng và tương phản không tràn số uint8; chạy đúng 5 bộ lọc (original, color_enhance, grayscale, bw_adaptive, bw_otsu) kèm làm sắc nét.",
                "PASSED",
            ],
            [
                "tests/test_ocr.py",
                "3",
                "Nhận diện văn bản tiếng Việt và tiếng Anh; đọc chữ màu trên nền thưa kèm metadata độ tin cậy; báo lỗi OCR_ENGINE_UNAVAILABLE khi thiếu engine.",
                "PASSED",
            ],
            [
                "tests/test_pdf_and_storage.py",
                "6",
                "Xuất PDF ảnh 1 trang và nhiều trang; xuất PDF văn bản OCR tiếng Việt bôi đen/sao chép được; báo lỗi khi danh sách trang hoặc văn bản rỗng; lưu trữ thư mục cố định và chặn đường dẫn ghi không hợp lệ.",
                "PASSED",
            ],
        ],
        col_widths_cm=[5.0, 1.6, 7.9, 2.0],
        aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER],
        font_size=9.5,
        cell_pad_v=45,
    )

    _h2(doc, "2. Đánh giá trên tập ảnh thật có đáp án")
    _p(
        doc,
        "Nhóm đã xây dựng tập dữ liệu kiểm thử gồm 11 ảnh thật tại eval/ground_truth.json (4 ảnh chụp tài liệu trên bàn từ nguồn công khai không chứa thông tin cá nhân kết hợp 7 ảnh thật trong thư mục Mẫu ảnh thử/) và chạy đánh giá tự động bằng scripts/evaluate_real_images.py. Kết quả chi tiết lưu tại eval/eval_results.json và eval/EVAL_REPORT.md.",
        first_line_cm=0.8,
        space_after=3,
    )
    _p(
        doc,
        "Đánh giá phát hiện 4 góc tài liệu trên 4 ảnh chụp thực tế đạt tỷ lệ thành công 4/4 (100%), IoU trung bình 0.9151 và sai số góc trung bình 45.66 px (2.29% đường chéo ảnh):",
        first_line_cm=0.8,
        space_after=3,
    )
    _add_styled_table(
        doc,
        headers=["Ảnh", "Kích thước", "Phương pháp", "IoU", "Sai số góc TB", "% đường chéo"],
        rows=[
            ["real_doc_01_muo", "1200x1600", "contour_otsu", "0.8814", "53.53 px", "2.68%"],
            ["real_doc_02_opencv_page", "1200x1600", "contour_otsu", "0.9964", "2.41 px", "0.12%"],
            ["real_doc_03_hello_card", "500x561", "contour_canny", "1.0000", "0.00 px", "0.00%"],
            ["real_doc_04_speech_ballot", "1200x1600", "contour_canny_closed", "0.7826", "126.70 px", "6.34%"],
        ],
        col_widths_cm=[4.9, 2.2, 3.6, 1.7, 2.1, 2.0],
        aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
        font_size=9.2,
        cell_pad_v=40,
    )
    _p(
        doc,
        "Đánh giá OCR theo engine trên toàn bộ 11 ảnh thật (chạy tự động không chỉnh tay):",
        first_line_cm=0.8,
        space_after=3,
    )
    _add_styled_table(
        doc,
        headers=["Engine", "Số ảnh", "Char Acc TB", "CER TB", "Word Acc TB", "WER TB", "TG TB"],
        rows=[
            ["auto (EasyOCR + VietOCR)", "11", "75.96%", "0.2404", "40.86%", "0.5914", "6.43 s"],
            ["vietocr (vgg_transformer)", "11", "69.60%", "0.3040", "37.61%", "0.6239", "16.56 s"],
            ["tesseract (vie+eng)", "11", "56.72%", "0.4397", "45.82%", "0.5691", "2.56 s"],
        ],
        col_widths_cm=[5.2, 1.5, 2.1, 1.8, 2.2, 1.8, 1.9],
        aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
        font_size=9.2,
        cell_pad_v=40,
    )
    _dash_item(doc, "Văn bản in rõ nét: Tesseract đạt độ chính xác ký tự 97.33% (văn bản tiếng Việt in) và 95.47% (trang sách OpenCV), thời gian nhanh nhất.", space_after=1.5, font_size=11.0, line_spacing=1.08)
    _dash_item(doc, "Chữ viết tay tiếng Việt và chữ nghệ thuật: chế độ auto tự chuyển sang VietOCR đạt 70.18% ký tự (so với 13.01% của Tesseract); trên chữ nghệ thuật tiếng Anh VietOCR đạt 74.16% (Tesseract đạt 19.59%).", space_after=1.5, font_size=11.0, line_spacing=1.08)
    _dash_item(doc, "Lỗi sai thực tế: ở ảnh real_doc_01_muo (IoU 0.8814) và real_doc_04_speech_ballot (IoU 0.7826), vùng gỗ sáng hoặc nền laptop nhiễu làm lệch góc trên-trái, ảnh hưởng trực tiếp tới kết quả OCR; người dùng có thể kéo chỉnh lại 4 góc trên Canvas để khắc phục.", space_after=1.5, font_size=11.0, line_spacing=1.08)

    _h2(doc, "3. Kết quả đạt được")
    _dash_item(doc, "Ứng dụng chạy hoàn toàn cục bộ, bảo mật tài liệu cá nhân và có giao diện trực quan hiển thị từng bước tiền xử lý ảnh.", space_after=1.5, font_size=11.5, line_spacing=1.08)
    _dash_item(doc, "Vận dụng đầy đủ kiến thức Xử lý ảnh số từ Chương 1 đến Chương 7 (EXIF, histogram, CLAHE, lọc Bilateral/Gaussian, FFT 2D, CIE Lab, Gray World, hình thái học khử bóng đổ, ngưỡng thích nghi, Canny và HoughLinesP).", space_after=1.5, font_size=11.5, line_spacing=1.08)
    _dash_item(doc, "Hỗ trợ OCR đa engine tiếng Việt và tiếng Anh, đọc được cả văn bản in chuẩn, chữ màu lẫn chữ viết tay.", space_after=1.5, font_size=11.5, line_spacing=1.08)
    _dash_item(doc, "Xuất được PDF văn bản OCR nhúng font Unicode tiếng Việt (bôi đen, sao chép và tìm kiếm được) hoặc PDF hình ảnh chuẩn A4.", space_after=1.5, font_size=11.5, line_spacing=1.08)
    _dash_item(doc, "Triển khai linh hoạt qua start.bat 1-click trên Windows hoặc tệp độc lập DocScan_XLA.exe (~77 MB), dễ chia sẻ và chạy lại trên máy khác.", space_after=1.5, font_size=11.5, line_spacing=1.08)

    _h2(doc, "4. Hạn chế và hướng phát triển")
    _dash_item(doc, "Quản lý phiên làm việc: Danh sách trang PAGES hiện lưu trong RAM nên khi tắt server, các trang chưa xuất PDF sẽ không còn (các tài liệu đã xuất vẫn lưu an toàn trong scanned_documents/). Hướng khắc phục là lưu tạm phiên làm việc xuống ổ đĩa.", space_after=1.5, font_size=11.5, line_spacing=1.08)
    _dash_item(doc, "Khác biệt bản đóng gói: Tệp DocScan_XLA.exe chỉ tích hợp Tesseract OCR để giữ dung lượng nhẹ (~77 MB), còn EasyOCR và VietOCR cần chạy từ môi trường Python. Có thể bổ sung tùy chọn tải mô hình theo yêu cầu ở lần chạy đầu.", space_after=1.5, font_size=11.5, line_spacing=1.08)
    _dash_item(doc, "Trải nghiệm tài liệu nhiều trang và trang cong: Trong tương lai nhóm dự kiến thêm kéo thả sắp xếp lại thứ tự trang trước khi xuất PDF và thử nghiệm mô hình phân đoạn nhẹ để làm phẳng tài liệu bị cong hoặc trùng màu nền.", space_after=1.5, font_size=11.5, line_spacing=1.08)

    output_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_docx))
    print(f"Saved DOCX: {output_docx}")


def update_toc_and_export_pdf(docx_path: Path, pdf_path: Path) -> None:
    import win32com.client

    abs_docx = str(docx_path.resolve())
    abs_pdf = str(pdf_path.resolve())

    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    doc = None
    try:
        doc = word.Documents.Open(abs_docx)
        if doc.TablesOfContents.Count >= 1:
            doc.TablesOfContents(1).Update()
        doc.Fields.Update()
        # Update TOC once more after pagination settles
        if doc.TablesOfContents.Count >= 1:
            doc.TablesOfContents(1).Update()
        doc.Save()
        # 17 = wdFormatPDF
        doc.SaveAs(abs_pdf, FileFormat=17)
        print(f"Updated TOC and exported PDF: {pdf_path}")
    finally:
        if doc is not None:
            doc.Close(SaveChanges=False)
        word.Quit()


def main() -> int:
    # Self-check: ensure no em dashes crept into script output text
    build_docx(OUT_DOCX)
    update_toc_and_export_pdf(OUT_DOCX, OUT_PDF)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
