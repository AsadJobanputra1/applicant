---
name: setup
description: One-time onboarding - upload resume, set preferences, and do a work history interview
argument-hint: "'interview' to skip to the interview portion"
---

# Setup Skill

> **Priority hierarchy**: See `shared/references/priority-hierarchy.md` for conflict resolution.

One-time onboarding that ensures all your data is in place before using the other skills.

## Quick Start

- `/applicant:setup` - Full onboarding (checks what's missing, does only what's needed)
- `/applicant:setup interview` - Just the work history interview (if resume/prefs are already done)

## File Structure

```
scripts/
  conduct-interview.md    # Work history interview guide
```

The profile template is at `shared/templates/profile.md`.

## Data Directory

Resolve the data directory and read its path manifest using `shared/references/env.md`. For setup, if no directory exists this is a fresh install — create it in Step 1, and write the `DATA_DIR/env.md` manifest in Step 5.

---

## Workflow

### Step 0: Check What's Already Done

Resolve the data directory, then check which of these exist and have real content (not just templates): resume, preferences, linkedin-contacts.csv, profile.md.

Beyond the data files, setup also confirms two **runtime prerequisites** that can't be verified from the filesystem — the Python `.docx` dependencies and the Claude in Chrome extension. These are handled in Step 4.7. See `skills/setup/verification.md` for the full standalone checklist (useful during testing).

If `$ARGUMENTS` is "interview", skip to Step 3 (but check that a resume exists first).

If everything exists, tell the user they're good to go and list the available skills. Otherwise, run only the missing phases in order.

### Step 1: Resume

Ask the user to provide their resume. Accept:
- A file path (copy it into `DATA_DIR/resume/`)
- Pasted text (save as `DATA_DIR/resume/resume.md`)

Confirm it was saved and briefly summarize what you see (name, most recent role, number of roles).

### Step 2: Preferences

Ask the user in one natural question:

> "What kind of jobs are you looking for? Tell me about target roles, location preferences, salary expectations, and anything you'd want to filter out."

From their response, save `DATA_DIR/preferences.md`:

```markdown
# Job Preferences

## Target Roles
- [parsed from response]

## Location
[parsed from response]

## Compensation
[parsed from response]

## Must-Haves
- [parsed from response]

## Dealbreakers
- [parsed from response]

## Nice-to-Haves
- [parsed from response]
```

If they leave something out, that's fine — save what you have. They can always update later.

### Step 2.5: EEO / Voluntary Disclosures

Ask the user for their diversity disclosure preferences in one message. These are used to pre-fill EEO and voluntary disclosure sections on job applications (Workday, Greenhouse, Lever, Taleo, etc.). All are optional — any field can be "Prefer not to answer".

