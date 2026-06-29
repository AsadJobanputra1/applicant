---
name: apply
description: Fills out and submits job application forms on Greenhouse, Lever, Workday, and other ATS platforms using browser automation. Use when the user wants to apply to a job posting or complete an application form.
argument-hint: "job URL, 'last' to use most recent job, or 'current' to fill the active browser tab"
---

# Apply Skill

> **Priority hierarchy**: See `shared/references/priority-hierarchy.md` for conflict resolution.

Fill out job application forms on Greenhouse, Lever, Workday, and other ATS platforms using browser automation.

## Quick Start

- `/applicant:apply` - Start the flow (will ask for a job URL or use the most recent job)
- `/applicant:apply https://...` - Apply to a specific job posting
- `/applicant:apply last` - Apply using the most recent job folder
- `/applicant:apply current` - Fill the application form already open in the active browser tab

## File Structure

```
scripts/
  fill-page.md              # Form-filling subagent prompt
```

## Data Directory

Resolve the data directory and read its path manifest using `shared/references/env.md`.

---

## Workflow

The steps below are delimited with `<step>` tags and referenced by `name`. Copy this checklist into your response and check items off as you go. Steps 4 and 5 run **concurrently** — do not serialize them.

```
[ ] 0  Prerequisites
[ ] 1  Determine target job
[ ] 2  Build/load application data
[ ] 3  Navigate + detect form requirements
[ ] 4+5 PARALLEL: tailor-resume (subagent) // scan all fields
[ ] ->  barrier: finish materials (gaps, cuts, DOCX, cover letter)
[ ] 6  Propose answers (single approval)
[ ] 7  Fill form
[ ] 8  Review + submit (explicit confirm)
[ ] 9  Log application
```

<step id="0" name="prerequisites">

**Check Prerequisites**

Resolve the data directory, then check prerequisites per `shared/references/prerequisites.md`. Resume file is required. Load `DATA_DIR/application-data.md` if it exists (created in the `application-data` step if not).

</step>

<step id="1" name="determine-target-job">

**Determine Target Job**

Parse `$ARGUMENTS`:

**If a URL:**
- Check if a matching job folder exists in `DATA_DIR/jobs/` (match by company slug in folder name or by URL). If found, load `posting.md`, `resume.md`, `cover-letter.md` from that folder.
- If no match, set up browser per `shared/references/browser-setup.md`, fetch the posting, save it to a new folder at `DATA_DIR/jobs/[company-slug]-[date]/posting.md`.

**If "last" or empty:**
- Find the most recently modified job folder in `DATA_DIR/jobs/`
- Load its `posting.md`, `resume.md`, `cover-letter.md`
- Confirm with the user which job this is for

**If "current":**
- Skip navigation — will use the current browser tab as-is
- Match the tab's URL against saved job folders to load context if possible

Report what's loaded:

```
Applying to [Role] at [Company].
```

</step>

<step id="2" name="application-data">

**Build/Load Application Data**

If `DATA_DIR/application-data.md` exists, read it and load the values.

If it does NOT exist, build it:
- Extract what you can from the resume: name, email, phone, LinkedIn, location
- Present extracted data to the user. Ask them to confirm and fill in gaps: work authorization, visa sponsorship, EEO preferences (default all EEO to "Decline to self-identify")
- Save to `DATA_DIR/application-data.md` using this format:

```markdown
# Application Data

## Personal Information
- First Name: ...
- Last Name: ...
- Email: ...
- Phone: ...
- City: ...
- Country: United States

## Online Profiles
- LinkedIn: ...
- GitHub: ...
- Portfolio: ...

## Standard Answers
- How did you hear about us: Job Board
- Previously worked at this company: No
- Authorized to work in the US: Yes
- Requires visa sponsorship: No

## EEO / Voluntary Disclosures
- Gender: Decline to self-identify
- LGBTQ+ community: Prefer not to answer
- Visible minority: Prefer not to answer
- Race/Ethnicity: Decline to self-identify
- Disability: I don't wish to answer
- Indigenous person: Prefer not to answer
- Newcomer/refugee: Prefer not to answer
- Veteran status: I am not a veteran
- Military experience: Prefer not to answer
```
</step>

<step id="3" name="navigate-and-detect">

**Navigate to Application Form and Detect Requirements**

Set up browser per `shared/references/browser-setup.md` (`tabs_context` → `tabs_create` → `navigate`).

**If `$ARGUMENTS` is "current"**: Skip navigation. Call `tabs_context_mcp` to get the active tab.

**Otherwise**, detect ATS type from URL patterns (see `shared/references/ats-patterns.md`) and navigate accordingly:

**Lever** (`jobs.lever.co/...`):
- Navigate to the posting URL with `/apply` appended, or navigate to the posting and click "APPLY FOR THIS JOB"

