#!/usr/bin/env python3
"""Print an issue's next allowed step from its recorded history, and change nothing (#294).

Doc: `process.md`, Decision points
Doc: `process.md`, Second QA launch
Doc: `process.md`, Reading a return
Doc: `procedures/orchestrator-comments.md`, Assert clean record

Run from the project folder as `make next N=<issue number>` (templates/Makefile.github.mk),
which refuses a bad N with a usage line before anything runs, or directly:
    python3 -B <kit>/scripts/next.py <number>

What it reads, and only this:
- the issue and its comments, through github_api.py, with the GET shapes issue-close.sh uses
  (`gh api repos/<repo>/issues/<N>`, every page of `.../issues/<N>/comments?per_page=100`,
  and `gh api repos/<repo>`); the comment pages are read raw only to keep each comment's URL;
- agent-kit.conf (settings.py, with the issue's overrides and rulings, as `make settings N=`);
- `_docs/records/decisions/` (decisions.py), `.scratch/reflection-<N>-<role>.md` and
  `_docs/records/reflections/<N>.md` as text;
- git: only `git rev-parse --short HEAD` and `git status --porcelain -- <reflections file>`.
It writes nothing but standard output: no comment, label, close, commit or file.

The comment rules are issue_record.py's, the module issue-close.sh imports (owner filtering
and order, QA verdicts, Engineer commit comments, the hash and tier lines, waivers and the
Close comment), so `make next` and `make issue-close` read the record the same way. The body
hash check is issue-hash.py's; the routes are route-findings.py's; the open decision points
and rework items are decisions.py's (each loaded from this folder, so there is one parser).

The Assert clean record (procedures/orchestrator-comments.md, Assert clean record) is the
first line of an owner comment, exactly
    Orchestrator: Assert clean after <QA comment URL> at <short HEAD>: clean, HEAD unmoved
or the same with `not clean` (optionally `not clean: <what failed>`) in place of
`clean, HEAD unmoved`. A comment holding any Close comment line (`QA PASS commit:`,
`Merge commit:`, `Verify:`, `Summary:`) is not a record. A record names a verdict when its URL
is that QA comment's URL and it was posted at or after it. A verdict with no record naming
it is not clean; one whose first record says not clean is discarded, and once a later verdict
replaces it, it needs no clean record and makes no order breach.

Output, each a `<Label>: <value>` line (procedures/formats.md, The line rule), in this order:
    State: <state>
    Next: <one step>          a make command, a launch outline (the lines below), or a wait
    Role: / Issue: / Commit: / Launch: / Scope: / Input:   the launch outline only
    Missing: <record>         one per record the step still needs, or `none`
    Human: <judgment point>   one per point, or `none`
    Rule: `<file>.md`, <Section>
or, for a history it can't place, `State: unknown` and `Reason: <why>`, with no Next line.

States (the order they are tested in):
    unknown            Light (not covered), not open, unreadable, or a close the gate refuses
    issue-close-due    the close gate (check_close) allows the close: Next `make issue-close`
    records-missing    the gate allows it, but a counted verdict has no clean record
    discarded-verdict-counted  the gate allows it only by counting a verdict a not-clean
                       record discarded (the gate reads no record)
    not-approved       no `approved` label
    hash-mismatch      the body's sha256 is not the recorded one (make issue-hash)
    confirm-missing    no Confirm names this body's hash and nothing else backs it (below)
    body-rework-due    the human rejected the body point that backs the current text, or chose
                       another option: Next is the PM's step, with no Human line (#325 C5)
    engineer-due       no owner Engineer commit comment yet
    qa-due             no QA verdict since the last Engineer commit comment
    assert-clean-due   the latest verdict has no Assert clean record
    qa-rerun-due       the latest verdict's record says not clean, so it is discarded
    route-findings-due the latest counted verdict is FAIL
    second-qa-due      Heavy, one counted PASS since the last Engineer commit comment
    close-comment-due  the PASSes the tier needs are recorded
Choices (D-294-4): the hash check gates every state but issue-close-due and records-missing,
where the close gate's own tier rule decides, so the two agree (C7). Any Human line (an open
stop point, a finding routed to the human, an order breach, a hash mismatch) makes Next
wait for the human. An open continued point is a Human line only from close-comment-due on;
before that, one Human line asks for the review when the open points of every ledger file reach
DECISION_BUDGET (#242). A pending reflection (C6) holds back every launch, but not the Assert clean
record, which comes first after a QA launch.

An edited body (#325, body_held): after the hash check passes, and unless an owner Confirm
comment (`Approved by: human confirmation in session` and a `Body sha256:` line) names the
current hash, make next reads the hash records (owner `PM:` comments with a `Body sha256:`
line) of the current hash. The newest one with a `Continued:` line names the point. A
label-first issue is one whose newest hash record with a `Grooming authorised by:` line,
whatever hash it names, says `approved label`. confirm-missing, with a Human line naming the
point and the two ways out (the human confirms the current text, or the PM puts the approved
text back and records its hash again): a `Continued:` value that is not one point id, or two
`Continued:` lines; a point not in this issue's ledger, of another issue, of a kind other
than `body`, or a stop point; on a label-first issue, no Confirm comment before that record;
and a label-first issue with no `Continued:` line in any record of the current hash. Goes
on: an open continued `body` point of this issue; an approved one (a Missing line names the
hash record without `Continued:` until the PM posts it); and a groom-first issue with no
`Continued:` line. A rejected point, or another option, is body-rework-due until the body
holds another text: a repeated record of the rejected hash or a `reworked` entry doesn't
clear it.

Exit codes: 0 a step is offered; 3 the step waits for the human; 1 State: unknown; 2 usage.
Standard library only.
"""
from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import github_api  # noqa: E402
import issue_record  # noqa: E402
import settings  # noqa: E402


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


