# Ashby-Style Match Scoring

How to score a resume against a job description the way modern AI-assisted application review (Ashby's AI-Assisted Application Review, in particular) actually evaluates it.

**This is different from `fit-scoring.md`.** That file scores how well a *job* fits the candidate's preferences (used during job-search). This file scores how well a *candidate's resume* fits a job's criteria (used during tailor-resume and apply).

## How Ashby evaluates (the model we mirror)

Verified from Ashby's 2024-09-10 release post:

1. **Recruiters define criteria** in the Ashby job settings — capability statements derived from the JD's must-haves, not keyword lists.
2. The AI parses each resume and, **per criterion**, returns one of:
   - **Meets** — found explicit evidence in the resume text
   - **Does not Meet** — searched and found no evidence
   - **Unknown** — could not determine
   - **Skipped** — resume unreadable
3. Each determination includes **citations** — the exact resume sentence(s) the AI used as evidence.
4. Recruiters filter the candidate list to **"meets all must-haves"** and review those first; everyone else is reviewed cursorily or rejected.
5. **PII is redacted before the AI sees the resume.** Evidence has to be in the experience text — name, photo, links don't count.

Implications for our scoring:

- **Outcome-based, not keyword-based.** A resume with "Python, ML, SQL" gets 0 credit on "has shipped an ML model to production"; a bullet that says "shipped a fraud-detection model serving 10M requests/day" gets full credit.
- **Binary per criterion** — there is no partial credit in Ashby's filter. Either you meet a must-have or you don't.
- **Unknown is a loss.** If the evidence is buried, ambiguous, or implicit, the AI marks Unknown and you fail the "meets all must-haves" filter the same as if you'd had nothing.
- **Explicit citation matters.** Every must-have needs an unambiguous, quotable sentence in the resume.

## Scoring procedure

### 1. Extract criteria from `posting.md`

Read the job posting and write down what a recruiter would type into Ashby's criteria field. Each criterion is:

- A specific capability or outcome statement (not a keyword).
- Either **Must-Have** (responsibilities, hard requirements) or **Nice-to-Have** (preferred quals, bonus skills).
- Phrased so a "Yes/No, with evidence" answer is possible.

Good criteria:
- "Has shipped an AI/ML product to production at scale"
- "Has managed engineering or product teams of 5+ people"
- "Has B2B SaaS experience selling to enterprise customers"
- "Has led 0→1 product launches"

Bad criteria (too keyword-ish or too vague):
- "Knows Python"
- "Strong communication skills"
- "Cultural fit"

Aim for 4–8 must-haves and 3–5 nice-to-haves. More than that and the filter becomes unrealistic; fewer and you can't differentiate candidates.

### 2. Grade the resume

For each criterion, search the resume text (only — not the profile, not the cover letter) for evidence. Mentally redact the candidate's name and contact line first; that's not evidence.

Assign:

| Determination | Meaning |
|---|---|
| **Meets** | An explicit, unambiguous sentence in the resume directly supports this criterion. Quote it. |
| **Does not Meet** | Resume covers the relevant experience area but contradicts or lacks this specific capability. |
| **Unknown** | Adjacent experience suggests it's plausible, but no explicit evidence. |

Record the evidence quote (the actual sentence from the resume) and a one-line gap note when not Meets.

**Relevance is binary.** Once you have mapped bullets to criteria, every bullet falls into one
of two groups. A bullet that provides evidence for a requirement (must-have or nice-to-have) is,
by definition, relevant — it is a requirement-proving bullet. A bullet that proves no criterion
AND does not reinforce the core narrative is a **dilution candidate**: present, but creating
doubt (e.g., individual-contributor or tactical detail in a leadership resume). The two groups
are mutually exclusive — never flag a requirement-proving bullet as dilution. Dilution
candidates are recorded for the user to approve removal; they are never cut silently.

### 3. Write the coverage file

The single scoring artifact is `coverage.md`. It maps each requirement to the resume bullet
that provides evidence for it (or records the gap), reports the must-have %, and ends with a
**Recommendations / Feedback** section. There is no separate scorecard file — this replaces it.

The **Evidence bullet** column must quote the exact bullet from the resume that proves the
criterion (verbatim), not a paraphrase. If nothing proves it, leave it blank and fill the Gap.

```markdown
# Coverage — [Role] at [Company]

**Must-Have Match: X/Y (Z%)**  ← this is the filter you must pass
**Overall Match: P% (must-haves weighted 2x)**
**Resume scored: [tailored | base]**

## Coverage Map
| # | Requirement | Must/Nice | Determination | Evidence bullet (verbatim) | Gap |
|---|---|---|---|---|---|
| 1 | Has shipped an AI/ML product to production at scale | Must | Meets | "Architected CampusMind.ai serving 4 universities and 60k students" | — |
| 2 | Has managed engineering teams of 10+ | Must | Unknown | — | Resume says "led teams" without size — needs an explicit number |
| 3 | Familiarity with vector databases | Nice | Meets | "Built RAG search on Pinecone over 2M docs" | — |

## Dilution / Cut Candidates
Bullets that are present but hurt the 7-second scan — off-level, off-domain, or doubt-creating,
and proving no requirement. **These require user approval before removal — never cut silently.**
Leave the table empty (or omit) if there are none.

| Bullet (verbatim) | Why it hurts | Recommended action |
|---|---|---|
| "Personally fixed 200 production bugs in the payments service" | IC/tactical detail in a VP-level resume; signals wrong altitude and proves no requirement | Cut |
| "Wrote unit tests for the onboarding flow" | Task-completion detail with no bearing on any criterion | Cut |

## Recommendations / Feedback
Prioritized, concrete suggestions for improving the resume (this is where the recruiter
review in `tailor-resume` writes its findings):

1. **[High]** Add a team-size metric to the [Role] bullet to close must-have #2.
2. **[Med]** Lead the [Company] section with the AI/ML bullet — it proves the top must-have but is currently third.
3. **[Low]** Tighten the summary; it buries the strongest signal.
```

Save to `DATA_DIR/jobs/[folder]/coverage.md`.

### 4. Gap-closing loop (mandatory before finalizing)

For each criterion graded **Does not Meet** or **Unknown**:

1. Check `profile.md` and `job-history.md` for evidence not yet on the resume. If found, surface it (and update the tailored resume).
2. If profile has nothing, ask the user a targeted question:
   - "The JD requires *managing teams of 10+*. Have you done this? Tell me where, when, the team size, and what you owned."
   - "The JD asks for *enterprise B2B SaaS sales experience*. Does any of your work history apply? Specifics please."
3. If the user has the evidence: add it to the resume in the appropriate bullet, **and** persist it to `profile.md` under the relevant role's **Key Accomplishments** section (so future tailorings can use it).
4. If the user genuinely does not have the evidence: leave it as Does not Meet. **Do not fabricate.** The accuracy rules in `tailor-resume/SKILL.md` are binding.

### 5. Re-score after revision

Run grading again on the revised resume and rewrite `coverage.md` with the new
determinations, evidence bullets, and percentages. Show the user before → after numbers:

```
Match improved: 50% → 83% must-haves (4/6 → 5/6). 1 remaining gap.
```

### 6. Decision point

- **All must-haves Meet (100%)** — strong application, proceed.
- **Most must-haves Meet (>80%)** — proceed but flag the gap to the user.
- **Multiple must-haves Does-not-Meet/Unknown (<80%)** — tell the user honestly: "You won't pass the meets-all-must-haves filter. Apply anyway? Or skip and find better-fit roles?"

## Anti-patterns to avoid

- **Keyword stuffing.** Adding "managed teams of 10+" to a Skills section does not constitute evidence. Evidence is a bullet under a role with context.
- **Fabricating numbers.** If the user said "5–7" people, write 5–7, not 10. If they're not sure, ask.
- **Inferring from job title alone.** "Director" doesn't prove management; the bullets must.
- **Counting cover letter content.** Ashby evaluates the *resume*. Cover letter is read separately and weighted less.
- **Treating Nice-to-Haves as filters.** They differentiate among candidates who already meet the must-haves; missing a few is fine if must-haves are strong.