**Greenhouse** (`boards.greenhouse.io/...` or page with `grnhse_iframe`):
- Navigate to the posting URL
- Extract iframe tokens via `javascript_tool`:
  ```javascript
  const iframe = document.getElementById('grnhse_iframe');
  const url = new URL(iframe.src);
  JSON.stringify({
    boardToken: url.searchParams.get('for'),
    jobToken: url.searchParams.get('token')
  });
  ```
- Navigate to direct form URL: `https://job-boards.greenhouse.io/embed/job_app?for={boardToken}&token={jobToken}`

**Workday** (`*.myworkdayjobs.com/...`):
- Navigate to the posting. Click "Apply Now".
- If a landing page appears with Autofill/Manual options, click "Apply Manually".
- If an auth gate appears, **tell the user to sign in, then say "continue" when ready**. Account creation is a prohibited action — the user must handle authentication themselves.

**Unknown ATS**:
- Navigate to the URL, take a screenshot
- Attempt to identify the form. If unrecognizable, tell the user and ask for guidance.

**Detect form requirements.** Once on the application form, do a quick read (`read_page(filter="interactive")`, or scroll through for Workday) to determine:
- Does the form have a **resume/CV upload** field?
- Does the form have a **cover letter** upload or text field?
- Are there any **unusual required fields** that need special attention?

Record these requirements — they determine what materials to generate in the `tailor-resume` step and at the barrier.

</step>

<parallel-phase>

**Steps 4 and 5 run concurrently. Launch the `tailor-resume` subagent (step 4) as a background agent, then immediately run the `scan-fields` step (step 5) on the main thread while it works. Do NOT wait for the subagent before scanning. Join at the `<barrier>`.**

> **Ordering is strict.** The full tailor-resume pipeline (draft → critique → adversarial review → gap-closing → DOCX) MUST complete before the match summary is shown. Do NOT run inline match scoring as a shortcut or substitute for the adversarial recruiter review.

> **Why a subagent.** A background subagent cannot prompt the user, so it runs only the non-interactive pipeline and returns its payload; the interactive gap/cut prompts run on the parent at the `<barrier>`. The recruiter-review subagent is unchanged — it stays nested inside tailor-resume.

<step id="4" name="tailor-resume">

**Generate Materials (background subagent)**

Check if `DATA_DIR/jobs/[job-folder]/resume.md` exists for this job:
- If YES: the resume is already tailored. Skip launching the subagent; reuse the existing `resume.md` and `coverage.md`.
- If NO: Launch **tailor-resume as a background subagent** that runs the **non-interactive** portion of `skills/tailor-resume/SKILL.md` and returns its results. The subagent runs, in order:
  - Step 3: draft tailored resume
  - Step 3b: critique and rewrite pass
  - Step 3c: **adversarial recruiter review subagent** (spawns recruiter-review.md — this writes `coverage.md`) ← MANDATORY, do not skip
  - Then **STOP before Step 3d** and return: the draft `resume.md` path, the `coverage.md` path, the **gap list**, and the **cut list**. Do NOT run Step 3d (gap/cut user prompts), Step 3e (DOCX), or the cover letter — those are interactive or downstream and run on the parent at the `<barrier>`.

Do **not** wait for the subagent here. Immediately run the `scan-fields` step while it works.

</step>

<step id="5" name="scan-fields">

**Scan All Fields (main thread, concurrent with step 4)**

Run this scan concurrently with the `tailor-resume` subagent — do not wait for the subagent to finish. The field scan does not depend on resume content, so this is where the subagent's runtime is hidden.

Before filling anything, scan the entire form to inventory every field. Do NOT fill fields during this step — read only. Batch independent browser calls with `browser_batch` where possible to cut round-trips.

**For Lever/Greenhouse (single-page forms):**
- Call `read_page(tabId, filter="interactive")` to get all fields at once

**For Workday (multi-step wizard):**
- Scan the current page by scrolling top-to-bottom, calling `read_page` at each viewport position
- Collect all field labels, types, and whether they're required
- Note: you'll scan each wizard page as you reach it (see the `fill-form` step)

**For each field found**, record:
- Field label
- Field type (text, dropdown, radio, checkbox, file upload)
- Whether it's required
- The element ref for later filling

</step>

<barrier>

**Finish Materials**

**Wait for BOTH the `tailor-resume` subagent and the `scan-fields` step to complete before continuing.**

