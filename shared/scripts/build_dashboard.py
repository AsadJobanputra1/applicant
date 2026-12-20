#!/usr/bin/env python3
"""Build a one-file HTML dashboard of an applicant's data directory.

Reads DATA_DIR (profile, preferences, answers, job folders, run logs) and
writes DATA_DIR/dashboard.html, with five tabs:

  Applications  each job folder: status, ATS, answers given, files, screenshots
  Answers       application-data.md as searchable tables
  Profile       profile.md, preferences.md, profile-questions.md
  Runs          tailoring-log.jsonl, each job's version comparison, coverage
                and fact-check flags, and the step timeline from trace.jsonl
  Patterns      what keeps going missing across runs and how much tailoring gains

Standard library only. Nothing is sent anywhere: the page links to the
job files by relative path, so keep it inside DATA_DIR.

Usage: build_dashboard.py DATA_DIR [--out PATH] [--open]
"""
import argparse
import html
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from urllib.parse import quote

IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp")


# ---------- reading ----------

def read_text(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def read_json(path):
    text = read_text(path)
    if text is None:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def read_jsonl(path):
    text = read_text(path)
    rows = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            rows.append({"_bad_line": line})
    return rows


def bullet_fields(md):
    """'- **Key**: value' and '- Key: value' lines -> ordered dict."""
    out = {}
    for line in (md or "").splitlines():
        m = re.match(r"\s*[-*]\s+(?:\*\*(.+?)\*\*|([^:*][^:]*?))\s*:\s*(.*)$", line)
        if m:
            out[(m.group(1) or m.group(2)).strip()] = m.group(3).strip()
    return out


def sections(md):
    """Split markdown into [(heading, level, body_lines)] on ## and ### headings."""
    result, current = [], ("", 1, [])
    for line in (md or "").splitlines():
        m = re.match(r"(#{2,3})\s+(.*)", line)
        if m:
            result.append(current)
            current = (m.group(2).strip(), len(m.group(1)), [])
        else:
            current[2].append(line)
    result.append(current)
    return [s for s in result if s[0] or any(l.strip() for l in s[2])]


# ---------- markdown to html (the subset the plugin writes) ----------

def inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
               lambda m: f'<a href="{html.escape(m.group(2))}" target="_blank" rel="noopener">{m.group(1)}</a>', t)
    t = re.sub(r'(?<![="\w>])(https?://[^\s<)]+)',
               lambda m: f'<a href="{m.group(1)}" target="_blank" rel="noopener">{m.group(1)}</a>', t)
    return t


def md_to_html(md):
    lines = (md or "").splitlines()
    out, para, i = [], [], 0

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            flush(); i += 1; continue
        m = re.match(r"(#{1,6})\s+(.*)", s)
        if m:
            flush()
            level = min(len(m.group(1)) + 1, 6)
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
            i += 1; continue
        if re.match(r"^(-{3,}|\*{3,})$", s):
            flush(); out.append("<hr>"); i += 1; continue
        if s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            if rows:
                head, body = rows[0], rows[1:]
                out.append("<div class='tablewrap'><table><thead><tr>" +
                           "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>" +
                           "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body) +
                           "</tbody></table></div>")
            continue
        if re.match(r"^([-*+]|\d+[.)])\s+", s):
            flush()
            ordered = bool(re.match(r"^\d", s))
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>")
            while i < len(lines):
                cur = lines[i]
                mm = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)", cur)
                if mm:
                    depth = len(mm.group(1).replace("\t", "  ")) // 2
                    cls = f" class='d{min(depth, 3)}'" if depth else ""
                    out.append(f"<li{cls}>{inline(mm.group(3))}</li>")
                    i += 1
                elif cur.strip() and cur.startswith((" ", "\t")):
                    out[-1] = out[-1][:-5] + " " + inline(cur.strip()) + "</li>"
                    i += 1
                else:
                    break
            out.append(f"</{tag}>")
            continue
        if s.startswith(">"):
            flush(); out.append(f"<blockquote>{inline(s.lstrip('> '))}</blockquote>"); i += 1; continue
        para.append(s); i += 1
    flush()
    return "\n".join(out)