issue_hash = load("kit_issue_hash_for_next", "issue-hash.py")
route_findings = load("kit_route_findings_for_next", "route-findings.py")
decisions = load("kit_decisions_for_next", "decisions.py")
check_format = route_findings.check_format

USAGE = "Usage: make next N=<issue number>"
ROLES = ("pm", "engineer", "qa")
RECORD = re.compile(r"Orchestrator: Assert clean after (https://\S+) at ([0-9a-f]{7,40}): "
                    r"(clean, HEAD unmoved|not clean(?:: .+)?)[ \t]*")
CLOSE_LINES = ("QA PASS commit", "Merge commit", "Verify", "Summary")
RULE = {
    "approved": "`process.md`, Approved text",
    "engineer": "`process.md`, Lifecycle step 3",
    "qa": "`process.md`, Lifecycle step 4",
    "assert": "`process.md`, Lifecycle step 5",
    "fail": "`process.md`, Lifecycle step 6",
    "second": "`process.md`, Second QA launch",
    "close-comment": "`procedures/orchestrator-comments.md`, Close",
    "close": "`process.md`, Lifecycle step 9",
    "points": "`process.md`, Decision points",
    "reflection": "`process.md`, Reading a return",
}
QA_SCOPE = "`team/qa-engineer.md`, the whole check (a re-check's scope follows RECHECK)"
SECOND_SCOPE = ("`team/qa-engineer.md`, Code review; full diff "
                "(`procedures/orchestrator-comments.md`, Second QA launch message)")


class Unknown(Exception):
    """A history make next can't place; str() is the reason."""


def records_of(comments):
    """[(stamp, url, clean)] for the owner Assert clean records, in order."""
    found = []
    for stamp, _, body in comments:
        match = RECORD.fullmatch(body.split("\n", 1)[0].rstrip("\r"))
        if match is None or any(issue_record.line_value(body, label) for label in CLOSE_LINES):
            continue
        found.append((stamp, match.group(1), match.group(3).startswith("clean")))
    return found


