#!/usr/bin/env bash
# Close one GitHub issue, only when the issue's recorded history shows the process was
# followed. Run through the make target, from the project folder:
#     make issue-close N=<issue number> [REASON=completed|not-planned]
# or directly: bash _docs/agent-kit/scripts/issue-close.sh <number> [completed|not-planned]
#
# Doc: `process.md`, Second QA launch
# Doc: `team/pm.md`, Tier line
# Doc: `procedures/orchestrator-comments.md`, Close
#
# Only the orchestrator closes issues (process.md, Lifecycle step 9). This is the one
# sanctioned way; it does nothing else to an issue: no edit, label, reopen, delete or
# comment. It prints one line on success.
#
# What it reads (all from the comments of the REPOSITORY OWNER's account; a comment from
# any other account, or from a deleted account (null author), is ignored for every check).
# A QA verdict is the first line: FAIL if it says FAIL anywhere, PASS only if it starts
# `QA: PASS` (team/qa-engineer.md). An Engineer comment reports a commit when it says
# "commit" and holds any 7 to 40 hex characters, all-digit short hashes included:
#   completed, Standard or Heavy: the issue is open and has `approved`; the latest `QA:`
#     verdict is PASS; at least one `QA:` PASS (two for Heavy, by label or by the PM's
#     approved proposal) was posted at or after the last `Engineer:` comment that reports
#     a commit, unless the human waived a gate (below); an `Orchestrator:` Close
#     comment at or after the latest PASS has the lines
#         QA PASS commit: <7 to 40 hex>   (this value must appear in the latest PASS)
#         Merge commit: <7 to 40 hex>
#         Verify: <text>
#         Summary: <path>
#   completed, Light (`tier:light`): `approved`; an `Engineer:` comment with a
#     `tier-check: PASS` line; an `Orchestrator:` Close comment at or after it with the
#     Merge commit, Verify and Summary lines and `Human approved diff: yes`. No QA.
#   not-planned: an `Orchestrator: Close as not planned` comment with the lines
#         Human approved closure: <YYYY-MM-DD>
#         Backlog review: <path or comment URL>
#     No `approved` label and no QA verdict are needed.
# The tier: with any `tier:` label, the labels decide as today (`tier:heavy` over
# `tier:standard` over `tier:light`) and no proposal is read. With `approved` and no tier
# label, it is the highest of Standard and the `Proposed tier:` line in the first owner
# `PM:` comment that has one and names the current body's sha256 on a `Body sha256:` line
# (the digest is the one `issue-hash.py` computes); a Light proposal has no effect and a
# malformed value refuses. When no owner `PM:` comment names the current body's hash, the
# CLOSE_UNPROVEN_TIER setting in agent-kit.conf decides: `refuse` (the default) refuses
# the close, and `standard` checks the issue as Standard. That setting is read only in
# this case; `settings.py` is imported from the script's directory and a failure refuses.
# A `Continued:` record never lowers the tier (#325): with no tier label, when an owner
# `PM:` record of the current hash has a `Continued: D-<issue>-<n>` line, the tier is the
# higher of the reading above and the same reading for the approved record's hash (the
# newest earlier hash record of another hash with no `Continued:` line on it or on an
# earlier record of its hash); Heavy when there is no approved record, and a malformed
# `Proposed tier:` on that hash's first proposal refuses. A tier label still wins.
# Comments are ordered by createdAt, ties by their order in the list; "at or after"
# compares createdAt only, so a PASS posted at the same time counts as after.
# The comment rules above are applied by issue_record.py (check_close), the module next.py
# (`make next`) imports too, so the two read the record the same way (#294 C7); this script
# keeps no copy of them. An `Orchestrator: Assert clean` record is neither read nor required.
# QA gate waivers: the human may waive the Heavy second QA launch or the QA re-check for one
# issue, and only those (customizing.md, WAIVABLE_GATES; #197 records the waiver and parses
# it, #218 accepts it here). The Close comment must name each waiver it relies on, one line
# each from column 1:
#     Waived: <gate>
# A waiver counts only when the project's WAIVABLE_GATES setting lists its gate, an owner
# `Orchestrator: Ruling` comment with a `Human ruled:` line holds a `Waiver: <gate> - <reason>`
# line, and that comment was posted at or after the latest owner `Engineer:` commit comment
# and the latest owner `QA:` verdict: a waiver written before the state it waives, or followed
# by a new commit or verdict, counts for nothing. `heavy-second-qa` lets one owner QA PASS
# stand for two on an effective-Heavy issue. `qa-recheck` counts PASSes from the last owner
# Engineer commit comment before the latest PASS (not the last one overall), and lets the
# latest verdict be FAIL when an owner Engineer commit comment follows it. At least one owner
# QA PASS is always needed. Refused, closing nothing: a needed waiver the Close comment does
# not name; a `Waived:` line with no counted `Waiver:` for that gate; a gate the project's
# WAIVABLE_GATES leaves out (the reason names the setting and its value); a `Waived:` line for
# a gate the close did not need, so the record says only what happened; any `Waived:` line on
# a Light or not-planned close; and a refusal from read_settings or read_rulings, whose reason
# is passed on. The `approved` and `tier:` labels, the body hash, the effective tier and its
# resolution, the protected-file and push rules and the checks below are never waived. The
# waiver setting and the rulings are read only when the close needs a waiver or the Close
# comment has a `Waived:` line, so a project's waiver settings and ruling lines cannot block
# a close that needs none; a failure to import settings.py is "cannot tell". These are
# recorded lines, not proof the human said them (all roles share the owner's account).
# Nothing left outside the pull request (#257): with REASON completed (Standard, Heavy and
# Light), after the comments pass, it also refuses, closing nothing, when
#   - `git status --porcelain` prints anything (ignored files such as .scratch/ don't count);
#   - HEAD is not on the issue's branch (`issue-<N>` or `issue-<N>-<slug>`, or a cloud
#     session's `claude/...`), read from `git status --porcelain=v2 --branch`: a detached
#     HEAD or the default branch is refused, because the HEAD check below means nothing there.
#     A project whose Branching commits directly to the default branch can't pass this check;
#     its closes need the issue branch flow;
#   - the Close comment's Merge commit is not a commit in the local repository (run
#     `git fetch origin` first);
#   - that commit is not reachable from origin/<default branch>: `origin/HEAD` (the target of
#     refs/remotes/origin/HEAD), else `origin/main`;
#   - HEAD is not an ancestor of that commit: a commit on the issue branch is outside the
#     merged pull request. A squash or rebase merge also fails here, so the kit's flow merges
#     with a merge commit.
# REASON=not-planned runs none of these. Run it from the project folder, on the issue
# branch, after `git fetch origin`. The only git commands it runs are
# `git status`, `git cat-file` and `git merge-base --is-ancestor`; it never fetches.
# Beyond that, it checks the recorded lines, not the facts: it cannot see that the human
# approved a diff. All roles share the owner's account, so
# the checks stop mistakes and shortcuts, not a role set on bypassing the process.
#
# The repository is the GITHUB_REPO line of agent-kit.conf (github_api.py validates it);
# the REST API is used because `gh issue` cannot find the repository from the git remote
# everywhere (Kiro Web). The only gh calls it makes are these shapes, fixed here, never
# built from issue text (the first three are made by github_api.py, every page of the
# comments is read):
#     gh api repos/<repo>/issues/<N>
#     gh api "repos/<repo>/issues/<N>/comments?per_page=100&page=<P>"
#     gh api repos/<repo>
#     gh api repos/<repo>/issues/<N> --method PATCH -f state=closed -f state_reason=completed
#                                            (or -f state_reason=not_planned)
# (the last is the only write). It fails closed: if gh is missing, fails, prints nothing
# or malformed JSON, or a field is missing, it refuses and closes nothing.
#
# Exit codes: 0 closed; 1 gh failed on the close (no retry); 2 bad N or REASON (no gh
# command ran); 4 refused, or could not check.
set -u
set -o pipefail
export LC_ALL=C

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd) || exit 2
die() {
  echo "issue-close: $2" >&2
  exit "$1"
}
# shellcheck source=issue-text-lib.sh
. "$here/issue-text-lib.sh"

