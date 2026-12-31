"""The comment rules `make issue-close` and `make next` both apply (#294 C7).

Imported by the checker inside issue-close.sh and by next.py, never run, so the close gate and
the advisor read an issue's recorded history the same way. Until #294 these rules were
issue-close.sh's own copy; issue-close.sh's header comment still states what they mean.

The rules here:
- owner filtering and comment order (read_issue): only the repository owner's comments count; a
  deleted account (null author) is skipped; order is createdAt, ties by list order;
- the QA verdict of a comment (verdict_of);
- an `Engineer:` comment that reports a commit (reports_commit);
- `Body sha256:` and `Proposed tier:` (recorded_hash, proposed_tier, body_digest);
- the hash records, their `Continued: D-<issue>-<n>` lines and the approved record
  (hash_records, continued_values, approved_record; #325), which next.py reads to judge an
  edited body;
- the effective tier (tier_record, proposal_for, effective_tier). With no tier label and a
  record of the current hash that has a `Continued:` line, the tier is the higher of the
  current hash's reading and the approved record's hash's, read the same way; Heavy when
  there is no approved record; a malformed `Proposed tier:` on the approved record's first
  proposal refuses (#325 C6). A `Continued:` record never lowers the tier. A tier label still
  wins, lowering included;
- waivers and the Close comment's lines (line_value, waived_gates, close_comment, and the
  whole close decision, check_close).

Errors: Refused(reason) is a refusal with its reason; CannotTell means the record can't be read
(the close gate's "cannot tell"). settings.py is imported from this folder only when a rule
needs a setting (CLOSE_UNPROVEN_TIER, WAIVABLE_GATES and the rulings), and an import failure
is CannotTell. It reads agent-kit.conf in the current folder then, and nothing else; it starts
no process. Standard library only.
"""
from __future__ import annotations

import hashlib
import re

HEX = r"[0-9a-f]{7,40}"
HASH_LINE = re.compile(r"Body sha256: ([0-9a-f]{64})")
PROPOSED = re.compile(r"Proposed tier:[ \t]*(.*?)[ \t]*$")
TIERS = ("light", "standard", "heavy")
WAIVED = re.compile(r"^Waived: (.*?)[ \t]*$", re.M)
CONTINUED = re.compile(r"Continued:(.*?)[ \t]*")


class Refused(Exception):
    """A refusal; str() is the reason."""


class CannotTell(Exception):
    """The record cannot be read, so nothing can be decided."""


def kit_settings():
    """settings.py from this folder, imported only when a check needs it; CannotTell on failure."""
    try:
        import settings
    except Exception:
        raise CannotTell()
    return settings


def read_issue(issue, repo) -> dict:
    """The fields the rules read, from the `github_api.py issue` JSON and `owner` JSON.

    Returns {"state", "body", "names", "owner", "comments"}; comments are the owner's, as
    (createdAt, index in the list, body), ordered by createdAt, ties by index. CannotTell on any
    missing or malformed field (fail closed).
    """
    try:
        state = issue["state"]
        issue_body = issue.get("body")
        names = [label["name"] for label in issue["labels"]]
        issue_author = issue["author"]  # must be present (fail closed); null means a deleted account
        if issue_author is not None and not isinstance(issue_author["login"], str):
            raise CannotTell()
        owner = repo["owner"]["login"]
        raw = issue["comments"]
        if not (isinstance(state, str) and isinstance(raw, list) and all(isinstance(n, str) for n in names)
                and isinstance(owner, str) and owner):
            raise CannotTell()
        comments = []
        for index, item in enumerate(raw):
            body, author, stamp = item["body"], item["author"], item["createdAt"]
            # A deleted account's comment has a null author: it is not the owner's, so it is
            # skipped like any other non-owner comment instead of blocking the whole issue.
            if author is None:
                continue
            login = author["login"]
            if not (isinstance(body, str) and isinstance(login, str) and isinstance(stamp, str) and stamp):
                raise CannotTell()
            if login == owner:
                comments.append((stamp, index, body))
    except CannotTell:
        raise
    except Exception:
        raise CannotTell()
    comments.sort(key=lambda c: (c[0], c[1]))
    return {"state": state, "body": issue_body, "names": names, "owner": owner, "comments": comments}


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


