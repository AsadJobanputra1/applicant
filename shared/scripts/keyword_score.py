#!/usr/bin/env python3
"""Keyword coverage of a resume against a posting.

Reads the keyword lists in posting.json and reports the share found in the
resume text, by category. Matching is case-insensitive on word boundaries and
tolerates simple plural and punctuation differences, so "SOWs" matches "SOW"
and "Scrum-Master" matches "Scrum Master". The same formula runs for every
version of a resume, so scores compare across versions and runs.

Usage:
  keyword_score.py POSTING.json RESUME (resume.md | resume.data.json | .docx | .txt) [--json]
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fact_check import read_text  # noqa: E402

WEIGHTS = {"skills": 1.0, "tools": 1.0, "methods": 1.0, "domain": 1.0, "certifications": 1.0, "titles": 1.0}


def canon(text):
    t = text.lower().replace("&", " and ")
    t = re.sub(r"[^a-z0-9+#.]+", " ", t)
    words = [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in t.split()]
    return " " + " ".join(words) + " "


def resume_text(path):
    if path.endswith(".json"):
        d = json.load(open(path))
        parts = [d.get("summary", "")]
        for j in d.get("jobs", []):
            parts += [j.get("title", "")] + j.get("bullets", [])
        parts += [f"{s.get('category', '')} {s.get('items', '')}" for s in d.get("skills", [])]
        parts += [" ".join(str(v) for v in e.values()) for e in d.get("education", [])]
        for x in d.get("extras", []):
            parts += x.get("items", [])
        return "\n".join(parts)
    text = read_text(path)
    if text is None:
        raise SystemExit(f"Cannot read {path}")
    return text


def score(posting, text):
    body = canon(text)
    by_cat, matched, missing = {}, [], []
    seen = set()
    for cat, terms in posting.get("keywords", {}).items():
        hits = []
        for term in terms:
            key = canon(term)
            if not key.strip() or key in seen:
                continue
            seen.add(key)
            found = key in body
            hits.append(found)
            (matched if found else missing).append({"term": term, "category": cat})
        if hits:
            by_cat[cat] = {"found": sum(hits), "total": len(hits)}
    total = sum(WEIGHTS.get(c, 1.0) * v["total"] for c, v in by_cat.items())
    found = sum(WEIGHTS.get(c, 1.0) * v["found"] for c, v in by_cat.items())
    return {"score": round(100 * found / total, 1) if total else 0.0, "by_category": by_cat,
            "matched": matched, "missing": missing}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("posting")
    ap.add_argument("resume")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    result = score(json.load(open(a.posting)), resume_text(a.resume))
    if a.json:
        print(json.dumps(result, indent=1))
        return
    print(f"Keyword coverage: {result['score']}%")
    for cat, v in result["by_category"].items():
        print(f"  {cat}: {v['found']}/{v['total']}")
    if result["missing"]:
        print("Missing: " + ", ".join(m["term"] for m in result["missing"]))


if __name__ == "__main__":
    main()
