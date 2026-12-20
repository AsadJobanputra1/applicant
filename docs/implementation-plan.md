# Applicant plugin: implementation plan

Status board for the 2026 rework. Update the checkboxes and the decisions log as work lands, so any session can pick up where the last one stopped.

## Objectives

1. **Faster tailoring.** One tailoring pass and one fact check replace the draft, critique, recruiter review and triple scoring. Target: under 3 minutes and at most 2 question rounds per job.
2. **A score worth trusting.** A deterministic keyword coverage score plus requirement coverage, with the baseline stored next to the result, computed the same way every run.
3. **No invented facts.** A script checks every company, title, date, degree and number in a tailored resume against the master profile. New claims need the user's approval and are saved to the profile.
4. **Nothing the user says is lost.** Every answer given during setup, tailoring or applying is saved to the applicant's data before the run ends.
5. **Focused agents.** Skills coordinate; agents with their own context do one stage each.
6. **A second opinion.** JobEasyApply's MCP tailors and scores in parallel, and the user sees both versions side by side.
7. **Safe applying.** Legal terms, consents and submissions always ask. Works with BrowserOS neo.

## Target architecture

```
skills/ (coordinators: what runs, where the user is asked)
  setup          -> profile-builder
  tailor-resume  -> posting-reader -> [tailor || jobeasy-runner] -> fact-check -> scorer -> compare -> render
  apply          -> account-creator/verifier -> form-filler (per page) -> save answers
agents/ (one stage each, own context)
  profile-builder, posting-reader, tailor, scorer, jobeasy-runner, form-filler,
  account-creator, account-verifier
shared/scripts/ (deterministic)
  fact_check.py, keyword_score.py, render_docx.py, save_answers (or a documented edit rule)
DATA_DIR/
  master.json      single source of truth for the candidate
  application-data.md   reusable form answers
  jobs/<slug>/     posting.json, tailored.json, comparison.md, resume.docx, applied.md
```

## Phases

### Phase 1: stop losing data, ask before consenting
- [x] Rule in setup, tailor-resume, apply: save each user answer immediately; show a "saved to profile" list at the end of a run.
- [x] apply: arbitration, terms, AI-transcription and SMS consents are asked, never defaulted.
- [x] env resolution prints the data directory in use and stops if it differs from the applicant named in the request.
- Done when: a full apply run leaves every answered question in `application-data.md` or `master.json`.

### Phase 2: master profile and fact check
- [-] `master.json` schema (dropped: owner chose markdown only; `profile.md` + `resume/base.data.json` instead) (roles, client projects, metrics with source, certifications, education, skills, claims with provenance and confirmation date).
- [x] `profile-builder` agent: resumes and interview answers to `master.json`; lists conflicts for the user.
- [x] `shared/scripts/fact_check.py`: tailored resume vs `master.json`; reports unknown employers, titles, dates, degrees, numbers.
- [-] Migrate to `master.json` (dropped with the above)
- Done when: fact_check flags an invented number and passes a faithful resume.

### Phase 3: tailoring pipeline
- [x] `posting-reader` agent: URL or text to `posting.json` (title, company, must-haves, nice-to-haves, keywords by category).
- [x] `shared/scripts/keyword_score.py`: keyword coverage %, matched and missing by category.
- [x] `tailor` agent: one pass, `master.json` + `posting.json` to `tailored.json` with evidence per requirement and a gap list.
- [x] `scorer` agent: requirement coverage plus keyword score, for baseline and tailored.
- [x] `jobeasy-runner` agent: calls `tailor_resume_sections` and `score_resume_ats`, maps output to `tailored.json` shape.
- [x] `comparison.md`: native vs JobEasyApply, scores, fact-check flags, time.
- [ ] Render docx from `tailored.json`; better default design.
- [x] tailor-resume skill rewritten as a short coordinator.
- Done when: one job goes from URL to comparison and docx in under 3 minutes with at most 2 question rounds.

### Phase 4: applying
- [x] apply browser steps for BrowserOS neo (snapshot, act, upload, request_human_help).
- [x] `form-filler` agent: one page at a time; saved answers first, asks for the rest, returns new answers to save; never answers essay questions on its own.
- [x] Wire `account-creator` and `account-verifier` into apply.
- [ ] Per-site field memory (optional, after the above works).

