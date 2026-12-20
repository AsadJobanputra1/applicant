# Prerequisites by Skill

Check that required data files exist before proceeding. If any required file is missing, show the failure message and stop.

## Required Files

| File | setup | job-search | tailor-resume | cover-letter | network-scan | apply |
|------|:-----:|:----------:|:------------:|:------------:|:------------:|:-----:|
| `DATA_DIR/resume/*` | — | Required | Required | Required | Required | Required |
| `DATA_DIR/preferences.md` | — | Required | — | — | Required | — |
| `DATA_DIR/profile.md` | — | — | Recommended | Recommended | — | — |
| `DATA_DIR/linkedin-contacts.csv` | — | — | — | — | Required | — |
| `DATA_DIR/application-data.md` | — | — | — | — | — | Created if missing |

## Browser

Skills that browse (job-search, network-scan, apply, cover-letter with a URL) need the BrowserOS neo MCP server (`mcp__browseros-neo__*`). See `shared/references/browser-setup.md`.

## Failure Messages

- **Browser not connected**: "Start BrowserOS neo and run `claude mcp add --transport http --scope user browseros-neo http://127.0.0.1:9010/mcp`, then restart the session."
- **Resume missing**: "Run `/applicant:setup` first to upload your resume."
- **Preferences missing**: "Run `/applicant:setup` first to configure your resume and preferences."
- **LinkedIn contacts missing**: "No LinkedIn contacts found. Run `/applicant:setup` and import your contacts first."
- **Profile missing (tailor-resume)**: Warn that the resume will be based only on resume text and may require more corrections. Recommend running `/applicant:setup interview` first. Allow the user to proceed if they choose.
- **Profile missing (cover-letter)**: Warn that the cover letter will be based only on the resume. Recommend running `/applicant:setup interview` first. Proceed anyway.
