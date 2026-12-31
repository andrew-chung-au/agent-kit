"""Tests for next.py and the `make next` target (issue #294).

Two kinds of test:
- in-process: next.py's advise() on a gathered context built here (the issue, its comments with
  their URLs, the recorded hash, the settings, the ledger points and the pending reflections),
  one case per state, launch order, record, outline and judgment point (C1 to C5);
- end to end: next.py run as `make next` runs it, in a throwaway git repository under .scratch/
  with the fake GitHub API (fake_gh_rest.py) first on PATH, for the reflections (C6), the
  read-only limits (C8, with a gh that fails on any write argument and tests/git_stub.py
  failing every git subcommand but the five allowed) and the refused N values.
The C7 comparison captures every fixture test_issue_close.py passes to its close helpers, adds a
clean Assert clean record after each QA verdict, and compares make next's offer of
`make issue-close` with issue-close.sh's own checker (run from the script's text) on each.
No network and no real GitHub.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

import git_stub
import test_issue_close as tic
from fake_gh_rest import FAKE_GH, rest_config
from kit_repo import build_env, new_workdir
from test_route_findings import block, qa

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "agent-kit"
SCRIPT = KIT / "scripts" / "next.py"
CLOSE_SCRIPT = KIT / "scripts" / "issue-close.sh"

_spec = importlib.util.spec_from_file_location("kit_next_for_tests", SCRIPT)
nxt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nxt)
issue_record = nxt.issue_record
settings = nxt.settings

OWNER = "the-owner"
OTHER = "someone-else"
BODY = "Groomed issue body for the next-step tests.\n"
DIGEST = issue_record.body_digest(BODY)
VALUES = settings.read_settings(str(REPO / "agent-kit.conf"))
GH_REPO = tic.GH_REPO


def url(n: int) -> str:
    return f"https://github.com/o/r/issues/7#issuecomment-{1000 + n}"


def c(body: str, n: int, login: str = OWNER) -> dict:
    return {"author": {"login": login}, "body": body, "createdAt": f"2026-12-10T10:{n:02d}:00Z", "url": url(n)}


def pm(tier="standard", digest=DIGEST, n=0) -> dict:
    return c(f"PM: groomed\nProposed tier: {tier}\nBody sha256: {digest}", n)


def eng(n: int) -> dict:
    return c("Engineer: built it, commit 1a2b3c4 on the branch\nVerify: PASS", n)


def qpass(n: int) -> dict:
    return c(qa(), n)


def qfail(n: int, category="defect") -> dict:
    return c(qa(block("F-7-1", category=category)), n)


def rec(n: int, of: int, clean=True, login=OWNER) -> dict:
    result = "clean, HEAD unmoved" if clean else "not clean: HEAD moved"
    return c(f"Orchestrator: Assert clean after {url(of)} at abc1234: {result}", n, login)


def close(n: int) -> dict:
    return c("Orchestrator: closing.\nQA PASS commit: 1a2b3c4\nMerge commit: def5678\nVerify: PASS\n"
             "Summary: _session-summaries/x.md", n)


def ledger_point(k: int, mode: str, effort: str = "S", kind: str = "choice", answer=None, rework=False,
                 reworked=None) -> dict:
    """A point of issue 7, as decisions.read_ledger returns it (open unless answered)."""
    return {"id": f"D-7-{k}", "kind": kind, "answer": answer, "mode": mode, "effort": effort, "rework": rework,
            "reworked": reworked, "rollback": "put the approved text back"}


def ctx(comments, labels=("approved",), body=BODY, points=None, reflections=(), elsewhere=0) -> dict:
    """`elsewhere`: the open continued points of the other issues' ledger files."""
    issue = {"number": 7, "state": "OPEN", "labels": [{"name": n} for n in labels],
             "author": {"login": OWNER}, "body": body, "comments": list(comments)}
    return {"number": 7, "issue": issue, "repo": {"owner": {"login": OWNER}},
            "dump": dict(issue, repositoryOwner={"login": OWNER}),
            "recorded": nxt.issue_hash.recorded_hash(list(comments), OWNER), "values": VALUES,
            "points": points or {}, "open_total": nxt.decisions.open_points({7: points or {}}) + elsewhere,
            "reflections": list(reflections), "head": "abc1234"}


def advise(comments, **kw):
    lines, code = nxt.advise(ctx(comments, **kw))
    return lines, code


def field(lines, label):
    return [line[len(label) + 2:] for line in lines if line.startswith(label + ": ")]


HEAVY = ("approved",)  # with pm("heavy"): Heavy by the approved proposal


class StateTest(unittest.TestCase):
    """C1: one case per state, with the printed lines and the exit code."""

    def assert_state(self, comments, state, code, **kw):
        lines, got = advise(comments, **kw)
        self.assertEqual(field(lines, "State"), [state], lines)
        self.assertEqual(got, code, lines)
        if state != "unknown":
            self.assertEqual([line.split(": ", 1)[0] for line in lines][:2], ["State", "Next"])
            self.assertTrue(field(lines, "Missing"))
            self.assertTrue(field(lines, "Human"))
            self.assertEqual(len(field(lines, "Rule")), 1)
            self.assertEqual(lines[-1].split(": ", 1)[0], "Rule")
        return lines

    def test_not_approved(self):
        lines = self.assert_state([pm()], "not-approved", 3, labels=())
        self.assertIn("waits for the human", field(lines, "Next")[0])
        self.assertEqual(field(lines, "Rule"), ["`process.md`, Approved text"])

    def test_hash_mismatch(self):
        lines = self.assert_state([pm(digest="a" * 64), eng(1)], "hash-mismatch", 3)
        self.assertIn("show the human the diff", field(lines, "Human")[0])
        self.assertIn(DIGEST, field(lines, "Human")[0])

    def test_no_hash_record_is_a_mismatch(self):
        self.assert_state([eng(1)], "hash-mismatch", 3)

    def test_engineer_due(self):
        lines = self.assert_state([pm()], "engineer-due", 0)
        self.assertEqual(field(lines, "Role"), ["Engineer"])
        self.assertEqual(field(lines, "Rule"), ["`process.md`, Lifecycle step 3"])

    def test_qa_due_after_the_engineer_commit(self):
        lines = self.assert_state([pm(), eng(1)], "qa-due", 0)
        self.assertEqual(field(lines, "Role"), ["QA"])
        self.assertEqual(field(lines, "Missing"), ["none"])

    def test_assert_clean_record_missing_after_any_verdict(self):
        for verdict in (qpass(2), qfail(2)):
            with self.subTest(verdict=verdict["body"][:8]):
                lines = self.assert_state([pm(), eng(1), verdict], "assert-clean-due", 0)
                self.assertTrue(field(lines, "Next")[0].startswith("make assert-clean"))
                self.assertEqual(field(lines, "Missing"), [f"an Assert clean record naming {url(2)}"])

    def test_fail_and_route_findings_due(self):
        lines = self.assert_state([pm(), eng(1), qfail(2), rec(3, 2)], "route-findings-due", 0)
        self.assertTrue(field(lines, "Next")[0].startswith("make route-findings N=7"))
        self.assertEqual(field(lines, "Rule"), ["`process.md`, Lifecycle step 6"])

    def test_heavy_second_launch_due(self):
        lines = self.assert_state([pm("heavy"), eng(1), qpass(2), rec(3, 2)], "second-qa-due", 0)
        self.assertEqual(field(lines, "Rule"), ["`process.md`, Second QA launch"])

    def test_close_comment_due_standard_and_heavy(self):
        lines = self.assert_state([pm(), eng(1), qpass(2), rec(3, 2)], "close-comment-due", 0)
        self.assertTrue(field(lines, "Next")[0].startswith("make issue-comment N=7"))
        self.assertEqual(field(lines, "Rule"), ["`procedures/orchestrator-comments.md`, Close"])
        self.assert_state([pm("heavy"), eng(1), qpass(2), rec(3, 2), qpass(4), rec(5, 4)],
                          "close-comment-due", 0)

    def test_issue_close_due(self):
        lines = self.assert_state([pm(), eng(1), qpass(2), rec(3, 2), close(4)], "issue-close-due", 0)
        self.assertEqual(field(lines, "Next"), ["make issue-close N=7"])
        self.assertEqual(field(lines, "Rule"), ["`process.md`, Lifecycle step 9"])

    def test_unknown_prints_a_reason_no_next_and_exits_non_zero(self):
        cases = {
            "light": ([pm(), eng(1)], ("approved", "tier:light"), "Light is not covered"),
            "refused close": ([pm(), eng(1), qpass(2), rec(3, 2),
                               c("Orchestrator: closing.\nQA PASS commit: 0badc0d\nMerge commit: def5678\n"
                                 "Verify: PASS\nSummary: s.md", 4)], ("approved",), "make issue-close would refuse"),
            "malformed comment": ([{"body": "QA: PASS"}], ("approved",), "malformed"),
        }
        for name, (comments, labels, reason) in cases.items():
            with self.subTest(name=name):
                lines, code = advise(comments, labels=labels)
                self.assertEqual(lines[0], "State: unknown")
                self.assertIn(reason, field(lines, "Reason")[0])
                self.assertEqual(field(lines, "Next"), [])
                self.assertEqual(code, 1)


