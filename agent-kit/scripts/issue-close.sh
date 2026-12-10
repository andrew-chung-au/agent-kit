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
# Comments are ordered by createdAt, ties by their order in the list; "at or after"
# compares createdAt only, so a PASS posted at the same time counts as after.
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
import hashlib, json, re, sys

# Exit 0: allowed to close. 1: refused (the reason is printed). 2: could not tell.
def refuse(why):
    print(why)
    sys.exit(1)

def kit_settings():
    """settings.py from the scripts directory (argv[3]), imported only when a check needs it.

    A failure to import it means the check cannot tell, so nothing is closed (exit 2).
    """
    try:
        sys.path.insert(0, sys.argv[3])
        import settings
    except Exception:
        sys.exit(2)
    return settings

try:
    issue = json.loads(sys.stdin.read())
    repo = json.loads(sys.argv[1])
    reason = sys.argv[2]
    state = issue["state"]
    issue_body = issue.get("body")
    names = [label["name"] for label in issue["labels"]]
    issue_author = issue["author"]  # must be present (fail closed); null means a deleted account
    if issue_author is not None and not isinstance(issue_author["login"], str):
        sys.exit(2)
    owner = repo["owner"]["login"]
    raw = issue["comments"]
    if not (isinstance(state, str) and isinstance(raw, list) and all(isinstance(n, str) for n in names)
            and isinstance(owner, str) and owner):
        sys.exit(2)
    comments = []
    for index, item in enumerate(raw):
        body, author, stamp = item["body"], item["author"], item["createdAt"]
        # A deleted account's comment has a null author: it is not the owner's, so it is
        # skipped like any other non-owner comment instead of blocking the whole issue.
        if author is None:
            continue
        login = author["login"]
        if not (isinstance(body, str) and isinstance(login, str) and isinstance(stamp, str) and stamp):
            sys.exit(2)
        if login == owner:
            comments.append((stamp, index, body))
except Exception:
    sys.exit(2)

comments.sort(key=lambda c: (c[0], c[1]))
if state != "OPEN":
    refuse("the issue is not open")

HEX = r"[0-9a-f]{7,40}"
HASH_LINE = re.compile(r"Body sha256: ([0-9a-f]{64})")
PROPOSED = re.compile(r"Proposed tier:[ \t]*(.*?)[ \t]*$")
TIERS = ("light", "standard", "heavy")

def body_digest(text):
    # The digest issue-hash.py's body_digest computes: sha256 of the body's UTF-8 text.
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def recorded_hash(text):
    # As issue-hash.py reads it: the last whole `Body sha256:` line in the comment.
    found = None
    for line in text.splitlines():
        match = HASH_LINE.fullmatch(line)
        if match:
            found = match.group(1)
    return found

def proposed_tier(text):
    # The value of the first `Proposed tier:` line, or None when the comment has none.
    # splitlines() reads CRLF and bare CR as line endings, as recorded_hash does, so a
    # carriage return is never kept in the value and a bare-CR line is still found.
    for line in text.splitlines():
        match = PROPOSED.fullmatch(line)
        if match:
            return match.group(1)
    return None

def line_value(body, label, pattern=r".+"):
    match = re.search(r"^" + re.escape(label) + r": (" + pattern + r")[ \t]*$", body, re.M)
    return match.group(1) if match else None

WAIVED = re.compile(r"^Waived: (.*?)[ \t]*$", re.M)

def waived_gates(text):
    # The Close comment's `Waived: <gate>` lines, in the order written; one gate per line from
    # column 1 (C3). A `Waived:` line indented or with a list marker is not one of these lines.
    return [match.group(1) for match in WAIVED.finditer(text)]

def prefixed(prefix):
    return [c for c in comments if c[2].startswith(prefix)]

def verdict_of(body):
    # team/qa-engineer.md: the comment starts with `QA: PASS` or `QA: FAIL`. A first line
    # that says FAIL anywhere is FAIL; PASS only when the line starts `QA: PASS`, so
    # "QA: NOT PASS" or "QA: did not PASS" is no verdict.
    first = body.split("\n", 1)[0]
    if re.search(r"\bFAIL\b", first):
        return "FAIL"
    return "PASS" if re.match(r"QA: PASS\b", first) else None

