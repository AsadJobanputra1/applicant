# Saving answers and trusting sources

## Save every answer

Anything the user tells you about the candidate is saved before the run ends, whichever skill asked.

| What the user said | Where it goes |
|---|---|
| Personal details, contact, address, citizenship, work authorization | `DATA_DIR/application-data.md` → Personal Information / Standard Answers |
| Form answers that repeat across employers (notice period, background checks, convictions, accommodation, SMS consent, years of experience, education summary) | `application-data.md` → Custom Answers |
| Job-specific answers (salary given, referral, start date) | `DATA_DIR/jobs/<slug>/applied.md` and, if reusable, Custom Answers with "(per job)" |
| Facts about work history: roles, titles, dates, scope, metrics, tools, clients | `DATA_DIR/profile.md` under the role, with the date it was confirmed |
| New claims the user supplied or approved for a resume | `profile.md` → Confirmed Claims, with date and who confirmed |
| Corrections | Replace the old line in `profile.md`; keep one line noting what it replaced |
| Preferences (roles, location, pay, dealbreakers) | `DATA_DIR/preferences.md` |

Save as soon as the answer arrives, not at the end. When a run finishes, show the user a short **Saved to profile** list of what changed. If nothing changed, say so.

Never save passwords, verification codes or links from email.

## Order of trust for candidate facts

When sources disagree, the higher one wins. Report the conflict to the user; do not settle it silently.

1. What the user said in this run
2. `DATA_DIR/profile.md` (maintained file, most recent edit wins)
3. Confirmed Claims in `profile.md`
4. `DATA_DIR/application-data.md`
5. Files in `DATA_DIR/resume/`, newest first by modified date
6. Anything else (LinkedIn export, old job folders)

A tailored resume may only state facts found in sources 1 to 5. `shared/scripts/fact_check.py` applies this order.

## Consent and legal terms

Never accept on the user's behalf without asking in this run: arbitration agreements, terms and conditions, privacy notices, AI screening or transcription consent, SMS or marketing consent, e-signatures, background-check authorization. Show what the text says in one or two lines and ask. A saved answer from an earlier run (for example "SMS consent: Yes") is a proposal to confirm, not permission.
