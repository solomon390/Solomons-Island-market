# -*- coding: utf-8 -*-
"""Build the course paper from the provided template."""
import copy
import importlib
import os
import sys

import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Emu

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEMPLATE = r"C:\Users\selem\Desktop\paper-template(1).docx"
OUTPUT = os.path.join(ROOT, "Solomons_Island_Market_Paper.docx")

sys.path.insert(0, HERE)
parts = [importlib.import_module(f"part{i}") for i in range(1, 6)]
BLOCKS = []
for p in parts:
    BLOCKS.extend(p.BLOCKS)

INK = RGBColor(0, 0, 0)
ACCENT = RGBColor(0x1F, 0x3A, 0x40)
GREY = RGBColor(0x44, 0x44, 0x44)


def set_cell_shading(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def set_cell_margins(table, top=40, bottom=40, left=70, right=70):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for side, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def set_repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def set_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def add_field(paragraph, instr):
    runs = []
    r_begin = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    r_begin._r.append(fld_begin)
    runs.append(r_begin)

    r_instr = paragraph.add_run()
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = f" {instr} "
    r_instr._r.append(instr_el)
    runs.append(r_instr)

    r_sep = paragraph.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fld_sep)
    runs.append(r_sep)

    r_text = paragraph.add_run("1")
    runs.append(r_text)

    r_end = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld_end)
    runs.append(r_end)
    return runs[0]


def ensure_heading(doc, name, level):
    styles = doc.styles
    try:
        return styles[name]
    except KeyError:
        pass
    from docx.enum.style import WD_STYLE_TYPE
    style = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = styles["Normal"]
    style.next_paragraph_style = styles["Normal"]
    pPr = style.element.get_or_add_pPr()
    outline = OxmlElement("w:outlineLvl")
    outline.set(qn("w:val"), str(level - 1))
    pPr.append(outline)
    return style


def style_setup(doc):
    for sec in doc.sections:
        grid = sec._sectPr.find(qn("w:docGrid"))
        if grid is not None:
            sec._sectPr.remove(grid)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = INK
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), "Times New Roman")
    rfonts.set(qn("w:hAnsi"), "Times New Roman")
    rfonts.set(qn("w:eastAsia"), "SimSun")
    rfonts.set(qn("w:cs"), "Times New Roman")
    pf = normal.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(6)
    pf.widow_control = True

    h1 = ensure_heading(doc, "Heading 1", 1)
    h1.font.name = "Times New Roman"
    h1.font.size = Pt(14)
    h1.font.bold = True
    h1.font.italic = False
    h1.font.color.rgb = INK
    h1.paragraph_format.space_before = Pt(18)
    h1.paragraph_format.space_after = Pt(8)
    h1.paragraph_format.line_spacing = 1.3
    h1.paragraph_format.keep_with_next = True
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    h2 = ensure_heading(doc, "Heading 2", 2)
    h2.font.name = "Times New Roman"
    h2.font.size = Pt(12.5)
    h2.font.bold = True
    h2.font.italic = False
    h2.font.color.rgb = INK
    h2.paragraph_format.space_before = Pt(12)
    h2.paragraph_format.space_after = Pt(4)
    h2.paragraph_format.line_spacing = 1.3
    h2.paragraph_format.keep_with_next = True
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT


def clear_body_after_cover(doc):
    body = doc.element.body
    children = list(body)
    break_index = None
    for i, el in enumerate(children):
        if el.tag == qn("w:p") and el.find(qn("w:pPr")) is not None:
            if el.find(qn("w:pPr")).find(qn("w:sectPr")) is not None:
                break_index = i
                break
    if break_index is None:
        raise RuntimeError("Cover section break not found in template")
    for el in children[break_index + 1:]:
        if el.tag == qn("w:sectPr"):
            continue
        body.remove(el)
    return break_index


def clean(text):
    return str(text).replace("\\'", "'").replace("`", "")


def add_body_paragraph(doc, text, spacing=1.5):
    p = doc.add_paragraph()
    p.style = doc.styles["Normal"]
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = spacing
    r = p.add_run(clean(text))
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    return p


def add_heading(doc, text, level):
    p = doc.add_paragraph(style=f"Heading {level}")
    run = p.add_run(clean(text))
    run.font.name = "Times New Roman"
    run.font.size = Pt(14 if level == 1 else 12.5)
    run.font.bold = True
    run.font.color.rgb = INK
    return p


def add_caption(doc, text, before=2, after=10, size=9.5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = True
    r = p.add_run(clean(text))
    r.font.name = "Times New Roman"
    r.font.size = Pt(size)
    r.font.bold = True
    return p


def set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "9AA5AB")
        borders.append(el)
    tblPr.append(borders)


def add_table(doc, caption, headers, rows, widths):
    add_caption(doc, caption, before=8, after=4)
    table = doc.add_table(rows=1, cols=len(headers))
    set_table_borders(table)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    total = sum(widths)
    scale = 6.05 / total
    widths = [w * scale for w in widths]

    hdr = table.rows[0]
    set_repeat_header(hdr)
    set_cant_split(hdr)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.width = Inches(widths[i])
        set_cell_shading(cell, "E3EAEC")
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(h)
        r.font.name = "Times New Roman"
        r.font.size = Pt(9)
        r.font.bold = True

    for row_data in rows:
        row = table.add_row()
        set_cant_split(row)
        for i, val in enumerate(row_data):
            cell = row.cells[i]
            cell.width = Inches(widths[i])
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(clean(val))
            r.font.name = "Times New Roman"
            r.font.size = Pt(9)

    set_cell_margins(table)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(0)
    spacer.paragraph_format.line_spacing = 1.0
    spacer_run = spacer.add_run("")
    spacer_run.font.size = Pt(6)
    return table