> "Most applications include optional diversity questions. I'll remember your answers and use them automatically. You can say 'Prefer not to answer' for any.
>
> **Universal (asked everywhere):**
> - Gender
> - Pronouns (He/Him, She/Her, They/Them, Prefer not to answer — increasingly asked on Greenhouse/Lever)
> - LGBTQ+ community member (Yes / No / Prefer not to answer)
>
> **US-specific (EEOC — required on US federal contractor postings):**
> - Hispanic/Latino origin — asked as a *separate* Yes/No before race (Yes / No / Prefer not to answer)
> - Race/Ethnicity (White, Black/African American, Asian, Hispanic/Latino, Native American, Pacific Islander, Two or more races, Prefer not to answer)
> - US Veteran Status (Not a protected veteran / Protected veteran / I don't wish to answer)
> - Disability — Section 503 (Yes / No / I don't wish to answer)
>
> **Canadian-specific (Employment Equity Act — asked on Canadian federal employer postings):**
> - Visible minority (Yes / No / Prefer not to answer)
> - Indigenous person / Aboriginal (Yes / No / Prefer not to answer)
> - Newcomer / refugee (Yes / No / Prefer not to answer)
> - Disability — Canadian (Yes / No / Prefer not to answer)
>
> **Common on many forms:**
> - Military experience (Yes / No / Prefer not to answer)"

Save answers to `DATA_DIR/application-data.md` under `## EEO / Voluntary Disclosures` using this structure:

```markdown
## EEO / Voluntary Disclosures

### Universal
- Gender: [answer]
- Pronouns: [answer]

### US-Specific (EEOC)
- Hispanic/Latino origin: [answer]
- Race/Ethnicity: [answer]
- US Veteran Status: [answer]
- Disability (Section 503): [answer]

### Canadian (Employment Equity Act)
- Visible minority: [answer]
- Indigenous person: [answer]
- Newcomer/refugee: [answer]
- Disability (Canadian): [answer]

### Common on Many Forms
- LGBTQ+ community: [answer]
- Military experience: [answer]
```

**Notes for filling forms:**
- **Hispanic/Latino** is asked as a standalone Yes/No on US Workday and Greenhouse forms *before* the race dropdown — match on labels like "Hispanic or Latino", "Are you Hispanic/Latino", "Latino origin"
- **US Veteran Status**: match on "protected veteran", "VEVRAA" — options are "I am not a protected veteran" / "I am a protected veteran" / "I don't wish to answer"
- **LGBTQ+**: if a form offers only "Yes" / "Prefer not to answer" (no "No"), map "No" → "Prefer not to answer"
- **Disability**: US forms cite Section 503 / Rehabilitation Act; Canadian forms cite Employment Equity Act — they're separate fields if both appear
- If the user skips this step, default all fields to "Prefer not to answer" / "Decline to self-identify"

### Step 3: LinkedIn Contacts (optional)

If `DATA_DIR/linkedin-contacts.csv` doesn't exist, ask:

> "Want to import your LinkedIn contacts? This lets us flag when you know someone at a company that's hiring. You can skip this and add them later."

If they want to proceed, give these instructions:

> **How to export your LinkedIn connections:**
> 1. Go to linkedin.com/mypreferences/d/download-my-data
> 2. Select "Connections" and request the download
> 3. LinkedIn will email you a link (usually within minutes)
> 4. Download the ZIP and find `Connections.csv` inside
> 5. Upload or paste the path to that file here

Save the file as `DATA_DIR/linkedin-contacts.csv`.

Confirm it was saved and tell them how many contacts were imported. If they skip, move on — this is optional.

### Step 4: Work History Interview

Have a conversational interview to build a work history profile. Go through each role on the resume, most recent first. For each role, ask:

1. "Tell me about [Company] — what did they do, and what was your role really about?"
2. "What were your biggest accomplishments? Let's get specific with numbers if you have them."
3. "Anything else — challenges, team building, why you moved on?"

**Keep it conversational.** Follow up when answers are vague ("Do you remember roughly what the numbers were?"), but don't interrogate. Spend more time on recent/impactful roles, less on older ones.

After the interview, save the profile to `DATA_DIR/profile.md` using this structure:

```markdown
# Work History Profile

*Last updated: [DATE]*

## Candidate Overview
**Name**: [Name]
**Core expertise**: [2-3 sentences]
**Career throughline**: [narrative arc]

---

## Role: [Title] at [Company]
**Dates**: [Start - End]
**Company context**: [what they do, stage, size]

### Key Accomplishments
1. **[Headline]**: [Situation → Action → Result with metrics]
2. **[Headline]**: [Situation → Action → Result with metrics]

### Other Details
- Team/leadership: [details]
- Tools/methods: [details]
- Why they left: [context]

---

## Cross-Role Patterns
**Superpower**: [what they do best]
**Recurring themes**: [patterns across roles]
```

### Step 4.5: DOCX Template (optional)

If the user provided a styled `.docx` resume in Step 1, offer to convert it into a template so future tailored resumes inherit its fonts, styles, and layout:

> "Want your tailored resumes to keep the same fonts/styling as the resume you just uploaded? I can convert it into a template that the tailor-resume skill uses going forward."

The conversion is **Claude-driven and verified** — you classify each paragraph (reliable), a
deterministic script applies your mapping (preserving each section's real style), and a
verification render catches style bugs before the template is saved. Do NOT use regex guessing.

If yes:

1. **Check deps.** `python3 -c "import docxtpl, docx"`. If it fails, instruct the user to run
   `pip3 install docxtpl python-docx`, then continue.

2. **Inspect the source layout.** Run:
   ```bash
   python3 <plugin>/shared/scripts/make_template.py --inspect <uploaded.docx>
   ```
   This prints a JSON array of `[{index, text, style}]` for every paragraph.

3. **Classify each paragraph** into a field/section and build a `MAP.json` (schema in
   `shared/references/docx-output.md`). Map: `name`, `contact`, `summary`, the section-heading
   paragraphs, one representative job's title paragraph (use `runs` to keep "title bold, meta
   normal"), one representative bullet, and the experience loop markers. List every extra
   sample job/bullet paragraph in `delete`, and every real section heading in `section_headings`.
   - **If a content paragraph (summary/bullet) is authored in a `Heading *` style** in the source
     (a common cause of the heading-font bug), add `"style": "Normal"` to that replacement so it
     renders as body text.

4. **Show the user the mapping for approval** before building — e.g.:
   ```
   Detected layout:
     P0  'Jane Doe'              -> name (Title)
     P1  'Austin, TX | ...'      -> contact (Normal)
     P3  'Seasoned operator...'  -> summary (was Heading 2 -> forcing Normal)
     P4  'Experience'            -> section heading
     P5  'Director of Product…'  -> job title (loop, bold title + normal meta)
     P6  'Did a big thing…'      -> bullet (List Bullet)
   Approve and I'll build + verify the template.
   ```

5. **Build the template:**
   ```bash
   python3 <plugin>/shared/scripts/make_template.py --map <uploaded.docx> \
     <DATA_DIR>/templates/resume-template.docx <MAP.json>
   ```
   Save the `MAP.json` next to it as `<DATA_DIR>/templates/resume-template.map.json` for future
   re-runs/debugging. Surface any `WARNING` lines to the user.

6. **Verify before trusting it:**
   ```bash
   python3 <plugin>/shared/scripts/verify_template.py \
     <DATA_DIR>/templates/resume-template.docx --type resume
   ```
   This renders the template with bundled sample data and checks: summary is not a heading,
   bullets are a list style, and the job loop expands all sample jobs. If it reports `FAIL`,
   fix the mapping (Step 3) and re-run until it passes.

7. If the user has a cover-letter `.docx` they like, repeat with `--type cover-letter`
   (fields: `name`, `contact`, `date`, `greeting`, a `{%p for p in paragraphs %}` body loop,
   `closing`, `signature`).

Skip this step entirely if the user didn't upload a `.docx`, or if they prefer the plugin's
default ATS-safe layout (which `render_docx.py --no-template` produces automatically).

### Step 4.7: Environment Check (dependencies + browser)

Confirm the two runtime prerequisites the other skills depend on. Both checks are **informational** — surface what's missing and how to fix it, but don't block onboarding for a user who only wants the markdown features. The full standalone version of these checks lives in `skills/setup/verification.md`.

**Python & docx dependencies** (needed for `.docx` resume/cover-letter output):

1. `python3 --version` — confirm Python 3 is available.
2. `python3 -c "import docxtpl, docx"` — confirm the docx packages are importable.

If either fails, tell the user:

> "`.docx` output needs two Python packages. Run: `pip3 install docxtpl python-docx`. Until then, tailored resumes and cover letters will still be produced as markdown, just not as `.docx`."

(This matches the install hint `render_docx.py` already prints on `ImportError`.)

**Claude in Chrome extension** (needed for browser automation):

The `job-search`, `apply`, and `network-scan` skills — plus the browser-fetch paths in `tailor-resume`, `cover-letter`, and `score-match` — drive a real Chrome window through the **Claude in Chrome** extension. It must be installed and connected:

1. Install it from https://chromewebstore.google.com/detail/claude-in-chrome
2. Sign in to the extension with the **same account** as Claude Code.
3. Grant the extension permission for the site when prompted (refresh the page after granting).
4. First-time setup: restart Chrome so the native host registers.

Optionally verify the connection now by calling `tabs_context_mcp`. If it connects, tell the user the browser is ready. If it fails, point them to the "Browser won't connect" checklist in `shared/references/browser-setup.md` and let them continue — they can connect later before running a browser skill.

### Step 5: Write the Path Manifest

Write `DATA_DIR/env.md` so every other skill can resolve file locations from one place
instead of re-deriving them. Use the schema in `shared/references/env.md`. Fill in resolved
**absolute** paths for: `data_dir`, `plugin_scripts` (the plugin's `shared/scripts` dir),
`resume_dir`, `profile`, `preferences`, `linkedin_contacts`, `application_data`,
`job_history`, `resume_template`, `cover_letter_template`, `jobs_dir`, and the telegram
config paths. For optional files that don't exist yet, still write their expected path so
skills know where to create them.

Regenerate this file whenever a new artifact is added later (e.g. a docx template in
Step 4.5).

### Step 6: Summary

```
You're all set! Here's what we have:

- Resume: [filename] in DATA_DIR/resume/
- Preferences: [summary of target roles and key criteria]
- LinkedIn Contacts: [number] imported (or "skipped")
- Work History Profile: [number of roles covered]
- DOCX Template: [configured / using default]
- Dependencies: [docxtpl + python-docx OK / run: pip3 install docxtpl python-docx]
- Browser extension: [connected / install at chromewebstore.google.com/detail/claude-in-chrome]

You're ready to use:
- /applicant:job-search - Find matching jobs
- /applicant:tailor-resume [job URL] - Tailor your resume
- /applicant:cover-letter [job URL] - Write a cover letter
- /applicant:score-match [job URL] - Score your resume vs a JD
- /applicant:apply [job URL] - Apply end-to-end
```

---

## Response Format

Structure the final summary output with these sections:

1. **Setup Summary** — what was configured (resume, preferences, contacts, profile) with brief details
2. **What's Next** — list available skills the user can now run

---

## Permissions Required
If on windows, add to `%USERPROFILE%\.claude\settings.json`. If on macOS or Linux, add to `~/.claude/settings.json`:

Add to `~/.claude/settings.json`:

```json
{
  "permissions": {
    "allow": [
      "Read(~/.applicant/**)",
      "Write(~/.applicant/**)",
      "Edit(~/.applicant/**)"
    ]
  }
}
```