# ---------- html helpers ----------

def esc(v):
    return html.escape("" if v is None else str(v))


def link(path, out_dir, label=None):
    rel = os.path.relpath(path, out_dir)
    return f'<a href="{quote(rel)}" target="_blank">{esc(label or os.path.basename(path))}</a>'


def details(summary, body, open_=False):
    return f"<details{' open' if open_ else ''}><summary>{summary}</summary><div class='inner'>{body}</div></details>"


def chips(items, cls=""):
    return "".join(f"<span class='chip {cls}'>{esc(x)}</span>" for x in items) or "<span class='muted'>none</span>"


def kv_table(pairs):
    return ("<table class='kv'>" +
            "".join(f"<tr><th>{esc(k)}</th><td>{inline(str(v))}</td></tr>" for k, v in pairs) +
            "</table>")


def num(v, suffix=""):
    return "–" if v is None else f"{v}{suffix}"


def status_class(status):
    s = (status or "").lower()
    if "offer" in s:
        return "st-offer"
    if "interview" in s:
        return "st-interview"
    if any(w in s for w in ("reject", "declin", "closed", "withdr")):
        return "st-rejected"
    if "submit" in s or "applied" in s:
        return "st-applied"
    return "st-none"


# ---------- jobs ----------

def load_job(job_dir):
    name = os.path.basename(job_dir)
    posting = read_json(os.path.join(job_dir, "posting.json")) or {}
    comparison = read_json(os.path.join(job_dir, "comparison.json")) or {}
    posting_md = read_text(os.path.join(job_dir, "posting.md"))
    applied_md = read_text(os.path.join(job_dir, "applied.md"))
    fields = bullet_fields(applied_md)
    title = posting.get("title") or comparison.get("title")
    company = posting.get("company") or comparison.get("company")
    files = sorted(os.listdir(job_dir))
    for f in files:
        dm = re.match(r"^.+? - (.+) - (.+)\.docx$", f)
        if dm and not f.lower().startswith("cover"):
            title, company = title or dm.group(1), company or dm.group(2)
            break
    if posting_md and not (title and company):
        first = next((l.lstrip("# ").strip() for l in posting_md.splitlines() if l.startswith("#")), "")
        if first:
            parts = re.split(r"\s+(?:at|@|-|–|—|:)\s+", first, maxsplit=1)
            title = title or re.sub(r"\s*\(.*$", "", parts[0])
            if len(parts) > 1:
                company = company or parts[1]
    m = re.search(r"(\d{4}-\d{2}-\d{2})$", name)
    return {
        "name": name,
        "dir": job_dir,
        "title": title or name,
        "company": company or re.sub(r"-\d{4}-\d{2}-\d{2}$", "", name).replace("-", " ").title(),
        "date": fields.get("Date") or (m.group(1) if m else ""),
        "status": fields.get("Status") or ("Not applied" if not applied_md else "Logged"),
        "fields": fields,
        "applied_md": applied_md,
        "posting": posting,
        "posting_md": posting_md,
        "resume_md": read_text(os.path.join(job_dir, "resume.md")),
        "coverage_md": read_text(os.path.join(job_dir, "coverage.md")),
        "comparison": comparison,
        "trace": read_jsonl(os.path.join(job_dir, "trace.jsonl")),
        "files": files,
    }


def load_jobs(data_dir):
    jobs_dir = os.path.join(data_dir, "jobs")
    if not os.path.isdir(jobs_dir):
        return []
    jobs = [load_job(os.path.join(jobs_dir, d)) for d in os.listdir(jobs_dir)
            if os.path.isdir(os.path.join(jobs_dir, d)) and not d.startswith(".")]
    return sorted(jobs, key=lambda j: (j["date"], j["name"]), reverse=True)


# ---------- tabs ----------

