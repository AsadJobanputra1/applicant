#!/usr/bin/env bash
#
# Deterministic, no-API tests for the .docx pipeline (make_template / verify_template
# / render_docx). Proves the heading-font bug is caught and fixed. Run this on every
# change to shared/scripts — it needs only python3 + docxtpl + python-docx.
#
# Usage: tests/run-script-tests.sh
#
. "$(cd "$(dirname "$0")" && pwd)/_lib.sh"

python3 -c "import docx, docxtpl" 2>/dev/null \
  || die "missing deps. Run: pip3 install docxtpl python-docx"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
pass=0; fail=0
ok()   { c_green "  PASS: $*"; pass=$((pass+1)); }
bad()  { c_red   "  FAIL: $*"; fail=$((fail+1)); }

c_bold "Building fixture resume.docx"
python3 "$FIXTURES_DIR/make_resume_docx.py" "$WORK/resume.docx" >/dev/null
ok "built resume.docx"

c_bold "1) --inspect emits paragraph+style JSON"
python3 "$SCRIPTS_DIR/make_template.py" --inspect "$WORK/resume.docx" > "$WORK/inspect.json"
if python3 -c "import json,sys; d=json.load(open('$WORK/inspect.json')); sys.exit(0 if any(x['style']=='Heading 2' for x in d) else 1)"; then
  ok "inspect shows the summary authored as Heading 2 (bug source present)"
else
  bad "inspect did not surface the Heading 2 summary"
fi

c_bold "2) bug repro: mapping summary without a style override warns + fails verify"
python3 -c "
import json
m=json.load(open('$FIXTURES_DIR/resume-template.map.json'))
for r in m['replacements']:
    r.pop('style', None)
json.dump(m, open('$WORK/bug-map.json','w'))
"
if python3 "$SCRIPTS_DIR/make_template.py" --map "$WORK/resume.docx" "$WORK/tpl_bug.docx" "$WORK/bug-map.json" 2>"$WORK/bug.stderr" >/dev/null; then
  grep -q "WARNING" "$WORK/bug.stderr" && ok "build warned about content on a Heading style" \
    || bad "expected a WARNING about the Heading-styled summary"
fi
if python3 "$SCRIPTS_DIR/verify_template.py" "$WORK/tpl_bug.docx" --type resume >/dev/null 2>&1; then
  bad "verify should FAIL on the buggy template but passed"
else
  ok "verify FAILs on the buggy template (bug reproduced)"
fi

c_bold "3) fixed map: build + verify pass"
python3 "$SCRIPTS_DIR/make_template.py" --map "$WORK/resume.docx" "$WORK/tpl.docx" \
  "$FIXTURES_DIR/resume-template.map.json" 2>"$WORK/fix.stderr" >/dev/null
grep -q "WARNING" "$WORK/fix.stderr" && bad "fixed map should not warn" || ok "fixed map builds with no warnings"
if python3 "$SCRIPTS_DIR/verify_template.py" "$WORK/tpl.docx" --type resume > "$WORK/verify.out" 2>&1; then
  ok "verify_template PASSes (summary not heading, bullets list, jobs expand)"
else
  cat "$WORK/verify.out"; bad "verify_template FAILed on the fixed template"
fi

c_bold "4) render with sample data: summary renders as body, all jobs expand"
python3 "$SCRIPTS_DIR/render_docx.py" "$WORK/tpl.docx" "$SCRIPTS_DIR/sample_resume.json" "$WORK/out.docx" >/dev/null
python3 - "$WORK/out.docx" <<'PY' && ok "rendered output: summary is body, 3 jobs, bold title + normal meta" || bad "rendered output checks failed"
import sys
from docx import Document
d = Document(sys.argv[1])
summary = next((p for p in d.paragraphs if p.text.startswith("Product leader")), None)
assert summary is not None and not summary.style.name.startswith("Heading"), "summary is heading/missing"
titles = [p for p in d.paragraphs if "—" in p.text and "(" in p.text]
assert len(titles) == 3, f"expected 3 job titles, got {len(titles)}"
runs = [r for r in titles[0].runs if r.text.strip()]
assert runs[0].bold and not runs[1].bold, "title run should be bold, meta run normal"
PY

c_bold "5) --no-template fallback still builds an ATS-safe doc"
python3 "$SCRIPTS_DIR/render_docx.py" --no-template "$SCRIPTS_DIR/sample_resume.json" "$WORK/nt.docx" >/dev/null
python3 - "$WORK/nt.docx" <<'PY' && ok "--no-template summary is Normal, headings are Heading 1" || bad "--no-template structure wrong"
import sys
from docx import Document
d = Document(sys.argv[1])
summary = next((p for p in d.paragraphs if p.text.startswith("Product leader")), None)
assert summary and summary.style.name == "Normal"
assert any(p.text == "Experience" and p.style.name.startswith("Heading") for p in d.paragraphs)
PY

echo
if [ "$fail" -eq 0 ]; then c_green "script tests: $pass passed, 0 failed"; else c_red "script tests: $pass passed, $fail FAILED"; exit 1; fi