class LaunchOrderTest(unittest.TestCase):
    """C2: the Heavy second launch only after a PASS and its clean record."""

    def test_second_launch_before_the_first_pass_is_refused(self):
        lines, _ = advise([pm("heavy"), eng(1)])
        self.assertEqual(field(lines, "State"), ["qa-due"])
        self.assertNotIn(nxt.SECOND_SCOPE, field(lines, "Scope"))

    def test_second_launch_before_the_record_is_refused(self):
        lines, _ = advise([pm("heavy"), eng(1), qpass(2)])
        self.assertEqual(field(lines, "State"), ["assert-clean-due"])
        self.assertEqual(field(lines, "Missing"), [f"an Assert clean record naming {url(2)}"])

    def test_no_qa_launch_after_a_fail_before_a_new_commit(self):
        lines, _ = advise([pm("heavy"), eng(1), qfail(2), rec(3, 2)])
        self.assertNotIn("QA", field(lines, "Role"))
        self.assertIn("a new owner Engineer: comment that reports a commit, before any QA launch",
                      field(lines, "Missing"))

    def test_a_qa_verdict_after_a_fail_with_no_commit_is_a_breach(self):
        lines, code = advise([pm("heavy"), eng(1), qfail(2), rec(3, 2), qpass(4), rec(5, 4)])
        self.assertEqual(code, 3)
        self.assertTrue(any(url(4) in h and url(2) in h for h in field(lines, "Human")))

    def test_parallel_launch_from_287(self):
        # #287: one fix round, two QA launches in parallel; both verdicts minutes apart, no record between.
        for extra in ([], [rec(5, 2), rec(6, 3)]):
            with self.subTest(records_after=bool(extra)):
                lines, code = advise([pm("heavy"), eng(1), qpass(2), qpass(3)] + extra)
                self.assertEqual(code, 3)
                human = field(lines, "Human")
                self.assertTrue(any(url(2) in h and url(3) in h and "which verdict stands" in h for h in human))
                self.assertIn("waits for the human", field(lines, "Next")[0])

    def test_standard_is_never_offered_a_second_launch(self):
        lines, _ = advise([pm("standard"), eng(1), qpass(2), rec(3, 2)])
        self.assertEqual(field(lines, "State"), ["close-comment-due"])

    def test_allowed_heavy_second_launch(self):
        lines, code = advise([pm("heavy"), eng(1), qpass(2), rec(3, 2)])
        self.assertEqual(code, 0)
        self.assertEqual(field(lines, "Scope"), [nxt.SECOND_SCOPE])


class RecordTest(unittest.TestCase):
    """C3: what counts as an Assert clean record."""

    def test_clean_none_and_not_clean(self):
        self.assertEqual(field(advise([pm(), eng(1), qpass(2), rec(3, 2)])[0], "State"), ["close-comment-due"])
        self.assertEqual(field(advise([pm(), eng(1), qpass(2)])[0], "State"), ["assert-clean-due"])
        lines, _ = advise([pm(), eng(1), qpass(2), rec(3, 2, clean=False)])
        self.assertEqual(field(lines, "State"), ["qa-rerun-due"])
        self.assertEqual(field(lines, "Role"), ["QA"])

    def test_refused_records_count_as_none(self):
        for name, record in (("another account", rec(3, 2, login=OTHER)),
                             ("another QA comment", rec(3, 99)),
                             ("holds a Close line", c(rec(3, 2)["body"] + "\nVerify: PASS", 3))):
            with self.subTest(name=name):
                self.assertEqual(field(advise([pm(), eng(1), qpass(2), record])[0], "State"),
                                 ["assert-clean-due"])

    def test_the_close_check_ignores_a_record_after_the_latest_pass(self):
        comments = [pm(), eng(1), qpass(2), close(3), rec(4, 2, clean=False)]
        view = {"number": 7, "state": "OPEN", "labels": [{"name": "approved"}], "author": {"login": OWNER},
                "body": BODY, "comments": comments}
        repo = {"owner": {"login": OWNER}}
        self.assertEqual(issue_record.check_close(view, repo, "completed"), "def5678")
        self.assertEqual(run_checker(view, repo, REPO).returncode, 0)


def gate(comments):
    """issue-close.sh's own checker on these comments: True when it would allow the close."""
    view = {"number": 7, "state": "OPEN", "labels": [{"name": "approved"}], "author": {"login": OWNER},
            "body": BODY, "comments": comments}
    return run_checker(view, {"owner": {"login": OWNER}}, REPO).returncode == 0