class Advice:
    def __init__(self, ctx):
        self.ctx = ctx
        self.number = ctx["number"]
        self.state = None
        self.next = None
        self.outline = []
        self.missing = []
        self.human = []
        self.rule = None
        self.launch = False

    def url(self, comment):
        item = self.ctx["issue"]["comments"][comment[1]]
        value = item.get("url") if isinstance(item, dict) else None
        return value if isinstance(value, str) and value else f"the owner comment of {comment[0]}"

    def set(self, state, step, rule):
        self.state, self.next, self.rule = state, step, rule

    def set_launch(self, state, role, fresh, scope, inputs, rule):
        self.set(state, f"launch the {role} (outline below; the brief takes its facts from these lines)", rule)
        self.launch = True
        self.outline = [f"Role: {role}", f"Issue: #{self.number}", f"Commit: {self.ctx['head']}",
                        f"Launch: {fresh}", f"Scope: {scope}"] + [f"Input: {i}" for i in inputs]

    def ask(self, text, rule):
        """A judgment point (C5): a Human line, with the rule that makes it one."""
        self.human.append((text, rule))

    def lines(self):
        waiting = bool(self.human)
        if waiting:
            self.next = "waits for the human (the Human lines); no launch or close until each is answered"
            self.outline = []
            self.rule = self.human[0][1]
        out = [f"State: {self.state}", f"Next: {self.next}"] + self.outline
        out += [f"Missing: {m}" for m in self.missing] or ["Missing: none"]
        out += [f"Human: {h}" for h, _ in self.human] or ["Human: none"]
        out.append(f"Rule: {self.rule}")
        return out, 3 if waiting else 0


def is_confirm(body):
    """An owner Confirm comment's text: `Approved by: human confirmation in session` and a hash."""
    return (body.startswith("Orchestrator:") and issue_record.recorded_hash(body) is not None
            and re.search(r"^Approved by: human confirmation in session", body, re.M) is not None)


def body_held(advice, comments, digest, points, number):
    """True when the current body, recorded with the hash `digest`, holds back every launch
    (#325 C3 to C5), with advice's state, Next and Human lines set; False to go on, perhaps with
    a Missing line. Called after the hash check passed."""
    if any(is_confirm(c[2]) and issue_record.recorded_hash(c[2]) == digest for c in comments):
        return False  # the human confirmed this text, whatever the Continued: lines say
    records = issue_record.hash_records(comments)
    groomed = [c for c in records if re.search(r"^Grooming authorised by:", c[2], re.M)]
    label_first = bool(groomed) and re.search(r"^Grooming authorised by: approved label", groomed[-1][2],
                                              re.M) is not None
    current = [c for c in records if issue_record.recorded_hash(c[2]) == digest]
    edited = [c for c in current if issue_record.continued_values(c[2])]
    ways = ("the human confirms the current text (an Orchestrator Confirm comment naming Body sha256 "
            f"{digest}), or the PM puts the approved text back and records its hash again")

    def refuse(reason):
        advice.set("confirm-missing", "waits for the human", RULE["approved"])
        advice.ask(f"{reason}; {ways}", RULE["approved"])
        return True

    if not edited:
        if label_first:
            return refuse("label-first path: no owner Orchestrator Confirm comment with `Approved by: human "
                          f"confirmation in session` names Body sha256 {digest}")
        return False  # groom-first: the label approved the recorded text
    record = edited[-1]
    values = issue_record.continued_values(record[2])
    match = re.fullmatch(rf" ({check_format.DECISION_ID})", values[0]) if len(values) == 1 else None
    if match is None:
        said = ", ".join(settings.echo("Continued:" + v) for v in values)
        return refuse(f"the newest PM: hash record of Body sha256 {digest} with a Continued: line needs exactly "
                      f"one `Continued: D-{number}-<n>` line, but has {len(values)}: {said}; so no point backs the "
                      "edited body")
    point_id = match.group(1)
    point = points.get(point_id)
    if int(point_id.split("-")[1]) != number:
        return refuse(f"Continued: {point_id} names a point of another issue, not one of #{number}")
    if point is None:
        return refuse(f"Continued: {point_id} is not in this issue's ledger (`make decisions N={number}`), so the "
                      "review never showed the edit")
    if point.get("kind") != "body" or point["mode"] != "continue":
        return refuse(f"Continued: {point_id} is a {point['mode']} point of kind {point.get('kind')}; only a "
                      "continued point of kind body backs an edited body")
    if point["answer"] is not None and point["rework"]:
        # C5: the human rejected the edit or chose another option; the body still holds that text.
        other = "" if point["answer"] == "reject" else (
            f", or write the text of the option the human chose ({point['answer']}), which then goes through Confirm")
        advice.set("body-rework-due", f"launch the PM to put the approved text back in the body and record its hash "
                   f"again in a PM: comment{other}; no other role starts until then", RULE["approved"])
        advice.missing.append(f"the body without the text of {point_id}, which the human answered {point['answer']}")
        return True
    if label_first and not any(is_confirm(c[2]) and c[0:2] < record[0:2] for c in comments):
        return refuse(f"label-first path: Continued: {point_id} is in order, but no Confirm comment comes before "
                      "that record, so the text before the edit was never confirmed")
    if point["answer"] is not None and not any(c[0:2] > record[0:2] and not issue_record.continued_values(c[2])
                                               for c in current):
        advice.missing.append(f"a PM: hash record of Body sha256 {digest} without a Continued: line ({point_id} "
                              "is approved)")
    return False


