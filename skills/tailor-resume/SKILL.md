---
name: tailor-resume
description: Tailor your resume for a specific job posting
argument-hint: "job URL"
---

# Resume Tailoring Skill

> **Priority hierarchy**: See `shared/references/priority-hierarchy.md` for conflict resolution.

Create compelling, tailored resumes that make it obvious you're the right candidate for a specific job.

## Quick Start

- `/applicant:tailor-resume` - Start the flow (will ask for a job URL)
- `/applicant:tailor-resume https://...` - Tailor resume for a specific job posting

## File Structure

```
scripts/
  tailor-resume.md        # Resume tailoring subagent prompt
  recruiter-review.md     # Adversarial recruiter review subagent prompt
```

The profile template is at `shared/templates/profile.md`.

## Data Directory

Resolve the data directory and read its path manifest using `shared/references/env.md`.

---

## Workflow

### Step 0: Check Prerequisites

Resolve the data directory, then check prerequisites per `shared/references/prerequisites.md`. Resume is required; profile is strongly recommended. If the user proceeds without a profile, set a flag to present all assumptions for verification (see Step 3a below).

If `$ARGUMENTS` is a URL, continue to Step 1.
Otherwise, ask for a job URL.

### Step 1: Get Job Details

Accept a job URL from the user (from `$ARGUMENTS` or by asking).

Use Claude in Chrome MCP tools to fetch the job posting per `shared/references/browser-setup.md`.

Parse and extract:
- **Job title** and level (IC vs. manager, seniority)
- **Company** name and what they do
- **Responsibilities** - what the job actually involves day-to-day
- **Requirements** - must-have qualifications
- **Nice-to-haves** - preferred qualifications
- **Keywords** - industry terms, tools, methodologies mentioned
- **Team context** - who they report to, team size, cross-functional partners
- **Company stage/size** indicators

**Create a job folder** at `DATA_DIR/jobs/[company-slug]-[date]/` and save the parsed job posting to `posting.md`.

If the page can't be loaded or parsed, ask the user to paste the job description directly.

### Step 2: Analyze Match (Ashby-style criteria extraction)

Before writing, map the candidate's experience to the job using `shared/references/match-scoring.md`:

1. **Level match**: Confirm the candidate's experience level matches the role. A VP-level candidate applying for a Director role should lean on strategic impact. A Director applying for VP should emphasize scope and leadership growth.

2. **Extract evaluation criteria from the posting** the way an Ashby AI reviewer would see them (per `match-scoring.md`):
   - 4–8 **Must-Haves** — capability/outcome statements derived from the JD's required qualifications and responsibilities.
   - 3–5 **Nice-to-Haves** — preferred qualifications.
   Each criterion is a "Yes/No, with evidence" question, not a keyword.

3. **Score the base resume** against the extracted criteria. For each criterion, record Meets / Does not Meet / Unknown with the supporting (or missing) evidence quote. Note the baseline must-have %.

4. **Compelling narrative**: Determine the 2-3 sentence story of why this person is the obvious choice. What's the throughline?

### Step 3: Generate Tailored Resume

Create the tailored resume following these principles:

**Structure:**
- **Header**: Name, contact info, LinkedIn (same as original)
- **Summary/Profile**: 2-3 sentences positioning the candidate specifically for THIS role. Not generic - reference the company and role context directly.
- **Experience**: All roles from the resume, but with bullet points rewritten, reordered, and selectively emphasized
- **Skills**: Reorganized to lead with what the job asks for
- **Education**: Same as original

