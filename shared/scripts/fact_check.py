#!/usr/bin/env python3
"""Check a tailored resume against the candidate's source files.

Every number, money amount, percentage, year, employer and job title in the
tailored resume must appear in a source. Sources are searched in the trust
order from shared/references/saving-answers.md, and the first source that
contains a fact is reported. A job title that a higher-ranked source contradicts
for the same employer is reported as a conflict.

Usage:
  fact_check.py TAILORED (resume.md | resume.data.json) --data-dir DATA_DIR [--extra FILE ...] [--json]

Exit code: 0 when every fact is found, 1 when something is unverified or
conflicting, 2 on bad input.
"""
import argparse
import json
import os
import re
import sys

MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?\s?(?:[kKmMbB]\b|million\b|billion\b|thousand\b)?\+?")
PERCENT = re.compile(r"\d+(?:\.\d+)?\s?%")
YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
NUMBER = re.compile(r"(?<![\w$.])\d+(?:\.\d+)?\+?(?![\w%])")
JOB_HEADER = re.compile(r"^###\s+(?P<title>.+?),\s+(?P<company>.+?)\s+\((?P<dates>[^)]*)\)\s*$")


def norm_money(text):
    t = text.lower().replace(",", "").replace("$", "").replace("+", "").strip()
    m = re.match(r"(\d+(?:\.\d+)?)\s*([a-z]*)", t)
    if not m:
        return None
    value = float(m.group(1))
    scale = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6, "b": 1e9, "billion": 1e9}.get(m.group(2), 1)
    return value * scale


def money_values(text):
    return {norm_money(x) for x in MONEY.findall(text)} - {None}


def numbers(text):
    stripped = MONEY.sub(" ", PERCENT.sub(" ", text))
    return {float(x.rstrip("+")) for x in NUMBER.findall(stripped)}


def percents(text):
    return {float(x.replace("%", "").strip()) for x in PERCENT.findall(text)}


STOP = {"and", "the", "for", "with", "tools", "tool", "management", "best", "practices", "skills", "set", "up"}


def stem(word):
    return word[:4]


def skill_stems(skill):
    """Key word stems of a skill phrase; every one must appear in a single source."""
    return {stem(w) for w in squash(re.sub(r"\(.*?\)", "", skill)).split() if len(w) > 2 and w not in STOP}


def split_items(text):
    """Split a skills line on commas outside parentheses."""
    items, depth, cur = [], 0, ""
    for ch in text:
        depth += ch == "("
        depth -= ch == ")"
        if ch == "," and depth <= 0:
            items.append(cur)
            cur = ""
        else:
            cur += ch
    return [i.strip() for i in items + [cur] if i.strip()]