class DiscardedVerdictTest(unittest.TestCase):
    """F-294-1: a verdict a not-clean record discarded, then re-run, is Lifecycle step 5 followed."""

    def assert_no_breach(self, lines, code):
        self.assertNotEqual(code, 3, lines)
        self.assertEqual(field(lines, "Human"), ["none"], lines)

    def test_a_discarded_fail_re_run_standard_and_heavy(self):
        for tier in ("standard", "heavy"):
            with self.subTest(tier=tier):
                history = [pm(tier), eng(1), qfail(2), rec(3, 2, clean=False), qpass(4), rec(5, 4)]
                lines, code = advise(history)
                self.assert_no_breach(lines, code)
                self.assertEqual(field(lines, "State"),
                                 ["second-qa-due" if tier == "heavy" else "close-comment-due"])

    def test_a_discarded_pass_re_run_standard_and_heavy(self):
        for tier in ("standard", "heavy"):
            with self.subTest(tier=tier):
                history = [pm(tier), eng(1), qpass(2), rec(3, 2, clean=False), qpass(4), rec(5, 4)]
                lines, code = advise(history)
                self.assert_no_breach(lines, code)
                self.assertEqual(field(lines, "State"),
                                 ["second-qa-due" if tier == "heavy" else "close-comment-due"])
                if tier == "heavy":
                    self.assertEqual(field(lines, "Input"), [f"the first PASS {url(4)}"])

    def test_the_re_run_still_needs_its_own_record(self):
        lines, _ = advise([pm(), eng(1), qfail(2), rec(3, 2, clean=False), qpass(4)])
        self.assertEqual(field(lines, "State"), ["assert-clean-due"])
        self.assertEqual(field(lines, "Missing"), [f"an Assert clean record naming {url(4)}"])

    def test_close_agrees_with_the_gate_after_a_discarded_verdict(self):
        cases = {
            "standard, discarded FAIL": [pm(), eng(1), qfail(2), rec(3, 2, clean=False), qpass(4), rec(5, 4),
                                         close(6)],
            "standard, discarded PASS": [pm(), eng(1), qpass(2), rec(3, 2, clean=False), qpass(4), rec(5, 4),
                                         close(6)],
            "heavy, discarded FAIL": [pm("heavy"), eng(1), qfail(2), rec(3, 2, clean=False), qpass(4), rec(5, 4),
                                      qpass(6), rec(7, 6), close(8)],
            "heavy, discarded PASS": [pm("heavy"), eng(1), qpass(2), rec(3, 2, clean=False), qpass(4), rec(5, 4),
                                      qpass(6), rec(7, 6), close(8)],
        }
        for name, history in cases.items():
            with self.subTest(name=name):
                self.assertTrue(gate(history))
                lines, code = advise(history)
                self.assertEqual(field(lines, "Next"), ["make issue-close N=7"], lines)
                self.assertEqual(code, 0)

    def test_a_discarded_pass_the_gate_needs_is_not_counted(self):
        # Heavy: the gate reads no record, so it counts the discarded PASS as one of two.
        history = [pm("heavy"), eng(1), qpass(2), rec(3, 2, clean=False), qpass(4), rec(5, 4), close(6)]
        self.assertTrue(gate(history))
        lines, code = advise(history)
        self.assertEqual(field(lines, "State"), ["discarded-verdict-counted"])
        self.assertEqual(code, 3)
        self.assertIn("needs 2 owner QA PASS", field(lines, "Human")[0])

    def test_a_discarded_verdict_with_no_re_run_still_asks_for_a_fresh_launch(self):
        lines, _ = advise([pm(), eng(1), qfail(2), rec(3, 2, clean=False)])
        self.assertEqual(field(lines, "State"), ["qa-rerun-due"])


class OutlineTest(unittest.TestCase):
    """C4: a launch prints an outline whose facts come from the record."""

    def outline(self, lines):
        return {label: field(lines, label) for label in ("Role", "Issue", "Commit", "Launch", "Scope", "Input")}

    def test_engineer_fix_launch(self):
        got = self.outline(advise([pm(), eng(1), qfail(2), rec(3, 2)])[0])
        self.assertEqual(got["Role"], ["Engineer"])
        self.assertEqual(got["Issue"], ["#7"])
        self.assertEqual(got["Commit"], ["abc1234"])
        self.assertTrue(got["Launch"][0].startswith("resumed or fresh"))
        self.assertEqual(got["Input"], [f"the latest QA comment {url(2)}", "finding F-7-1"])

    def test_first_qa_launch(self):
        got = self.outline(advise([pm(), eng(1)])[0])
        self.assertEqual((got["Role"], got["Launch"], got["Scope"]), (["QA"], ["fresh"], [nxt.QA_SCOPE]))
        self.assertEqual(got["Input"], [f"the Engineer comment {url(1)}"])

    def test_a_re_check_passes_the_latest_qa_comment(self):
        got = self.outline(advise([pm(), eng(1), qfail(2), rec(3, 2), eng(4)])[0])
        self.assertEqual(got["Input"], [f"the Engineer comment {url(4)}", f"the latest QA comment {url(2)}"])

    def test_heavy_second_launch(self):
        got = self.outline(advise([pm("heavy"), eng(1), qpass(2), rec(3, 2)])[0])
        self.assertEqual(got["Launch"], ["fresh, never resumed"])
        self.assertIn("`team/qa-engineer.md`, Code review", got["Scope"][0])
        self.assertIn("full diff", got["Scope"][0])
        self.assertIn("`procedures/orchestrator-comments.md`, Second QA launch message", got["Scope"][0])
        self.assertEqual(got["Input"], [f"the first PASS {url(2)}"])


class JudgmentTest(unittest.TestCase):
    """C5: each kind of judgment point is a Human line, and Next waits."""

    def assert_waits(self, lines, code, fragment):
        self.assertEqual(code, 3)
        self.assertIn("waits for the human", field(lines, "Next")[0])
        self.assertEqual(field(lines, "Role"), [])
        self.assertTrue(any(fragment in h for h in field(lines, "Human")), lines)

    def test_a_finding_routed_to_the_human(self):
        lines, code = advise([pm(), eng(1), qfail(2, category="criterion"), rec(3, 2)])
        self.assert_waits(lines, code, "F-7-1 routes to the human: ship, fix or amend")

    def test_an_open_decision_point(self):
        point = {"id": "D-7-1", "answer": None, "mode": "stop", "rework": False, "reworked": None}
        lines, code = advise([pm(), eng(1)], points={"D-7-1": point})
        self.assert_waits(lines, code, "decision point D-7-1 is open")
        self.assertEqual(field(lines, "Rule"), ["`process.md`, Decision points"])

    def test_a_body_hash_mismatch(self):
        lines, code = advise([pm(digest="b" * 64), eng(1)])
        self.assert_waits(lines, code, "show the human the diff")

    def test_an_order_breach(self):
        lines, code = advise([pm("heavy"), eng(1), qpass(2), qpass(3)])
        self.assert_waits(lines, code, "order breach")


