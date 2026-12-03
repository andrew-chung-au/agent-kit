#!/usr/bin/env bash
# Verification gate: tests, optional lint and type checks, whitespace, and weakened-test detection.
# Run from the project folder, normally as `make verify [BASE=<commit>]`.
# BASE defaults to the merge base with the main branch, then the branch's upstream,
# then HEAD; the base and the reason are printed. An explicit BASE still wins.
# Exit 0 = PASS (warnings need a stated reason), 1 = FAIL.
set -uo pipefail
. "$(dirname "$0")/lib.sh"
load_conf

BASE="${1:-}"
if [ -z "$BASE" ] || [ "$BASE" = "0000000000000000000000000000000000000000" ]; then
  head_sha="$(git rev-parse --verify HEAD 2>/dev/null || true)"
  BASE=""
  BASE_REASON=""

  # Bounded main-branch candidates, in order: origin/main, the remote default branch the
  # remote HEAD names, then local main. A candidate whose merge base is HEAD is skipped,
  # so being on main with unpushed commits still reaches the upstream fallback (#223).
  candidates=("origin/main")
  default_ref="$(git symbolic-ref -q --short refs/remotes/origin/HEAD 2>/dev/null || true)"
  [ -n "$default_ref" ] && candidates+=("$default_ref")
  candidates+=("main")
  for candidate in "${candidates[@]}"; do
    candidate_sha="$(git rev-parse --verify --quiet --end-of-options "$candidate^{commit}" 2>/dev/null || true)"
    [ -n "$candidate_sha" ] || continue
    merge_base="$(git merge-base HEAD "$candidate_sha" 2>/dev/null || true)"
    [ -n "$merge_base" ] || continue
    [ "$merge_base" = "$head_sha" ] && continue
    BASE="$merge_base"
    BASE_REASON="merge base with $candidate"
    break
  done

  if [ -z "$BASE" ]; then
    branch="$(git symbolic-ref -q --short HEAD 2>/dev/null || true)"
    upstream="$(git rev-parse --verify --quiet --end-of-options '@{upstream}^{commit}' 2>/dev/null || true)"
    if [ -n "$upstream" ]; then
      BASE="$upstream"
      BASE_REASON="upstream of ${branch:-HEAD}"
    else
      BASE="$head_sha"
      BASE_REASON="HEAD"
    fi
  fi
  echo "BASE: $BASE ($BASE_REASON)"
  if [ -n "$head_sha" ] && [ "$BASE" = "$head_sha" ]; then
    echo "NOTE: BASE is HEAD, so the checks compare HEAD with itself and the run covers no change."
  fi
fi
fail=0
warn=0

run_gate() { # run_gate LABEL COMMAND
  section "$1 ($2)"
  if bash -c "$2"; then
    echo "PASS: $1"
  else
    echo "FAIL: $1"
    fail=1
  fi
}

section "Changes in this folder since $BASE"
git diff --stat "$BASE" -- .
untracked="$(git ls-files --others --exclude-standard -- .)"
if [ -n "$untracked" ]; then
  echo "Untracked files (not in the diff, but present when tests run):"
  echo "$untracked"
fi

if [ -n "$TEST_CMD" ]; then
  run_gate "Tests" "$TEST_CMD"
else
  section "Tests"
  echo "WARN: no TEST_CMD in agent-kit.conf, so nothing was tested. Fine only before any code exists."
  warn=1
fi
[ -n "$LINT_CMD" ] && run_gate "Lint" "$LINT_CMD"
[ -n "$TYPECHECK_CMD" ] && run_gate "Type check" "$TYPECHECK_CMD"

section "Whitespace (git diff --check)"
if git diff --check "$BASE" -- .; then
  echo "PASS: no whitespace errors"
else
  echo "FAIL: whitespace errors"
  fail=1
fi

section "Weakened tests"
changed_tests=()
deleted_tests=()
# -z: NUL-delimited "status<NUL>path<NUL>", so git never quotes an unusual name
# (non-ASCII, double quote, backslash) and no pattern is matched against a quoted form.
while IFS= read -r -d '' status && IFS= read -r -d '' path; do
  [ -z "$path" ] && continue
  matches_any "$path" "${TEST_FILES[@]}" || continue
  if [ "$status" = "D" ]; then deleted_tests+=("$path"); else changed_tests+=("$path"); fi
done < <(git diff --relative --name-status --no-renames -z "$BASE")

if [ "${#deleted_tests[@]}" -gt 0 ]; then
  echo "FAIL: test files deleted:"
  printf '  %s\n' "${deleted_tests[@]}"
  fail=1
fi

if [ "${#changed_tests[@]}" -gt 0 ]; then
  test_diff="$(git diff -U0 "$BASE" -- "${changed_tests[@]}")"
  added="$(printf '%s\n' "$test_diff" | grep -E '^\+[^+]' || true)"
  removed="$(printf '%s\n' "$test_diff" | grep -E '^-[^-]' || true)"

  skips="$(printf '%s\n' "$added" | grep -E \
    'pytest\.mark\.(skip|xfail)|pytest\.skip\(|unittest\.skip|\.skip\(|\.only\(|\.todo\(|\bxit\(|\bxdescribe\(|t\.Skip\(|#\[ignore\]' || true)"
  if [ -n "$skips" ]; then
    echo "FAIL: skip, xfail or focus markers added:"
    printf '%s\n' "$skips"
    fail=1
  fi

  n_added="$(printf '%s\n' "$added" | grep -cE 'assert|expect\(' || true)"
  n_removed="$(printf '%s\n' "$removed" | grep -cE 'assert|expect\(' || true)"
  echo "Assertion lines: $n_added added, $n_removed removed"
  if [ "$n_removed" -gt 0 ]; then
    echo "WARN: assertions removed or rewritten; give a reason for each:"
    printf '%s\n' "$removed" | grep -E 'assert|expect\('
    warn=1
  fi

  fixtures="$(printf '%s\n' "${changed_tests[@]}" | grep -E 'conftest|fixture' || true)"
  if [ -n "$fixtures" ]; then
    echo "WARN: test fixtures changed; check they weren't loosened:"
    printf '  %s\n' $fixtures
    warn=1
  fi
else
  echo "No test files changed."
fi

section "Result"
if [ "$fail" -ne 0 ]; then
  echo "VERIFY: FAIL"
  exit 1
elif [ "$warn" -ne 0 ]; then
  echo "VERIFY: PASS WITH WARNINGS (each warning needs a stated reason)"
else
  echo "VERIFY: PASS"
fi
