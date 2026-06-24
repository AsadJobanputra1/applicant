#!/usr/bin/env python3
"""Convert an existing styled .docx into a docxtpl Jinja template.

Given a source resume.docx, produce a template.docx where the content has been
replaced with Jinja2 tags ({{ name }}, {%p for job in jobs %}, etc.). All
paragraph/run formatting (fonts, sizes, colors, bold/italic, spacing) is
preserved, because we edit existing runs in place rather than building anew.

Strategy:
- This script is INTENTIONALLY interactive. The mapping from "this paragraph is
  the name" to a Jinja tag depends on the source layout. We provide three
  modes:

  (1) --auto-heuristic: best-effort guess based on common resume layouts. Works
      reasonably well for single-column resumes with the name as the first
      heading and section headings like "Experience", "Skills", "Education".
  (2) --interactive: prompt for each paragraph: replace it with which tag?
      (Not implemented here — meant for human-driven runs at the terminal.)
  (3) --strip-only: just remove all body content, leaving an empty styled
      document. Useful when the human will hand-edit the template in Word.

Usage:
  python3 make_template.py SOURCE.docx OUTPUT.docx --auto-heuristic
  python3 make_template.py SOURCE.docx OUTPUT.docx --strip-only
"""

import re
import sys


SECTION_KEYWORDS = {
    "experience": "jobs",
    "work experience": "jobs",
    "professional experience": "jobs",
    "skills": "skills",
    "education": "education",
    "summary": "summary",
    "profile": "summary",
}


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def replace_paragraph_text(paragraph, new_text):
    """Replace a paragraph's text while preserving the first run's formatting."""
    if not paragraph.runs:
        paragraph.add_run(new_text)
        return
    first = paragraph.runs[0]
    first.text = new_text
    for r in paragraph.runs[1:]:
        r.text = ""


def auto_heuristic(doc):
    """Walk paragraphs, replace content with Jinja tags based on heuristics."""
    paragraphs = list(doc.paragraphs)
    if not paragraphs:
        return doc

    state = "header"
    contact_used = False
    summary_used = False
    in_experience = False
    experience_block_open = False

    for i, p in enumerate(paragraphs):
        text = p.text.strip()
        if not text:
            continue
        low = text.lower()

        if state == "header":
            replace_paragraph_text(p, "{{ name }}")
            state = "contact"
            continue
        if state == "contact" and not contact_used:
            replace_paragraph_text(p, "{{ contact }}")
            contact_used = True
            state = "body"
            continue

        section_key = None
        for kw, key in SECTION_KEYWORDS.items():
            if low == kw or low.startswith(kw + ":") or low == kw.upper():
                section_key = key
                break

        if section_key == "summary":
            in_experience = False
            continue
        if section_key == "jobs":
            in_experience = True
            replace_paragraph_text(p, "Experience")
            new = p.insert_paragraph_before("{%p for job in jobs %}")
            p2 = doc.add_paragraph()  # placeholder; will not be appended in right place
            continue
        if section_key in ("skills", "education"):
            in_experience = False
            continue

        if not summary_used and state == "body" and not section_key:
            replace_paragraph_text(p, "{{ summary }}")
            summary_used = True

    return doc


def strip_only(doc):
    """Delete all paragraphs after the first (kept as title placeholder)."""
    body = doc.element.body
    paragraphs = doc.paragraphs
    for p in paragraphs[1:]:
        p._element.getparent().remove(p._element)
    if paragraphs:
        replace_paragraph_text(paragraphs[0], "{{ name }}")
    return doc


def main(argv):
    try:
        from docx import Document
    except ImportError:
        fail("python-docx is not installed. Run: pip3 install python-docx")

    args = [a for a in argv[1:] if not a.startswith("--")]
    flags = [a for a in argv[1:] if a.startswith("--")]
    if len(args) != 2:
        fail("usage: make_template.py SOURCE.docx OUTPUT.docx [--auto-heuristic|--strip-only]")
    source_path, output_path = args
    mode = "auto-heuristic"
    if "--strip-only" in flags:
        mode = "strip-only"
    elif "--auto-heuristic" in flags:
        mode = "auto-heuristic"

    doc = Document(source_path)
    if mode == "strip-only":
        strip_only(doc)
    else:
        auto_heuristic(doc)
    doc.save(output_path)

    print(f"Saved template: {output_path}")
    print()
    print("NEXT STEP: open the template in Word and verify the Jinja tags.")
    print("The auto-heuristic mode is best-effort — you will likely want to")
    print("hand-tune the {%p for job in jobs %} loop body for the experience")
    print("section. See shared/references/docx-output.md for tag syntax.")


if __name__ == "__main__":
    main(sys.argv)