def waived_gates(text):
    # The Close comment's `Waived: <gate>` lines, in the order written; one gate per line from
    # column 1 (C3). A `Waived:` line indented or with a list marker is not one of these lines.
    return [match.group(1) for match in WAIVED.finditer(text)]


def prefixed(comments, prefix):
    return [c for c in comments if c[2].startswith(prefix)]


def verdict_of(body):
    # team/qa-engineer.md: the comment starts with `QA: PASS` or `QA: FAIL`. A first line
    # that says FAIL anywhere is FAIL; PASS only when the line starts `QA: PASS`, so
    # "QA: NOT PASS" or "QA: did not PASS" is no verdict.
    first = body.split("\n", 1)[0]
    if re.search(r"\bFAIL\b", first):
        return "FAIL"
    return "PASS" if re.match(r"QA: PASS\b", first) else None


def reports_commit(body):
    # An Engineer comment reports a commit when it says "commit" and holds any 7 to 40 hex,
    # all-digit short hashes included.
    return bool(re.search(r"(?i)\bcommit", body) and re.search(r"\b" + HEX + r"\b", body))


def verdicts(comments):
    """[(comment, "PASS" | "FAIL")] for the owner `QA:` comments that carry a verdict."""
    found = [(c, verdict_of(c[2])) for c in prefixed(comments, "QA:")]
    return [(c, v) for c, v in found if v]


def engineer_commits(comments):
    """The owner `Engineer:` comments that report a commit, in order."""
    return [c for c in prefixed(comments, "Engineer:") if reports_commit(c[2])]


def label_tier(names):
    return "heavy" if "tier:heavy" in names else "light" if (
        "tier:light" in names and "tier:standard" not in names) else "standard"


def hash_records(comments):
    """The hash records (#325): the owner `PM:` comments with a `Body sha256:` line, in order."""
    return [c for c in prefixed(comments, "PM:") if recorded_hash(c[2]) is not None]


def continued_values(text):
    """What follows `Continued:` on each of a comment's `Continued:` lines (from column 1;
    spaces at the end left out), in order. A body point's record has exactly one, whose text is
    one space and a decision point id (#325); any `Continued:` line counts as one."""
    # splitlines(), as recorded_hash reads lines, so a CRLF or bare-CR line is found too.
    return [match.group(1) for match in map(CONTINUED.fullmatch, text.splitlines()) if match]


def approved_record(comments, digest):
    """The approved record for a body whose hash is `digest` (#325): the newest hash record
    before the first record of `digest` with a `Continued:` line that names another hash and
    has no `Continued:` line on it or on an earlier record of its own hash. None when no record
    of `digest` has a `Continued:` line, or when no record before it qualifies."""
    records = hash_records(comments)
    first = next((i for i, c in enumerate(records)
                  if recorded_hash(c[2]) == digest and continued_values(c[2])), None)
    if first is None:
        return None
    edited = set()  # hashes with a Continued: record so far
    found = None
    for comment in records[:first]:
        value = recorded_hash(comment[2])
        if continued_values(comment[2]):
            edited.add(value)
        if value != digest and value not in edited:
            found = comment
    return found


def proposal_for(comments, digest):
    """(proven, proposed): whether an owner PM: comment names `digest`, and the value of the
    first one's `Proposed tier:` line that has one (None when none has)."""
    proven = False
    for stamp, index, text in comments:
        if not text.startswith("PM:") or recorded_hash(text) != digest:
            continue
        proven = True
        value = proposed_tier(text)
        if value is not None:
            return True, value
    return proven, None


def tier_record(names, comments, issue_body):
    """(label tier, labelled, proven, proposed): what the labels and the first owner PM:
    proposal for the current body's hash say, with no setting read. CannotTell for a
    non-text body when no tier label settles the tier."""
    tier = label_tier(names)
    if any(name.startswith("tier:") for name in names):
        return tier, True, True, None
    if not isinstance(issue_body, str):
        raise CannotTell()  # a missing or non-text body is "cannot tell"
    proven, proposed = proposal_for(comments, body_digest(issue_body))
    return tier, False, proven, proposed


def proposal_tier(proposed, which):
    """Standard, or Heavy for a `heavy` proposal; Refused on a malformed value (Light has no
    effect without its label)."""
    if proposed is None:
        return "standard"
    if proposed not in TIERS:
        raise Refused(f"the first owner PM: comment for {which} has "
                      f"'Proposed tier: {proposed}'; it must be exactly light, standard or heavy")
    return "heavy" if proposed == "heavy" else "standard"


