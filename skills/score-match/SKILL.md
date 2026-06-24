---
name: score-match
description: Score a resume against a job posting using Ashby-style criteria evaluation
argument-hint: "job URL, 'last' to use most recent job, or empty to pick interactively"
---

# Match Score Skill

> **Priority hierarchy**: See `shared/references/priority-hierarchy.md` for conflict resolution.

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

**If `$ARGUMENTS` is a URL:**
- Find or create the job folder. If `posting.md` is missing, fetch it via Claude in Chrome MCP per `shared/references/browser-setup.md` and save it.

**If `$ARGUMENTS` is "last" or empty:**
- Find the most recently modified folder in `DATA_DIR/jobs/`.
- Load `posting.md`.

**Resume selection** (in order):
1. `DATA_DIR/jobs/[folder]/resume.md` — tailored, if present
2. `DATA_DIR/resume/<base resume>` — base resume

Note in the output which resume was scored.

### Step 2: Score, close gaps, re-score

Run the full scoring procedure in `shared/references/match-scoring.md` — it is the single
source of truth. That procedure covers everything: extract Must-Have / Nice-to-Have criteria,
grade each criterion (**Meets / Does not Meet / Unknown**) with verbatim evidence bullets,
compute the Must-Have and Overall Match %, write `DATA_DIR/jobs/[folder]/coverage.md`, run the
gap-closing loop (persisting any new evidence to `profile.md` Key Accomplishments), and
re-score. Do not re-derive the model here; follow that file.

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
      "mcp__claude-in-chrome__*"
    ]
  }
}
```
