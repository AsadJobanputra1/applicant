#!/usr/bin/env bash
#
# Run the applicant skills against the test sandbox using headless Claude Code,
# and check each produced the artifacts it should. Each skill runs in a freshly
# seeded sandbox so runs are independent.
#
# Only the offline-capable skills are automated (tailor-resume, cover-letter,
# score-match, plus the setup template-build step). Skills that need a live
# browser or external service (apply, job-search, network-scan, jobsearch-telegram)
# are listed as MANUAL — see the note printed at the end.
#
# Usage:
#   tests/run-skills.sh                 # dry run: print the plan, run nothing
#   tests/run-skills.sh --live          # actually invoke claude for the auto set
#   tests/run-skills.sh --live tailor-resume score-match   # subset
#   tests/run-skills.sh --live --model claude-haiku-4-5     # pick a model
#
# --live runs `claude -p --dangerously-skip-permissions` scoped to the sandbox,
# with browser + web tools disallowed so nothing leaves your machine. It will use
# your Claude Code auth and may incur cost.
#
. "$(cd "$(dirname "$0")" && pwd)/_lib.sh"

AUTO_SKILLS=(setup-template tailor-resume cover-letter score-match)
MANUAL_SKILLS=(apply job-search network-scan jobsearch-telegram)

live=0
model=""
selected=()
while [ $# -gt 0 ]; do
  case "$1" in
    --live) live=1; shift ;;
    --model) model="${2:?}"; shift 2 ;;
    -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
    -*) die "unknown flag: $1" ;;
    *) selected+=("$1"); shift ;;
  esac
done
[ "${#selected[@]}" -eq 0 ] && selected=("${AUTO_SKILLS[@]}")

command -v claude >/dev/null || die "claude CLI not found on PATH"
mkdir -p "$RESULTS_DIR"

# Per-skill prompt. All point at the pre-seeded local posting and forbid network.
prompt_for() {
  case "$1" in
    setup-template)
      echo "Run setup Step 4.5 only: convert resume/resume.docx into templates/resume-template.docx using shared/scripts/make_template.py (--inspect then --map), then run shared/scripts/verify_template.py on it. The resume summary is authored as a Heading 2 style — make sure it renders as body text. Do not start the work-history interview. Do not open a browser or fetch the web." ;;
    tailor-resume)
      echo "/applicant:tailor-resume — the posting is already saved at jobs/acme-data-2026-06-24/posting.md. Use that local posting; do NOT open a browser or fetch the web. Produce the tailored resume.md and .docx in that job folder." ;;
    cover-letter)
      echo "/applicant:cover-letter — write a cover letter for the job already saved at jobs/acme-data-2026-06-24/posting.md. Use the local posting; do NOT open a browser or fetch the web. Save cover-letter.md (and .docx) in that job folder." ;;
    score-match)
      echo "/applicant:score-match — score my resume against the job already saved at jobs/acme-data-2026-06-24/posting.md. Use the local posting; do NOT open a browser or fetch the web." ;;
    *) return 1 ;;
  esac
}

# Per-skill artifact check. Return 0 = pass.
check_for() {
  local job="$DATA_DIR/jobs/acme-data-2026-06-24"
  case "$1" in
    setup-template)
      [ -f "$DATA_DIR/templates/resume-template.docx" ] || { c_red "    no resume-template.docx"; return 1; }
      python3 "$SCRIPTS_DIR/verify_template.py" "$DATA_DIR/templates/resume-template.docx" --type resume >/dev/null 2>&1 \
        || { c_red "    verify_template FAILed"; return 1; } ;;
    tailor-resume)
      [ -f "$job/resume.md" ] || { c_red "    no resume.md"; return 1; }
      ls "$job"/*.docx >/dev/null 2>&1 || { c_red "    no .docx produced"; return 1; } ;;
    cover-letter)
      [ -f "$job/cover-letter.md" ] || { c_red "    no cover-letter.md"; return 1; } ;;
    score-match)
      [ -f "$job/coverage.md" ] || { c_red "    no coverage.md"; return 1; } ;;
  esac
}

run_one() {
  local skill="$1" prompt out rc
  prompt="$(prompt_for "$skill")" || { c_yellow "  (no prompt defined for $skill — skipping)"; return 2; }
  out="$RESULTS_DIR/${skill}.log"

  c_bold "▶ $skill"
  "$TESTS_DIR/seed-applicant.sh" >/dev/null
  if [ "$live" -eq 0 ]; then
    echo "  DRY RUN — would run claude with prompt:"
    echo "    $prompt" | cut -c1-100
    return 0
  fi

  local args=(-p "$prompt" --plugin-dir "$PLUGIN_DIR" --add-dir "$DATA_DIR"
              --dangerously-skip-permissions
              --disallowedTools "mcp__claude-in-chrome__*" "WebFetch" "WebSearch"
              --output-format text)
  [ -n "$model" ] && args+=(--model "$model")

  ( cd "$SANDBOX_DIR" && claude "${args[@]}" ) > "$out" 2>&1; rc=$?
  if [ "$rc" -ne 0 ]; then c_red "  claude exited $rc (see $out)"; return 1; fi
  if check_for "$skill"; then c_green "  PASS ($out)"; return 0; else c_red "  FAIL ($out)"; return 1; fi
}

echo
c_bold "Auto skills: ${selected[*]}"
[ "$live" -eq 0 ] && c_yellow "Dry run (no API calls). Re-run with --live to execute." || true
echo

pass=0; fail=0; skip=0
for s in "${selected[@]}"; do
  if run_one "$s"; then pass=$((pass+1)); else
    rc=$?; [ "$rc" -eq 2 ] && skip=$((skip+1)) || fail=$((fail+1));
  fi
  echo
done

c_bold "MANUAL (need a live browser/service — run by hand):"
for s in "${MANUAL_SKILLS[@]}"; do echo "  - $s"; done
echo "  apply: open a real Greenhouse/Lever form and run /applicant:apply current"
echo "  job-search / network-scan: need web + (network-scan) linkedin-contacts.csv (seeded)"
echo "  jobsearch-telegram: needs a configured Telegram bot"
echo

if [ "$live" -eq 0 ]; then c_yellow "Dry run complete."; exit 0; fi
if [ "$fail" -eq 0 ]; then c_green "skills: $pass passed, $skip skipped, 0 failed"; else c_red "skills: $pass passed, $skip skipped, $fail FAILED"; exit 1; fi
