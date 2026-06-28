#!/usr/bin/env bash
#
# Clear the test .applicant data directory so a test run starts clean.
#
# By default this targets the SANDBOX directory (tests/sandbox/.applicant), never
# your real ~/.applicant. To recreate an empty skeleton afterwards, pass --skeleton.
#
# Usage:
#   tests/clear-applicant.sh                 # wipe tests/sandbox/.applicant
#   tests/clear-applicant.sh --skeleton      # wipe, then recreate empty subdirs
#   tests/clear-applicant.sh --target DIR    # wipe DIR/.applicant (guarded)
#
. "$(cd "$(dirname "$0")" && pwd)/_lib.sh"

skeleton=0
target_data="$DATA_DIR"

while [ $# -gt 0 ]; do
  case "$1" in
    --skeleton) skeleton=1; shift ;;
    --target)   target_data="${2:?--target needs a directory}/.applicant"; shift 2 ;;
    -h|--help)  sed -n '2,14p' "$0"; exit 0 ;;
    *) die "unknown arg: $1" ;;
  esac
done

assert_not_real "$target_data"

if [ -d "$target_data" ]; then
  rm -rf "$target_data"
  c_green "Cleared $target_data"
else
  c_yellow "Nothing to clear (no $target_data)"
fi

if [ "$skeleton" -eq 1 ]; then
  mkdir -p "$target_data/resume" "$target_data/templates" "$target_data/jobs"
  c_green "Recreated empty skeleton under $target_data"
fi
