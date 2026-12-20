# Setup Verification Checklist

A standalone checklist to confirm an Applicant install is fully working. Run it after
`/applicant:setup`, or any time a skill misbehaves, to isolate whether the problem is
data, Python dependencies, or the browser connection. Step 4.7 of the setup skill points
here.

First resolve `DATA_DIR` per `shared/references/env.md`: it's `./.applicant` if that
exists in the working directory, otherwise `~/.applicant`. The commands below assume
`~/.applicant`; swap in the resolved path if different.

---

## 1. Data files

```bash
ls ~/.applicant/resume/                 # at least one resume file
ls ~/.applicant/preferences.md          # job-search / network-scan need this
ls ~/.applicant/profile.md              # work-history profile (recommended)
ls ~/.applicant/env.md                  # path manifest (written by setup Step 5)
```

**Pass:** `resume/` is non-empty and `env.md` exists. `preferences.md` and `profile.md`
are recommended (some skills warn but still run without them — see
`shared/references/prerequisites.md`).

## 2. Python dependencies

Needed only for `.docx` resume/cover-letter output. Markdown output works without them.

```bash
python3 --version                                   # expect Python 3.x
python3 -c "import docxtpl, docx; print('ok')"      # expect: ok
```

**Fix on failure:**

```bash
pip3 install docxtpl python-docx
```

**Pass:** both commands succeed and the second prints `ok`.

## 3. docx render smoke test

Confirms the render script can actually produce a file. Uses the `--no-template`
(ATS-safe) path so it needs no user template. Canonical command shape from
`shared/references/docx-output.md`:

```bash
# <plugin> = the installed applicant-claude-skills dir (this repo's root)
echo '{"name":"Test User","contact":"City | test@example.com","summary":"Smoke test.","jobs":[],"skills":[],"education":[],"extras":[]}' > /tmp/_verify.json
python3 <plugin>/shared/scripts/render_docx.py --no-template /tmp/_verify.json /tmp/_verify.docx
ls -l /tmp/_verify.docx && rm -f /tmp/_verify.json /tmp/_verify.docx
```

**Pass:** `_verify.docx` is created (non-zero size). If render fails on a bad template,
the script auto-falls back to the ATS-safe builder, so a failure here means a real
environment problem (missing deps from step 2).

## 4. Browser (BrowserOS neo)

Required by `job-search`, `apply`, `network-scan`, and the browser-fetch paths in
`tailor-resume`, `cover-letter`, and `score-match`.

Manual checklist:
- [ ] BrowserOS neo is running and connected to Claude Code (see `shared/references/browser-setup.md`).
- [ ] `claude mcp list` shows `browseros-neo` as connected.

Live check (from within a skill session): call the BrowserOS neo `tabs` tool with action `list`.
- **Pass:** it lists tabs without an error.
- **Fail:** the tools are missing or report `browser session not connected` → follow "If the browser is not connected" in `shared/references/browser-setup.md`.

## 5. Expected result

| Check | Pass criteria |
|-------|---------------|
| Data files | `resume/` non-empty, `env.md` present |
| Python deps | `import docxtpl, docx` prints `ok` |
| docx render | `_verify.docx` produced |
| Browser | BrowserOS neo `tabs` list works |

All four green → every Applicant skill (markdown, `.docx`, and browser-driven) should run.
Greens 1–3 only → markdown and `.docx` work; browser skills will fail until the extension
connects. Greens 1 + 4 only → browser skills work; `.docx` output needs `pip3 install
docxtpl python-docx`.
