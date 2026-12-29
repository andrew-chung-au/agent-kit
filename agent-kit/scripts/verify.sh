#!/usr/bin/env bash
# Verification gate: tests, optional lint and type checks, whitespace, and weakened-test detection.
# Run from the project folder, normally as `make verify [BASE=<commit>]`.
# Doc: `procedures/verify.md`, Verify a change
# BASE defaults to the merge base with the main branch, then the branch's upstream,
# then HEAD; the base and the reason are printed. An explicit BASE still wins.
# Untracked, non-ignored files are checked as new files: a whitespace error in one fails,
# and an untracked test file is read as an added test. A base that is HEAD ends at best
# as PASS WITH WARNINGS, saying what was compared (#293).
# Exit 0 = PASS (warnings need a stated reason), 1 = FAIL.
set -uo pipefail
. "$(dirname "$0")/lib.sh"
load_conf

BASE="${1:-}"
if [ -z "$BASE" ] || [ "$BASE" = "0000000000000000000000000000000000000000" ]; then
  # The shared selection in lib.sh, also used by check-tier.sh (#223, #254).
  select_default_base
elif ! git rev-parse --verify --quiet --end-of-options "$BASE^{commit}" >/dev/null 2>&1; then
  # An explicit BASE that names no commit stops here, under its own name (#269), before any
  # check reads it: git diff would print "bad object" and the result would blame whitespace.
  section "BASE"
  echo "BASE $BASE is not a commit in this clone."
  echo "VERIFY: FAIL"
  exit 1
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
# Untracked, non-ignored files (#293): git diff never lists them, so the whitespace and
# weakened-test checks read each one as a new file. Ignored files (.scratch/) are left out.
untracked=()
while IFS= read -r -d '' path; do
  [ -n "$path" ] && untracked+=("$path")
done < <(git ls-files --others --exclude-standard -z -- .)
if [ "${#untracked[@]}" -gt 0 ]; then
  echo "Untracked files (checked below as new files):"
  printf '  %s\n' "${untracked[@]}"
fi

# new_file_diff OPTION... -- PATH: git diff of an untracked file against nothing.
# Exit 0 = clean, 1 = a problem --check found or git failed. --no-index exits 1 for
# "differences found" alone, which every new file has, so only that status is clean.
new_file_diff() {
  local rc=0
  git diff --no-index --no-ext-diff "$@" || rc=$?
  [ "$rc" -le 1 ]
}

if [ -n "$TEST_CMD" ]; then
  run_gate "Tests" "$TEST_CMD"
else
  section "Tests"
  echo "WARN: no TEST_CMD in agent-kit.conf, so nothing was tested. Fine only before any code exists."
  warn=1
fi
[ -n "$LINT_CMD" ] && run_gate "Lint" "$LINT_CMD"
[ -n "$TYPECHECK_CMD" ] && run_gate "Type check" "$TYPECHECK_CMD"

section "Whitespace (git diff --check, untracked files included)"
ws_fail=0
git diff --check "$BASE" -- . || ws_fail=1
# ${a[@]+...}: an empty array is not "unbound" under set -u in bash 3.2 either.
for path in ${untracked[@]+"${untracked[@]}"}; do
  new_file_diff --check -- /dev/null "$path" || ws_fail=1
done
if [ "$ws_fail" -eq 0 ]; then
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
new_tests=()
for path in ${untracked[@]+"${untracked[@]}"}; do
  matches_any "$path" "${TEST_FILES[@]}" && new_tests+=("$path")
done
if [ "${#new_tests[@]}" -gt 0 ]; then
  echo "Untracked test files, read as added:"
  printf '  %s\n' "${new_tests[@]}"
fi

if [ "${#deleted_tests[@]}" -gt 0 ]; then
  echo "FAIL: test files deleted:"
  printf '  %s\n' "${deleted_tests[@]}"
  fail=1
fi

if [ "${#changed_tests[@]}" -gt 0 ] || [ "${#new_tests[@]}" -gt 0 ]; then
  test_diff=""
  if [ "${#changed_tests[@]}" -gt 0 ]; then
    test_diff="$(git diff -U0 "$BASE" -- "${changed_tests[@]}")"
  fi
  for path in ${new_tests[@]+"${new_tests[@]}"}; do
    test_diff+=$'\n'"$(new_file_diff -U0 -- /dev/null "$path")"
  done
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

  fixtures="$(printf '%s\n' ${changed_tests[@]+"${changed_tests[@]}"} ${new_tests[@]+"${new_tests[@]}"} | grep -E 'conftest|fixture' || true)"
  if [ -n "$fixtures" ]; then
    echo "WARN: test fixtures changed; check they weren't loosened:"
    printf '  %s\n' $fixtures
    warn=1
  fi
else
  echo "No test files changed."
fi

section "Result"
# A base that is HEAD (#293) is never a plain PASS: no commit was compared, so the
# whitespace and weakened-test checks saw only what is uncommitted.
head_sha="$(git rev-parse --verify --quiet HEAD 2>/dev/null || true)"
base_sha="$(git rev-parse --verify --quiet --end-of-options "$BASE^{commit}" 2>/dev/null || true)"
if [ -n "$head_sha" ] && [ "$base_sha" = "$head_sha" ]; then
  if [ -n "$(git status --porcelain -- .)" ]; then
    echo "WARN: BASE is HEAD ($head_sha): the whitespace and weakened-test checks compared only uncommitted changes and ${#untracked[@]} untracked file(s) with HEAD, and no commit. Run with BASE=<commit> to check commits."
  else
    echo "WARN: BASE is HEAD ($head_sha) and there are no uncommitted changes or untracked files to compare, so the whitespace and weakened-test checks saw nothing; only the commands above checked the code. Run with BASE=<commit> to check commits."
  fi
  warn=1
fi
if [ "$fail" -ne 0 ]; then
  echo "VERIFY: FAIL"
  exit 1
elif [ "$warn" -ne 0 ]; then
  echo "VERIFY: PASS WITH WARNINGS (each warning needs a stated reason)"
else
  echo "VERIFY: PASS"
fi
