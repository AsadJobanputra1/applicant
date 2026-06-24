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


def build_resume(doc, data):
    h = doc.add_heading(data["name"], level=0)
    if data.get("contact"):
        doc.add_paragraph(data["contact"])
    if data.get("summary"):
        doc.add_heading("Summary", level=1)
        doc.add_paragraph(data["summary"])
    if data.get("jobs"):
        doc.add_heading("Experience", level=1)
        for job in data["jobs"]:
            line = job.get("title", "")
            if job.get("company"):
                line += f" — {job['company']}"
            p = doc.add_paragraph()
            p.add_run(line).bold = True
            meta = " | ".join(x for x in [job.get("location"), job.get("dates")] if x)
            if meta:
                p.add_run(f"  ({meta})")
            for b in job.get("bullets", []):
                doc.add_paragraph(b, style="List Bullet")
    if data.get("skills"):
        doc.add_heading("Skills", level=1)
        for s in data["skills"]:
            p = doc.add_paragraph()
            p.add_run(f"{s['category']}: ").bold = True
            p.add_run(s["items"])
    if data.get("education"):
        doc.add_heading("Education", level=1)
        for e in data["education"]:
            parts = [e.get("degree"), e.get("school"), e.get("year")]
            doc.add_paragraph(", ".join(str(x) for x in parts if x))
    for extra in data.get("extras", []):
        doc.add_heading(extra["heading"], level=1)
        for item in extra.get("items", []):
            doc.add_paragraph(item, style="List Bullet")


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
    style.font.name = "Calibri"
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
