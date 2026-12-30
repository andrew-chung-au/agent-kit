#!/usr/bin/env bash
# Pre-commit checks for one project: forbidden files, protected files, whitespace.
# Called by the repo's pre-commit hook from the project folder. Fast: no tests here.
# With no argument it refuses every protected path without HUMAN_APPROVED=1. The hook passes
# one argument only when the kit's own commit-msg hook will check the same commit with
# check-commit-msg.sh (#258):
#   docs    a commit: doc paths (is_doc_path) are left to that check, a live path is refused
#   merge   a merge: every protected path is left to that check, which knows the merged commit
# It reads agent-kit.conf as HEAD holds it (load_guard_conf in lib.sh, #327).
# Doc: `team/software-engineer.md`, Commits
# Doc: `blueprints.md`, Git hooks
set -uo pipefail
. "$(dirname "$0")/lib.sh"
load_guard_conf

defer="${1:-}"
fail=0
forbidden=()
protected=()
listed=""
# -z: NUL-delimited "status<NUL>path<NUL>", so git never quotes an unusual name
# (non-ASCII, double quote, backslash) and no pattern is matched against a quoted form.
# The last record is "/<git's exit status>", which no path can be: a git that fails is
# a refusal, never an empty list. --ignore-submodules=none: a setting can't hide a path.
while IFS= read -r -d '' status; do
  case "$status" in /*) listed="$status"; break ;; esac
  IFS= read -r -d '' path || break
  [ -z "$path" ] && continue
  if [ "$status" != "D" ] && matches_any "$path" "${FORBIDDEN[@]}" && ! matches_any "$path" "${ALLOWED[@]}"; then
    forbidden+=("$path")
  fi
  if matches_any "$path" "${PROTECTED[@]}"; then
    if [ "$defer" = "merge" ] || { [ "$defer" = "docs" ] && is_doc_path "$path"; }; then
      continue
    fi
    protected+=("$path")
  fi
done < <(git diff --cached --relative --name-status --no-renames --ignore-submodules=none -z; printf '/%s\0' "$?")

project="$(basename "$(pwd)")"

if [ "$listed" != "/0" ]; then
  echo "agent-kit [$project]: git could not list the staged changes, so they can't be checked." >&2
  fail=1
fi

if [ "${#forbidden[@]}" -gt 0 ]; then
  echo "agent-kit [$project]: these files must never be committed:" >&2
  printf '  %s\n' "${forbidden[@]}" >&2
  echo "  Unstage them with: git restore --staged <path>" >&2
  fail=1
fi

if [ "${#protected[@]}" -gt 0 ] && [ "${HUMAN_APPROVED:-}" != "1" ]; then
  echo "agent-kit [$project]: this commit changes protected files:" >&2
  printf '  %s\n' "${protected[@]}" >&2
  echo "  Protected files change only with human approval. If the human has approved" >&2
  echo "  this specific change, commit with: HUMAN_APPROVED=1 git commit ..." >&2
  fail=1
fi

if ! git diff --cached --check -- . >&2; then
  echo "agent-kit [$project]: whitespace errors in staged changes (see above)." >&2
  fail=1
fi

exit "$fail"
