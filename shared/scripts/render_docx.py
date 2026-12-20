#!/usr/bin/env python3
"""Render a resume or cover letter .docx from structured JSON.

Usage:
  python3 render_docx.py TEMPLATE.docx DATA.json OUTPUT.docx
  python3 render_docx.py --no-template DATA.json OUTPUT.docx [--type resume|cover-letter]

With a template: uses docxtpl (Jinja2 tags inside the .docx) so output inherits
the template's fonts, styles, and layout.
Without a template: builds a clean, ATS-safe document with python-docx.

DATA.json schema (resume):
{
  "name": "Jane Doe",
  "contact": "Austin, TX | jane@x.com | 555-0123 | linkedin.com/in/janedoe",
  "summary": "Two short sentences.",
  "jobs": [{"title": "...", "company": "...", "location": "...", "dates": "...",
            "bullets": ["...", "..."]}],
  "skills": [{"category": "Product", "items": "A, B, C"}],
  "education": [{"degree": "...", "school": "...", "year": "..."}],
  "extras": [{"heading": "Patents", "items": ["..."]}]
}

DATA.json schema (cover letter):
{
  "name": "...", "contact": "...", "date": "...", "greeting": "Dear Hiring Manager,",
  "paragraphs": ["...", "..."], "closing": "Regards,", "signature": "Jane Doe"
}
"""

import json
import sys


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def render_with_template(template_path, data, output_path):
    try:
        from docxtpl import DocxTemplate
    except ImportError:
        fail("docxtpl is not installed. Run: pip3 install docxtpl")
    doc = DocxTemplate(template_path)
    doc.render(data)
    doc.save(output_path)
    print(f"Rendered {output_path} from template {template_path}")


FONT = "Calibri"
INK = "1F2937"
ACCENT = "1F3864"


def set_font(style, size, bold=None, color=INK):
    """Set a style's font, clearing theme fonts so Word does not substitute its heading font."""
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor
    style.font.name = FONT
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    style.font.italic = False
    style.font.color.rgb = RGBColor.from_string(color)
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(fonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        fonts.attrib.pop(qn(attr), None)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(attr), FONT)


def set_spacing(style, before, after, line=1.0):
    from docx.shared import Pt
    pf = style.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line


def clear_border(style):
    from docx.oxml.ns import qn
    ppr = style.element.get_or_add_pPr()
    for b in ppr.findall(qn("w:pBdr")):
        ppr.remove(b)


def bottom_rule(style, color=ACCENT):
    from docx.oxml.ns import qn
    clear_border(style)
    ppr = style.element.get_or_add_pPr()
    bdr = ppr.makeelement(qn("w:pBdr"), {})
    line = bdr.makeelement(qn("w:bottom"), {qn("w:val"): "single", qn("w:sz"): "6", qn("w:space"): "1", qn("w:color"): color})
    bdr.append(line)
    ppr.append(bdr)


def apply_resume_styles(doc):
    """One consistent, ATS-safe look: Calibri, tight spacing, small navy section headings."""
    from docx.shared import Pt
    styles = doc.styles
    set_font(styles["Normal"], 10.5)
    set_spacing(styles["Normal"], 0, 2)
    title = styles["Title"]
    set_font(title, 20, bold=True, color=ACCENT)
    set_spacing(title, 0, 2)
    clear_border(title)
    h1 = styles["Heading 1"]
    set_font(h1, 11.5, bold=True, color=ACCENT)
    set_spacing(h1, 10, 4)
    h1.paragraph_format.keep_with_next = True
    bottom_rule(h1)
    for name, size in (("Heading 2", 11), ("Heading 3", 10.5)):
        h = styles[name]
        set_font(h, size, bold=True)
        set_spacing(h, 6, 0)
        h.paragraph_format.keep_with_next = True
    bullet = styles["List Bullet"]
    set_font(bullet, 10.5)
    set_spacing(bullet, 0, 1)
    bullet.paragraph_format.left_indent = Pt(14)
    bullet.paragraph_format.first_line_indent = Pt(-10)