class ContinuedPointTest(unittest.TestCase):
    """#242 C16: make next waits for a continued point only at the budget and at the close."""

    # The steps the issue names: a launch (each role), an Assert clean record, a findings route.
    STEPS = {
        "engineer-due": [pm()],
        "qa-due": [pm(), eng(1)],
        "assert-clean-due": [pm(), eng(1), qpass(2)],
        "qa-rerun-due": [pm(), eng(1), qpass(2), rec(3, 2, clean=False)],
        "route-findings-due": [pm(), eng(1), qfail(2), rec(3, 2)],
        "second-qa-due": [pm("heavy"), eng(1), qpass(2), rec(3, 2)],
    }
    CLOSING = {
        "close-comment-due": [pm(), eng(1), qpass(2), rec(3, 2)],
        "issue-close-due": [pm(), eng(1), qpass(2), rec(3, 2), close(4)],
    }
    WAITING = {
        "not-approved": ([pm()], ()),
        "hash-mismatch": ([pm(digest="a" * 64)], ("approved",)),
        "confirm-missing": ([c(f"PM: groomed\nGrooming authorised by: approved label\nProposed tier: standard\n"
                               f"Body sha256: {DIGEST}", 0)], ("approved",)),
    }

    def points(self, *items):
        return {p["id"]: p for p in items}

    def test_below_the_budget_a_continued_point_holds_nothing_back(self):
        points = self.points(ledger_point(1, "continue", "E"), ledger_point(2, "continue"))  # 4 of 5
        for state, comments in self.STEPS.items():
            with self.subTest(state=state):
                expected, code = advise(comments)
                self.assertEqual((field(expected, "State"), code), ([state], 0))
                self.assertEqual(advise(comments, points=points), (expected, 0))

    def test_at_or_above_the_budget_one_line_asks_for_the_review(self):
        cases = {"at": (self.points(ledger_point(1, "continue", "E"), ledger_point(2, "continue", "R")), 0),
                 "above": (self.points(ledger_point(1, "continue", "E"), ledger_point(2, "continue", "E")), 0),
                 "with another issue's points": (self.points(ledger_point(1, "continue")), 4),
                 "all of another issue": ({}, 5)}
        for name, (points, elsewhere) in cases.items():
            for state, comments in self.STEPS.items():
                with self.subTest(case=name, state=state):
                    lines, code = advise(comments, points=points, elsewhere=elsewhere)
                    self.assertEqual((field(lines, "State"), code), ([state], 3))
                    self.assertEqual(len(field(lines, "Human")), 1, lines)
                    self.assertIn("the review", field(lines, "Human")[0])
                    self.assertIn("waits for the human", field(lines, "Next")[0])
                    self.assertEqual(field(lines, "Role"), [])
                    self.assertEqual(field(lines, "Rule"), ["`process.md`, Decision points"])

    def test_at_the_close_every_open_point_waits(self):
        points = self.points(ledger_point(1, "continue"), ledger_point(2, "stop"))
        for state, comments in self.CLOSING.items():
            with self.subTest(state=state):
                lines, code = advise(comments, points=points)
                self.assertEqual((field(lines, "State"), code), ([state], 3))
                human = field(lines, "Human")
                self.assertEqual([h.split()[2] for h in human], ["D-7-1", "D-7-2"])
                self.assertIn("waits for the human", field(lines, "Next")[0])

    def test_a_stop_point_waits_in_every_state(self):
        points = self.points(ledger_point(1, "stop"))
        for state, comments in {**self.STEPS, **self.CLOSING}.items():
            with self.subTest(state=state):
                lines, code = advise(comments, points=points)
                self.assertEqual((field(lines, "State"), code), ([state], 3))
                self.assertEqual(len(field(lines, "Human")), 1)
                self.assertIn("decision point D-7-1 is open (mode stop)", field(lines, "Human")[0])
        for state, (comments, labels) in self.WAITING.items():
            with self.subTest(state=state):
                lines, code = advise(comments, labels=labels, points=points)
                self.assertEqual((field(lines, "State"), code), ([state], 3))
                self.assertIn("decision point D-7-1 is open (mode stop)", field(lines, "Human")[-1])
                self.assertEqual(field(lines, "Rule"), ["`process.md`, Approved text"])

    def test_a_stop_point_beside_a_continued_one_still_waits(self):
        points = self.points(ledger_point(1, "continue"), ledger_point(2, "stop"))
        for state, comments in self.STEPS.items():
            with self.subTest(state=state):
                lines, code = advise(comments, points=points)
                self.assertEqual(code, 3)
                self.assertEqual(len(field(lines, "Human")), 1)
                self.assertIn("D-7-2", field(lines, "Human")[0])
                self.assertEqual(field(lines, "Role"), [])

    def test_the_budget_is_the_issues(self):
        values = dict(VALUES, DECISION_BUDGET=("1", "issue #7 ruling"))
        context = ctx([pm(), eng(1)], points=self.points(ledger_point(1, "continue")))
        self.assertEqual(nxt.advise(context)[1], 0)
        self.assertEqual(nxt.advise(dict(context, values=values))[1], 3)


APPROVED_BODY = "The approved text, before the body point.\n"
APPROVED = issue_record.body_digest(APPROVED_BODY)
BETWEEN_BODY = "The text after the first of two body points.\n"
BETWEEN = issue_record.body_digest(BETWEEN_BODY)


def groomed(n, label_first, digest=APPROVED, tier="standard"):
    """The grooming hash record: label-first (`approved label`) or groom-first."""
    by = "approved label" if label_first else "human in session, 2026-12-09"
    return c(f"PM: groomed\nGrooming authorised by: {by}\nProposed tier: {tier}\nBody sha256: {digest}", n)


def confirm(n, digest=APPROVED):
    return c(f"Orchestrator: Confirm\nApproved by: human confirmation in session, 2026-12-09\nBody sha256: {digest}", n)


def edit(n, continued=(" D-7-1",), digest=DIGEST, tier="standard"):
    """A body point's hash record: its `Continued:` lines (each the text after the colon)."""
    lines = ["PM: body point"] + [f"Continued:{v}" for v in continued] + ([f"Proposed tier: {tier}"] if tier else [])
    return c("\n".join(lines + [f"Body sha256: {digest}"]), n)


def again(n, digest=DIGEST, tier="standard"):
    """A hash record without `Continued:` (and without `Grooming authorised by:`)."""
    return c(f"PM: recorded again\nProposed tier: {tier}\nBody sha256: {digest}", n)


def body_point(k=1, **kw):
    return {f"D-7-{k}": ledger_point(k, kw.pop("mode", "continue"), kind=kw.pop("kind", "body"), **kw)}


APPROVE = {"answer": "approve"}
REJECT = {"answer": "reject", "rework": True}


