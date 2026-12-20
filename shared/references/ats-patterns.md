# ATS Navigation Patterns

Browser automation patterns (BrowserOS neo) for the major Applicant Tracking Systems. Findings from live testing on real application forms.

## Greenhouse

**Embedding**: Cross-origin iframe (`id="grnhse_iframe"`) hosted at `job-boards.greenhouse.io`.

**MCP tool access**: `snapshot` and `act` cannot see inside the cross-origin iframe. Only `run` (or `evaluate_in_page`) can extract information from the host page.

**URL pattern**:
- Iframe src: `https://boards.greenhouse.io/embed/job_app?for={boardToken}&token={jobId}`
- Direct form URL: `https://job-boards.greenhouse.io/embed/job_app?for={boardToken}&token={jobId}`
- Extract tokens via JS: `document.getElementById('grnhse_iframe').src` → parse with `new URL()` then `.searchParams.get('for')` / `.searchParams.get('token')`

**Workaround**: Navigate directly to the Greenhouse form URL using the extracted board/job tokens. This loads the form as a top-level page where `snapshot` and `act` work normally.

**Token extraction** (security filter blocks full URLs — extract params individually):
```javascript
const iframe = document.getElementById('grnhse_iframe');
const url = new URL(iframe.src);
JSON.stringify({
  boardToken: url.searchParams.get('for'),
  jobToken: url.searchParams.get('token')
});
```

**Standard fields**: First Name*, Last Name*, Email*, Phone*, Resume/CV* (file upload), Cover Letter (file upload), Location (City)*, Country Code* (dropdown), LinkedIn Profile, How did you hear?* (dropdown), EEO section, work authorization questions, privacy policy checkbox, Submit button.

**Apply button text**: "Apply for this job" (on the job posting page, outside the iframe).

---

## Lever

**Embedding**: NO iframe. Form renders natively on `jobs.lever.co`.

**MCP tool access**: `snapshot` and `act` (including `fields[]` batch fill) work directly. This is the most automation-friendly ATS.

**URL pattern**:
- Job posting: `https://jobs.lever.co/{company}/{jobUUID}`
- Application form: `https://jobs.lever.co/{company}/{jobUUID}/apply`
- Navigation: Click "APPLY FOR THIS JOB" button on posting, or append `/apply` to the posting URL.

**Standard fields**: Location* (combobox with GUID values), Resume/CV* (file upload via "ATTACH RESUME/CV" button), Full name*, Pronouns (checkboxes), Email*, Phone, Current location*, Current company, LinkedIn URL, Twitter URL, GitHub URL, Portfolio URL, Other website, custom company-specific sections (e.g. visa sponsorship, acknowledgements), Additional Information textarea (cover letter), EEO survey, Submit button.

**Apply button text**: "APPLY FOR THIS JOB" (all caps, on the job posting page).

---

## Workday

**Embedding**: NO iframe. Redirects to a separate Workday-hosted domain.

**MCP tool access**: `snapshot` works — buttons, textboxes, and dropdown buttons are visible with refs. Scroll and re-snapshot to capture all fields on a long page. If a radio button is missing from the snapshot, use `grep` for its label or click it with `run`.

**URL pattern**:
- Careers page (company-branded): `https://jobs.{company}.com/jobs/job/{jobId}-{slug}/`
- Workday application: `https://{company}.wd{N}.myworkdayjobs.com/en-US/EXT/job/{location}/{title}_{jobId}/apply`
- Apply Manually: append `/applyManually` to the apply URL
- Autofill with Resume: append `/autofillWithResume` to the apply URL

**Landing page**: Clicking "Apply Now" on the careers page opens a new tab on `*.myworkdayjobs.com` with three options:
1. **Autofill with Resume** (primary button)
2. **Apply Manually**
3. **Use My Last Application**

**Multi-step wizard** (6 pages after auth):
1. My Information
2. My Experience
3. Application Questions
4. Voluntary Disclosures
5. Self Identify
6. Review

**Account**: Workday may require an account before the wizard starts. The account-creator agent prepares the sign-up and the user handles credentials, one-time codes and captchas (`request_human_help`). Fill the wizard only after sign-in.

**Navigation**: "Save and Continue" button at bottom of each page. Clicking it with empty required fields shows an "Errors Found" box listing all missing fields with clickable links. The button becomes greyed out during validation.

**Page 1 — My Information fields** (order top to bottom):
1. How Did You Hear About Us?* — hierarchical dropdown with categories (e.g. "Job Board/Job Posting", "Social Media/Internet") and sub-options. Opens as a popup list; also has a Search textbox for filtering. Appears as `textbox "Search"` in `snapshot`.
2. Have you previously worked for this organization?* — Yes/No radio buttons. may be missing from `snapshot`; find it with `grep` or click it with `run`.
3. Country* — button dropdown, pre-filled "United States of America". Appears as `button "Country United States of America Required"` in `snapshot`.
4. **Name section**: First Name* (textbox with suggestions button), Last Name* (textbox).
5. **Address section**: Address Line 1, City, State (dropdown "Select One"), Postal Code. All optional on this Gartner form.
6. **Email Address** — read-only, pre-filled from Workday account.
7. **Phone section**: Phone Device Type* (dropdown "Select One Required"), Phone Number* (textbox).

**Dropdown interaction pattern**: Workday dropdowns are `button` elements that open popup panels. For the "How Did You Hear About Us?" field, clicking reveals a hierarchical list where each category has a `>` arrow for sub-options, plus a Search textbox at the bottom. For simple dropdowns like "State" or "Phone Device Type", clicking the button opens a panel with options.

---

## UKG / UltiPro

**Embedding**: NO iframe. Redirects to `recruiting.ultipro.com` (or `*.ukg.com`) hosted pages.

**Notes**: Multi-step form similar to Workday; some tenants require an account or email verification (user handles codes). Pages are JavaScript-heavy: `snapshot` after each step, and wait for text before acting. Dropdowns are custom widgets: click, then pick the option from the new snapshot.

---

## Oracle HCM (Oracle Recruiting Cloud)

**Embedding**: NO iframe. Hosted at `*.oraclecloud.com/hcmUI/CandidateExperience/...`.

**Notes**: Single-page-app wizard; refs change often, so re-snapshot after every action. Often asks to create an account or sign in with email and a one-time code (user handles it). Resume upload is a file input: use `upload`. Dropdowns are custom listboxes; type to filter, then select.

---

## Automation Strategy Summary

| Feature | Greenhouse | Lever | Workday |
|---------|-----------|-------|---------|
| Iframe | Yes (cross-origin) | No | No |
| `snapshot` works | No (needs workaround) | Yes | Yes |
| `act` fill works | No (needs workaround) | Yes | Yes (after auth) |
| Auth required | No | No | Yes (account) |
| Form type | Single page | Single page | Multi-step wizard |
| Apply button | "Apply for this job" | "APPLY FOR THIS JOB" | "Apply Now" → landing page |
| Difficulty | Medium | Easy | Hard |

**Recommended approach by ATS**:
- **Lever**: Direct form filling via `act` `fields[]` with refs from `snapshot`. Most straightforward.
- **Greenhouse**: Extract iframe tokens → navigate to direct form URL → fill fields. Requires extra navigation step.
- **Workday**: Account creation/sign-in is handled with the user (account-creator agent). Then fill the multi-step wizard across 5 pages + review. Scroll and re-snapshot on each page to discover all fields. Use validation errors ("Save and Continue" with empty fields) to discover all required fields on a page.