Once both are done:
- Run **tailor-resume Step 3d's two interactions** on the parent (the subagent returned the gap list and cut list but could not prompt the user): **Interaction 1** — gap-closing questions (free text); then **Interaction 2** — cut approval via `AskUserQuestion`. See `skills/tailor-resume/SKILL.md` Step 3d.
- Apply the gap answers and approved cuts, re-score, and rewrite `coverage.md`.
- Load `DATA_DIR/jobs/[job-folder]/coverage.md`. If still absent after the subagent ran, re-run tailor-resume rather than falling back to inline scoring.
- Finalize the resume and render the **DOCX** (tailor-resume Step 3e).
- Generate the **cover letter** only if the `navigate-and-detect` step found a cover-letter field: if `cover-letter.md` doesn't exist, run the cover-letter skill inline per `skills/cover-letter/SKILL.md` (use the posting, tailored resume, and profile), save to the job folder, present it for quick review, then produce the `.docx` per `shared/references/docx-output.md`. If the form has no cover-letter field, skip this entirely.
- Show the summary:

```
Prepared for [Role] at [Company]:
- Tailored resume (md + docx): [generated / already existed]
- Cover letter (md + docx): [generated / already existed / not required by form]
- Match: X/Y must-haves met (Z%) — [note any gaps flagged by recruiter review]

Ready to fill the application. Proceeding...
```

</barrier>

</parallel-phase>

<step id="6" name="propose-answers">

**Propose Answers and Get Approval**

Uses the completed `scan-fields` inventory (fields/refs) and the finished materials (resume + cover letter) from the barrier.

Generate a proposed answer for every field using this priority order:
- **Application data** — match from `application-data.md` per the Field Matching Reference below
- **Reasonable defaults** — for common fields not in application data:
  - Legal First/Last Name → same as First/Last Name
  - Electronic signature → full name
  - Arbitration/terms agreements → Accept (note to user)
  - Interview process acknowledgments → Accept
  - AI transcription consent → Accept
  - Contract/temp work questions → "No" (unless application data says otherwise)
- **Custom Answers** — check the "Custom Answers" section of `application-data.md` for previously cached answers
- **Best guess** — for any remaining fields, generate a reasonable answer based on the field label and job context
- **Cannot determine** — only if truly ambiguous and no reasonable default exists

Present ONE consolidated summary to the user:

```
Here's my plan for the [Company] application:

**Auto-fill from your data:**
- First Name: Jane
- Last Name: Doe
- Email: jane@example.com
- Phone: 555-0123
- LinkedIn: https://linkedin.com/in/janedoe
...

**Proposed answers (please review):**
- Legal First Name: Jane (same as first name)
- Electronic signature: Jane Doe
- Arbitration agreement: Accept
- Contract work: No
- [Any other non-obvious fields]: [proposed answer]

**Needs your input:**
- [Only truly ambiguous fields, if any]

**File uploads** (I'll attach these automatically; if the path can't be shared I'll ask you to upload manually):
- Resume: [file path]
- Cover letter: [file path] (if applicable)

Approve and I'll fill everything in. Or tell me what to change.
```

**Key principle:** Ask once, fill once. Do not interrupt with per-field questions. The only user interaction should be this single approval (plus the final submit confirmation in the `review-and-submit` step).

After the user approves (with any edits), cache any new answers in `DATA_DIR/application-data.md` under a "Custom Answers" section so they're reused on future applications.

</step>

<step id="7" name="fill-form">

**Fill Form**

After approval, fill everything in one pass.

**Delegate to the subagent.** Invoke `scripts/fill-page.md` with:
- ATS type (lever/greenhouse/workday/unknown)
- The approved field→value mapping (all answers, not just application data)
- Tab ID
- File paths for resume and cover letter uploads

The subagent fills all fields on the current page, then returns what was filled and what remains.

**For multi-page forms (Workday)**, loop until the review page:
- Fill current page → click "Save and Continue"
- If validation errors: read the errors, fix the fields, retry
- On the new page: inventory fields as in the `scan-fields` step, match against the approved answers, fill, advance

**File upload handling:**
Use the `file_upload` MCP tool for PDF/DOCX resume and cover letter uploads (see `shared/references/browser-setup.md` → Uploading Files): locate the file input ref with `read_page`/`find`, then call `file_upload` with the path and ref. Do not click the upload control — that opens a native picker you can't see. If `file_upload` rejects the path because the data directory isn't shared with the session, fall back to surfacing the file path and asking the user to upload it manually (include the path in the `propose-answers` summary so they can upload while reviewing).

</step>

<step id="8" name="review-and-submit">

**Review Before Submit**

When a review/confirmation page is reached or all fields on a single-page form are filled, proceed in order:

- (a) Take a screenshot with `computer(action="screenshot", save_to_disk=true)` — this returns the saved file path in the tool result.
- (b) Copy that file into the job folder so it's kept with the application: `cp "<returned_path>" "DATA_DIR/jobs/[company-slug]-[date]/review-screenshot.png"`
- (c) Confirm everything looks correct.
- (d) **Ask the user for explicit confirmation before submitting** — this is a required explicit-permission action per browser automation rules.