class BodyPointTest(unittest.TestCase):
    """#325 C3 to C5: make next offers no launch on an edited body that nothing backs."""

    # The record before the edit, on each path: groom-first, and label-first with its Confirm.
    BEFORE = {"groom-first": [groomed(0, False)], "label-first": [groomed(0, True), confirm(1)]}

    def assert_refused(self, comments, points, *named, **kw):
        lines, code = advise(comments, points=points, **kw)
        self.assertEqual((field(lines, "State"), code), (["confirm-missing"], 3), lines)
        self.assertEqual(field(lines, "Role"), [])
        human = field(lines, "Human")
        self.assertTrue(all("(mode stop)" in h for h in human[1:]), lines)  # an open stop point waits too
        for text in named + ("the human confirms the current text", "the PM puts the approved text back"):
            self.assertIn(text, human[0])
        self.assertEqual(field(lines, "Rule"), ["`process.md`, Approved text"])
        return lines

    def assert_goes_on(self, comments, points, state="engineer-due", **kw):
        lines, code = advise(comments, points=points, **kw)
        self.assertEqual((field(lines, "State"), code), ([state], 0), lines)
        self.assertEqual(field(lines, "Human"), ["none"])
        return lines

    def test_c3_a_continued_line_that_names_no_one_point(self):
        cases = {"two ids on one line": (" D-7-1, D-7-2",), "not an id": (" soon",), "no space": ("D-7-1",),
                 "empty": ("",), "two lines": (" D-7-1", " D-7-1")}
        for path, before in self.BEFORE.items():
            for name, continued in cases.items():
                with self.subTest(path=path, case=name):
                    self.assert_refused(before + [edit(2, continued)], body_point(), "needs exactly one")

    def test_c3_a_named_point_the_ledger_does_not_back(self):
        cases = {
            "not in the ledger": ({}, (" D-7-1",), "is not in this issue's ledger"),
            "another issue's point": (body_point(), (" D-8-1",), "a point of another issue"),
            "another kind": (body_point(kind="choice"), (" D-7-1",), "of kind choice"),
            "a stop point": (body_point(mode="stop"), (" D-7-1",), "is a stop point of kind body"),
        }
        for path, before in self.BEFORE.items():
            for name, (points, continued, reason) in cases.items():
                with self.subTest(path=path, case=name):
                    point = continued[0].strip()
                    self.assert_refused(before + [edit(2, continued)], points, point, reason)

    def test_c3_label_first_without_a_confirm_before_the_edit(self):
        comments = [groomed(0, True), edit(1), confirm(2)]  # a Confirm of the approved hash, but after it
        self.assert_refused(comments, body_point(), "D-7-1", "the text before the edit was never confirmed")
        self.assert_refused([groomed(0, True), edit(1)], body_point(), "never confirmed")

    def test_c3_label_first_with_no_continued_line(self):
        # Today a repeated record without a Grooming authorised by: line skipped the Confirm check.
        self.assert_refused([groomed(0, True), again(1, digest=APPROVED)], {}, "label-first path",
                            body=APPROVED_BODY)
        self.assert_refused([groomed(0, True), confirm(1), again(2)], {}, "label-first path")

    def test_c4_a_confirm_of_the_current_hash_goes_on_whatever_continued_says(self):
        for path, before in self.BEFORE.items():
            for continued in ((" soon",), (" D-7-1", " D-7-2"), (" D-8-1",)):
                with self.subTest(path=path, continued=continued):
                    self.assert_goes_on(before + [edit(2, continued), confirm(3, DIGEST)], {})

    def test_c4_an_open_continued_body_point(self):
        for path, before in self.BEFORE.items():
            with self.subTest(path=path):
                lines = self.assert_goes_on(before + [edit(2)], body_point())
                self.assertEqual(field(lines, "Missing"), ["none"])
                self.assertEqual(field(lines, "Role"), ["Engineer"])

    def test_c4_an_approved_point_recorded_again(self):
        for path, before in self.BEFORE.items():
            for answer in (APPROVE, {"answer": "q1=A"}):  # by an answer or by silence: both are approve
                with self.subTest(path=path, answer=answer):
                    lines = self.assert_goes_on(before + [edit(2), again(3)], body_point(**answer))
                    self.assertEqual(field(lines, "Missing"), ["none"])

    def test_c4_an_approved_point_not_yet_recorded_again(self):
        for path, before in self.BEFORE.items():
            with self.subTest(path=path):
                lines = self.assert_goes_on(before + [edit(2)], body_point(**APPROVE))
                self.assertEqual(field(lines, "Role"), ["Engineer"])
                self.assertEqual(field(lines, "Missing"), [f"a PM: hash record of Body sha256 {DIGEST} without a "
                                                           "Continued: line (D-7-1 is approved)"])

    def test_c4_groom_first_with_no_continued_line(self):
        self.assert_goes_on([groomed(0, False, digest=DIGEST), again(1)], {})
        self.assert_goes_on([groomed(0, False), again(1, digest=APPROVED)], {}, body=APPROVED_BODY)

    def test_c5_a_rejected_point_or_another_option_sends_the_body_back(self):
        cases = {
            "rejected": ([edit(2)], REJECT, "put the approved text back"),
            "another option": ([edit(2)], {"answer": "q1=B", "rework": True}, "the option the human chose (q1=B)"),
            "recorded again without Continued": ([edit(2), again(3)], REJECT, "put the approved text back"),
            "a reworked entry": ([edit(2)], dict(REJECT, reworked="abc1234"), "put the approved text back"),
        }
        for path, before in self.BEFORE.items():
            for name, (after, answer, step) in cases.items():
                with self.subTest(path=path, case=name):
                    lines = self.assert_goes_on(before + after, body_point(**answer), state="body-rework-due")
                    self.assertIn(step, field(lines, "Next")[0])
                    self.assertTrue(field(lines, "Next")[0].startswith("launch the PM"))
                    self.assertEqual(field(lines, "Role"), [])

    def test_c5_with_a_stop_point_open_it_waits(self):
        points = dict(body_point(**REJECT), **body_point(2, mode="stop", kind="scope"))
        lines, code = advise(self.BEFORE["groom-first"] + [edit(2)], points=points)
        self.assertEqual((field(lines, "State"), code), (["body-rework-due"], 3))
        self.assertIn("D-7-2", field(lines, "Human")[0])

    def test_c5_the_approved_text_back_goes_on_with_the_rework_item(self):
        for path, before in self.BEFORE.items():
            with self.subTest(path=path):
                comments = before + [edit(2), again(3, digest=APPROVED)]
                lines = self.assert_goes_on(comments, body_point(**REJECT), body=APPROVED_BODY)
                self.assertEqual(field(lines, "Input"), ["rework D-7-1: put the approved text back"])


class ContinuedTierTest(unittest.TestCase):
    """#325 C6: make next reads the tier floor; one QA PASS after the last commit, the point approved."""

    HEAVY_RECORD = pm("heavy", digest=APPROVED, n=0)
    ONE_PASS = [eng(5), qpass(6), rec(7, 6)]

    def state(self, comments, labels=("approved",)):
        points = dict(body_point(**APPROVE), **body_point(2, **APPROVE))
        lines, code = advise(comments + self.ONE_PASS, labels=labels, points=points)
        self.assertEqual(code, 0, lines)
        return field(lines, "State")[0]

    def test_refused_on_an_approved_heavy_record(self):
        cases = {
            "standard": [self.HEAVY_RECORD, edit(1)],
            "no tier line": [self.HEAVY_RECORD, edit(1, tier=None)],
            "standard, then a record without Continued": [self.HEAVY_RECORD, edit(1), again(2)],
            "no tier line, then a record without Continued": [self.HEAVY_RECORD, edit(1, tier=None), again(2)],
            "two edits, both standard, the first approved in between": [
                self.HEAVY_RECORD, edit(1, digest=BETWEEN), again(2, digest=BETWEEN), edit(3, (" D-7-2",))],
        }
        for name, comments in cases.items():
            with self.subTest(case=name):
                self.assertEqual(self.state(comments), "second-qa-due")

    def test_the_same_result_as_today(self):
        self.assertEqual(self.state([pm("standard", digest=APPROVED), edit(1, tier="heavy")]), "second-qa-due")
        self.assertEqual(self.state([edit(1)]), "second-qa-due")  # no approved record: Heavy
        self.assertEqual(self.state([self.HEAVY_RECORD, edit(1)], ("approved", "tier:heavy")), "second-qa-due")

    def test_closed_after_one_pass(self):
        self.assertEqual(self.state([pm("standard", digest=APPROVED), edit(1)]), "close-comment-due")
        self.assertEqual(self.state([self.HEAVY_RECORD, edit(1)], ("approved", "tier:standard")),
                         "close-comment-due")

    def test_a_malformed_approved_tier_line_is_unknown(self):
        lines, code = advise([pm("hevy", digest=APPROVED), edit(1)] + self.ONE_PASS, points=body_point(**APPROVE))
        self.assertEqual((lines[0], code), ("State: unknown", 1))
        self.assertIn("'Proposed tier: hevy'", field(lines, "Reason")[0])