### Phase 5: tests and measurement
- [x] Fixtures: master.json, posting, faithful and fabricated tailored resumes.
- [x] Tests for fact_check.py and keyword_score.py.
- [x] Record time and question rounds per run in `jobs/<slug>/run.json`.
- [ ] Trim old prompts: remove repeated MANDATORY lists, keep one rules section.

### Phase 6: dashboard and run debugger (2.1.0)
- [x] `shared/scripts/trace.py`: append step events to `JOB/trace.jsonl` (run, step, status, agent, model, inputs, outputs, note, data).
- [x] `shared/references/run-trace.md`: which events tailor-resume and apply write; form-filler returns a source per value.
- [x] `shared/scripts/build_dashboard.py`: one local HTML page with Applications, Answers, Profile, Runs (comparison, coverage, timeline) and Patterns tabs. Standard library only.
- [x] `/applicant:dashboard` skill: build and open; `mark <job> <status>` updates `applied.md`.
- [x] `applied.md` Status starts with Submitted, Interview, Offer, Rejected or Withdrawn.
- [x] Tests: trace events, dashboard tabs, HTML escaping (tests/run-tailor-script-tests.sh, 11 checks).
- [ ] Live check: one tailoring run and one application write a full trace.
- Later: a local server version that can edit answers and statuses.

## Decisions log

| Date | Decision |
|---|---|
| 2026-12-19 | JobEasyApply MCP runs in parallel; owner accepts that resume text is sent to it. |
| 2026-12-19 | Several question rounds are fine; batch per stage or per form page. |
| 2026-12-19 | Account creation and passwords stay with the user; agents hand off. |
| 2026-12-20 | Markdown stays the source of truth (`profile.md`, `application-data.md`); `resume/base.data.json` is the structured copy for scoring. |
| 2026-12-20 | JobEasyApply receives the base resume, not the profile. |
| 2026-12-20 | Winner = highest local keyword score among versions with no unverified facts; all versions and a run log kept for later study. |
| 2026-12-20 | Tailor agent runs on Opus; other agents Sonnet/Haiku. |
| 2026-12-20 | Fact check trusts sources in order: user this run, profile.md, confirmed claims, application-data.md, resumes newest first. Contradictions are flagged as conflicts. |
| 2026-12-20 | JobEasyApply MCP ships in the plugin's `.mcp.json`. |
| 2026-12-20 | Recruiter review becomes an on-request "deep review". |
| 2026-12-20 | Tag `v1.0` marks the version before this rework (bf1ecfb). |
| 2026-12-20 | Dashboard is a generated static page in `DATA_DIR` (private, no server); the coordinating skill writes the trace, not the agents. |

## Open questions
- Release: version 2.0.0 (v1.2.0 already existed). Tag `v2.0.0` after a live tailor-resume run with the new agents works.
- Not yet tested live: the form-filler and account agents on a real form.
- Remaining: better default .docx design; trimming repeated rules in cover-letter, job-search, network-scan; per-site field memory.

## Live test results

**2026-12-20, Technical Program Manager at UiPath (Ashby)**: 592 s wall clock including one round of 11 questions; about 4 minutes of agent time before questions.

| Version | Keyword | Must-haves (blind) | JobEasyApply ATS | Unverified facts |
|---|---|---|---|---|
| base | 21.6% | 69% | 78 | 0 |
| jobeasy | 32.4% | 75% | 78 | 2 |
| native, first pass | 48.6% | 81% | 75 | 0 |
| native, after answers | 67.6% | 100% | 88 | 0 |

Findings applied:
- JobEasyApply's tailor reports its own before/after (68 to 92) that its scorer does not confirm; its rewrite added unsupported tools and outcomes. Its scores vary a few points between identical calls.
- The biggest gain came from the user's answers, not the first draft: ask gap questions early.
- Ashby pages need the browser or the public posting API; `read` returned nothing, `evaluate_in_page` worked.
- Fact check needed to separate title qualifiers in brackets and to match skills by key-word stems.
- Agents run without the plugin installed by passing the agent file as instructions to a general-purpose subagent; the installed plugin must be updated before the skill text changes reach `/applicant:tailor-resume`.

**2026-12-20, apply to UiPath (Ashby) with form-filler**: one page, filled by the agent in about a minute; 4 consent questions and 1 per-employer question asked in one round; submitted after the user's yes.
- Direct `snapshot` calls can return metadata only; use `run` with `page.snapshot()`.
- Ashby yes/no questions appear as bare "Yes"/"No" buttons in order; read labels from page text.
- Sticky headers hide fields in full-page screenshots; verify values from the snapshot.
