# -*- coding: utf-8 -*-
"""Markdown to Word (.docx). Needs python-docx, nothing else.

Layout contract:
    body  Microsoft YaHei 11pt, 1.5 line spacing, 6pt after
    H1 18pt / H2 15pt / H3 13pt, bold, space before and after
    code  Consolas 9pt, light grey background, single spacing
    caption  9pt grey 777, centred
    table  Table Grid, bold header on light grey
    A4, 22mm top/bottom, 20mm left/right, centred page numbers
"""
from __future__ import annotations

import os

from .mdparse import Block, parse

BODY_FONT = "微软雅黑"
CODE_FONT = "Consolas"
BLACK = "000000"
GREY = "777777"


def _require_docx():
    try:
        import docx  # noqa: F401
    except ImportError as exc:  # pragma: no cover
        raise SystemExit(
            "needs python-docx: pip install articlekit[docx]"
        ) from exc
    return docx


def _set_cjk(run, font: str) -> None:
    from docx.oxml.ns import qn

    run.font.name = font
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        from docx.oxml import OxmlElement

        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), font)
    rfonts.set(qn("w:ascii"), font)
    rfonts.set(qn("w:hAnsi"), font)


def _shade(cell_or_par, hex_fill: str) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    el = cell_or_par._tc if hasattr(cell_or_par, "_tc") else cell_or_par._p
    pr = el.find(qn("w:tcPr")) if hasattr(cell_or_par, "_tc") else el.get_or_add_pPr()
    if pr is None:
        pr = OxmlElement("w:tcPr")
        el.append(pr)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    pr.append(shd)


def _page_number_footer(section) -> None:
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run._r.addnext(fld)


def _add_runs(par, runs: list[dict]) -> None:
    from docx.shared import Pt

    for r in runs:
        run = par.add_run(r.get("text", ""))
        if r.get("bold"):
            run.bold = True
        if r.get("code"):
            run.font.name = CODE_FONT
            run.font.size = Pt(10)
        _set_cjk(run, CODE_FONT if r.get("code") else BODY_FONT)


def build(doc_path: str, blocks: list[Block], image_width_mm: float = 160.0,
          page_numbers: bool = True) -> str:
    docx = _require_docx()
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Mm, Pt, RGBColor

    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.top_margin = section.bottom_margin = Mm(22)
    section.left_margin = section.right_margin = Mm(20)
    if page_numbers:
        _page_number_footer(section)

    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(11)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.space_before = Pt(0)

    for b in blocks:
        if b.type == "heading":
            sizes = {1: 18, 2: 15, 3: 13, 4: 12}
            par = doc.add_paragraph()
            par.paragraph_format.space_before = Pt(14 if b.level <= 2 else 10)
            par.paragraph_format.space_after = Pt(6)
            par.paragraph_format.line_spacing = 1.25
            par.paragraph_format.keep_with_next = True
            run = par.add_run(b.text)
            run.bold = True
            run.font.size = Pt(sizes.get(b.level, 12))
            run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
            _set_cjk(run, BODY_FONT)

        elif b.type == "paragraph":
            par = doc.add_paragraph()
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT
            _add_runs(par, b.runs)

        elif b.type == "code":
            par = doc.add_paragraph()
            par.paragraph_format.line_spacing = 1.0
            par.paragraph_format.space_before = Pt(4)
            par.paragraph_format.space_after = Pt(8)
            par.paragraph_format.left_indent = Mm(4)
            run = par.add_run(b.text)
            run.font.name = CODE_FONT
            run.font.size = Pt(9)
            _set_cjk(run, CODE_FONT)
            _shade(par, "F4F4F4")

        elif b.type == "image":
            par = doc.add_paragraph()
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            par.paragraph_format.space_before = Pt(6)
            par.paragraph_format.space_after = Pt(2)
            if os.path.exists(b.path):
                par.add_run().add_picture(b.path, width=Mm(image_width_mm))
            else:
                run = par.add_run("[missing image] %s" % b.path)
                run.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
            if b.alt:
                cap = doc.add_paragraph()
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap.paragraph_format.space_after = Pt(10)
                run = cap.add_run(b.alt)
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(0x77, 0x77, 0x77)
                _set_cjk(run, BODY_FONT)

        elif b.type == "caption":
            cap = doc.add_paragraph()
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = cap.add_run(b.text)
            run.italic = True
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x77, 0x77, 0x77)
            _set_cjk(run, BODY_FONT)

        elif b.type in ("bullet_list", "numbered_list"):
            style = "List Bullet" if b.type == "bullet_list" else "List Number"
            for item in b.items:
                try:
                    par = doc.add_paragraph(style=style)
                except KeyError:  # style missing in the template, fall back to a manual marker
                    par = doc.add_paragraph()
                    item = ("• " if b.type == "bullet_list" else "1. ") + item
                par.paragraph_format.line_spacing = 1.4
                par.paragraph_format.space_after = Pt(3)
                _add_runs(par, [{"text": item}])

        elif b.type == "table":
            ncol = len(b.header)
            table = doc.add_table(rows=1, cols=ncol)
            table.style = "Table Grid"
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            hdr = table.rows[0].cells
            for j, cell_text in enumerate(b.header):
                hdr[j].text = ""
                par = hdr[j].paragraphs[0]
                run = par.add_run(cell_text)
                run.bold = True
                run.font.size = Pt(10)
                _set_cjk(run, BODY_FONT)
                _shade(hdr[j], "EFEFEF")
            for row in b.rows:
                cells = table.add_row().cells
                for j, cell_text in enumerate(row[:ncol]):
                    cells[j].text = ""
                    par = cells[j].paragraphs[0]
                    run = par.add_run(cell_text)
                    run.font.size = Pt(10)
                    _set_cjk(run, BODY_FONT)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)

    doc.save(doc_path)
    return doc_path


def from_markdown(md_path: str, doc_path: str, image_width_mm: float = 160.0,
                  page_numbers: bool = True) -> str:
    with open(md_path, encoding="utf-8") as fh:
        text = fh.read()
    blocks = parse(text, os.path.dirname(os.path.abspath(md_path)))
    return build(doc_path, blocks, image_width_mm=image_width_mm, page_numbers=page_numbers)