**Bullet point principles:**
- **Each bullet should provide evidence for a specific requirement** from Step 2's extracted criteria. Before writing a bullet, know which must-have or nice-to-have it proves. Write it as quotable, outcome/metric-based evidence (the way an Ashby reviewer cites a sentence), not a keyword echo. Aim to cover every must-have with at least one bullet.
- Lead each role with the bullets most relevant to the target job
- Rewrite bullets to mirror the job posting's language where authentic
- Include metrics and quantified impact (from work history profile)
- **Apply the relevance test to every bullet.** A bullet earns its place only if it (a) provides evidence for a must-have or nice-to-have, or (b) reinforces the core narrative. A bullet that does neither is dilution — it creates doubt in the 7-second scan, especially off-level detail like individual-contributor coding work in a leadership resume. The test is binary: a bullet that proves a requirement is relevant by definition (reword it if the evidence is buried, never cut it); only bullets that prove nothing are removal candidates. Removing an existing bullet is flagged for user approval in Step 3d, not done silently.
- Add bullets from the work history profile that weren't on the original resume but ARE relevant to this job
- Each bullet should start with a strong action verb
- Each bullet should show: what you did → how you did it → what the impact was

**Level-matching:**
- For executive roles: emphasize strategy, P&L ownership, board interaction, team building, cross-functional leadership
- For director roles: emphasize program ownership, team management, operational excellence, stakeholder management
- For IC roles: emphasize hands-on execution, technical depth, individual contributions, collaboration

**Writing rules (CRITICAL — target Flesch score above 90):**
- Write like a sharp executive, not a language model. Short sentences. Plain words.
- Every sentence gets one idea. If a sentence has "and" connecting two unrelated clauses, split it.
- Never use emdashes. Use commas, periods, colons, semicolons, or parentheses instead.
- Vary sentence structure. Not every bullet should follow the exact same pattern.
- No preamble clauses. Bad: "Leveraging deep expertise in marketplace dynamics, led..." Good: "Led..."
- No stacking adjectives. Bad: "cross-functional, data-driven, customer-centric approach". Pick one.
- No filler phrases: "demonstrating ability to", "showcasing expertise in", "with a track record of", "needed to drive", "spanning", "leveraging", "utilizing"
- No compound noun piles: "AI-driven product opportunity identification and execution" — just say what you did
- Summaries must be 2-3 SHORT sentences. Each sentence under 20 words. No run-on sentences connecting multiple capabilities with commas and "and".

**Strict accuracy rules (CRITICAL):**
- ONLY use information explicitly stated on the resume or in the work history profile
- NEVER assume business model (B2B vs B2C), revenue type, or company stage unless stated
- NEVER infer scope beyond what's written (e.g., don't add "P&L ownership" if resume says "revenue targets")
- NEVER add responsibilities, skills, or functional areas the candidate didn't mention
- NEVER assume cross-functional partnerships that aren't listed
- When the resume is ambiguous, use conservative language or omit the detail entirely
- If you need to frame experience differently for the target role, only reframe what IS there, never invent what ISN'T

**What NOT to do:**
- Don't fabricate experience or skills the candidate doesn't have
- Don't use generic buzzwords that aren't backed by specific experience
- Don't make the resume longer than 2 pages
- Don't change job titles or dates
- Don't remove roles (gaps look suspicious)
- Don't assume anything about the candidate's business, scope, or responsibilities that isn't explicitly documented

### Step 3b: Critique and Rewrite (MANDATORY — do this before presenting)

Before showing the resume to the user, review every line and fix AI-sounding writing. Go sentence by sentence and ask:

1. **Is this sentence doing too much?** If it has more than one comma-separated clause, split it into separate sentences or bullet points.
2. **Would a real person say this?** Read it out loud. If it sounds like a LinkedIn post or a ChatGPT response, rewrite it.
3. **Is there filler?** Cut any phrase that doesn't add information. "Demonstrating ability to identify and execute on AI-driven product opportunities from ideation through production" → "Built an AI product from idea to production."
4. **Are there stacked buzzwords?** "Cross-functional, data-driven, customer-centric leadership" → pick the one that matters for this job and give a concrete example.
5. **Is the summary under control?** Max 3 sentences. Each under 20 words. No sentence should list more than 2 things.
6. **Does this bullet signal the wrong level or domain?** If a bullet reads as individual-contributor or tactical work in a leadership resume (or off-domain for the target role) and proves no requirement, mark it as a dilution candidate. Do not delete it here — the adversarial review (Step 3c) confirms it and the user approves removal in Step 3d.