class InProcessReflectionTest(unittest.TestCase):
    """C6, the ordering: a pending reflection holds back launches, not the Assert clean record."""

    PENDING = ["append .scratch/reflection-7-qa.md to _docs/records/reflections/7.md, then commit that file on its own"]

    def test_no_launch_while_a_reflection_is_pending(self):
        lines, _ = advise([pm(), eng(1)], reflections=self.PENDING)
        self.assertEqual(field(lines, "Role"), [])
        self.assertIn(self.PENDING[0], field(lines, "Missing"))
        self.assertEqual(field(lines, "Rule"), ["`process.md`, Reading a return"])

    def test_the_record_comes_before_the_append(self):
        lines, _ = advise([pm(), eng(1), qpass(2)], reflections=self.PENDING)
        self.assertTrue(field(lines, "Next")[0].startswith("make assert-clean"))
        self.assertEqual(field(lines, "Missing"), [f"an Assert clean record naming {url(2)}"] + self.PENDING)


def checker_text() -> str:
    text = CLOSE_SCRIPT.read_text(encoding="utf-8")
    start = text.index("read -r -d '' checker << 'PY' || true\n")
    start = text.index("\n", start) + 1
    return text[start:text.index("\nPY\n", start)]


def run_checker(view, repo, cwd, reason="completed"):
    """issue-close.sh's checker, run as the script runs it, on one issue."""
    return subprocess.run([sys.executable, "-B", "-c", checker_text(), json.dumps(repo), reason,
                           str(KIT / "scripts")], input=json.dumps(view), cwd=str(cwd),
                          capture_output=True, text=True, timeout=60)


def captured_close_fixtures():
    """Every fixture test_issue_close.py passes to close_ok or refuse_view, with its conf lines."""
    found = []
    for name in sorted(dir(tic)):
        cls = getattr(tic, name)
        if not (isinstance(cls, type) and issubclass(cls, tic.CloseBase) and cls is not tic.CloseBase):
            continue
        for method in sorted(m for m in dir(cls) if m.startswith("test")):
            test = cls(method)
            confs = {}

            def project(*lines, _confs=confs):
                key = f"project-{len(_confs) + 1}"
                _confs[key] = lines
                return key

            def capture(comments, *rest, labels=("approved",), state="OPEN", reason=None, body=tic.BODY,
                        record=True, cwd=None, _confs=confs, _where=f"{name}.{method}"):
                found.append({"where": _where, "comments": comments, "labels": labels, "state": state,
                              "reason": reason or "completed", "body": body, "record": record,
                              "conf": _confs.get(cwd, ())})

            test.project = project
            test.close_ok = capture
            test.refuse_view = capture
            try:
                getattr(test, method)()
            except Exception:
                pass  # a test that runs the script or git directly is not a close-helper fixture
    return found


class SharedParserTest(unittest.TestCase):
    """C7: one module, and make next offers make issue-close exactly when the checker allows."""

    def test_issue_close_imports_the_module_and_keeps_no_copy(self):
        script = CLOSE_SCRIPT.read_text(encoding="utf-8")
        self.assertIn("import issue_record", script)
        self.assertIn("issue_record.check_close(issue, repo, reason)", script)
        for definition in ("def verdict_of", "def recorded_hash", "def proposed_tier", "def line_value",
                           "def waived_gates", "def close_comment", "HASH_LINE =", "PROPOSED =", "WAIVED ="):
            self.assertNotIn(definition, script)
        self.assertIn("issue_record.", SCRIPT.read_text(encoding="utf-8"))

    def test_next_and_the_close_checker_agree_on_every_close_fixture(self):
        fixtures = captured_close_fixtures()
        self.assertGreater(len(fixtures), 100)
        work = new_workdir(prefix="next-compare-")
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        folders = {}
        repo = {"owner": {"login": tic.OWNER}}
        compared = allowed = 0
        here = os.getcwd()
        self.addCleanup(os.chdir, here)
        for fixture in fixtures:
            if fixture["reason"] != "completed":
                continue  # make next never offers a not-planned close (the human's backlog review does)
            if issue_record.label_tier(fixture["labels"]) == "light":
                continue  # Light is out of scope for make next (State: unknown)
            conf = fixture["conf"]
            if conf not in folders:
                folder = work / f"conf-{len(folders)}"
                folder.mkdir()
                text = f'GITHUB_REPO="{GH_REPO}"\n' + "".join(f"{line}\n" for line in conf)
                (folder / "agent-kit.conf").write_text(text, encoding="utf-8")
                folders[conf] = folder
            folder = folders[conf]
            view = json.loads(tic.issue(fixture["comments"], labels=fixture["labels"], state=fixture["state"],
                                        body=fixture["body"], record=fixture["record"]))
            with_records = with_record_after_each_verdict(view)
            verdict = run_checker(view, repo, folder)
            self.assertEqual(run_checker(with_records, repo, folder).returncode, verdict.returncode,
                             fixture["where"])  # the records change nothing for the close gate
            for case, issue in (("records", with_records), ("no records", with_urls(view))):
                os.chdir(folder)
                try:
                    lines, _ = nxt.advise(next_ctx(issue))
                finally:
                    os.chdir(here)
                offers = "Next: make issue-close N=7" in lines
                with self.subTest(fixture=fixture["where"], case=case):
                    if case == "records":
                        self.assertEqual(offers, verdict.returncode == 0, lines)
                    else:
                        self.assertFalse(offers, lines)
                        if verdict.returncode == 0:
                            self.assertTrue(any(m.startswith("a clean Assert clean record naming")
                                                for m in field(lines, "Missing")), lines)
            compared += 1
            allowed += verdict.returncode == 0
        self.assertGreater(compared, 80)
        self.assertGreater(allowed, 20)


def with_urls(view):
    view = json.loads(json.dumps(view))
    for index, item in enumerate(view["comments"]):
        if isinstance(item, dict):
            item["url"] = f"https://github.com/o/r/issues/7#issuecomment-{5000 + index}"
    return view


def with_record_after_each_verdict(view):
    """The view with an owner clean Assert clean record right after each owner QA verdict."""
    view = with_urls(view)
    out = []
    for item in view["comments"]:
        out.append(item)
        author = item.get("author") if isinstance(item, dict) else None
        body = item.get("body") if isinstance(item, dict) else None
        if (isinstance(author, dict) and author.get("login") == tic.OWNER and isinstance(body, str)
                and body.startswith("QA:") and issue_record.verdict_of(body)):
            out.append({"author": {"login": tic.OWNER}, "createdAt": item["createdAt"],
                        "body": f"Orchestrator: Assert clean after {item['url']} at abc1234: clean, HEAD unmoved"})
    for index, item in enumerate(out):
        if isinstance(item, dict) and "url" not in item:
            item["url"] = f"https://github.com/o/r/issues/7#issuecomment-{9000 + index}"
    view["comments"] = out
    return view