def advise(ctx):
    """(output lines, exit code) for the gathered context (see gather)."""
    try:
        return derive(ctx)
    except Unknown as why:
        return [f"State: unknown", f"Reason: {why}"], 1


def derive(ctx):
    issue, repo, number = ctx["issue"], ctx["repo"], ctx["number"]
    try:
        data = issue_record.read_issue(issue, repo)
    except issue_record.CannotTell:
        raise Unknown("the issue or a comment is missing a field or malformed, so nothing can be decided")
    comments, names = data["comments"], data["names"]
    if issue_record.label_tier(names) == "light":
        raise Unknown("Light is not covered (a tier:light label); make next covers Standard and Heavy")
    if data["state"] != "OPEN":
        raise Unknown("the issue is not open")
    advice = Advice(ctx)
    records = records_of(comments)
    found = issue_record.verdicts(comments)
    engineer = issue_record.engineer_commits(comments)
    floor = engineer[-1][0] if engineer else ""
    after = [(c, v) for c, v in found if c[0] >= floor]
    points = ctx["points"]
    open_points = [p for p in points.values() if p["answer"] is None]
    rework = [p for p in points.values() if p["rework"] and p["reworked"] is None]

    def record(comment, before=None):
        """True (clean), False (not clean) or None (no record) for a QA comment."""
        for stamp, url, clean in records:
            if stamp >= comment[0] and url == advice.url(comment) and (before is None or stamp <= before):
                return clean
        return None

    def ask_points(mode=None):
        """A Human line per open point, or per open point of one mode."""
        for p in open_points:
            if mode in (None, p["mode"]):
                advice.ask(f"decision point {p['id']} is open (mode {p['mode']}); answer it first "
                           f"(`make decisions N={number}`)", RULE["points"])

    def ask_review():
        """One Human line when the open continued points of every issue reach the budget (#242)."""
        total, budget = ctx["open_total"], int(check_format.setting(ctx["values"], "DECISION_BUDGET"))
        if decisions.budget_state(total, budget) != "within budget":
            advice.ask(f"the open continued points ({total}) have reached DECISION_BUDGET ({budget}): stop for the "
                       "review alone, and launch no role until it is answered (`make decisions`)", RULE["points"])

    # The close gate decides first: make next offers make issue-close only when it would close.
    try:
        merge = issue_record.check_close(issue, repo, "completed")
    except issue_record.Refused as why:
        merge = None
        if found and issue_record.close_comment(comments, found[-1][0][0], True):
            raise Unknown(f"a Close comment is posted, but make issue-close would refuse: {why}")
    except issue_record.CannotTell:
        raise Unknown("make issue-close could not tell whether the issue may be closed")
    # A verdict whose first record says not clean is discarded (Lifecycle step 5); once a later
    # verdict replaces it, it needs no clean record and makes no order breach (F-294-1).
    replaced = [c for c, _ in found[:-1] if record(c) is False]
    if merge is not None:
        needed = [c for c, _ in after] + ([found[-1][0]] if found and found[-1][0] not in
                                         [c for c, _ in after] else [])
        lacking = [c for c in needed if record(c) is not True and c not in replaced]
        without = None
        if replaced and not lacking:
            # The close gate reads no record, so it may count a discarded verdict: ask it again
            # without the discarded comments.
            kept = [item for index, item in enumerate(issue["comments"])
                    if index not in {c[1] for c in replaced}]
            try:
                issue_record.check_close(dict(issue, comments=kept), repo, "completed")
            except (issue_record.Refused, issue_record.CannotTell) as why:
                without = str(why) or "it cannot tell"
        if without is not None:
            advice.set("discarded-verdict-counted", "waits for the human (the Human line)", RULE["assert"])
            advice.ask("the close counts a QA verdict an Assert clean record discarded; without it, make "
                       f"issue-close would refuse: {without}", RULE["assert"])
        elif lacking:
            advice.set("records-missing", "waits for the human (the Human line)", RULE["assert"])
            advice.missing = [f"a clean Assert clean record naming {advice.url(c)}" for c in lacking]
            advice.ask("the Close comment is posted, but these QA verdicts have no clean Assert clean record, so "
                       "the record doesn't show QA changed nothing; the human decides", RULE["assert"])
        else:
            advice.set("issue-close-due", f"make issue-close N={number}", RULE["close"])
        ask_points()
        if rework:
            advice.missing += [f"rework {p['id']}: its reworked entry (`make decisions N={number}`)" for p in rework]
            advice.ask("a rework item has no reworked entry, and Lifecycle step 9 refuses the close", RULE["close"])
        return advice.lines()

    if "approved" not in names:
        advice.set("not-approved", "waits for the human", RULE["approved"])
        advice.ask("the issue has no approved label; the human reads the groomed body and labels it",
                   RULE["approved"])
        ask_points("stop")
        return advice.lines()
    body = data["body"]
    if not isinstance(body, str):
        raise Unknown("the issue body is not text")
    digest = issue_record.body_digest(body)
    if ctx["recorded"] != digest:
        advice.set("hash-mismatch", "waits for the human", RULE["approved"])
        advice.ask(f"Body sha256 {digest} is not the recorded {ctx['recorded'] or 'none'} "
                   f"(`make issue-hash N={number}`); show the human the diff of the body", RULE["approved"])
        ask_points("stop")
        return advice.lines()
    if body_held(advice, comments, digest, points, number):
        ask_points("stop")
        return advice.lines()
    try:
        tier = issue_record.effective_tier(names, comments, body)
    except issue_record.Refused as why:
        raise Unknown(f"the effective tier can't be read: {why}")
    except issue_record.CannotTell:
        raise Unknown("the effective tier can't be read")
    if tier == "light":
        raise Unknown("Light is not covered")

    for (first, v1), (second, _) in zip(after, after[1:]):
        between = record(first, before=second[0])
        if between is False:
            continue  # discarded by a not-clean record and re-run: Lifecycle step 5 followed (F-294-1)
        if between is None:
            advice.ask(f"order breach: QA comments {advice.url(first)} and {advice.url(second)} have no Assert "
                       "clean record between them (a parallel launch?), and the process doesn't say which "
                       "verdict stands", RULE["assert"])
        elif v1 == "FAIL":
            advice.ask(f"order breach: QA comment {advice.url(second)} follows the FAIL {advice.url(first)} "
                       "with no Engineer commit comment between them", RULE["fail"])

    if rework:
        advice.set_launch("engineer-due", "Engineer", "resumed or fresh (`process.md`, Orchestrator)",
                          "the rework items (`team/software-engineer.md`)",
                          [f"rework {p['id']}: {p['rollback']}" for p in rework], RULE["engineer"])
        advice.missing += [f"rework {p['id']}: a commit and its reworked entry" for p in rework]
    elif not engineer:
        advice.set_launch("engineer-due", "Engineer", "fresh",
                          "every acceptance criterion (`team/software-engineer.md`)", ["none"],
                          RULE["engineer"])
    elif not after:
        inputs = [f"the Engineer comment {advice.url(engineer[-1])}"]
        if found:
            inputs.append(f"the latest QA comment {advice.url(found[-1][0])}")
        advice.set_launch("qa-due", "QA", "fresh", QA_SCOPE, inputs, RULE["qa"])
    else:
        latest, verdict = after[-1]
        clean = record(latest)
        counted = [(c, v) for c, v in after if record(c) is True]
        passes = [c for c, v in counted if v == "PASS"]
        if clean is None:
            advice.set("assert-clean-due", "make assert-clean, confirm HEAD is unmoved, then post the Assert clean "
                       f"record (`make issue-comment N={number} FILE=.scratch/<name>.md`)", RULE["assert"])
            advice.missing.append(f"an Assert clean record naming {advice.url(latest)}")
        elif clean is False:
            second = tier == "heavy" and any(c[0] < latest[0] for c in passes)
            advice.set_launch("qa-rerun-due", "QA", "fresh", SECOND_SCOPE if second else QA_SCOPE,
                              [f"the discarded QA comment {advice.url(latest)} (its record says not clean)"],
                              RULE["assert"])
        elif verdict == "FAIL":
            try:
                routes = route_findings.route(number, ctx["values"], check_format.owner_qa_comments(ctx["dump"]))
            except check_format.CheckError as error:
                raise Unknown(f"make route-findings would refuse: {error.place}: {error.reason}")
            fix = [r.split()[0] for r in routes if " route engineer " in f" {r} "]
            for line in routes:
                if " route human " in f" {line} ":
                    advice.ask(f"finding {line.split()[0]} routes to the human: ship, fix or amend",
                               RULE["fail"])
            advice.set_launch("route-findings-due", "Engineer", "resumed or fresh (`process.md`, Orchestrator)",
                              "the findings `make route-findings` routes to engineer",
                              [f"the latest QA comment {advice.url(latest)}"] + [f"finding {f}" for f in fix],
                              RULE["fail"])
            advice.next = (f"make route-findings N={number}, then launch the Engineer for the findings it routes "
                           "to engineer (outline below)")
            advice.missing.append("a new owner Engineer: comment that reports a commit, before any QA launch")
        elif tier == "heavy" and len(passes) < 2:
            advice.set_launch("second-qa-due", "QA", "fresh, never resumed", SECOND_SCOPE,
                              [f"the first PASS {advice.url(passes[0])}"], RULE["second"])
        else:
            advice.set("close-comment-due", f"make issue-comment N={number} FILE=.scratch/<name>.md (the Close "
                       "comment, after the human's merge and git fetch origin)", RULE["close-comment"])
            advice.missing.append("the human's merge of the pull request, named on the Close comment's "
                                  "Merge commit: line")

    # An open stop point waits in every state. A continued point waits only once the Close comment
    # is due, or, as one review line, at the budget (#242). Points come first in the Human lines.
    others, advice.human = advice.human, []
    if advice.state == "close-comment-due":
        ask_points()
    else:
        ask_points("stop")
        ask_review()
    advice.human += others

    pending = ctx["reflections"]
    if pending:
        advice.missing += pending
        if advice.launch and not advice.human:
            advice.next = ("append and commit the reflection on the Missing lines first; then run make next again "
                           "for the launch")
            advice.outline = []
            advice.rule = RULE["reflection"]
    return advice.lines()