{ [ "$#" -eq 1 ] || [ "$#" -eq 2 ]; } || die 2 "Usage: issue-close.sh N [completed|not-planned] (N is one issue number)"
number="$1"
reason="completed"
[ "$#" -eq 2 ] && reason="$2"
check_number "$number"
case "$reason" in
  completed | not-planned) ;;
  *) die 2 "REASON must be absent, completed or not-planned" ;;
esac

command -v gh > /dev/null 2>&1 || die 4 "cannot check issue $number: gh was not found; nothing was closed"
github_repo || die 4 "cannot check issue $number: no valid GITHUB_REPO=\"<owner>/<name>\" line in agent-kit.conf; nothing was closed"
issue_json=$(python3 -B "$here/github_api.py" issue "$REPO" "$number" 2> /dev/null) || die 4 "cannot read issue $number with gh; nothing was closed"
repo_json=$(python3 -B "$here/github_api.py" owner "$REPO" 2> /dev/null) || die 4 "cannot read the repository owner with gh; nothing was closed"

# The checker reads the issue JSON on standard input, not as an argument, so a long
# comment history cannot hit the argument-length limit and make the issue unclosable.
# `read -d ''` returns 1 at the end of the here-document; that is expected.
read -r -d '' checker << 'PY' || true
import json, sys