def tab_applications(jobs, out_dir):
    if not jobs:
        return "<p class='muted'>No job folders yet.</p>"
    counts = Counter(status_class(j["status"]) for j in jobs)
    rows = []
    for j in jobs:
        f = j["fields"]
        rows.append(
            f"<tr><td>{esc(j['date'])}</td><td><a href='#job-{esc(j['name'])}'>{esc(j['company'])}</a></td>"
            f"<td>{esc(j['title'])}</td><td><span class='status {status_class(j['status'])}' title='{esc(j['status'])}'>"
            f"{esc(re.sub(r' *[(].*', '', j['status']))}</span></td>"
            f"<td>{esc(re.sub(r' *[(].*', '', f.get('ATS', '')))}</td></tr>")
    summary = (f"<div class='stats'><div><b>{len(jobs)}</b>jobs</div><div><b>{counts['st-applied']}</b>applied</div>"
               f"<div><b>{counts['st-interview']}</b>interviewing</div><div><b>{counts['st-offer']}</b>offers</div>"
               f"<div><b>{counts['st-rejected']}</b>closed</div></div>")
    table = ("<div class='tablewrap'><table class='list'><thead><tr><th>Date</th><th>Company</th><th>Role</th>"
             "<th>Status</th><th>ATS</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")
    cards = []
    for j in jobs:
        d = j["dir"]
        body = []
        if j["fields"]:
            body.append(kv_table(j["fields"].items()))
        elif j["applied_md"]:
            body.append(md_to_html(j["applied_md"]))
        imgs = [f for f in j["files"] if f.lower().endswith(IMAGE_EXT)]
        if imgs:
            body.append("<div class='shots'>" + "".join(
                f"<a href='{quote(os.path.relpath(os.path.join(d, f), out_dir))}' target='_blank'>"
                f"<img loading='lazy' src='{quote(os.path.relpath(os.path.join(d, f), out_dir))}' alt='{esc(f)}'>"
                f"<span>{esc(f)}</span></a>" for f in imgs) + "</div>")
        others = [f for f in j["files"] if f not in imgs]
        body.append("<p class='files'>" + " · ".join(link(os.path.join(d, f), out_dir) for f in others) + "</p>")
        if j["posting_md"]:
            body.append(details("Posting", md_to_html(j["posting_md"])))
        if j["resume_md"]:
            body.append(details("Resume sent (markdown)", md_to_html(j["resume_md"])))
        if j["coverage_md"]:
            body.append(details("Coverage review", md_to_html(j["coverage_md"])))
        cards.append(f"<section class='card' id='job-{esc(j['name'])}'><h3>{esc(j['company'])} · {esc(j['title'])} "
                     f"<span class='status {status_class(j['status'])}'>{esc(re.sub(r' *[(].*', '', j['status']))}</span></h3>"
                     f"<p class='muted'>{esc(j['name'])}</p>{''.join(body)}</section>")
    return summary + table + "".join(cards)


def tab_answers(data_dir):
    md = read_text(os.path.join(data_dir, "application-data.md"))
    if md is None:
        return "<p class='muted'>No application-data.md yet.</p>"
    out = ["<input class='filter' placeholder='Filter answers…' oninput='filterRows(this, \"answers\")'>",
           "<div id='answers'>"]
    for heading, level, body in sections(md):
        pairs, rest = [], []
        for line in body:
            m = re.match(r"\s*[-*]\s+([^:]+?):\s*(.*)$", line)
            if m:
                value = m.group(2).strip()
                note = ""
                nm = re.match(r"^(.*?)\s*\(([^()]*)\)\s*$", value)
                if nm and nm.group(1):
                    value, note = nm.group(1), nm.group(2)
                pairs.append((m.group(1).strip(), value, note))
            elif line.strip() and not line.startswith("#"):
                rest.append(line)
        if not heading and not pairs:
            continue
        tag = "h3" if level == 2 else "h4"
        out.append(f"<{tag}>{esc(heading)}</{tag}>")
        if pairs:
            out.append("<div class='tablewrap'><table class='answers'><thead><tr><th>Question</th><th>Answer</th>"
                       "<th>Note / source</th></tr></thead><tbody>" +
                       "".join(f"<tr><td>{esc(q)}</td><td>{inline(a) if a else '<span class=muted>blank</span>'}</td>"
                               f"<td class='muted'>{inline(n)}</td></tr>" for q, a, n in pairs) +
                       "</tbody></table></div>")
        if rest:
            out.append(md_to_html("\n".join(rest)))
    out.append("</div>")
    return "".join(out)


