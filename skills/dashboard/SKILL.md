---
name: dashboard
description: Show the applicant's data as one local web page - applications and their status, saved answers, profile, tailoring runs with a step-by-step debugger, and patterns across runs. Use when the user wants to see, review or debug what the plugin has stored or done.
argument-hint: "empty to build and open, a tab name (applications, answers, profile, runs, patterns), or 'mark <job> <status>'"
---

# Dashboard

Builds `DATA_DIR/dashboard.html` from the applicant's files and opens it. The page is a snapshot: rebuild it after a run to see new data. Nothing leaves the computer.

Resolve `DATA_DIR` per `shared/references/env.md` and say whose data is shown. `SCRIPTS` is this plugin's `shared/scripts`; it needs only the Python standard library.

## Build and open
```bash
python3 SCRIPTS/build_dashboard.py DATA_DIR --open
```
It prints `{"out", "applicant", "jobs", "runs", "traced_jobs"}`. If the user named a tab, open `file://<out>#<tab>` instead of using `--open`.

Tabs:
- **Applications**: every job folder with its status from `applied.md`, answers given, screenshots, posting, resume sent and coverage review.
- **Answers**: `application-data.md` as filterable tables, with notes and sources.
- **Profile**: `profile.md`, `preferences.md`, open questions in `profile-questions.md`, base resume files.
- **Runs**: `tailoring-log.jsonl`; for each job, the versions compared (keyword %, must-haves, JobEasyApply ATS, unverified facts), each version's coverage and notes, and the step timeline from `JOB/trace.jsonl` (see `shared/references/run-trace.md`).
- **Patterns**: which version wins, average keyword gain, and keywords still missing across jobs (good profile questions).

Jobs from before tracing show no timeline; that is expected.

## Update a status (`mark <job> <status>`)
When the user reports news (interview, offer, rejection), find the job folder (match company or slug, confirm if unsure) and change the `- **Status**:` line in `JOB/applied.md`. Start it with `Submitted`, `Interview`, `Offer`, `Rejected` or `Withdrawn`, add the detail and date in brackets, and add a line to `DATA_DIR/job-history.md`. Then rebuild.

## Report
One line: the page path, and counts of jobs, runs and traced jobs. Point out anything that needs attention: a step that never finished, an unverified fact in a winning resume, or open profile questions.

The page holds the applicant's personal data. Keep it inside `DATA_DIR` (it links to job files by relative path), and do not publish or upload it.
