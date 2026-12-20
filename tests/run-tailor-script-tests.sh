#!/usr/bin/env bash
#
# Deterministic, no-API tests for the tailoring scripts: fact_check.py,
# keyword_score.py, compare_candidates.py, trace.py and build_dashboard.py, using the fictional Jordan Tester.
#
# Usage: tests/run-tailor-script-tests.sh
#
. "$(cd "$(dirname "$0")" && pwd)/_lib.sh"

PY="${PYTHON:-python3}"
T="$FIXTURES_DIR/tailor"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cp -R "$T/data" "$WORK/data"
cp -R "$T/job" "$WORK/job"
pass=0; fail=0
ok()  { c_green "  PASS: $*"; pass=$((pass+1)); }
bad() { c_red   "  FAIL: $*"; fail=$((fail+1)); }

c_bold "1) fact_check passes a faithful resume"
if "$PY" "$SCRIPTS_DIR/fact_check.py" "$WORK/job/candidates/faithful/resume.data.json" --data-dir "$WORK/data" >"$WORK/fc1" 2>&1; then
  ok "faithful resume verified"
else bad "faithful resume flagged: $(cat "$WORK/fc1")"; fi

c_bold "2) fact_check flags invented title and numbers"
"$PY" "$SCRIPTS_DIR/fact_check.py" "$WORK/job/candidates/invented/resume.data.json" --data-dir "$WORK/data" --json >"$WORK/fc2" || true
for fact in '"$40M"' '"30"' 'VP of Product' '"Looker"'; do
  grep -q "$fact" "$WORK/fc2" && ok "flagged $fact" || bad "missed $fact"
done

c_bold "3) keyword_score finds matched and missing terms"
"$PY" "$SCRIPTS_DIR/keyword_score.py" "$WORK/job/posting.json" "$WORK/job/candidates/faithful/resume.data.json" --json >"$WORK/ks"
"$PY" - "$WORK/ks" <<'PYEOF' && ok "Looker missing, SQL and pricing matched, score in range" || bad "keyword_score result: $(cat "$WORK/ks")"
import json, sys
r = json.load(open(sys.argv[1]))
missing = {m["term"] for m in r["missing"]}; matched = {m["term"] for m in r["matched"]}
assert "Looker" in missing and "SQL" in matched and "pricing" in matched, r
assert 50 <= r["score"] < 100, r["score"]
PYEOF

c_bold "4) compare_candidates picks the clean version and logs the run"
"$PY" "$SCRIPTS_DIR/compare_candidates.py" "$WORK/job" --data-dir "$WORK/data" --seconds 90 --question-rounds 1 >/dev/null
"$PY" - "$WORK" <<'PYEOF' && ok "faithful wins despite lower keyword score; log written" || bad "compare result: $(cat "$WORK/job/comparison.json")"
import json, os, sys
w = sys.argv[1]
c = json.load(open(f"{w}/job/comparison.json"))
scores = {v["name"]: v["keyword_score"] for v in c["versions"]}
assert scores["invented"] > scores["faithful"], scores
assert c["winner"] == "faithful" and c["winner_clean"], c
assert os.path.exists(f"{w}/job/resume.md") and os.path.exists(f"{w}/job/resume.data.json")
log = [json.loads(l) for l in open(f"{w}/data/tailoring-log.jsonl")]
assert log[-1]["winner"] == "faithful" and log[-1]["seconds"] == 90
PYEOF

c_bold "5) trace.py appends step events and rejects bad JSON"
J="$WORK/job"
"$PY" "$SCRIPTS_DIR/trace.py" "$J" --run tailor --step posting-reader --status start --agent posting-reader --model sonnet
"$PY" "$SCRIPTS_DIR/trace.py" "$J" --run tailor --step posting-reader --status done --outputs posting.json,posting.md
"$PY" "$SCRIPTS_DIR/trace.py" "$J" --run tailor --step tailor --status start --agent tailor --model opus
"$PY" "$SCRIPTS_DIR/trace.py" "$J" --run apply --step form-page --status info \
  --data '{"page": 1, "fields": [{"label": "Email", "value": "jordan@example.com", "source": "application-data.md"}], "skipped": ["Arbitration agreement"]}'
if "$PY" "$SCRIPTS_DIR/trace.py" "$J" --run tailor --step x --status info --data '{bad' 2>/dev/null; then
  bad "accepted invalid --data"; else ok "invalid --data refused"; fi
"$PY" - "$J/trace.jsonl" <<'PYEOF' && ok "4 events with run, step, status, time" || bad "trace: $(cat "$J/trace.jsonl")"
import json, sys
ev = [json.loads(l) for l in open(sys.argv[1])]
assert len(ev) == 4, len(ev)
assert all({"ts", "run", "step", "status"} <= set(e) for e in ev)
assert ev[1]["outputs"] == ["posting.json", "posting.md"] and ev[3]["data"]["page"] == 1
PYEOF

c_bold "6) build_dashboard.py renders every tab from the data folder"
mkdir -p "$WORK/data/jobs"
mv "$J" "$WORK/data/jobs/acme-2026-01-02"
cat > "$WORK/data/jobs/acme-2026-01-02/applied.md" <<'MDEOF'
# Application Log

- **Date**: 2026-01-02
- **ATS**: Greenhouse
- **Status**: Submitted (confirmation page)
MDEOF
"$PY" "$SCRIPTS_DIR/build_dashboard.py" "$WORK/data" >"$WORK/db.json"
"$PY" - "$WORK" <<'PYEOF' && ok "tabs, job, comparison, unfinished step and form page all shown" || bad "dashboard: $(cat "$WORK/db.json")"
import json, sys
w = sys.argv[1]
info = json.load(open(f"{w}/db.json"))
assert info["jobs"] == 1 and info["traced_jobs"] == 1 and info["runs"] >= 1, info
page = open(f"{w}/data/dashboard.html").read()
for needle in ("id='applications'", "id='answers'", "id='profile'", "id='runs'", "id='patterns'",
               "acme-2026-01-02", "Submitted", "faithful", "Started but never finished",
               "tailor › tailor", "Page 1: 1 fields", "Arbitration agreement", "Looker"):
    assert needle in page, needle
assert "<script>alert" not in page
PYEOF

c_bold "7) build_dashboard.py escapes text it reads"
printf -- '- Evil: <script>alert(1)</script>\n' >> "$WORK/data/application-data.md"
"$PY" "$SCRIPTS_DIR/build_dashboard.py" "$WORK/data" >/dev/null
grep -q '<script>alert(1)' "$WORK/data/dashboard.html" && bad "unescaped script tag" || ok "HTML in data escaped"

echo
[ "$fail" -eq 0 ] && c_green "All $pass checks passed" || { c_red "$fail failed, $pass passed"; exit 1; }