**Common AI patterns to kill:**
- "I combine X with Y, Z, and the W needed to..." → Split into separate statements
- "...demonstrating [abstract quality]" → Delete or replace with the actual result
- "...spanning [long list]" → Pick the most relevant 1-2 items
- "Led [action], [action], and [action] across [scope]" → One action per bullet
- Any bullet over 2 lines is probably trying to do too much — split it
- Gerund clauses tacked onto the end: "...delivering X while maintaining Y" → Two sentences

**Test:** After rewriting, re-read the summary and first 3 bullets. If any sentence takes more than one breath to read out loud, it's too long. Shorten it.

**Output:**

Save the tailored resume draft to `DATA_DIR/jobs/[company-slug]-[date]/resume.md`. Do not present it to the user yet — it goes through the recruiter review (Step 3c) and gap-closing (Step 3d) first, then you present the final version in Step 3d.

### Step 3a: Verify Assumptions (if no profile exists)

If no work history profile was available, present the user with a list of every assumption made:

```
Before we finalize, here are the assumptions I made. Please correct
any that are wrong:

1. [Company] - I assumed [X]. Is that right?
2. [Role scope] - I described your scope as [Y]. Accurate?
3. [Business model] - I framed this as [Z]. Correct?
...
```

Wait for the user to verify or correct before finalizing. Apply all corrections to the resume AND save them to `DATA_DIR/profile.md` so they persist.

### Step 3c: Adversarial Recruiter Review (MANDATORY)

Get a fresh, adversarial pair of eyes on the draft before the user sees it. Spawn a subagent using the prompt in `skills/tailor-resume/scripts/recruiter-review.md`. Pass it:
- the draft `resume.md`,
- the `posting.md`,
- the Must-Have / Nice-to-Have criteria extracted in Step 2.

The subagent reviews the resume cold as a skeptical recruiter (7-second scan, likely-reject reasons, which requirements lack clear evidence — especially missing metrics, and which bullets dilute the narrative) and writes the coverage file. It returns:
- `DATA_DIR/jobs/[folder]/coverage.md` — the requirement → evidence-bullet → gap map, the Must-Have %, a **Dilution / Cut Candidates** table, and a **Recommendations / Feedback** section, all per `shared/references/match-scoring.md`.
- A prioritized **gap list** (criteria missing evidence) to drive Step 3d.
- A **cut list** (dilution candidates) for the user to approve in Step 3d.

### Step 3d: Close Gaps, Re-Score, and Present (MANDATORY)

Step 3d's gap and cut decisions require the **user**, so they run as **two separate, sequential interactions** — never combined into one message (a user scanning a single blob approves one and skips the other). Do Interaction 1 (gaps) first; only after it is answered, do Interaction 2 (cuts).

> **Who runs Step 3d.** When tailor-resume is run standalone, the main agent runs both interactions. When it is invoked as a background subagent (e.g. by `apply`), the subagent stops after Step 3c and returns the gap list and cut list; the **parent** runs these two interactions, because a background subagent cannot prompt the user.

#### Interaction 1 — Close gaps (free text)

Work the gap list from the recruiter review using the gap-closing loop in `shared/references/match-scoring.md`. For each criterion graded Does-not-Meet or Unknown (especially gaps where a metric or specific evidence is missing):

1. Check `DATA_DIR/profile.md` and `DATA_DIR/job-history.md` for evidence the tailored resume didn't use. If found, weave it into the appropriate bullet and update the resume.
2. If profile has nothing, ask the user one batched set of targeted questions (one per gap), as a normal free-text message. Example:
   ```
   To close 2 gaps the recruiter review flagged:
   1. JD requires "managed teams of 10+". Your resume says "led cross-functional initiatives" but no team size. Have you managed a team of 10+? Where, when, what size, what owned?
   2. JD requires "enterprise B2B SaaS sales". Any direct experience here? Tell me specifics.
   ```
   End the turn and **wait for the user's answers**. Do not mention or include the cut list in this message.