def effective_tier(names, comments, issue_body):
    """The effective tier (process.md, Tiers). Refused or CannotTell as the close gate decides."""
    tier, labelled, proven, proposed = tier_record(names, comments, issue_body)
    if labelled:
        return tier
    # No tier label: the tier is the highest of Standard and the first owner PM: proposal
    # for the current body's hash (process.md, Tiers). Standard is the floor; a changed
    # body or no record at all is the project's CLOSE_UNPROVEN_TIER decision (C3).
    if not proven:
        settings = kit_settings()
        try:
            behaviour = settings.read_settings("agent-kit.conf")["CLOSE_UNPROVEN_TIER"][0]
        except Exception as error:
            raise Refused(str(error))  # the reader's reason is passed on
        if behaviour == "refuse":
            raise Refused("no owner PM: comment names the current body's hash (Body sha256:), and "
                          "CLOSE_UNPROVEN_TIER is 'refuse'; record a new body hash in a PM: comment "
                          "or add a tier label")
    if proposal_tier(proposed, "the current body's hash") == "heavy":
        tier = "heavy"
    # A Continued: record never lowers the tier (#325 C6): when a record of the current hash has
    # a Continued: line, the tier is at least the approved record's, read the same way, and Heavy
    # when there is no approved record to compare with.
    digest = body_digest(issue_body)
    if any(continued_values(c[2]) for c in hash_records(comments) if recorded_hash(c[2]) == digest):
        approved = approved_record(comments, digest)
        if approved is None:
            return "heavy"
        floor = proposal_tier(proposal_for(comments, recorded_hash(approved[2]))[1], "the approved record's hash")
        if floor == "heavy":
            tier = "heavy"
    return tier


def close_comment(comments, after_stamp, need_commit):
    """The latest owner Close-layout comment at or after after_stamp, or None."""
    best = None
    for stamp, index, body in prefixed(comments, "Orchestrator:"):
        if stamp < after_stamp:
            continue
        if (line_value(body, "Merge commit", HEX) and line_value(body, "Verify")
                and line_value(body, "Summary")
                and (not need_commit or line_value(body, "QA PASS commit", HEX))
                and (need_commit or line_value(body, "Human approved diff", r"yes"))):
            best = (stamp, index, body)
    return best