def add_figure(doc, filename, caption, width_in):
    path = os.path.join(HERE, "figures", filename)
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Inches(width_in))
    cap = add_caption(doc, caption, before=0, after=12)
    cap.paragraph_format.keep_with_next = False


def add_code(doc, code, caption):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.18)
    p.paragraph_format.right_indent = Inches(0.1)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_together = True
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F4F5F6")
    pPr.append(shd)
    r = p.add_run(code)
    r.font.name = "Consolas"
    r.font.size = Pt(8)
    rpr = r._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    rf.set(qn("w:ascii"), "Consolas")
    rf.set(qn("w:hAnsi"), "Consolas")
    cap = add_caption(doc, caption, before=2, after=12, size=9)
    cap.paragraph_format.keep_with_next = False


def add_reference(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Inches(0.35)
    p.paragraph_format.first_line_indent = Inches(-0.35)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(10.5)


def add_toc(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.page_break_before = True
    r = p.add_run("Table of Contents")
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = INK

    body_p = doc.add_paragraph()
    body_p.paragraph_format.space_after = Pt(6)
    add_field(body_p, r'TOC \o "1-2" \h \z \u')


def setup_footer(doc):
    sec = doc.sections[-1]
    sec.footer.is_linked_to_previous = False
    sec.different_first_page_header_footer = True
    p = sec.footer.paragraphs[0]
    for child in list(p._p):
        if child.tag != qn("w:pPr"):
            p._p.remove(child)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = add_field(p, "PAGE")
    run.font.name = "Times New Roman"
    run.font.size = Pt(10)

    first = sec.first_page_footer.paragraphs[0]
    for child in list(first._p):
        if child.tag != qn("w:pPr"):
            first._p.remove(child)

    sectPr = sec._sectPr
    pg = sectPr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        sectPr.append(pg)
    pg.set(qn("w:start"), "0")


def fill_cover_title(doc):
    body = doc.element.body
    for el in list(body)[:10]:
        for t in el.iter(qn("w:t")):
            if t.text and "[Paper Title]" in t.text:
                t.text = t.text.replace(
                    "[Paper Title]",
                    "Solomon's Island Market: A Blockchain-Enabled Island Trading Game")


def collapse_cover_section(doc):
    body = doc.element.body
    for el in list(body):
        if el.tag != qn("w:p"):
            continue
        pPr = el.find(qn("w:pPr"))
        if pPr is None:
            continue
        sect = pPr.find(qn("w:sectPr"))
        if sect is None:
            continue
        pPr.remove(sect)
        for child in list(el):
            if child.tag != qn("w:pPr"):
                el.remove(child)
        spacing = OxmlElement("w:spacing")
        spacing.set(qn("w:before"), "0")
        spacing.set(qn("w:after"), "0")
        spacing.set(qn("w:line"), "20")
        spacing.set(qn("w:lineRule"), "exact")
        pPr.append(spacing)
        run = OxmlElement("w:r")
        br = OxmlElement("w:br")
        br.set(qn("w:type"), "page")
        run.append(br)
        el.append(run)
        return


def build():
    doc = docx.Document(TEMPLATE)
    clear_body_after_cover(doc)
    style_setup(doc)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_before = Pt(0)
    title.paragraph_format.space_after = Pt(4)
    title.paragraph_format.line_spacing = 1.15
    tr = title.add_run("Solomon's Island Market")
    tr.font.name = "Times New Roman"
    tr.font.size = Pt(20)
    tr.font.bold = True

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.paragraph_format.space_after = Pt(4)
    sub.paragraph_format.line_spacing = 1.2
    sr = sub.add_run("Design and Implementation of a Blockchain-Enabled Island Trading Simulation "
                     "with an Authoritative Economic Core")
    sr.font.name = "Times New Roman"
    sr.font.size = Pt(13)
    sr.font.italic = True

    line = doc.add_paragraph()
    line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    line.paragraph_format.space_before = Pt(2)
    line.paragraph_format.space_after = Pt(14)
    lr = line.add_run("A Course Paper")
    lr.font.name = "Times New Roman"
    lr.font.size = Pt(11)

    abstract_mode = False
    for kind, *payload in BLOCKS:
        if kind == "h1":
            abstract_mode = payload[0].startswith("Abstract")
            if payload[0].startswith(("References", "Appendix")):
                heading = add_heading(doc, payload[0], 1)
                heading.paragraph_format.page_break_before = True
            elif payload[0].startswith("1 Introduction"):
                heading = add_heading(doc, payload[0], 1)
                heading.paragraph_format.page_break_before = True
            else:
                add_heading(doc, payload[0], 1)
        elif kind == "h2":
            add_heading(doc, payload[0], 2)
        elif kind == "p":
            add_body_paragraph(doc, payload[0], 1.15 if abstract_mode else 1.5)
            if payload[0].startswith("Keywords:"):
                add_toc(doc)
        elif kind == "t":
            caption, headers, rows, widths = payload
            add_table(doc, caption, headers, rows, widths)
        elif kind == "f":
            add_figure(doc, *payload)
        elif kind == "code":
            add_code(doc, *payload)
        elif kind == "ref":
            add_reference(doc, payload[0])
        elif kind == "pb":
            doc.add_page_break()
        else:
            raise ValueError(f"unknown block {kind}")

    setup_footer(doc)
    collapse_cover_section(doc)
    fill_cover_title(doc)

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    doc.save(OUTPUT)
    print("saved", OUTPUT)


if __name__ == "__main__":
    build()