def next_ctx(issue):
    comments = issue["comments"]
    try:
        recorded = nxt.issue_hash.recorded_hash(comments, tic.OWNER)
    except ValueError:
        recorded = None
    return {"number": 7, "issue": issue, "repo": {"owner": {"login": tic.OWNER}},
            "dump": dict(issue, repositoryOwner={"login": tic.OWNER}), "recorded": recorded,
            "values": VALUES, "points": {}, "open_total": 0, "reflections": [], "head": "abc1234"}


# ---- End to end -------------------------------------------------------------------------------

READ_ONLY_GH = FAKE_GH.replace(
    "config = json.load(",
    'if any(a in ("--method", "-f", "-F") for a in args):\n'
    '    sys.stderr.write("fake gh: write argument refused\\n")\n'
    '    sys.exit(9)\n'
    "config = json.load(", 1)
ALLOWED_GIT = ("status", "rev-parse", "log", "cat-file", "merge-base")


def complement_patterns(words):
    """Glob patterns (git_stub.py) that match every argument string whose first word is not in words."""
    patterns = {"[!" + "".join(sorted({w[0] for w in words})) + "]*"}
    for word in words:
        for size in range(1, len(word) + 1):
            prefix = word[:size]
            nexts = {w[size] for w in words if w.startswith(prefix) and len(w) > size}
            whole = prefix in words
            if not whole:
                patterns.add(prefix)
            allowed = nexts | ({" "} if whole else set())
            patterns.add(prefix + "[!" + "".join(sorted(allowed)) + "]*")
    return sorted(patterns)


class EndToEndBase(unittest.TestCase):
    def setUp(self):
        self.work = new_workdir(prefix="next-")
        self.addCleanup(shutil.rmtree, self.work, ignore_errors=True)
        self.ghdir = self.work / "gh-bin"
        self.ghdir.mkdir()
        gh = self.ghdir / "gh"
        gh.write_text(READ_ONLY_GH, encoding="utf-8")
        gh.chmod(0o755)
        self.env = build_env(self.work)
        self.env["PATH"] = f"{self.ghdir}{os.pathsep}{self.env['PATH']}"
        self.proj = self.work / "proj"
        self.proj.mkdir()
        (self.proj / "agent-kit.conf").write_text(f'GITHUB_REPO="{GH_REPO}"\n', encoding="utf-8")
        (self.proj / ".gitignore").write_text(".scratch/\n", encoding="utf-8")
        records = self.proj / "_docs" / "records" / "reflections"
        records.mkdir(parents=True)
        (records / "7.md").write_text("# Reflections for #7\n", encoding="utf-8")
        self.git("init", "-q", "-b", "issue-7")
        # The make test reaches the kit through an `agent-kit` link that git must not see.
        (self.proj / ".git" / "info" / "exclude").write_text("agent-kit\n", encoding="utf-8")
        (self.proj / "agent-kit").symlink_to(KIT)
        self.git("add", "agent-kit.conf", ".gitignore", "_docs/records/reflections/7.md")
        self.git("commit", "-q", "-m", "start")
        self.config([pm(), eng(1)])

    def git(self, *args):
        return tic.git(self.proj, self.env, *args)

    def config(self, comments, labels=("approved",)):
        view = json.dumps({"number": 7, "state": "OPEN", "labels": [{"name": n} for n in labels],
                           "author": {"login": OWNER}, "body": BODY})
        config = rest_config(view)
        config["comments"] = {"list": [{"user": item["author"], "body": item["body"],
                                        "created_at": item["createdAt"], "html_url": item["url"]}
                                       for item in comments]}
        config["repo_view"] = {"stdout": json.dumps({"owner": {"login": OWNER}})}
        (self.ghdir / "config.json").write_text(json.dumps(config), encoding="utf-8")
        (self.ghdir / "calls.log").unlink(missing_ok=True)

    def calls(self):
        log = self.ghdir / "calls.log"
        return [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []

    def run_next(self, env=None):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), "7"], cwd=str(self.proj), env=env or self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)

    def reflection(self, role="qa", heading="### qa, 2026-12-10T10:30Z"):
        scratch = self.proj / ".scratch"
        scratch.mkdir(exist_ok=True)
        (scratch / f"reflection-7-{role}.md").write_text(f"{heading}\n\nNothing to report.\n", encoding="utf-8")


class EndToEndTest(EndToEndBase):
    def test_a_launch_outline_takes_the_commit_from_git(self):
        done = self.run_next()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        lines = done.stdout.splitlines()
        head = self.git("rev-parse", "--short", "HEAD")
        self.assertEqual(field(lines, "Commit"), [head])
        self.assertEqual(field(lines, "State"), ["qa-due"])
        self.assertEqual(field(lines, "Input"), [f"the Engineer comment {url(1)}"])

    def test_the_open_points_of_every_ledger_file_count(self):  # #242 C16
        folder = self.proj / "_docs" / "records" / "decisions"
        folder.mkdir()

        def write(number, *efforts):
            entries = [{"event": "open", "id": f"D-{number}-{k}", "at": "2026-12-10T10:00Z", "kind": "files",
                        "mode": "continue", "impact": "L", "effort": effort,
                        "questions": [{"q": "q1", "text": "?", "options": {"A": "a", "B": "b"}, "recommended": "A"}],
                        "dependents": [], "rollback": "revert it"} for k, effort in enumerate(efforts, 1)]
            (folder / f"{number}.jsonl").write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
        write(7, "S")
        write(8, "E")
        done = self.run_next()
        self.assertEqual((done.returncode, field(done.stdout.splitlines(), "Human")), (0, ["none"]), done.stderr)
        write(8, "E", "S")
        done = self.run_next()
        self.assertEqual(done.returncode, 3, done.stdout + done.stderr)
        self.assertEqual(len(field(done.stdout.splitlines(), "Human")), 1)

    def test_unknown_exits_one(self):
        self.config([pm(), eng(1)], labels=("approved", "tier:light"))
        done = self.run_next()
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout.splitlines()[0], "State: unknown")

    def test_a_gh_failure_is_unknown(self):
        config = json.loads((self.ghdir / "config.json").read_text(encoding="utf-8"))
        config["comments"] = {"exit": 1}
        (self.ghdir / "config.json").write_text(json.dumps(config), encoding="utf-8")
        done = self.run_next()
        self.assertEqual(done.returncode, 1)
        self.assertIn("cannot read issue 7", done.stdout)