3. If the user has the evidence: add it to the resume AND persist it to `DATA_DIR/profile.md` under the relevant role's **Key Accomplishments** section so future tailorings can use it (reuse Step 5 update pattern).
4. If the user honestly doesn't have it: leave the gap. **Never fabricate.** The accuracy rules above remain binding.

If there are **no gaps**, skip Interaction 1 and go straight to Interaction 2.

#### Interaction 2 — Approve cuts (multiple choice)

**Only after the gap answers from Interaction 1 are applied**, present the recruiter review's cut candidates (dilution bullets) for approval using the **`AskUserQuestion`** tool — one question per cut candidate, so each is a distinct, un-skippable choice:

- `header`: a short chip like `"Bullet 1"`, `"Bullet 2"`.
- `question`: the **verbatim bullet** plus the one-line "why it hurts" from `coverage.md`.
- `multiSelect: false`.
- **Options (exactly two):**
  - `"Cut (Recommended)"` — description: the recruiter review flagged this bullet as dilution; removing it is recommended.
  - `"Keep"` — description: leave the bullet as-is in the resume.

`AskUserQuestion` allows at most **4 questions per call**. If there are more than 4 cut candidates, issue additional `AskUserQuestion` calls in batches of 4.

Apply each result: `Cut` → remove the bullet; `Keep` → leave it. Never cut a bullet that proves a requirement — if such a bullet was flagged, default to keeping it. If there are **no cut candidates**, skip Interaction 2 entirely.

Re-score after revision and rewrite `DATA_DIR/jobs/[folder]/coverage.md` with the updated determinations, percentages, and remaining dilution candidates (if any).

Then present the final resume to the user:

```
Here's your tailored resume for [Role] at [Company].

**Key changes I made:**
- [What was reordered/emphasized and why]
- [What bullets were rewritten and why]
- [What was added from your work history]

**Match:** [X/Y must-haves met (Z%)] — see coverage.md. [Note any remaining gap.]

**The narrative:** [2-3 sentence pitch for why you're the right person]

The resume is saved to: DATA_DIR/jobs/[folder]/resume.md
```

### Step 3e: Generate DOCX

After the markdown resume is finalized, produce a `.docx` per `shared/references/docx-output.md`:

1. Build `DATA_DIR/jobs/[folder]/resume.data.json` from the markdown sections.
2. Resolve template: `DATA_DIR/templates/resume-template.docx` if present, otherwise `--no-template`.
3. Run `python3 <plugin>/shared/scripts/render_docx.py` to produce `[First Last] - [Role] - [Company].docx` in the job folder.
4. Report the file path to the user. If the script printed `Template render failed (...); falling back to ATS-safe builder`, the user's `resume-template.docx` is broken — tell them the output used the default layout (not their template) and to re-run `/applicant:setup` Step 4.5 to rebuild and verify the template.

### Step 4: Iterate

Ask if the user wants to adjust anything:
- Tone (more technical, more strategic, more metrics-heavy)
- Emphasis (highlight certain roles or skills more)
- Length (condense to 1 page, expand detail in certain areas)
- Specific bullet points to rephrase

Apply changes and re-save (re-score and rewrite `coverage.md`, and re-render docx if content changed).

### Step 5: Update Profile (ALWAYS)

**Every time the user corrects a factual detail**, update `DATA_DIR/profile.md` immediately:
- Business model corrections (e.g., "Applicant is B2C, not B2B")
- Scope corrections (e.g., "I had revenue targets, not P&L ownership")
- Responsibility corrections (e.g., "I didn't manage candidate workflows")
- Any other clarification about roles, teams, or accomplishments

This prevents the same mistakes on future resumes. If the profile is still a blank template, create a new one with whatever the user has told you so far. Use the structure from `shared/templates/profile.md` but fill in only what you know for certain.

---

## Response Format

Structure user-facing output with these sections:

1. **Tailored Resume** — the full resume text
2. **Tailoring Notes** — key changes made (reordered bullets, rewritten sections, added content from profile) and the narrative pitch
3. **What's Next** — suggest iterating on tone/emphasis, or writing a cover letter with `/applicant:cover-letter`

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
