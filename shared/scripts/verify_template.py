#!/usr/bin/env python3
"""Verify a docxtpl resume/cover-letter template renders with correct styles.

Renders TEMPLATE.docx with bundled sample data (sample_resume.json /
sample_cover_letter.json), then re-opens the output and asserts the kinds of
things that silently broke before:

  resume:
    - the summary paragraph is NOT a heading style (the original bug);
    - bullet text lands in a list-style paragraph;
    - the job loop expanded to the right number of jobs.

  cover-letter:
    - every body paragraph rendered (loop expanded);
    - no body paragraph is a heading style.

Exits non-zero if any check FAILs, so the setup skill can loop until clean.

Usage:
  python3 verify_template.py TEMPLATE.docx [--type resume|cover-letter]
"""

import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(2)


def _load_sample(doc_type):
    name = "sample_cover_letter.json" if doc_type == "cover-letter" else "sample_resume.json"
    path = os.path.join(HERE, name)
    with open(path) as f:
        return json.load(f)


def _render(template_path, data, out_path):
    try:
        from render_docx import render_with_template
    except ImportError:
        fail("could not import render_docx.py (must sit beside this script).")
    render_with_template(template_path, data, out_path)


def _is_heading(style_name):
    return bool(style_name) and style_name.startswith("Heading")


def _is_list(style_name):
    if not style_name:
        return False
    low = style_name.lower()
    return "list" in low or "bullet" in low


def _paragraph_with(doc, needle):
    """Return the first paragraph whose text contains needle, or None."""
    for p in doc.paragraphs:
        if needle and needle in p.text:
            return p
    return None


def _style_name(p):
    return p.style.name if p.style is not None else ""


def verify_resume(doc, data):
    results = []

    # 1. Summary is not a heading.
    summary = data.get("summary", "")
    needle = summary.split(".")[0][:30] if summary else ""
    p = _paragraph_with(doc, needle)
    if p is None:
        results.append(("FAIL", "summary text not found in rendered output (tag may be missing)"))
    elif _is_heading(_style_name(p)):
        results.append(("FAIL", f"summary rendered in heading style {_style_name(p)!r} (the bug)"))
    else:
        results.append(("PASS", f"summary style is {_style_name(p)!r} (not a heading)"))

    # 2. First bullet of the first job is a list-style paragraph.
    jobs = data.get("jobs", [])
    first_bullet = jobs[0]["bullets"][0][:30] if jobs and jobs[0].get("bullets") else ""
    bp = _paragraph_with(doc, first_bullet)
    if bp is None:
        results.append(("FAIL", "first bullet text not found (bullet loop may be missing)"))
    elif _is_list(_style_name(bp)):
        results.append(("PASS", f"bullets use list style {_style_name(bp)!r}"))
    else:
        results.append(("WARN", f"first bullet style is {_style_name(bp)!r} (not a list style) — "
                                f"acceptable if the source resume styles bullets manually, but "
                                f"List Bullet parses best for ATS"))

    # 3. Job loop expanded to the right count (match by each job title).
    found = 0
    for job in jobs:
        title = job.get("title", "")
        if title and _paragraph_with(doc, title) is not None:
            found += 1
    if found == len(jobs):
        results.append(("PASS", f"job loop expanded all {found} sample jobs"))
    else:
        results.append(("FAIL", f"job loop expanded {found}/{len(jobs)} jobs "
                                f"(loop markers likely malformed)"))
    return results


def verify_cover_letter(doc, data):
    results = []
    paras = data.get("paragraphs", [])
    found = 0
    any_heading = None
    for para in paras:
        needle = para[:30]
        p = _paragraph_with(doc, needle)
        if p is not None:
            found += 1
            if _is_heading(_style_name(p)):
                any_heading = _style_name(p)
    if found == len(paras):
        results.append(("PASS", f"body loop expanded all {found} paragraphs"))
    else:
        results.append(("FAIL", f"body loop expanded {found}/{len(paras)} paragraphs"))
    if any_heading:
        results.append(("FAIL", f"a body paragraph rendered in heading style {any_heading!r}"))
    else:
        results.append(("PASS", "no body paragraph uses a heading style"))
    return results


def main(argv):
    args = argv[1:]
    doc_type = "resume"
    if "--type" in args:
        i = args.index("--type")
        doc_type = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1:
        fail("usage: verify_template.py TEMPLATE.docx [--type resume|cover-letter]")
    template_path = args[0]

    try:
        from docx import Document
    except ImportError:
        fail("python-docx is not installed. Run: pip3 install python-docx docxtpl")

    data = _load_sample(doc_type)
    with tempfile.TemporaryDirectory() as td:
        out_path = os.path.join(td, "verify_output.docx")
        try:
            _render(template_path, data, out_path)
        except SystemExit:
            raise
        except Exception as e:
            fail(f"template failed to render: {e}")
        doc = Document(out_path)
        if doc_type == "cover-letter":
            results = verify_cover_letter(doc, data)
        else:
            results = verify_resume(doc, data)

    print(f"\nVerification for {os.path.basename(template_path)} ({doc_type}):")
    for status, msg in results:
        print(f"  [{status}] {msg}")

    if any(s == "FAIL" for s, _ in results):
        print("\nResult: FAIL — fix the mapping and re-run before saving this template.")
        sys.exit(1)
    print("\nResult: PASS")


if __name__ == "__main__":
    main(sys.argv)
