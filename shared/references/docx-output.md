# DOCX Output

How to produce a polished `.docx` from a finalized `resume.md` or `cover-letter.md`.

Recruiters and AI review systems (Ashby's AI-Assisted Application Review, in particular) parse the resume text directly. An unreadable/unparseable resume gets every criterion marked **Skipped** in Ashby — meaning rejected by default. The pipeline below produces a machine-parseable, visually consistent document.

## When to generate

- After the user has approved the final `resume.md` in `tailor-resume`.
- After the user has approved the final `cover-letter.md` in `cover-letter`.
- Inside `apply`, before the user uploads the file to the application form.

## Pipeline

1. **Build structured JSON** from the markdown. Map sections explicitly — do not just dump text. Schema (resume):
   ```json
   {
     "name": "Jane Doe",
     "contact": "Austin, TX | jane@example.com | 555-0123 | linkedin.com/in/janedoe",
     "summary": "Two short sentences.",
     "jobs": [
       {
         "title": "Director of Product",
         "company": "Acme",
         "location": "Austin, TX",
         "dates": "2023 — Present",
         "bullets": ["...", "..."]
       }
     ],
     "skills": [{"category": "Product", "items": "Roadmapping, Discovery, ..."}],
     "education": [{"degree": "BSc Computer Science", "school": "U of T", "year": "2008"}],
     "extras": [{"heading": "Patents", "items": ["..."]}]
   }
   ```

   Cover letter schema:
   ```json
   {
     "name": "Jane Doe",
     "contact": "Austin, TX | jane@example.com | 555-0123",
     "date": "March 12, 2026",
     "greeting": "Dear Hiring Manager,",
     "paragraphs": ["...", "..."],
     "closing": "Regards,",
     "signature": "Jane Doe"
   }
   ```

   Save to `DATA_DIR/jobs/[folder]/resume.data.json` (or `cover-letter.data.json`).

2. **Resolve template**:
   - If `DATA_DIR/templates/resume-template.docx` exists (user converted their own .docx in `setup`), use it.
   - Otherwise, render with `--no-template` — the script builds a clean ATS-safe document from scratch.

   Same for cover letters (`cover-letter-template.docx`).

3. **Render** using `shared/scripts/render_docx.py`:
   ```bash
   # With user template (preserves their fonts/styles/layout):
   python3 <plugin>/shared/scripts/render_docx.py \
     "<DATA_DIR>/templates/resume-template.docx" \
     "<DATA_DIR>/jobs/[folder]/resume.data.json" \
     "<DATA_DIR>/jobs/[folder]/[First Last] - [Role] - [Company].docx"

   # No template (ATS-safe default):
   python3 <plugin>/shared/scripts/render_docx.py --no-template \
     "<DATA_DIR>/jobs/[folder]/resume.data.json" \
     "<DATA_DIR>/jobs/[folder]/[First Last] - [Role] - [Company].docx"
   ```

   For cover letters add `--type cover-letter` to the `--no-template` form.

   Dependencies: `pip3 install docxtpl python-docx`. The script prints exact install instructions on ImportError. If the template render itself fails (bad tags, etc.), the script automatically falls back to the ATS-safe builder.

4. **File naming**: `[First Last] - [Role] - [Company].docx` — keeps recruiter inboxes organized.

5. **Present the file path to the user**. For `apply`, attach the `.docx` with the `file_upload` MCP tool (see `browser-setup.md` → Uploading Files). If `file_upload` rejects the path because the data directory isn't shared with the session, fall back to surfacing the path clearly and asking the user to upload it manually.

## Template tag reference (docxtpl)

`{{ name }}`, `{{ contact }}`, `{{ summary }}` — plain substitutions.

`{%p for job in jobs %}` ... `{%p endfor %}` — paragraph-scoped loops. Each iteration becomes its own paragraph, preserving the original paragraph's style. Inside the loop use `{{ job.title }}`, `{{ job.company }}`, `{{ job.dates }}`, etc.

For bullets inside a job:
```
{%p for b in job.bullets %}{{ b }}{%p endfor %}
```
Place the inner `{%p %}` paragraph in your template, styled as a bullet list item.

See https://docxtpl.readthedocs.io/ for full tag syntax.

## ATS safety constraints (applies to ALL templates)

- Single column. **No text boxes, no nested tables in the body** — they break parsers.
- Standard heading text: "Experience", "Skills", "Education". Ashby and similar AIs cite by section heading.
- Use real paragraph styles, not manual spacing hacks.
- No images for content (decorative is fine but don't put text in them).
- Embed standard fonts (Calibri, Arial, Garamond, Helvetica). Avoid exotic fonts that get substituted.
- Keep to 2 pages.
- Save as `.docx`, not `.doc`.