if reason == "not-planned":
    for stamp, _, body in prefixed("Orchestrator: Close as not planned"):
        date = line_value(body, "Human approved closure", r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
        review = line_value(body, "Backlog review")
        if date and review:
            waived = waived_gates(body)
            if waived:
                refuse(f"the Close comment names `Waived: {waived[0]}`, but a not-planned close "
                       "has no QA gate to waive")
            sys.exit(0)
    refuse("no owner Orchestrator comment starting 'Orchestrator: Close as not planned' with "
           "'Human approved closure: <YYYY-MM-DD>' and 'Backlog review: <path or URL>' lines")

if "approved" not in names:
    refuse("the issue does not carry the approved label")
tier = "heavy" if "tier:heavy" in names else "light" if (
    "tier:light" in names and "tier:standard" not in names) else "standard"
if not any(name.startswith("tier:") for name in names):
    # No tier label: the tier is the highest of Standard and the first owner PM: proposal
    # for the current body's hash (process.md, Tiers). Standard is the floor; a changed
    # body or no record at all is the project's CLOSE_UNPROVEN_TIER decision (C3).
    if not isinstance(issue_body, str):
        sys.exit(2)  # a missing or non-text body is "cannot tell"
    digest = body_digest(issue_body)
    proven = False
    proposed = None
    for stamp, index, text in comments:
        if not text.startswith("PM:") or recorded_hash(text) != digest:
            continue
        proven = True
        value = proposed_tier(text)
        if value is not None:
            proposed = value
            break
    if not proven:
        settings = kit_settings()
        try:
            behaviour = settings.read_settings("agent-kit.conf")["CLOSE_UNPROVEN_TIER"][0]
        except Exception as error:
            refuse(str(error))  # the reader's reason is passed on
        if behaviour == "refuse":
            refuse("no owner PM: comment names the current body's hash (Body sha256:), and "
                   "CLOSE_UNPROVEN_TIER is 'refuse'; record a new body hash in a PM: comment "
                   "or add a tier label")
    if proposed is not None:
        if proposed not in TIERS:
            refuse("the first owner PM: comment for the current body's hash has "
                   f"'Proposed tier: {proposed}'; it must be exactly light, standard or heavy")
        if proposed == "heavy":
            tier = "heavy"

def close_comment(after_stamp, need_commit):
    """The latest owner Close-layout comment at or after after_stamp, or None."""
    best = None
    for stamp, index, body in prefixed("Orchestrator:"):
        if stamp < after_stamp:
            continue
        if (line_value(body, "Merge commit", HEX) and line_value(body, "Verify")
                and line_value(body, "Summary")
                and (not need_commit or line_value(body, "QA PASS commit", HEX))
                and (need_commit or line_value(body, "Human approved diff", r"yes"))):
            best = (stamp, index, body)
    return best

if tier == "light":
    tier_check = [c for c in prefixed("Engineer:")
                  if re.search(r"^tier-check: PASS", c[2], re.M)]
    if not tier_check:
        refuse("no owner Engineer comment with a 'tier-check: PASS' line (Light)")
    light_close = close_comment(tier_check[-1][0], False)
    if light_close is None:
        refuse("no owner Orchestrator Close comment at or after the tier-check comment with "
               "Merge commit, Verify, Summary and 'Human approved diff: yes' lines (Light)")
    waived = waived_gates(light_close[2])
    if waived:
        refuse(f"the Close comment names `Waived: {waived[0]}`, but a Light close has no QA gate "
               "to waive")
    print(line_value(light_close[2], "Merge commit", HEX))
    sys.exit(0)

verdicts = [(c, verdict_of(c[2])) for c in prefixed("QA:")]
verdicts = [(c, v) for c, v in verdicts if v]
if not verdicts:
    refuse("no owner QA comment with a PASS verdict")
engineer = [c for c in prefixed("Engineer:")
            if re.search(r"(?i)\bcommit", c[2])
            and re.search(r"\b" + HEX + r"\b", c[2])]  # any 7 to 40 hex, all-digit included
latest_verdict = verdicts[-1]
latest_verdict_stamp = latest_verdict[0][0]
latest_engineer = engineer[-1][0] if engineer else ""
passes_all = [c for c, v in verdicts if v == "PASS"]

def passes_after(floor):
    return [c for c in passes_all if c[0] >= floor]

needed = 2 if tier == "heavy" else 1
normal_passes = passes_after(latest_engineer)
passes = normal_passes
# Which gates this close needs a waiver for (#218; the gates and the setting are in
# customizing.md). qa-recheck: the latest verdict is FAIL, or the latest PASS comes before an
# Engineer commit comment, so the normal floor hides every PASS. heavy-second-qa: a Heavy issue
# with only one counted PASS.
recheck_needed = False
second_needed = False
if latest_verdict[1] == "FAIL":
    recheck_needed = True
    if not [c for c in engineer if c[0] >= latest_verdict_stamp]:
        refuse("the latest owner QA verdict is FAIL and no owner Engineer commit comment follows "
               "it, so no waiver can close this issue")
    if not passes_all:
        refuse("no owner QA comment with a PASS verdict")
    before = [c for c in engineer if c[0] <= passes_all[-1][0]]
    passes = passes_after(before[-1][0] if before else "")
elif not normal_passes:
    recheck_needed = True
    before = [c for c in engineer if c[0] <= passes_all[-1][0]]
    passes = passes_after(before[-1][0] if before else "")
if len(passes) < needed:
    if not passes:
        refuse("no owner QA comment with a PASS verdict")
    second_needed = True
latest = passes[-1]
close = close_comment(latest[0], True)
if close is None:
    refuse("no owner Orchestrator Close comment at or after the latest QA PASS with QA PASS commit, "
           "Merge commit, Verify and Summary lines")
named = line_value(close[2], "QA PASS commit", HEX)
if named not in latest[2]:
    refuse("the QA PASS commit named in the Close comment does not appear in the latest owner QA PASS comment")
waived = waived_gates(close[2])
if recheck_needed or second_needed or waived:
    settings = kit_settings()
    try:
        gates = settings.TABLE["WAIVABLE_GATES"][2][1]
    except Exception:
        sys.exit(2)  # cannot tell: settings.py holds no kit gate list to read
    # The gate names come from settings.py's one list, never copied here; its order is the
    # Heavy second launch, then the re-check (customizing.md, WAIVABLE_GATES).
    second_gate, recheck_gate = gates[0], gates[1]
    try:
        value = settings.read_settings("agent-kit.conf")["WAIVABLE_GATES"][0]
        waivable = () if value == "none" else tuple(value.split(","))
    except Exception as error:
        refuse(str(error))  # the reader's reason is passed on
    for gate in waived:
        if gate not in waivable:
            refuse(f"the Close comment names `Waived: {settings.echo(gate)}`, but WAIVABLE_GATES is "
                   f"{settings.echo(value)} in agent-kit.conf, so {settings.echo(gate)} cannot be waived here")
    needed_gates = ([second_gate] if second_needed else []) + ([recheck_gate] if recheck_needed else [])
    for gate in needed_gates:
        if gate not in waivable:
            refuse(f"the close needs the {gate} waiver, but WAIVABLE_GATES is {settings.echo(value)} "
                   "in agent-kit.conf, so it cannot be waived here")
    # A waiver counts only when its ruling comment was posted at or after the latest Engineer
    # commit comment and the latest QA verdict; a tie counts as at or after.
    after = max(latest_engineer, latest_verdict_stamp)
    try:
        counted = {gate for item in settings.read_rulings(issue, owner, waivable)
                   if item["createdAt"] >= after for gate, _, _ in item["waivers"]}
    except Exception as error:
        refuse(str(error))  # the reader's reason is passed on
    for gate in needed_gates:
        if gate not in waived:
            if gate == recheck_gate and latest_verdict[1] == "FAIL":
                refuse(f"the latest owner QA verdict is FAIL, and the close needs the {gate} waiver, "
                       f"but the Close comment has no `Waived: {gate}` line")
            count = len(normal_passes) if gate == recheck_gate else len(passes)
            refuse(f"needs {needed} owner QA PASS comment(s) at or after the last Engineer commit "
                   f"comment; found {count}; the close needs the {gate} waiver, and the Close comment "
                   f"has no `Waived: {gate}` line")
        if gate not in counted:
            refuse(f"the Close comment names `Waived: {gate}`, but no counted `Waiver: {gate} - "
                   "<reason>` line in an owner Orchestrator: Ruling comment is posted at or after the "
                   "latest Engineer commit comment and QA verdict")
    for gate in waived:
        if gate not in needed_gates:
            refuse(f"the Close comment names `Waived: {gate}`, but the close did not need that "
                   "waiver; name only the gates it relied on")
# On success with REASON completed, the one line printed is the Close comment's Merge commit.
print(line_value(close[2], "Merge commit", HEX))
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
