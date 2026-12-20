#!/usr/bin/env bash
#
# Deterministic, no-API tests for the tailoring scripts: fact_check.py,
# keyword_score.py and compare_candidates.py, using the fictional Jordan Tester.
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

echo
[ "$fail" -eq 0 ] && c_green "All $pass checks passed" || { c_red "$fail failed, $pass passed"; exit 1; }