def git(*args):
    done = subprocess.run(["git", *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
    if done.returncode != 0:
        raise Unknown(f"git {args[0]} failed here (run make next from the project folder)")
    return done.stdout


def pending_reflections(number):
    """Missing lines for each reflection not yet appended to, or not committed in, the issue's file."""
    record = Path("_docs/records/reflections") / f"{number}.md"
    text = record.read_text(encoding="utf-8") if record.is_file() else ""
    lines = text.splitlines()
    out = []
    for role in ROLES:
        path = Path(".scratch") / f"reflection-{number}-{role}.md"
        if not path.is_file():
            continue
        heading = next((ln.rstrip() for ln in path.read_text(encoding="utf-8").splitlines()
                        if ln.startswith("### ")), None)
        if heading is not None and heading not in lines:
            out.append(f"append {path} to {record}, then commit that file on its own")
    if git("status", "--porcelain", "--", str(record)).strip():
        out.append(f"commit {record} on its own (it has uncommitted changes)")
    return out


def issue_values(dump, number):
    """read_settings at the issue level, from the issue in memory (as `make settings N=`)."""
    values = settings.read_settings(settings.CONF)
    for name, (value, line) in settings.read_overrides(dump, number).items():
        values[name] = (value, f"issue #{number} body line {line}")
    gates = values["WAIVABLE_GATES"][0]
    waivable = () if gates == "none" else tuple(gates.split(","))
    for comment in settings.read_rulings(dump, dump["repositoryOwner"]["login"], waivable):
        for name, value, line in comment["rulings"]:
            values[name] = (value, f"issue #{number} ruling")
    return values


def gather(number: int) -> dict:
    """Everything advise() reads, from GitHub (GET only), the conf, the ledger, files and git."""
    try:
        repo_name = github_api.conf_repo()
        issue = github_api.head(repo_name, str(number))
        raw = github_api.gh_api_pages(f"repos/{repo_name}/issues/{number}/comments")
        repo = github_api.owner(repo_name)
    except ValueError as error:
        raise Unknown(f"cannot read issue {number}: {error}")
    comments = []
    for item in raw:
        if not isinstance(item, dict):
            raise Unknown(f"cannot read issue {number}: a comment is malformed")
        comment = {}
        if "user" in item:
            comment["author"] = github_api.login_of(item["user"])
        for source, target in (("body", "body"), ("created_at", "createdAt"), ("html_url", "url")):
            if source in item:
                comment[target] = item[source]
        comments.append(comment)
    issue["comments"] = comments
    owner = repo.get("owner") if isinstance(repo, dict) else None
    if not isinstance(owner, dict) or not isinstance(owner.get("login"), str) or not owner["login"]:
        raise Unknown("cannot read the repository owner")
    dump = dict(issue, number=number, repositoryOwner={"login": owner["login"]})
    try:
        recorded = issue_hash.recorded_hash(comments, owner["login"])
    except ValueError as error:
        raise Unknown(f"cannot read the recorded hash: {error}")
    try:
        values = issue_values(dump, number)
    except (settings.SettingsError, KeyError, TypeError) as error:
        raise Unknown(f"the settings refuse: {error}")
    try:
        ledger = decisions.read_ledger(decisions.LEDGER)
    except decisions.Refusal as error:
        raise Unknown(f"make decisions would refuse: {error.place}: {error.reason}")
    return {"number": number, "issue": issue, "repo": repo, "dump": dump, "recorded": recorded,
            "values": values, "points": ledger.get(number, {}), "open_total": decisions.open_points(ledger),
            "reflections": pending_reflections(number),
            "head": git("rev-parse", "--short", "HEAD").strip()}


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or not github_api.NUMBER.fullmatch(args[0]) or len(args[0]) > 9:
        print(USAGE, file=sys.stderr)
        return 2
    number = int(args[0])
    try:
        ctx = gather(number)
    except Unknown as why:
        lines, code = [f"State: unknown", f"Reason: {why}"], 1
    else:
        lines, code = advise(ctx)
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())
