"""
Creates resume/template.docx, the Word template build_resume.py fills in.

It defines the paragraph styles the builder uses (1. Applicant Name ...
9. Employer Name) with the look of the original Jake's Resume (Calibri, A4)
layout: A4 paper, 0.5" side margins, dark blue-grey name, letter-spaced
section headers over a thin rule, and Symbol bullets with a 9 pt hanging
indent. Run it only when the template needs to change:

    python resume/make_template.py
"""
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Twips

OUT = Path(__file__).resolve().parent / "template.docx"
FONT = "Calibri"
NAME_COLOR = RGBColor(0x32, 0x3E, 0x4F)
HEADER_COLOR = RGBColor(0x22, 0x2A, 0x35)
BULLET_NUM_ID = 9


def set_fonts(rpr_owner, font):
    """Point ascii, hAnsi and cs at one font; leave eastAsia to the document defaults."""
    rpr = rpr_owner.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme"):
        fonts.attrib.pop(qn(attr), None)
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        fonts.set(qn(attr), font)


def add_bullet_numbering(doc):
    """A one-level Symbol bullet list: bullet at the margin, text 9 pt in."""
    numbering = doc.part.numbering_part.element
    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), str(BULLET_NUM_ID))
    lvl = OxmlElement("w:lvl")
    lvl.set(qn("w:ilvl"), "0")
    for tag, val in (("w:start", "1"), ("w:numFmt", "bullet"), ("w:lvlText", ""), ("w:lvlJc", "left")):
        el = OxmlElement(tag)
        el.set(qn("w:val"), val)
        lvl.append(el)
    ppr = OxmlElement("w:pPr")
    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), "180")
    ind.set(qn("w:hanging"), "180")
    ppr.append(ind)
    lvl.append(ppr)
    rpr = OxmlElement("w:rPr")
    fonts = OxmlElement("w:rFonts")
    for attr in ("w:ascii", "w:hAnsi", "w:hint"):
        fonts.set(qn(attr), "Symbol" if attr != "w:hint" else "default")
    rpr.append(fonts)
    size = OxmlElement("w:sz")
    size.set(qn("w:val"), "18")
    rpr.append(size)
    lvl.append(rpr)
    abstract.append(lvl)
    # abstractNum elements must come before num elements
    first_num = numbering.find(qn("w:num"))
    if first_num is not None:
        first_num.addprevious(abstract)
    else:
        numbering.append(abstract)
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), str(BULLET_NUM_ID))
    ref = OxmlElement("w:abstractNumId")
    ref.set(qn("w:val"), str(BULLET_NUM_ID))
    num.append(ref)
    numbering.append(num)


def bottom_rule(style):
    ppr = style.element.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for attr, val in (("w:val", "single"), ("w:sz", "4"), ("w:space", "1"), ("w:color", "000000")):
        bottom.set(qn(attr), val)
    borders.append(bottom)
    ppr.append(borders)


def style(doc, name, *, size=None, bold=None, color=None, spacing=None, align=None):
    s = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    s.base_style = doc.styles["Normal"]
    s.quick_style = True
    if size:
        s.font.size = Pt(size)
    if bold is not None:
        s.font.bold = bold
    if color:
        s.font.color.rgb = color
    if spacing:
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:val"), str(spacing))
        rpr = s.element.get_or_add_rPr()
        sz = rpr.find(qn("w:sz"))  # schema order: ... color, spacing, ... sz
        sz.addprevious(sp) if sz is not None else rpr.append(sp)
    if align is not None:
        s.paragraph_format.alignment = align
    return s


def main():
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Twips(11906), Twips(16838)
    section.left_margin = section.right_margin = Inches(0.5)
    section.top_margin = section.bottom_margin = Inches(0.5)

    normal = doc.styles["Normal"]
    set_fonts(normal.element, FONT)
    normal.font.size = Pt(10)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.0

    add_bullet_numbering(doc)

    style(doc, "1. Applicant Name", size=22, bold=True, color=NAME_COLOR, align=WD_ALIGN_PARAGRAPH.CENTER)
    style(doc, "2. Job Title / Headline", size=12, color=NAME_COLOR, align=WD_ALIGN_PARAGRAPH.CENTER)
    bottom_rule(style(doc, "4. Section Headers", size=13, color=HEADER_COLOR, spacing=28))
    style(doc, "5. Summary Text", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    bullets = style(doc, "6. Bullet Points")
    num_pr = OxmlElement("w:numPr")
    for tag, val in (("w:ilvl", "0"), ("w:numId", str(BULLET_NUM_ID))):
        el = OxmlElement(tag)
        el.set(qn("w:val"), val)
        num_pr.append(el)
    bullets.element.get_or_add_pPr().insert(0, num_pr)
    style(doc, "6b. Training")
    style(doc, "7. Degree Name/Job Title", bold=True)
    style(doc, "7a. Project")
    style(doc, "8. Institution")
    style(doc, "9. Employer Name")

    doc.core_properties.title = "Resume template"
    doc.core_properties.author = "Pham Hong Hieu (Haven)"
    doc.save(str(OUT))
    print(f"wrote {OUT.name}")


if __name__ == "__main__":
    main()