def tab_profile(data_dir):
    parts = []
    for fname, label, open_ in (("profile.md", "Work history profile", True),
                                ("preferences.md", "Job preferences", True),
                                ("profile-questions.md", "Open profile questions", False)):
        md = read_text(os.path.join(data_dir, fname))
        if md is not None:
            parts.append(details(f"{label} <span class='muted'>({fname})</span>", md_to_html(md), open_))
    resume_dir = os.path.join(data_dir, "resume")
    if os.path.isdir(resume_dir):
        files = sorted(os.listdir(resume_dir))
        parts.append("<h3>Base resume files</h3><p class='files'>" +
                     " · ".join(link(os.path.join(resume_dir, f), data_dir) for f in files) + "</p>")
    return "".join(parts) or "<p class='muted'>No profile yet. Run /applicant:setup.</p>"


def parse_ts(ts):
    try:
        return datetime.fromisoformat(ts)
    except (TypeError, ValueError):
        return None


def fmt_secs(s):
    if s is None:
        return "–"
    s = int(round(s))
    return f"{s // 60}m {s % 60:02d}s" if s >= 60 else f"{s}s"


def render_trace(events):
    if not events:
        return ("<p class='muted'>No step trace for this job. Runs record one when the skills call "
                "<code>trace.py</code>.</p>")
    t0 = parse_ts(events[0].get("ts"))
    open_starts, rows = {}, []
    for idx, e in enumerate(events):
        if "_bad_line" in e:
            rows.append(f"<tr class='ev-error'><td colspan=7>Unreadable line: <code>{esc(e['_bad_line'])}</code></td></tr>")
            continue
        ts = parse_ts(e.get("ts"))
        key = (e.get("run"), e.get("step"))
        dur = ""
        agent, model = e.get("agent"), e.get("model")
        if e.get("status") == "start":
            open_starts[key] = (ts, agent, model)
        elif e.get("status") in ("done", "error") and key in open_starts:
            start_ts, agent0, model0 = open_starts.pop(key)
            agent, model = agent or agent0, model or model0
            if ts and start_ts:
                dur = fmt_secs((ts - start_ts).total_seconds())
        offset = fmt_secs((ts - t0).total_seconds()) if ts and t0 else ""
        io = []
        if e.get("inputs"):
            io.append("in: " + ", ".join(esc(x) for x in e["inputs"]))
        if e.get("outputs"):
            io.append("out: " + ", ".join(esc(x) for x in e["outputs"]))
        extra = ""
        data = e.get("data")
        if isinstance(data, dict) and isinstance(data.get("fields"), list):
            frows = "".join(f"<tr><td>{esc(f.get('label'))}</td><td>{esc(f.get('value'))}</td>"
                            f"<td class='muted'>{esc(f.get('source'))}</td></tr>"
                            for f in data["fields"] if isinstance(f, dict))
            extra = details(f"Page {esc(data.get('page', ''))}: {len(data['fields'])} fields"
                            + (f", {len(data.get('skipped') or [])} skipped" if data.get("skipped") else ""),
                            "<table class='answers'><thead><tr><th>Field</th><th>Value</th><th>Source</th></tr></thead>"
                            f"<tbody>{frows}</tbody></table>"
                            + (f"<p><b>Skipped:</b> {chips(data['skipped'], 'warn')}</p>" if data.get("skipped") else ""))
        elif data is not None:
            extra = details("data", f"<pre>{esc(json.dumps(data, indent=2))}</pre>")
        if not e.get("status") in ("start",) or not any(
                (x.get("run"), x.get("step")) == key and x.get("status") in ("done", "error") for x in events[idx + 1:]):
            rows.append(
                f"<tr class='ev-{esc(e.get('status'))}'><td class='muted'>+{offset}</td><td>{esc(e.get('run'))}</td>"
                f"<td><b>{esc(e.get('step'))}</b></td><td><span class='ev'>{esc(e.get('status'))}</span></td>"
                f"<td>{esc(agent or '')}{(' · ' + esc(model)) if model else ''}</td>"
                f"<td>{dur}</td><td>{esc(e.get('note') or '')}<div class='muted small'>{'<br>'.join(io)}</div>{extra}</td></tr>")
    unclosed = [f"{r} › {s}" for (r, s) in open_starts]
    warn = (f"<p class='warnbox'>Started but never finished: {chips(unclosed, 'warn')}</p>" if unclosed else "")
    return (warn + "<div class='tablewrap'><table class='trace'><thead><tr><th>When</th><th>Run</th><th>Step</th>"
            "<th>Status</th><th>Agent · model</th><th>Took</th><th>Detail</th></tr></thead><tbody>" +
            "".join(rows) + "</tbody></table></div>")


