#!/usr/bin/env bash
# Shared paths and helpers for the test scripts. Source this:  . "$(dirname "$0")/_lib.sh"
set -euo pipefail

TESTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$TESTS_DIR/.." && pwd)"
FIXTURES_DIR="$TESTS_DIR/fixtures"
SANDBOX_DIR="$TESTS_DIR/sandbox"
DATA_DIR="$SANDBOX_DIR/.applicant"          # env.md resolution finds this when CWD=sandbox
RESULTS_DIR="$TESTS_DIR/results"
PLUGIN_DIR="$REPO_DIR"
SCRIPTS_DIR="$REPO_DIR/shared/scripts"

# Refuse to operate on the user's real data directory.
REAL_APPLICANT="$HOME/.applicant"

c_green() { printf '\033[32m%s\033[0m\n' "$*"; }
c_red()   { printf '\033[31m%s\033[0m\n' "$*"; }
c_yellow(){ printf '\033[33m%s\033[0m\n' "$*"; }
c_bold()  { printf '\033[1m%s\033[0m\n' "$*"; }

die() { c_red "ERROR: $*"; exit 1; }

# Guard: never let a path resolve to the real ~/.applicant.
assert_not_real() {
  local target abs_target abs_real
  target="$1"
  abs_target="$(cd "$(dirname "$target")" 2>/dev/null && pwd)/$(basename "$target")" || abs_target="$target"
  abs_real="$(cd "$(dirname "$REAL_APPLICANT")" 2>/dev/null && pwd)/$(basename "$REAL_APPLICANT")" || abs_real="$REAL_APPLICANT"
  if [ "$abs_target" = "$abs_real" ]; then
    die "refusing to touch your real data directory: $abs_real (use the sandbox)."
  fi
}
