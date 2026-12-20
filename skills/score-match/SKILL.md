---
name: score-match
description: Score a resume against a job posting using Ashby-style criteria evaluation
argument-hint: "job URL, 'last' to use most recent job, or empty to pick interactively"
---

# Match Score Skill

> **Priority hierarchy**: See `shared/references/priority-hierarchy.md` for conflict resolution.
>
> **Saving answers**: Save everything the user tells you and resolve conflicting facts per `shared/references/saving-answers.md`.

Grade a resume against a job description the way modern AI-assisted application review (Ashby and similar) actually evaluates it: criterion by criterion, evidence-based, binary determinations. Then close the gaps.

## Quick Start

- `/applicant:score-match` — pick the most recent job folder and score it
- `/applicant:score-match last` — same as above
- `/applicant:score-match https://...` — fetch the posting (or load if already saved) and score

## Data Directory

Resolve the data directory and read its path manifest using `shared/references/env.md`.

---

## Workflow

### Step 0: Check Prerequisites

Per `shared/references/prerequisites.md`. Resume is required; tailored resume in the job folder is preferred but not required (fall back to the base resume).

### Step 1: Resolve target job
- URL: find or create the job folder; run the `posting-reader` agent if `posting.json` is missing.
- `last` or empty: the most recently modified folder in `DATA_DIR/jobs/`.

Resume to score: `JOB/resume.data.json` if tailored, otherwise `DATA_DIR/resume/base.data.json`. Say which.

### Step 2: Score
Put the resume under `JOB/candidates/<tailored|base>/resume.data.json` if it is not there, run the `scorer` agent, then `shared/scripts/compare_candidates.py JOB --data-dir DATA_DIR`. Show the table from `comparison.md` (keyword coverage, must-haves, facts to review) and the missing keywords and unmet must-haves. Ask the user about gaps they may be able to fill and save the answers per `shared/references/saving-answers.md`.

### Step 3: Recommend

Based on Must-Have Match %:
- **100%** — "Strong application. Run /applicant:apply to submit."
- **>80%** — "Apply. One gap won't kill it but tell me if you want to keep iterating."
- **<80%** — "You won't pass the must-haves filter. Apply anyway, keep iterating, or skip and find better-fit roles."

### Step 4: Update job history

Append the % to the entry in `DATA_DIR/job-history.md`:

```
- Acme — Director of Product | High | $180k-220k | Match: 83% (5/6 must-haves)
```

---

## Response Format

1. **Coverage** — the per-criterion table from `coverage.md` (requirement → evidence bullet → gap).
2. **Gap questions** — only if there are gaps; ask one batch, not field-by-field.
3. **Recommendation** — apply / iterate / skip.

---

## Permissions Required

Add to `~/.claude/settings.json`:

```json
{
  "permissions": {
    "allow": [
      "Read(~/.claude/skills/**)",
      "Read(~/.applicant/**)",
      "Write(~/.applicant/**)",
      "Edit(~/.applicant/**)",
      "mcp__browseros-neo__*"
    ]
  }
}
```