def render_comparison(job, data_dir):
    c = job["comparison"]
    if not c:
        return ""
    winner = c.get("winner")
    rows = []
    for v in c.get("versions", []):
        unv = v.get("unverified") or []
        rows.append(f"<tr class='{'win' if v.get('name') == winner else ''}'><td><b>{esc(v.get('name'))}</b>"
                    f"{' ★' if v.get('name') == winner else ''}</td><td>{num(v.get('keyword_score'), '%')}</td>"
                    f"<td>{num(v.get('must_have_pct'), '%')}</td><td>{num(v.get('jobeasy_ats'))}</td>"
                    f"<td class='{'bad' if unv else ''}'>{len(unv)}</td></tr>")
    out = [f"<p>Winner: <b>{esc(winner)}</b> {'(fact check clean)' if c.get('winner_clean') else '<span class=bad>(has unverified facts)</span>'}"
           f" · took {fmt_secs(c.get('seconds'))} · question rounds: {num(c.get('question_rounds'))}</p>",
           "<div class='tablewrap'><table class='list'><thead><tr><th>Version</th><th>Keyword</th><th>Must-haves</th>"
           "<th>JobEasy ATS</th><th>Unverified</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"]
    for v in c.get("versions", []):
        name = v.get("name")
        cand = os.path.join(job["dir"], "candidates", name or "")
        body = [f"<p><b>Missing keywords:</b> {chips(v.get('missing_keywords') or [])}</p>"]
        if v.get("unverified"):
            body.append(f"<p><b>Not found in her sources:</b> {chips(v['unverified'], 'bad')}</p>")
        cov = read_json(os.path.join(cand, "coverage.json"))
        if isinstance(cov, dict):
            for group in ("must_haves", "nice_to_haves"):
                items = cov.get(group) or []
                if items:
                    body.append(f"<h5>{group.replace('_', '-').title()}</h5><table class='answers'><thead><tr><th>Requirement</th>"
                                "<th>Met</th><th>Evidence</th></tr></thead><tbody>" +
                                "".join(f"<tr><td>{esc(i.get('requirement'))}</td><td class='met-{esc(i.get('met'))}'>"
                                        f"{esc(i.get('met'))}</td><td>{esc(i.get('evidence'))}</td></tr>" for i in items) +
                                "</tbody></table>")
        ats = read_json(os.path.join(cand, "ats.json"))
        if isinstance(ats, dict):
            body.append(f"<p><b>JobEasy ATS {esc(ats.get('score'))}</b>: {esc(ats.get('verdict'))}</p>"
                        f"<p>Its missing list: {chips(ats.get('missing') or [])}</p>")
        notes = read_text(os.path.join(cand, "notes.md"))
        if notes:
            body.append(details("Tailor notes", md_to_html(notes)))
        if os.path.isdir(cand):
            body.append("<p class='files'>" + " · ".join(link(os.path.join(cand, f), data_dir)
                                                         for f in sorted(os.listdir(cand))) + "</p>")
        out.append(details(f"Version <b>{esc(name)}</b>{' ★' if name == winner else ''}", "".join(body)))
    return "".join(out)