# Exit 0: allowed to close. 1: refused (the reason is printed). 2: could not tell.
# The rules are issue_record.py's check_close, imported from the scripts directory (argv[3]),
# the module `make next` reads them with (#294 C7); a failure to import it is "cannot tell".
try:
    sys.path.insert(0, sys.argv[3])
    import issue_record
except Exception:
    sys.exit(2)
try:
    issue = json.loads(sys.stdin.read())
    repo = json.loads(sys.argv[1])
    reason = sys.argv[2]
except Exception:
    sys.exit(2)
try:
    merge = issue_record.check_close(issue, repo, reason)
except issue_record.Refused as why:
    print(why)
    sys.exit(1)
except issue_record.CannotTell:
    sys.exit(2)
# On success with REASON completed, the one line printed is the Close comment's Merge commit.
if merge is not None:
    print(merge)
sys.exit(0)
PY
verdict=$(printf '%s' "$issue_json" | python3 -B -c "$checker" "$repo_json" "$reason" "$here")
code=$?
case "$code" in
  0) ;;
  1) die 4 "refused: $verdict; nothing was closed" ;;
  *) die 4 "cannot tell whether issue $number may be closed; nothing was closed" ;;
esac

# Nothing left outside the pull request (REASON completed only; see the header).
if [ "$reason" = "completed" ]; then
  merge="$verdict"
  [[ "$merge" =~ ^[0-9a-f]{7,40}$ ]] || die 4 "cannot tell whether issue $number may be closed; nothing was closed"
  status=$(git status --porcelain=v2 --branch 2> /dev/null) || die 4 "refused: git status failed here (run make issue-close from the project folder); nothing was closed"
  branch=""
  dirty=""
  while IFS= read -r line; do
    case "$line" in
      "# branch.head "*) branch="${line#"# branch.head "}" ;;
      "# "* | "") ;;
      *) dirty="yes" ;;
    esac
  done <<< "$status"
  [ -z "$dirty" ] || die 4 "refused: the working tree has uncommitted or untracked files (git status --porcelain is not empty); commit them on the issue branch first; nothing was closed"
  # The ancestor check below only means something on the issue's own branch (F-257-4): on
  # the default branch, or a detached HEAD, a commit left on the issue branch is invisible.
  if [[ ! "$branch" =~ ^issue-${number}(-[a-z0-9]+)*$ ]] && [[ ! "$branch" =~ ^claude/[A-Za-z0-9._/-]+$ ]]; then
    die 4 "refused: HEAD is not on issue $number's branch (issue-$number or issue-$number-<slug>, or a cloud session's claude/...); git status says the branch is '${branch:-unknown}'; check out the issue branch first; nothing was closed"
  fi
  git cat-file -e "$merge^{commit}" 2> /dev/null || die 4 "refused: the Merge commit $merge is not a commit in the local repository; run git fetch origin, then try again; nothing was closed"
  default_ref="origin/HEAD"
  git cat-file -e "$default_ref^{commit}" 2> /dev/null || default_ref="origin/main"
  git merge-base --is-ancestor "$merge" "$default_ref" 2> /dev/null || die 4 "refused: the Merge commit $merge is not on $default_ref (the default branch); run git fetch origin, and check the pull request was merged; nothing was closed"
  git merge-base --is-ancestor HEAD "$merge" 2> /dev/null || die 4 "refused: HEAD is not an ancestor of the Merge commit $merge, so a commit on this branch is outside the merged pull request (or it was squashed or rebased); nothing was closed"
fi

if [ "$reason" = "not-planned" ]; then
  gh api "repos/$REPO/issues/$number" --method PATCH -f state=closed -f state_reason=not_planned > /dev/null 2>&1
else
  gh api "repos/$REPO/issues/$number" --method PATCH -f state=closed -f state_reason=completed > /dev/null 2>&1
fi
code=$?
[ "$code" -eq 0 ] || die 1 "gh issue close failed (exit $code); nothing was retried, so check GitHub before closing again"
echo "issue-close: closed issue $number ($reason)"
