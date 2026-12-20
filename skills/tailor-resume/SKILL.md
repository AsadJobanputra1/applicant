---
name: tailor-resume
description: Tailor the candidate's resume for one job posting. Runs focused agents (posting reader, native tailor, JobEasyApply in parallel, scorer), fact-checks every version, picks the highest keyword score and renders a .docx.
argument-hint: "job URL or pasted posting"
---

# Tailor Resume

Coordinates the stages in `shared/references/tailoring-pipeline.md`; read it for file formats. Facts and saving follow `shared/references/saving-answers.md`. Resolve `DATA_DIR` per `shared/references/env.md` and tell the user which applicant's data is in use.

`SCRIPTS` is this plugin's `shared/scripts`. Run Python with the applicant's environment if `DATA_DIR/.venv` exists, otherwise `python3` (needs `python-docx` and `pypdf`).

Record the start time; you will log the total seconds and question rounds at the end.

Write a step trace to `JOB/trace.jsonl` with `SCRIPTS/trace.py --run tailor` around every agent call, script and question round, per `shared/references/run-trace.md`. It feeds the Runs tab of `/applicant:dashboard`.

## 1. Prepare
- `DATA_DIR/profile.md` and `DATA_DIR/resume/base.data.json` must exist. If either is missing, run the `profile-builder` agent first (as in `/applicant:setup`).
- Create `JOB = DATA_DIR/jobs/<company-slug>-<YYYY-MM-DD>/`. If it already has `resume.data.json`, ask whether to reuse it or re-tailor.

## 2. Read the posting
Run the `posting-reader` agent with the URL or pasted text and `JOB`. On `needs_paste`, ask the user to paste the description.

Copy `DATA_DIR/resume/base.data.json` to `JOB/candidates/base/resume.data.json`.

## 3. Tailor, two ways at once
Start both agents in the same message, in the background:
- `tailor` (native) with `JOB` and `DATA_DIR`.
- `jobeasy-runner` with `JOB`. If it returns `unavailable`, continue with native only and say why in the summary.

## 4. Score and check
When both finish:
1. Run the `scorer` agent on `JOB`.
2. If the JobEasyApply server is available and `candidates/native/ats.json` is missing, ask `jobeasy-runner` to `score native`.
3. Run `SCRIPTS/compare_candidates.py JOB --data-dir DATA_DIR`. It fact-checks every version, writes `JOB/comparison.md`, copies the winner to `JOB/resume.data.json` and `JOB/resume.md`, and logs the run.

## 5. Questions
Ask in one message, grouped (several rounds are fine when the answers lead to more):
- **Unverified facts** in the winner, from `comparison.md`: confirm each, give the right value, or remove it.
- **Gaps** from `candidates/native/notes.md`: must-haves with no evidence, one question each.

Save every answer per `saving-answers.md` (confirmed claims go to `profile.md` → Confirmed Claims). If answers change the resume, run `tailor` again in revise mode with the answers, then repeat step 4. Skip this step when there is nothing to ask.

## 6. Render
Render the winner:
```bash
SCRIPTS/render_docx.py [--no-template | DATA_DIR/templates/resume-template.docx] JOB/resume.data.json "JOB/<First Last> - <Role> - <Company>.docx"
```
Use the template when it exists. If the script reports a template fallback, tell the user.

Re-run `compare_candidates.py` with `--seconds <elapsed> --question-rounds <n>` if you have not logged timing yet. It overwrites `comparison.*` and appends the log line.

## 7. Report
```
Tailored resume for <Role> at <Company>
| Version | Keyword | Must-haves | JobEasyApply ATS | Facts to review |   (from comparison.md)
Winner: <name>. Resume: <docx path>
Biggest remaining gaps: <missing keywords or must-haves she may want to address>
Saved to profile: <list, or "nothing new">
```
All versions stay in `JOB/candidates/` so runs can be compared later (`DATA_DIR/tailoring-log.jsonl`).

Offer `/applicant:cover-letter` or `/applicant:apply` next, and `/applicant:dashboard` to see the run.

## Permissions
The agents need Read/Write/Edit on the data directory, WebFetch, the BrowserOS neo tools (`mcp__browseros-neo__*`) and the JobEasyApply MCP server that ships in this plugin's `.mcp.json`. JobEasyApply receives the base resume text and the posting.

## Deep review (on request)
If the user asks for a recruiter-style critique, run a subagent with `skills/tailor-resume/scripts/recruiter-review.md` on the winning version. It is not part of the default run.