def tab_runs(jobs, data_dir):
    log = read_jsonl(os.path.join(data_dir, "tailoring-log.jsonl"))
    out = ["<h3>Tailoring runs</h3>"]
    if log:
        rows = []
        for r in reversed(log):
            if "_bad_line" in r:
                rows.append(f"<tr><td colspan=8 class='bad'>Unreadable line: <code>{esc(r['_bad_line'])}</code></td></tr>")
                continue
            vs = r.get("versions") or {}
            base, win = vs.get("base") or {}, vs.get(r.get("winner")) or {}
            gain = (win.get("keyword") - base.get("keyword")) if isinstance(win.get("keyword"), (int, float)) and \
                isinstance(base.get("keyword"), (int, float)) else None
            rows.append(f"<tr><td>{esc(r.get('date'))}</td><td><a href='#run-{esc(r.get('job'))}'>{esc(r.get('company'))}</a></td>"
                        f"<td>{esc(r.get('title'))}</td><td>{esc(r.get('winner'))}{'' if r.get('winner_clean') else ' <span class=bad>!</span>'}</td>"
                        f"<td>{num(base.get('keyword'), '%')} → {num(win.get('keyword'), '%')}"
                        f"{f' <span class=good>(+{gain:.1f})</span>' if gain is not None else ''}</td>"
                        f"<td>{num(win.get('must_have'), '%')}</td><td>{fmt_secs(r.get('seconds'))}</td>"
                        f"<td>{num(r.get('question_rounds'))}</td></tr>")
        out.append("<div class='tablewrap'><table class='list'><thead><tr><th>Date</th><th>Company</th><th>Role</th><th>Winner</th>"
                   "<th>Keyword base → winner</th><th>Must-haves</th><th>Time</th><th>Q rounds</th></tr></thead><tbody>" +
                   "".join(rows) + "</tbody></table></div>")
    else:
        out.append("<p class='muted'>No tailoring-log.jsonl yet.</p>")
    traced = [j for j in jobs if j["comparison"] or j["trace"]]
    if not traced:
        out.append("<p class='muted'>No job has a comparison or a trace yet.</p>")
    for j in traced:
        body = render_comparison(j, data_dir) + "<h4>Step timeline</h4>" + render_trace(j["trace"])
        out.append(f"<section class='card' id='run-{esc(j['name'])}'><h3>{esc(j['company'])} · {esc(j['title'])}</h3>"
                   f"<p class='muted'>{esc(j['name'])}</p>{body}</section>")
    untraced = [j["company"] for j in jobs if not (j["comparison"] or j["trace"])]
    if untraced:
        out.append(f"<p class='muted'>Jobs from before run logging: {esc(', '.join(untraced))}</p>")
    return "".join(out)


def tab_patterns(jobs, data_dir):
    log = [r for r in read_jsonl(os.path.join(data_dir, "tailoring-log.jsonl")) if "_bad_line" not in r]
    missing, unverified, wins = Counter(), Counter(), Counter()
    for j in jobs:
        c = j["comparison"]
        if not c:
            continue
        wins[c.get("winner")] += 1
        for v in c.get("versions", []):
            if v.get("name") == c.get("winner"):
                missing.update(v.get("missing_keywords") or [])
            unverified.update(f"{v.get('name')}: {u}" for u in v.get("unverified") or [])
    gains = []
    for r in log:
        vs = r.get("versions") or {}
        b, w = (vs.get("base") or {}).get("keyword"), (vs.get(r.get("winner")) or {}).get("keyword")
        if isinstance(b, (int, float)) and isinstance(w, (int, float)):
            gains.append(w - b)
    if not log and not missing:
        return "<p class='muted'>Patterns appear after the first tailoring runs.</p>"
    avg = sum(gains) / len(gains) if gains else None
    secs = [r["seconds"] for r in log if isinstance(r.get("seconds"), (int, float))]
    out = [f"<div class='stats'><div><b>{len(log)}</b>runs</div>"
           f"<div><b>{'–' if avg is None else f'+{avg:.1f}'}</b>avg keyword gain</div>"
           f"<div><b>{fmt_secs(sum(secs) / len(secs)) if secs else '–'}</b>avg run time</div></div>",
           f"<h3>Which version won</h3><p>{chips([f'{k}: {v}' for k, v in wins.most_common()])}</p>",
           "<h3>Still missing from the winning resume</h3>"
           "<p class='muted'>Terms that stay missing across several jobs are worth a profile question.</p>",
           "<div class='tablewrap'><table class='list'><thead><tr><th>Keyword</th><th>Jobs</th></tr></thead><tbody>" +
           "".join(f"<tr><td>{esc(k)}</td><td>{n}</td></tr>" for k, n in missing.most_common(40)) +
           "</tbody></table></div>"]
    if unverified:
        out.append("<h3>Facts the check could not trace</h3>"
                   f"<p>{chips([f'{k} ×{n}' for k, n in unverified.most_common()], 'bad')}</p>")
    return "".join(out)


