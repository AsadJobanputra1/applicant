#!/usr/bin/env python3
"""Convert an existing styled .docx into a docxtpl Jinja template.

Given a source resume.docx, produce a template.docx where the content has been
replaced with Jinja2 tags ({{ name }}, {%p for job in jobs %}, etc.). All
paragraph/run formatting (fonts, sizes, colors, bold/italic, spacing) is
preserved, because we edit existing runs in place rather than building anew.

The mapping from "this paragraph is the name" to a Jinja tag depends on the
source layout, which is hard to guess reliably with regex. So classification is
done by the *caller* (the setup skill, driven by Claude), and this script only
applies an explicit, deterministic map. Two modes:

  (1) --inspect SOURCE.docx
      Print a JSON array [{index, text, style}, ...] for every body paragraph,
      so the caller can classify each paragraph into a field/section.

  (2) --map SOURCE.docx OUTPUT.docx MAP.json
      Apply an explicit MAP.json: replace paragraph/run text with Jinja tags,
      insert paragraph-loop markers ({%p for .. %} / {%p endfor %}), and delete
      leftover sample paragraphs (extra jobs/bullets). Formatting is preserved
      because we edit existing runs and reuse existing paragraph styles.

  (3) --strip-only SOURCE.docx OUTPUT.docx
      Delete all body content after the first paragraph (kept as the name
      placeholder). Useful when a human will hand-build the template in Word.

MAP.json schema:
  {
    "replacements": [
      {"paragraph": 0, "text": "{{ name }}"},
      {"paragraph": 1, "text": "{{ contact }}"},
      {"paragraph": 3, "text": "{{ summary }}"},
      {"paragraph": 6, "runs": [
        {"index": 0, "text": "{{ job.title }} — {{ job.company }}"},
        {"index": 1, "text": "  ({{ job.location }} | {{ job.dates }})"}
      ]},
      {"paragraph": 8, "text": "{{ b }}"}
    ],
    "loops": [
      {"for": "{%p for job in jobs %}", "endfor": "{%p endfor %}", "before": 6, "after": 8},
      {"for": "{%p for b in job.bullets %}", "endfor": "{%p endfor %}", "before": 8, "after": 8}
    ],
    "delete": [7, 9, 10, 11],
    "section_headings": [5]
  }

All "paragraph"/"before"/"after"/"delete"/"section_headings" indices refer to
the ORIGINAL paragraph order from --inspect. Indices are resolved to paragraph
elements before any mutation, so they stay stable while we edit.

Usage:
  python3 make_template.py --inspect SOURCE.docx
  python3 make_template.py --map SOURCE.docx OUTPUT.docx MAP.json
  python3 make_template.py --strip-only SOURCE.docx OUTPUT.docx
"""

import copy
import json
import sys


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def _load_document():
    try:
        from docx import Document
    except ImportError:
        fail("python-docx is not installed. Run: pip3 install python-docx")
    return Document


def replace_paragraph_text(paragraph, new_text):
    """Replace a paragraph's text while preserving the first run's formatting.

    The paragraph's style is untouched; run-level formatting of the first run
    (bold/italic/font) carries over to the new text.
    """
    if not paragraph.runs:
        paragraph.add_run(new_text)
        return
    first = paragraph.runs[0]
    first.text = new_text
    for r in paragraph.runs[1:]:
        r.text = ""


def replace_runs(paragraph, run_specs):
    """Set the text of specific runs by index, preserving each run's formatting.

    run_specs: list of {"index": int, "text": str}. Runs named in the specs get
    their text set (keeping their own bold/italic/font). Any run NOT named is
    cleared, so leftover sample text does not leak into the template.
    """
    runs = paragraph.runs
    named = {}
    for spec in run_specs:
        idx = spec["index"]
        if idx < 0 or idx >= len(runs):
            fail(
                f"run index {idx} out of range for paragraph with {len(runs)} runs "
                f"(text: {paragraph.text!r})"
            )
        named[idx] = spec["text"]
    for i, r in enumerate(runs):
        r.text = named.get(i, "")


def _new_marker_paragraph(reference_p, marker_text):
    """Create a standalone paragraph element holding a docxtpl loop marker.

    docxtpl strips the marker paragraph itself, so its style is irrelevant; we
    copy the reference paragraph's <w:pPr> only to keep the XML well-formed, then
    drop in a single run with the marker text.
    """
    from docx.oxml.ns import qn

    new_p = copy.deepcopy(reference_p)
    # Keep only the optional paragraph-properties (<w:pPr>), drop existing runs,
    # then add a single clean run holding the marker text.
    for child in list(new_p):
        if child.tag != qn("w:pPr"):
            new_p.remove(child)
    r = new_p.makeelement(qn("w:r"), {})
    t = new_p.makeelement(qn("w:t"), {})
    t.text = marker_text
    # preserve leading/trailing spaces in the marker
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    new_p.append(r)
    return new_p


