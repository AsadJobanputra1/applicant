#!/usr/bin/env python3
"""Build a styled tests/fixtures/resume.docx for the test sandbox.

Mirrors fixtures/resume.md, but deliberately styles the summary paragraph as
"Heading 2" so the template-conversion path (setup Step 4.5 / make_template.py)
is exercised against the heading-font bug it was built to fix.

Usage: python3 make_resume_docx.py [OUTPUT.docx]   (default: ./resume.docx)
"""
import os
import sys


def main():
    try:
        from docx import Document
        from docx.shared import Pt
    except ImportError:
        sys.exit("python-docx not installed. Run: pip3 install python-docx")

    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "resume.docx")

    doc = Document()
    doc.styles["Normal"].font.name = "Garamond"
    doc.styles["Normal"].font.size = Pt(11)

    doc.add_heading("Jordan Tester", level=0)
    doc.add_paragraph(
        "San Francisco, CA | jordan.tester@example.com | 555-0100 | linkedin.com/in/jordantester")

    doc.add_heading("Summary", level=1)
    # Intentionally mis-styled as a heading (the bug the template fix handles).
    doc.add_paragraph(
        "Product leader with 10 years building data products. Scaled two startups "
        "from zero to one and grew teams across discovery, pricing, and platform.",
        style="Heading 2")

    doc.add_heading("Experience", level=1)
    jobs = [
        ("Director of Product — Northwind Analytics", "  (San Francisco, CA | 2022 — Present)",
         ["Led a 14-person product org and grew ARR from $5M to $13M in 20 months.",
          "Launched a self-serve onboarding flow that cut time-to-value from 12 days to 2.",
          "Established a quarterly discovery cadence adopted across the company."]),
        ("Senior Product Manager — Cirrus Cloud", "  (Remote | 2018 — 2022)",
         ["Owned the billing platform serving 40k customers at 99.98% uptime.",
          "Shipped usage-based pricing that lifted net revenue retention by 11 points."]),
        ("Product Manager — Lumen Labs", "  (Austin, TX | 2015 — 2018)",
         ["Took the mobile app from concept to 300k monthly active users.",
          "Ran the first experimentation program and codified it into a team playbook."]),
    ]
    for title, meta, bullets in jobs:
        p = doc.add_paragraph()
        p.add_run(title).bold = True
        p.add_run(meta)
        for b in bullets:
            doc.add_paragraph(b, style="List Bullet")

    doc.add_heading("Skills", level=1)
    doc.add_paragraph("Product: Roadmapping, Discovery, Pricing, Experimentation")
    doc.add_paragraph("Technical: SQL, Python, Amplitude, Figma")

    doc.add_heading("Education", level=1)
    doc.add_paragraph("BSc Computer Science, University of Texas, 2010")

    doc.save(out)
    print(f"built {out}")


if __name__ == "__main__":
    main()