# ---------- page ----------

CSS = """
:root{--ink:#1d2433;--muted:#6b7385;--line:#e3e6ec;--bg:#f6f7f9;--card:#fff;--accent:#1f3864;--good:#1d7a46;--bad:#b42318;--warn:#a15c00}
*{box-sizing:border-box}body{margin:0;font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{background:var(--accent);color:#fff;padding:18px 28px}header h1{margin:0;font-size:20px}header p{margin:4px 0 0;opacity:.8;font-size:12px}
nav{display:flex;gap:4px;padding:0 24px;background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:2}
nav button{border:0;background:none;padding:12px 14px;font:inherit;color:var(--muted);cursor:pointer;border-bottom:2px solid transparent}
nav button.on{color:var(--accent);border-color:var(--accent);font-weight:600}
main{max-width:1150px;margin:0 auto;padding:20px 24px 60px}.tab{display:none}.tab.on{display:block}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px 18px;margin:16px 0}
.card h3{margin:0 0 2px;font-size:16px}h3{font-size:16px;margin:22px 0 8px}h4{font-size:14px;margin:16px 0 6px}h5{margin:12px 0 4px}
.tablewrap{overflow-x:auto}table{border-collapse:collapse;width:100%;margin:6px 0;background:#fff}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{font-weight:600;background:#fafbfc}table.list td:first-child{white-space:nowrap}
table.answers{table-layout:fixed}table.answers th:nth-child(1){width:34%}table.answers th:nth-child(2){width:33%}table.trace td:nth-child(-n+6){white-space:nowrap}table.kv th{width:160px;background:none;color:var(--muted);font-weight:500}
details{border:1px solid var(--line);border-radius:6px;margin:8px 0;background:#fff}summary{cursor:pointer;padding:8px 12px;font-weight:500}
details .inner{padding:4px 14px 12px}.muted{color:var(--muted)}.small{font-size:12px}.good{color:var(--good)}.bad{color:var(--bad)}
.chip{display:inline-block;padding:1px 8px;margin:2px 3px 2px 0;border-radius:10px;background:#eef1f6;font-size:12px}
.chip.bad{background:#fdecea;color:var(--bad)}.chip.warn{background:#fff4e0;color:var(--warn)}
.status{display:inline-block;font-size:12px;padding:1px 8px;border-radius:10px;font-weight:500;background:#eef1f6}
.st-applied{background:#e7eefb;color:var(--accent)}.st-interview{background:#fff4e0;color:var(--warn)}.st-offer{background:#e5f5ec;color:var(--good)}.st-rejected{background:#f1f1f1;color:var(--muted)}
.stats{display:flex;gap:12px;flex-wrap:wrap;margin:4px 0 14px}.stats div{background:#fff;border:1px solid var(--line);border-radius:8px;padding:10px 16px;color:var(--muted)}
.stats b{display:block;font-size:22px;color:var(--ink)}
.shots{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0}.shots a{display:flex;flex-direction:column;font-size:11px;color:var(--muted);text-decoration:none}
.shots img{width:220px;height:140px;object-fit:cover;object-position:top;border:1px solid var(--line);border-radius:4px}
.files{font-size:12px}a{color:var(--accent)}tr.win td{background:#f1f8f3}.met-yes{color:var(--good)}.met-no{color:var(--bad)}.met-partial,.met-unknown{color:var(--warn)}
.ev{font-size:11px;padding:1px 6px;border-radius:8px;background:#eef1f6}.ev-error .ev{background:#fdecea;color:var(--bad)}.ev-done .ev{background:#e5f5ec;color:var(--good)}
.warnbox{background:#fff4e0;border:1px solid #f3d9a8;padding:8px 12px;border-radius:6px}
.filter{width:100%;padding:8px 12px;border:1px solid var(--line);border-radius:6px;font:inherit;margin:4px 0 8px}
li.d1{margin-left:18px}li.d2{margin-left:36px}li.d3{margin-left:54px}pre{white-space:pre-wrap;font-size:12px}
blockquote{border-left:3px solid var(--line);margin:6px 0;padding:2px 12px;color:var(--muted)}
"""

