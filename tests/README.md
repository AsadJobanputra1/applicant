# Tests

Test harness for the `applicant` plugin. Everything runs against an isolated
**sandbox** (`tests/sandbox/.applicant`) — never your real `~/.applicant`. The
scripts refuse to touch `~/.applicant`.

## Layout

```
tests/
  fixtures/            # test data: resume.md, resume.docx (built), preferences.md,
                       #   profile.md, application-data.md, posting.md,
                       #   linkedin-contacts.csv, resume-template.map.json
  _lib.sh              # shared paths + the ~/.applicant guard
  clear-applicant.sh   # wipe the sandbox .applicant
  seed-applicant.sh    # populate the sandbox from fixtures
  run-script-tests.sh  # deterministic .docx pipeline tests (no API)
  run-skills.sh        # run skills via headless Claude + check artifacts
  sandbox/             # runtime working dir (gitignored)
  results/             # per-skill claude logs (gitignored)
```

## Quick start

```bash
# 1. Deterministic pipeline tests — no API, run these on every script change:
tests/run-script-tests.sh

# 2. Reset / seed the sandbox by hand if you want to poke at it:
tests/clear-applicant.sh --skeleton
tests/seed-applicant.sh

# 3. See what the skill runner would do (no API calls):
tests/run-skills.sh

# 4. Actually run the offline skills through headless Claude:
tests/run-skills.sh --live
tests/run-skills.sh --live tailor-resume score-match --model claude-haiku-4-5
```

## What's covered

`run-script-tests.sh` (no API) proves the docx pipeline end to end: `--inspect`
surfaces the Heading-2 summary, the bug reproduces (warning + verify FAIL), the
fixed map passes verification, the rendered output has a body-styled summary with
all jobs expanded (bold title / normal meta), and the `--no-template` fallback is
unchanged.

`run-skills.sh --live` runs the offline-capable skills in a seeded sandbox with
browser + web tools disallowed, then checks each produced its artifacts:

| Skill           | Artifact checked                                   |
|-----------------|----------------------------------------------------|
| setup-template  | `templates/resume-template.docx` + verify PASS     |
| tailor-resume   | `jobs/<job>/resume.md` + a `.docx`                  |
| cover-letter    | `jobs/<job>/cover-letter.md`                        |
| score-match     | `jobs/<job>/coverage.md`                            |

**Manual** (need a live browser/service, not automated): `apply`, `job-search`,
`network-scan`, `jobsearch-telegram`.

## Notes

- `--live` uses `claude -p --dangerously-skip-permissions` scoped to the sandbox.
  It uses your Claude Code auth and may incur cost. Browser/web tools are disabled
  so the runs stay local; the prompts point each skill at the pre-seeded local
  posting (`jobs/acme-data-2026-06-24/posting.md`).
- Test identity is a fictional "Jordan Tester" so test artifacts never mix with
  your real data.
- Requires `pip3 install docxtpl python-docx` for the docx scripts.