def squash(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def read_text(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".md", ".txt", ".csv"):
        return open(path, encoding="utf-8", errors="replace").read()
    if ext == ".json":
        return json.dumps(json.load(open(path)), ensure_ascii=False)
    if ext == ".docx":
        try:
            import docx
        except ImportError:
            return None
        d = docx.Document(path)
        parts = [p.text for p in d.paragraphs]
        for table in d.tables:
            for row in table.rows:
                parts.extend(c.text for c in row.cells)
        return "\n".join(parts)
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            return None
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    return None


def load_sources(data_dir, extra):
    """Return [(label, text)] in trust order, plus files that could not be read."""
    ordered, unread = [], []
    for name in ("profile.md", "application-data.md"):
        p = os.path.join(data_dir, name)
        if os.path.exists(p):
            ordered.append((name, read_text(p)))
    resume_dir = os.path.join(data_dir, "resume")
    if os.path.isdir(resume_dir):
        files = [os.path.join(resume_dir, f) for f in os.listdir(resume_dir) if not f.startswith(".")]
        for p in sorted(files, key=os.path.getmtime, reverse=True):
            text = read_text(p)
            (ordered.append(("resume/" + os.path.basename(p), text)) if text is not None else unread.append(p))
    for p in extra:
        text = read_text(p)
        (ordered.append((os.path.basename(p), text)) if text is not None else unread.append(p))
    return ordered, unread


def tailored_parts(path):
    """Return (body_text, jobs[{title, company, dates}], skills[str])."""
    if path.endswith(".json"):
        d = json.load(open(path))
        jobs = [{"title": j.get("title", ""), "company": j.get("company", ""), "dates": j.get("dates", "")} for j in d.get("jobs", [])]
        lines = [d.get("summary", "")]
        for j in d.get("jobs", []):
            lines += j.get("bullets", [])
        skills = [x for s in d.get("skills", []) for x in split_items(s.get("items", ""))]
        for e in d.get("education", []):
            lines.append(" ".join(str(v) for v in e.values()))
        for x in d.get("extras", []):
            lines += x.get("items", [])
        return "\n".join(lines), jobs, skills
    text = open(path, encoding="utf-8").read()
    jobs, body, skills, section = [], [], [], ""
    for i, line in enumerate(text.splitlines()):
        stripped = line.strip()
        if stripped.startswith("## "):
            section = stripped[3:].lower()
        m = JOB_HEADER.match(stripped)
        if m:
            jobs.append(m.groupdict())
        elif section.startswith("skill") and stripped.startswith("-"):
            items = stripped.split(":", 1)[-1].replace("*", "")
            skills += split_items(items)
        elif i > 1:
            body.append(line)
    return "\n".join(body), jobs, skills


def first_source(sources, test):
    for label, text in sources:
        if text and test(text):
            return label
    return None


def check(tailored_path, data_dir, extra=()):
    sources, unread = load_sources(data_dir, list(extra))
    if not sources:
        raise SystemExit(f"No readable sources in {data_dir}")
    body, jobs, skills = tailored_parts(tailored_path)
    results = []

    def add(kind, fact, found, detail=""):
        results.append({"kind": kind, "fact": fact, "source": found, "status": "ok" if found else "unverified", "detail": detail})

    for raw in sorted(set(MONEY.findall(body))):
        v = norm_money(raw)
        add("money", raw.strip(), first_source(sources, lambda t, v=v: v in money_values(t)))
    for v in sorted(percents(body)):
        add("percent", f"{v:g}%", first_source(sources, lambda t, v=v: v in percents(t)))
    years = set(YEAR.findall(body)) | {y for j in jobs for y in YEAR.findall(j["dates"])}
    for y in sorted(years):
        add("year", y, first_source(sources, lambda t, y=y: y in t))
    for v in sorted(numbers(YEAR.sub(" ", body))):
        if v < 2:
            continue
        add("number", f"{v:g}", first_source(sources, lambda t, v=v: v in numbers(t) or v in percents(t)))

    for skill in skills:
        stems = skill_stems(skill)
        if stems:
            add("skill", skill, first_source(sources, lambda t, st=stems: st <= set(map(stem, squash(t).split()))))

    for job in jobs:
        company = job["company"]
        title = re.sub(r"\s*\(.*?\)", "", job["title"]).strip() or job["title"]
        qualifier = re.findall(r"\((.*?)\)", job["title"])
        for q in qualifier:
            add("title note", f"({q}) at {company}", first_source(sources, lambda t, q=q: squash(q) in squash(t)))
        c_key = squash(re.sub(r"\b(inc|ltd|llc|corp|corporation|limited)\b\.?", "", company, flags=re.I))
        add("employer", company, first_source(sources, lambda t: c_key and c_key in squash(t)))
        title_src = first_source(sources, lambda t: squash(title) in squash(t))
        top = next((label for label, t in sources if t and c_key and c_key in squash(t)), None)
        if title_src and top and top != title_src and sources_rank(sources, top) < sources_rank(sources, title_src):
            top_text = dict(sources)[top]
            if squash(title) not in squash(top_text):
                results.append({"kind": "title", "fact": f"{title} at {company}", "source": title_src, "status": "conflict",
                                "detail": f"{top} mentions {company} but not this title"})
                continue
        add("title", f"{title} at {company}", title_src)

    return {"tailored": tailored_path, "sources": [s for s, _ in sources], "unread": unread, "results": results,
            "unverified": sum(r["status"] != "ok" for r in results)}


def sources_rank(sources, label):
    return [s for s, _ in sources].index(label)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tailored")
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--extra", nargs="*", default=[])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.tailored):
        print(f"Not found: {a.tailored}", file=sys.stderr)
        sys.exit(2)
    report = check(a.tailored, a.data_dir, a.extra)
    if a.json:
        print(json.dumps(report, indent=1))
    else:
        print(f"Sources (trust order): {', '.join(report['sources'])}")
        for p in report["unread"]:
            print(f"Could not read (install python-docx / pypdf?): {p}")
        bad = [r for r in report["results"] if r["status"] != "ok"]
        print(f"{len(report['results']) - len(bad)} facts verified, {len(bad)} need review")
        for r in bad:
            print(f"  [{r['status']}] {r['kind']}: {r['fact']}" + (f" ({r['detail']})" if r["detail"] else ""))
    sys.exit(1 if report["unverified"] else 0)


if __name__ == "__main__":
    main()