def build_resume(doc, data):
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
    from docx.shared import Pt
    apply_resume_styles(doc)
    section = doc.sections[0]
    text_width = section.page_width - section.left_margin - section.right_margin

    name = doc.add_paragraph(data["name"], style="Title")
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if data.get("contact"):
        contact = doc.add_paragraph(data["contact"])
        contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if data.get("summary"):
        doc.add_paragraph("Summary", style="Heading 1")
        doc.add_paragraph(data["summary"])
    if data.get("jobs"):
        doc.add_paragraph("Experience", style="Heading 1")
        for job in data["jobs"]:
            p = doc.add_paragraph(style="Heading 2")
            p.paragraph_format.tab_stops.add_tab_stop(text_width, WD_TAB_ALIGNMENT.RIGHT)
            p.add_run(job.get("title", ""))
            dates = str(job.get("dates", "")).replace("\u2014", "\u2013")
            if dates:
                tail = p.add_run(f"\t{dates}")
                tail.bold = False
            org = ", ".join(x for x in [job.get("company"), job.get("location")] if x)
            if org:
                o = doc.add_paragraph()
                o.paragraph_format.space_after = Pt(2)
                o.add_run(org).italic = True
            for b in job.get("bullets", []):
                doc.add_paragraph(b, style="List Bullet")
    for extra in data.get("extras", []):
        doc.add_paragraph(extra["heading"], style="Heading 1")
        for item in extra.get("items", []):
            doc.add_paragraph(item, style="List Bullet")
    if data.get("skills"):
        doc.add_paragraph("Skills", style="Heading 1")
        for s in data["skills"]:
            p = doc.add_paragraph()
            p.add_run(f"{s['category']}: ").bold = True
            p.add_run(s["items"])
    if data.get("education"):
        doc.add_paragraph("Education", style="Heading 1")
        for e in data["education"]:
            parts = [e.get("degree"), e.get("school"), e.get("year")]
            doc.add_paragraph(", ".join(str(x) for x in parts if x))


def build_cover_letter(doc, data):
    doc.add_paragraph(data["name"])
    if data.get("contact"):
        doc.add_paragraph(data["contact"])
    if data.get("date"):
        doc.add_paragraph(data["date"])
    doc.add_paragraph("")
    doc.add_paragraph(data.get("greeting", "Dear Hiring Manager,"))
    for para in data.get("paragraphs", []):
        doc.add_paragraph(para)
    doc.add_paragraph(data.get("closing", "Regards,"))
    doc.add_paragraph(data.get("signature", data["name"]))


def render_without_template(data, output_path, doc_type):
    try:
        from docx import Document
        from docx.shared import Pt, Inches
    except ImportError:
        fail("python-docx is not installed. Run: pip3 install python-docx")
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.7)
        section.bottom_margin = Inches(0.7)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)
    style = doc.styles["Normal"]
    style.font.name = FONT
    style.font.size = Pt(10.5)
    if doc_type == "cover-letter":
        build_cover_letter(doc, data)
    else:
        build_resume(doc, data)
    doc.save(output_path)
    print(f"Built {output_path} (no template, {doc_type})")


def main(argv):
    args_in = argv[1:]
    no_template = "--no-template" in args_in
    doc_type = "resume"
    if "--type" in args_in:
        i = args_in.index("--type")
        doc_type = args_in[i + 1]
        del args_in[i:i + 2]
    if "--no-template" in args_in:
        args_in.remove("--no-template")

    if no_template:
        if len(args_in) != 2:
            fail("usage: render_docx.py --no-template DATA.json OUTPUT.docx [--type resume|cover-letter]")
        data_path, output_path = args_in
        template_path = None
    else:
        if len(args_in) != 3:
            fail("usage: render_docx.py TEMPLATE.docx DATA.json OUTPUT.docx")
        template_path, data_path, output_path = args_in

    with open(data_path) as f:
        data = json.load(f)

    if template_path:
        try:
            render_with_template(template_path, data, output_path)
        except SystemExit:
            raise
        except Exception as e:
            print(f"Template render failed ({e}); falling back to ATS-safe builder.", file=sys.stderr)
            render_without_template(data, output_path, doc_type)
    else:
        render_without_template(data, output_path, doc_type)


if __name__ == "__main__":
    main(sys.argv)