JS = """
function show(id){document.querySelectorAll('.tab').forEach(t=>t.classList.toggle('on',t.id===id));
document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('on',b.dataset.t===id));history.replaceState(null,'','#'+id)}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>show(b.dataset.t));
document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#job-"],a[href^="#run-"]');if(!a)return;
const el=document.querySelector(a.getAttribute('href'));if(el){e.preventDefault();show(el.closest('.tab').id);el.scrollIntoView({behavior:'smooth'})}});
function filterRows(input,id){const q=input.value.toLowerCase();document.querySelectorAll('#'+id+' tbody tr').forEach(r=>r.style.display=r.textContent.toLowerCase().includes(q)?'':'none')}
const start=(location.hash||'').slice(1);if(document.getElementById(start))show(start);
"""


def build(data_dir, out_path):
    data_dir = os.path.abspath(data_dir)
    out_dir = os.path.dirname(os.path.abspath(out_path))
    answers = bullet_fields(read_text(os.path.join(data_dir, "application-data.md")))
    name = " ".join(x for x in (answers.get("First Name"), answers.get("Last Name")) if x) or "Applicant"
    jobs = load_jobs(data_dir)
    tabs = [("applications", "Applications", tab_applications(jobs, out_dir)),
            ("answers", "Answers", tab_answers(data_dir)),
            ("profile", "Profile", tab_profile(data_dir)),
            ("runs", "Runs", tab_runs(jobs, data_dir)),
            ("patterns", "Patterns", tab_patterns(jobs, data_dir))]
    page = (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width,initial-scale=1'><title>{esc(name)} · Applicant dashboard</title>"
            f"<style>{CSS}</style></head><body><header><h1>{esc(name)}</h1>"
            f"<p>{esc(data_dir)} · built {datetime.now().strftime('%Y-%m-%d %H:%M')}</p></header><nav>" +
            "".join(f"<button data-t='{t}'{' class=on' if i == 0 else ''}>{label}</button>" for i, (t, label, _) in enumerate(tabs)) +
            "</nav><main>" +
            "".join(f"<div class='tab{' on' if i == 0 else ''}' id='{t}'>{body}</div>" for i, (t, _, body) in enumerate(tabs)) +
            f"</main><script>{JS}</script></body></html>")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)
    return {"out": out_path, "applicant": name, "jobs": len(jobs),
            "runs": len(read_jsonl(os.path.join(data_dir, "tailoring-log.jsonl"))),
            "traced_jobs": sum(1 for j in jobs if j["trace"])}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data_dir")
    ap.add_argument("--out", help="default: DATA_DIR/dashboard.html")
    ap.add_argument("--open", action="store_true", help="open the page in the default browser")
    a = ap.parse_args()
    if not os.path.isdir(a.data_dir):
        sys.exit(f"build_dashboard.py: no such data directory: {a.data_dir}")
    out = a.out or os.path.join(a.data_dir, "dashboard.html")
    info = build(a.data_dir, out)
    print(json.dumps(info))
    if a.open:
        opener = "open" if sys.platform == "darwin" else "xdg-open"
        subprocess.run([opener, out], check=False)


if __name__ == "__main__":
    main()