Do NOT click Submit/Send until the user confirms.

</step>

<step id="9" name="log-application">

**Log the Application**

After submission (or if the user decides not to submit):

Create `DATA_DIR/jobs/[company-slug]-[date]/applied.md`:

```markdown
# Application Log

- **Date**: YYYY-MM-DD
- **ATS**: Greenhouse/Lever/Workday
- **Status**: Submitted / Draft (not submitted)
- **Screenshot**: review-screenshot.png
- **Notes**: [any relevant notes]
```

Update `DATA_DIR/job-history.md` — find the entry for this job and append the application status and date.

Present to user:

```
Applied to [Role] at [Company] on [date].
Files saved to: DATA_DIR/jobs/[folder]/

Next: /applicant:apply [next-job-url] (apply to another job)
      /applicant:job-search (find more jobs)
```

</step>

---

## Field Matching Reference

Match form field labels (case-insensitive, fuzzy) to application data:

| Label pattern | Data source | Input method |
|---------------|-------------|--------------|
| `first name` | Personal.FirstName | form_input / type |
| `last name` | Personal.LastName | form_input / type |
| `full name` | Personal.FirstName + LastName | form_input / type |
| `email` | Personal.Email | form_input / type |
| `phone` | Personal.Phone | form_input / type |
| `city`, `location`, `current location` | Personal.City | form_input / type / combobox |
| `country` | Personal.Country | dropdown selection |
| `linkedin` | Profiles.LinkedIn | form_input / type |
| `github` | Profiles.GitHub | form_input / type |
| `portfolio`, `website` | Profiles.Portfolio | form_input / type |
| `resume`, `cv` | File upload: resume PDF | file upload |
| `cover letter` | File upload: cover letter | file upload |
| `how did you hear` | StandardAnswers.HowHeard | dropdown: "Job Board" |
| `previously worked` | StandardAnswers.PreviouslyWorked | radio/checkbox: "No" |
| `authorized to work`, `work authorization` | StandardAnswers.WorkAuth | radio/dropdown |
| `sponsorship` | StandardAnswers.Sponsorship | radio/dropdown |
| `gender` | EEO Universal.Gender | dropdown |
| `pronoun` | EEO Universal.Pronouns | dropdown |
| `lgbtq`, `sexual orientation`, `2slgbtq` | EEO Common.LGBTQ | dropdown — if no "No" option, map "No" → "Prefer not to answer" |
| `hispanic`, `latino`, `hispanic or latino origin` | EEO US.HispanicLatino | dropdown/radio — US-specific, asked *before* race |
| `race`, `ethnicity` | EEO US.Race | dropdown |
| `veteran`, `protected veteran`, `vevraa` | EEO US.VeteranStatus | dropdown — use "I am not a protected veteran" unless stored otherwise |
| `disability` + US context (Section 503, Rehabilitation Act) | EEO US.DisabilityUS | dropdown/radio |
| `visible minority` | EEO Canadian.VisibleMinority | dropdown (Canadian Employment Equity Act) |
| `indigenous`, `aboriginal`, `first nations`, `métis`, `inuit` | EEO Canadian.Indigenous | dropdown (Canadian Employment Equity Act) |
| `newcomer`, `refugee` | EEO Canadian.Newcomer | dropdown (Canadian Employment Equity Act) |
| `disability` + Canadian context (Employment Equity Act) | EEO Canadian.DisabilityCA | dropdown/radio |
| `military`, `military experience`, `military member` | EEO Common.Military | dropdown/radio |

**Disability disambiguation**: If a form has only one disability field, use the US answer for US postings and the Canadian answer for Canadian postings. If both appear (rare), fill both from their respective stored values.

**Unrecognized fields**: Check if required. If required, ask the user. If optional, skip. Cache user answers in `DATA_DIR/application-data.md` under "Custom Answers" for reuse.

---

## ATS-Specific Interaction Notes

**Lever**: `form_input` with value or text works directly for all field types including dropdowns.

**Greenhouse**: `form_input` with value works after navigating to the direct form URL (outside the iframe).

**Workday**:
- `read_page(filter="interactive")` only returns viewport-visible elements. Must scroll top-to-bottom, calling `read_page` at each scroll position.
- Radio buttons are NOT returned by `read_page` — use `find` tool or `computer` click at coordinates.
- Dropdowns are `button` elements that open popup panels. Click the button → use `find` or `read_page` to locate options → click the option. For hierarchical dropdowns (like "How Did You Hear"), search within the popup using the Search textbox.

---

## Response Format

Structure user-facing output with these sections:

1. **Application Status** — what was filled, what was skipped, confirmation of submission
2. **Files Saved** — paths to any saved application logs
3. **Next Steps** — suggest cover letter if missing, or next job search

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