def inspect(Document, source_path):
    doc = Document(source_path)
    out = []
    for i, p in enumerate(doc.paragraphs):
        style = p.style.name if p.style is not None else None
        out.append({"index": i, "text": p.text, "style": style})
    if doc.tables:
        print(
            "WARNING: this document contains tables. The template tooling only "
            "handles single-column paragraph layouts; table content will not be "
            "mapped. Consider a single-column resume.",
            file=sys.stderr,
        )
    print(json.dumps(out, indent=2, ensure_ascii=False))


def apply_map(Document, source_path, output_path, map_path):
    with open(map_path) as f:
        spec = json.load(f)

    doc = Document(source_path)
    paragraphs = list(doc.paragraphs)

    def para(idx):
        if idx < 0 or idx >= len(paragraphs):
            fail(f"paragraph index {idx} out of range (document has {len(paragraphs)})")
        return paragraphs[idx]

    section_headings = set(spec.get("section_headings", []))
    warnings = []

    # (a) Text / run replacements.
    for rep in spec.get("replacements", []):
        idx = rep["paragraph"]
        p = para(idx)
        if "runs" in rep:
            replace_runs(p, rep["runs"])
            tag_preview = " ".join(s["text"] for s in rep["runs"])
        else:
            replace_paragraph_text(p, rep["text"])
            tag_preview = rep["text"]
        # Optional style override: corrects a mis-styled source paragraph (e.g. a
        # summary the source authored as "Heading 2") without disturbing others.
        if rep.get("style"):
            p.style = rep["style"]
        style_name = p.style.name if p.style is not None else ""
        # Guardrail: a content field landing on a Heading-styled paragraph is the
        # summary-as-heading bug class. Section headings are allowed to be headings.
        if (
            idx not in section_headings
            and style_name
            and style_name.startswith("Heading")
        ):
            warnings.append(
                f"paragraph {idx} maps content {tag_preview!r} but its style is "
                f"{style_name!r} — it will render in a heading font. If this is body "
                f"content (e.g. summary, a bullet), change its style to Normal/body."
            )

    # (b) Insert loop markers. Resolve target elements first to avoid drift.
    for loop in spec.get("loops", []):
        before_p = para(loop["before"])._p
        after_p = para(loop["after"])._p
        start = _new_marker_paragraph(before_p, loop["for"])
        end = _new_marker_paragraph(after_p, loop["endfor"])
        before_p.addprevious(start)
        after_p.addnext(end)

    # (c) Delete leftover sample paragraphs (extra jobs/bullets).
    for idx in spec.get("delete", []):
        p = para(idx)._p
        parent = p.getparent()
        if parent is not None:
            parent.remove(p)

    doc.save(output_path)
    print(f"Saved template: {output_path}")
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    if warnings:
        print(
            f"\n{len(warnings)} style warning(s) above. Run verify_template.py to "
            f"confirm the rendered output before saving this template.",
            file=sys.stderr,
        )


def strip_only(Document, source_path, output_path):
    doc = Document(source_path)
    paragraphs = doc.paragraphs
    for p in paragraphs[1:]:
        p._element.getparent().remove(p._element)
    if paragraphs:
        replace_paragraph_text(paragraphs[0], "{{ name }}")
    doc.save(output_path)
    print(f"Saved template: {output_path}")
    print("NEXT STEP: hand-build the body in Word using the tags in "
          "shared/references/docx-output.md.")


def main(argv):
    Document = _load_document()
    args = argv[1:]
    if not args:
        fail("usage: make_template.py --inspect SOURCE.docx | "
             "--map SOURCE.docx OUTPUT.docx MAP.json | "
             "--strip-only SOURCE.docx OUTPUT.docx")

    mode = args[0]
    rest = args[1:]

    if mode == "--inspect":
        if len(rest) != 1:
            fail("usage: make_template.py --inspect SOURCE.docx")
        inspect(Document, rest[0])
    elif mode == "--map":
        if len(rest) != 3:
            fail("usage: make_template.py --map SOURCE.docx OUTPUT.docx MAP.json")
        apply_map(Document, rest[0], rest[1], rest[2])
    elif mode == "--strip-only":
        if len(rest) != 2:
            fail("usage: make_template.py --strip-only SOURCE.docx OUTPUT.docx")
        strip_only(Document, rest[0], rest[1])
    else:
        fail(f"unknown mode {mode!r}. Use --inspect, --map, or --strip-only.")


if __name__ == "__main__":
    main(sys.argv)