def check_close(issue, repo, reason):
    """The close decision of `make issue-close` for the issue's comments.

    Returns the Close comment's Merge commit (REASON completed), or None (not-planned).
    Raises Refused(reason) or CannotTell. The git checks of issue-close.sh are not here.
    """
    data = read_issue(issue, repo)
    comments, names, owner = data["comments"], data["names"], data["owner"]
    if data["state"] != "OPEN":
        raise Refused("the issue is not open")

    if reason == "not-planned":
        for stamp, _, body in prefixed(comments, "Orchestrator: Close as not planned"):
            date = line_value(body, "Human approved closure", r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
            review = line_value(body, "Backlog review")
            if date and review:
                waived = waived_gates(body)
                if waived:
                    raise Refused(f"the Close comment names `Waived: {waived[0]}`, but a not-planned close "
                                  "has no QA gate to waive")
                return None
        raise Refused("no owner Orchestrator comment starting 'Orchestrator: Close as not planned' with "
                      "'Human approved closure: <YYYY-MM-DD>' and 'Backlog review: <path or URL>' lines")

    if "approved" not in names:
        raise Refused("the issue does not carry the approved label")
    tier = effective_tier(names, comments, data["body"])

    if tier == "light":
        tier_check = [c for c in prefixed(comments, "Engineer:")
                      if re.search(r"^tier-check: PASS", c[2], re.M)]
        if not tier_check:
            raise Refused("no owner Engineer comment with a 'tier-check: PASS' line (Light)")
        light_close = close_comment(comments, tier_check[-1][0], False)
        if light_close is None:
            raise Refused("no owner Orchestrator Close comment at or after the tier-check comment with "
                          "Merge commit, Verify, Summary and 'Human approved diff: yes' lines (Light)")
        waived = waived_gates(light_close[2])
        if waived:
            raise Refused(f"the Close comment names `Waived: {waived[0]}`, but a Light close has no QA gate "
                          "to waive")
        return line_value(light_close[2], "Merge commit", HEX)

    found = verdicts(comments)
    if not found:
        raise Refused("no owner QA comment with a PASS verdict")
    engineer = engineer_commits(comments)
    latest_verdict = found[-1]
    latest_verdict_stamp = latest_verdict[0][0]
    latest_engineer = engineer[-1][0] if engineer else ""
    passes_all = [c for c, v in found if v == "PASS"]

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
            raise Refused("the latest owner QA verdict is FAIL and no owner Engineer commit comment follows "
                          "it, so no waiver can close this issue")
        if not passes_all:
            raise Refused("no owner QA comment with a PASS verdict")
        before = [c for c in engineer if c[0] <= passes_all[-1][0]]
        passes = passes_after(before[-1][0] if before else "")
    elif not normal_passes:
        recheck_needed = True
        before = [c for c in engineer if c[0] <= passes_all[-1][0]]
        passes = passes_after(before[-1][0] if before else "")
    if len(passes) < needed:
        if not passes:
            raise Refused("no owner QA comment with a PASS verdict")
        second_needed = True
    latest = passes[-1]
    close = close_comment(comments, latest[0], True)
    if close is None:
        raise Refused("no owner Orchestrator Close comment at or after the latest QA PASS with QA PASS commit, "
                      "Merge commit, Verify and Summary lines")
    named = line_value(close[2], "QA PASS commit", HEX)
    if named not in latest[2]:
        raise Refused("the QA PASS commit named in the Close comment does not appear in the latest owner QA "
                      "PASS comment")
    waived = waived_gates(close[2])
    if recheck_needed or second_needed or waived:
        settings = kit_settings()
        try:
            gates = settings.TABLE["WAIVABLE_GATES"][2][1]
        except Exception:
            raise CannotTell()  # settings.py holds no kit gate list to read
        # The gate names come from settings.py's one list, never copied here; its order is the
        # Heavy second launch, then the re-check (customizing.md, WAIVABLE_GATES).
        second_gate, recheck_gate = gates[0], gates[1]
        try:
            value = settings.read_settings("agent-kit.conf")["WAIVABLE_GATES"][0]
            waivable = () if value == "none" else tuple(value.split(","))
        except Exception as error:
            raise Refused(str(error))  # the reader's reason is passed on
        for gate in waived:
            if gate not in waivable:
                raise Refused(f"the Close comment names `Waived: {settings.echo(gate)}`, but WAIVABLE_GATES is "
                              f"{settings.echo(value)} in agent-kit.conf, so {settings.echo(gate)} cannot be "
                              "waived here")
        needed_gates = ([second_gate] if second_needed else []) + ([recheck_gate] if recheck_needed else [])
        for gate in needed_gates:
            if gate not in waivable:
                raise Refused(f"the close needs the {gate} waiver, but WAIVABLE_GATES is {settings.echo(value)} "
                              "in agent-kit.conf, so it cannot be waived here")
        # A waiver counts only when its ruling comment was posted at or after the latest Engineer
        # commit comment and the latest QA verdict; a tie counts as at or after.
        after = max(latest_engineer, latest_verdict_stamp)
        try:
            counted = {gate for item in settings.read_rulings(issue, owner, waivable)
                       if item["createdAt"] >= after for gate, _, _ in item["waivers"]}
        except Exception as error:
            raise Refused(str(error))  # the reader's reason is passed on
        for gate in needed_gates:
            if gate not in waived:
                if gate == recheck_gate and latest_verdict[1] == "FAIL":
                    raise Refused(f"the latest owner QA verdict is FAIL, and the close needs the {gate} waiver, "
                                  f"but the Close comment has no `Waived: {gate}` line")
                count = len(normal_passes) if gate == recheck_gate else len(passes)
                raise Refused(f"needs {needed} owner QA PASS comment(s) at or after the last Engineer commit "
                              f"comment; found {count}; the close needs the {gate} waiver, and the Close comment "
                              f"has no `Waived: {gate}` line")
            if gate not in counted:
                raise Refused(f"the Close comment names `Waived: {gate}`, but no counted `Waiver: {gate} - "
                              "<reason>` line in an owner Orchestrator: Ruling comment is posted at or after the "
                              "latest Engineer commit comment and QA verdict")
        for gate in waived:
            if gate not in needed_gates:
                raise Refused(f"the Close comment names `Waived: {gate}`, but the close did not need that "
                              "waiver; name only the gates it relied on")
    return line_value(close[2], "Merge commit", HEX)