class ReflectionTest(EndToEndBase):
    """C6: pending, appended and committed, appended but not committed."""

    def test_pending_reflection(self):
        self.reflection()
        lines = self.run_next().stdout.splitlines()
        self.assertEqual(field(lines, "Role"), [])
        self.assertIn("append .scratch/reflection-7-qa.md to _docs/records/reflections/7.md, then commit that "
                      "file on its own", field(lines, "Missing"))

    def test_appended_and_committed(self):
        self.reflection()
        path = self.proj / "_docs" / "records" / "reflections" / "7.md"
        path.write_text(path.read_text(encoding="utf-8") + "\n### qa, 2026-12-10T10:30Z\n\nNothing to report.\n",
                        encoding="utf-8")
        self.git("add", "_docs/records/reflections/7.md")
        self.git("commit", "-q", "-m", "reflection")
        lines = self.run_next().stdout.splitlines()
        self.assertEqual(field(lines, "Missing"), ["none"])
        self.assertEqual(field(lines, "Role"), ["QA"])

    def test_appended_not_committed(self):
        self.reflection()
        path = self.proj / "_docs" / "records" / "reflections" / "7.md"
        path.write_text(path.read_text(encoding="utf-8") + "\n### qa, 2026-12-10T10:30Z\n\nNothing to report.\n",
                        encoding="utf-8")
        lines = self.run_next().stdout.splitlines()
        self.assertEqual(field(lines, "Missing"),
                         ["commit _docs/records/reflections/7.md on its own (it has uncommitted changes)"])
        self.assertEqual(field(lines, "Role"), [])


class ReadOnlyTest(EndToEndBase):
    """C8: GET-only gh, five git subcommands, nothing written."""

    def test_gh_and_git_stubs_stay_unused_and_nothing_changes(self):
        self.reflection()
        folder, log = git_stub.install(self.work)
        env = dict(self.env)
        env["PATH"] = f"{folder}{os.pathsep}{env['PATH']}"
        env["GIT_STUB_FAIL"] = "\n".join(complement_patterns(ALLOWED_GIT))
        before = self.git("status", "--porcelain", "--ignored")
        scratch = sorted(p.name for p in (self.proj / ".scratch").iterdir())
        for comments in ([pm(), eng(1)], [pm(), eng(1), qpass(2), rec(3, 2), close(4)]):
            with self.subTest(comments=len(comments)):
                self.config(comments)
                done = self.run_next(env)
                self.assertIn(done.returncode, (0, 3), done.stdout + done.stderr)
                self.assertNotIn("State: unknown", done.stdout)
                for call in self.calls():
                    self.assertFalse({"--method", "-f", "-F"} & set(call), call)
                    self.assertEqual(call[0], "api")
        made = git_stub.calls(log)
        self.assertTrue(made)
        for call in made:
            self.assertIn(call.split()[0], ALLOWED_GIT, call)
        self.assertEqual(self.git("status", "--porcelain", "--ignored"), before)
        self.assertEqual(sorted(p.name for p in (self.proj / ".scratch").iterdir()), scratch)

    def test_the_git_stub_patterns_refuse_other_subcommands(self):
        folder, log = git_stub.install(self.work)
        env = dict(self.env)
        env["PATH"] = f"{folder}{os.pathsep}{env['PATH']}"
        env["GIT_STUB_FAIL"] = "\n".join(complement_patterns(ALLOWED_GIT))
        for args, ok in ((["status", "--porcelain"], True), (["rev-parse", "--short", "HEAD"], True),
                         (["log", "-1"], True), (["commit", "-m", "x"], False), (["add", "x"], False),
                         (["stash"], False), (["statusx"], False), (["rev"], False), (["checkout", "x"], False)):
            with self.subTest(args=args):
                done = subprocess.run(["git", *args], cwd=str(self.proj), env=env, capture_output=True, text=True)
                self.assertEqual("failing on purpose" in done.stderr, not ok, done.stderr)

    def test_the_script_names_only_allowed_commands(self):
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("--method", text.split('"""', 2)[2])
        self.assertIn('git("rev-parse", "--short", "HEAD")', text)
        self.assertIn('git("status", "--porcelain", "--", str(record))', text)
        self.assertNotIn("open(", text.replace("read_text", ""))
        self.assertNotIn("write_text", text)


class MakeTargetTest(EndToEndBase):
    def make(self, *args):
        (self.ghdir / "calls.log").unlink(missing_ok=True)
        return subprocess.run(["make", "--no-print-directory", *args], cwd=str(REPO), env=self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)

    def test_bad_numbers_are_refused_before_any_command(self):
        for args in (["N=abc"], ["N=0"], ["N="], ["N=1;true"], [], ["N=1 2"], ["N=$(x)"]):
            with self.subTest(args=args):
                done = self.make("next", *args)
                self.assertNotEqual(done.returncode, 0)
                self.assertEqual(done.stdout, "")
                self.assertIn("Usage: make next N=<issue number>", done.stderr)
                self.assertEqual(self.calls(), [])

    def test_runs_the_script_from_the_project(self):
        done = subprocess.run(["make", "--no-print-directory", "-f", str(REPO / "Makefile"), "next", "N=7"],
                              cwd=str(self.proj), env=self.env, stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.splitlines()[0], "State: qa-due")
        self.assertEqual(self.calls()[0], ["api", f"repos/{GH_REPO}/issues/7"])

    def test_both_makefiles_have_the_target(self):
        for path, script in ((REPO / "Makefile", "agent-kit/scripts/next.py"),
                             (KIT / "templates" / "Makefile.github.mk", "_docs/agent-kit/scripts/next.py")):
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("next: ## ", text)
                self.assertIn("$(call issue-number-ok,$(value N))", text)
                self.assertIn(script, text)


class DocsTest(unittest.TestCase):
    def test_the_record_section_and_step_5(self):
        doc = (KIT / "procedures" / "orchestrator-comments.md").read_text(encoding="utf-8")
        section = doc[doc.index("## Assert clean record"):doc.index("## Second QA launch message")]
        flat = " ".join(section.split())
        for phrase in ("`Orchestrator: Assert clean after <QA comment URL> at <short HEAD>: clean, HEAD unmoved`",
                       "`not clean: <what failed>`", "`make next`", "Add no Close comment line",
                       "`make issue-close` doesn't read it"):
            self.assertIn(phrase, flat)
        self.assertIn("six issue comments", doc)
        process = " ".join((KIT / "process.md").read_text(encoding="utf-8").split())
        self.assertIn("Either way, post the record (`procedures/orchestrator-comments.md`, Assert clean record), "
                      "which `make next` reads.", process)

    def test_the_record_layout_in_the_doc_is_the_one_next_reads(self):
        line = "Orchestrator: Assert clean after https://github.com/o/r/issues/7#issuecomment-1 at abc1234: "
        self.assertTrue(nxt.RECORD.fullmatch(line + "clean, HEAD unmoved"))
        self.assertTrue(nxt.RECORD.fullmatch(line + "not clean: HEAD moved"))
        self.assertTrue(nxt.RECORD.fullmatch(line + "not clean"))
        self.assertFalse(nxt.RECORD.fullmatch(line + "clean"))
        for label in ("QA PASS commit", "Merge commit", "Verify", "Summary"):
            self.assertIn(f'"{label}"', SCRIPT.read_text(encoding="utf-8"))

    def test_decision_record_is_committed_and_indexed(self):
        self.assertTrue((REPO / "_docs" / "decisions" / "294-next-step-advisor.md").is_file())
        self.assertIn("_docs/decisions/294-next-step-advisor.md", (REPO / "_docs" / "index.md").read_text())

    def test_blueprints_names_the_new_files(self):
        text = (KIT / "blueprints.md").read_text(encoding="utf-8")
        for name in ("| `next` target |", "`scripts/next.py`", "`scripts/issue_record.py`"):
            self.assertIn(name, text)


if __name__ == "__main__":
    unittest.main()
