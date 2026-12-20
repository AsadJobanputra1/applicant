#!/usr/bin/env python3
"""Score every resume version for a job, pick the winner and log the run.

For each JOB/candidates/<name>/resume.data.json it runs the fact check and the
keyword score, reads the scorer's coverage.json and JobEasyApply's ats.json when
present, and writes JOB/comparison.json and JOB/comparison.md. The winner is the
version with the highest keyword coverage among versions with no unverified
facts; the base resume is scored for reference and never wins. The winner is
copied to JOB/resume.data.json and JOB/resume.md, and one line is appended to
DATA_DIR/tailoring-log.jsonl.

Usage:
  compare_candidates.py JOB_DIR --data-dir DATA_DIR [--seconds N] [--question-rounds N]
"""
import argparse
import datetime
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fact_check  # noqa: E402
import keyword_score  # noqa: E402


def load(path):
    return json.load(open(path)) if os.path.exists(path) else None


def to_markdown(d):
    lines = [f"# {d.get('name', '')}", d.get("contact", ""), "", "## Summary", d.get("summary", ""), "", "## Experience"]
    for j in d.get("jobs", []):
        lines += ["", f"### {j['title']}, {j['company']} ({j.get('dates', '')})"] + [f"- {b}" for b in j.get("bullets", [])]
    for x in d.get("extras", []):
        lines += ["", f"## {x['heading']}"] + [f"- {i}" for i in x.get("items", [])]
    lines += ["", "## Skills"] + [f"- **{s['category']}:** {s['items']}" for s in d.get("skills", [])]
    lines += ["", "## Education and Certifications"]
    for e in d.get("education", []):
        lines.append("- " + ", ".join(str(v) for v in (e.get("degree"), e.get("school"), e.get("year")) if v))
    return "\n".join(lines) + "\n"


def evaluate(job_dir, data_dir):
    posting = load(os.path.join(job_dir, "posting.json"))
    if not posting:
        raise SystemExit(f"Missing {job_dir}/posting.json")
    cand_root = os.path.join(job_dir, "candidates")
    rows = []
    for name in sorted(os.listdir(cand_root)):
        path = os.path.join(cand_root, name, "resume.data.json")
        if not os.path.exists(path):
            continue
        fc = fact_check.check(path, data_dir)
        ks = keyword_score.score(posting, keyword_score.resume_text(path))
        cov = load(os.path.join(cand_root, name, "coverage.json")) or {}
        ats = load(os.path.join(cand_root, name, "ats.json")) or {}
        rows.append({
            "name": name, "path": path, "keyword_score": ks["score"], "missing_keywords": [m["term"] for m in ks["missing"]],
            "must_have_pct": cov.get("must_have_pct"), "jobeasy_ats": ats.get("score"),
            "unverified": [f"{r['kind']}: {r['fact']}" for r in fc["results"] if r["status"] != "ok"],
        })
    contenders = [r for r in rows if r["name"] != "base"]
    clean = [r for r in contenders if not r["unverified"]]
    pool = clean or contenders
    winner = max(pool, key=lambda r: (r["keyword_score"], r["must_have_pct"] or 0)) if pool else None
    return posting, rows, winner, bool(clean)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job_dir")
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--seconds", type=float)
    ap.add_argument("--question-rounds", type=int)
    a = ap.parse_args()

    posting, rows, winner, winner_clean = evaluate(a.job_dir, a.data_dir)
    result = {"job": os.path.basename(a.job_dir.rstrip("/")), "title": posting.get("title"), "company": posting.get("company"),
              "date": datetime.date.today().isoformat(), "versions": rows,
              "winner": winner["name"] if winner else None, "winner_clean": winner_clean,
              "seconds": a.seconds, "question_rounds": a.question_rounds}
    json.dump(result, open(os.path.join(a.job_dir, "comparison.json"), "w"), indent=1)

    def fmt(v, suffix=""):
        return "-" if v is None else f"{v}{suffix}"
    md = [f"# Resume versions: {posting.get('title')} at {posting.get('company')}", "",
          "| Version | Keyword coverage | Must-haves | JobEasyApply ATS | Facts to review |", "|---|---|---|---|---|"]
    for r in rows:
        mark = " (winner)" if winner and r["name"] == winner["name"] else ""
        md.append(f"| {r['name']}{mark} | {fmt(r['keyword_score'], '%')} | {fmt(r['must_have_pct'], '%')} | "
                  f"{fmt(r['jobeasy_ats'])} | {len(r['unverified'])} |")
    for r in rows:
        if r["unverified"] or r["missing_keywords"]:
            md += ["", f"## {r['name']}"]
            if r["unverified"]:
                md.append("Facts not found in sources: " + "; ".join(r["unverified"]))
            if r["missing_keywords"]:
                md.append("Missing keywords: " + ", ".join(r["missing_keywords"]))
    if winner and not winner_clean:
        md += ["", "No version passed the fact check. The winner needs its flagged facts confirmed or removed."]
    open(os.path.join(a.job_dir, "comparison.md"), "w").write("\n".join(md) + "\n")

    if winner:
        shutil.copy(winner["path"], os.path.join(a.job_dir, "resume.data.json"))
        open(os.path.join(a.job_dir, "resume.md"), "w").write(to_markdown(json.load(open(winner["path"]))))

    log = {k: result[k] for k in ("job", "title", "company", "date", "winner", "winner_clean", "seconds", "question_rounds")}
    log["versions"] = {r["name"]: {"keyword": r["keyword_score"], "must_have": r["must_have_pct"], "ats": r["jobeasy_ats"],
                                   "unverified": len(r["unverified"])} for r in rows}
    with open(os.path.join(a.data_dir, "tailoring-log.jsonl"), "a") as f:
        f.write(json.dumps(log) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
