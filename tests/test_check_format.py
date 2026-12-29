"""Fixed fields for role returns, findings, QA comments and messages to the human (issue #198).

The script (agent-kit/scripts/check-format.py) runs as a subprocess with `python3 -I -B` on
files written under .scratch/, from the repo root, as `make check-format` runs it. The
accepted examples are read from the docs that define each layout, so a doc example and the
script cannot drift apart.
"""
from __future__ import annotations

import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

# #288 C4: the close gate's own fixtures. tests/ is on sys.path under `make test`, and importing
# test_issue_close puts the kit's scripts folder on it, as issue-close.sh's checker does.
import test_issue_close as close_tests  # noqa: E402
import issue_record  # noqa: E402  (the module issue-close.sh's checker imports)

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "agent-kit"
SCRIPT = KIT / "scripts" / "check-format.py"
SETTINGS = KIT / "scripts" / "settings.py"
SCRATCH = REPO / ".scratch"
FORMATS_DOC = KIT / "procedures" / "formats.md"
QA_DOC = KIT / "team" / "qa-engineer.md"
ASK_DOC = KIT / "procedures" / "asking-the-human.md"
FINDINGS = REPO / "_docs" / "records" / "findings"

_spec = importlib.util.spec_from_file_location("kit_check_format", SCRIPT)
check_format = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_format)

BOM = chr(0xFEFF)


def example(path: Path, first: str) -> str:
    """The fenced example in a doc whose first line starts with `first`."""
    for block in re.findall(r"```\n(.*?)```", path.read_text(encoding="utf-8"), re.S):
        if block.startswith(first):
            return block
    raise AssertionError(f"no example starting {first!r} in {path}")


RETURN = example(FORMATS_DOC, "Status:")
FINDING = example(FORMATS_DOC, "Id:")
QA = example(QA_DOC, "QA:")
MESSAGE = example(ASK_DOC, "Needs you:")
QA_N = "12"
FINDING_N = "198"
# The return example without its request, for the `Needs the human: none` cases.
RETURN_NONE = RETURN.split("\n\n", 1)[0].replace("Needs the human: yes", "Needs the human: none") + "\n"


def swap(text: str, old: str, new: str) -> str:
    assert old in text, old
    return text.replace(old, new, 1)


OWNER = "owner-account"
# Issue numbers the tests check, each given a dump with no comments (the defaults fixture).
DEFAULT_DUMPS = (12, 196, 197, 198, 199)


def write_dump(project: Path, number: int, body: str = "", labels=(), comments=()) -> None:
    """An issue as `make settings N=<n>` writes it, under the project's .scratch/ (#197 C2)."""
    data = {"number": number, "title": "T", "body": body, "state": "OPEN",
            "labels": [{"name": name} for name in labels], "author": {"login": OWNER},
            "comments": list(comments), "repositoryOwner": {"login": OWNER}}
    (project / ".scratch" / f"issue-{number}.json").write_text(json.dumps(data), encoding="utf-8")


def comment(body: str, author: str = OWNER, stamp: str = "2026-11-22T10:00:00Z") -> dict:
    return {"author": {"login": author}, "body": body, "createdAt": stamp}


class Runner(unittest.TestCase):
    """Each class gets a throwaway project folder under .scratch/: an agent-kit.conf with no
    setting lines, a dump per issue in DEFAULT_DUMPS, and the files checked in its .scratch/.
    The script runs there, as `make check-format` runs it from a project folder (#199 C3)."""

    @classmethod
    def setUpClass(cls):
        SCRATCH.mkdir(exist_ok=True)
        cls.project = Path(tempfile.mkdtemp(prefix="test-check-format-", dir=SCRATCH))
        (cls.project / ".scratch").mkdir()
        (cls.project / "agent-kit.conf").write_text("\n", encoding="utf-8")
        (cls.project / "agent-kit").symlink_to(KIT)  # for make, whose recipe names agent-kit/scripts/
        for number in DEFAULT_DUMPS:
            write_dump(cls.project, number)
        cls.folder = cls.project / ".scratch" / "cases"
        cls.folder.mkdir()
        cls.count = 0

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.project, ignore_errors=True)

    def put(self, data) -> str:
        type(self).count += 1
        path = self.folder / f"case-{self.count}.md"
        if isinstance(data, str):
            path.write_text(data, encoding="utf-8", newline="")
        else:
            path.write_bytes(data)
        return str(path.relative_to(self.project))

    def run_script(self, *args):
        return subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), *args], cwd=self.project,
                              capture_output=True, text=True, timeout=60)

    def check(self, kind: str, text, n: str | None = None):
        args = [kind, self.put(text)] + ([n] if n else [])
        return self.run_script(*args)

    def assert_ok(self, kind, text, n=None):
        done = self.check(kind, text, n)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "ok\n", ""))

    def assert_refused(self, kind, text, n=None, reason=None):
        done = self.check(kind, text, n)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(done.stdout, "")
        lines = done.stderr.splitlines()
        self.assertTrue(lines)
        for line in lines:
            self.assertRegex(line, r"^check-format: \.scratch/\S+ line [0-9]+: ")
        if reason:
            self.assertIn(reason, done.stderr)
        return done


class LineRuleTest(Runner):
    """C1: the line rule, each refused case for a finding and a role return."""

    CASES = {
        "indented": "  {l}: {v}",
        "tab indent": "\t{l}: {v}",
        "list marker": "- {l}: {v}",
        "star marker": "* {l}: {v}",
        "numbered": "1. {l}: {v}",
        "wrong case": "{lower}: {v}",
        "no space": "{l}:{v}",
        "two spaces": "{l}:  {v}",
        "tab after colon": "{l}:\t{v}",
        "empty value": "{l}:",
        "only a space": "{l}: ",
    }

    def cases(self, label, value):
        for name, form in self.CASES.items():
            yield name, form.format(l=label, v=value, lower=label.lower())

    def test_each_refused_form_in_a_finding(self):
        for name, line in self.cases("Impact", "L"):
            with self.subTest(case=name):
                self.assert_refused("finding", swap(FINDING, "Impact: L", line), FINDING_N)

    def test_each_refused_form_in_a_role_return(self):
        for name, line in self.cases("Verdict", "none"):
            with self.subTest(case=name):
                self.assert_refused("return", swap(RETURN_NONE, "Verdict: none", line))

    def test_reasons_name_the_rule(self):
        self.assert_refused("finding", swap(FINDING, "Impact: L", "- Impact: L"), FINDING_N,
                            "must start at column 1, with no indent or list marker")
        self.assert_refused("finding", swap(FINDING, "Impact: L", "impact: L"), FINDING_N,
                            "must be written `Impact:`")
        self.assert_refused("finding", swap(FINDING, "Impact: L", "Impact:  L"), FINDING_N,
                            "exactly one space")
        self.assert_refused("finding", swap(FINDING, "Impact: L", "Impact:"), FINDING_N, "empty value")

    def test_crlf_reads_as_lf(self):
        self.assert_ok("finding", FINDING.replace("\n", "\r\n"), FINDING_N)
        self.assert_ok("return", RETURN.replace("\n", "\r\n"))

    def test_a_byte_order_mark_is_refused(self):
        for kind, text, n in (("finding", FINDING, FINDING_N), ("return", RETURN, None)):
            with self.subTest(kind=kind):
                self.assert_refused(kind, BOM + text, n, "line 1: starts with a UTF-8 byte order mark")


class ReturnTest(Runner):
    """C2: the role return."""

    def test_the_formats_example_is_accepted(self):
        self.assert_ok("return", RETURN)
        self.assert_ok("return", RETURN_NONE)

    def test_example_has_ten_fields_and_a_request(self):
        head, request = RETURN.split("\n\n", 1)
        self.assertEqual([line.split(":")[0] for line in head.splitlines()],
                         ["Status", "Issue", "Commit", "Verdict", "Findings", "Decisions",
                          "Needs the human", "Recommendation", "Detail", "Checkpoint"])
        self.assertTrue(request.startswith("Approval needed: "))

    def test_refused(self):
        cases = {
            "an eleventh field line": (RETURN_NONE + "Extra: x\n", "nothing may follow"),
            "missing Recommendation": (re.sub(r"Recommendation: .*\n", "", RETURN_NONE), "Recommendation"),
            "Status: finished": (swap(RETURN_NONE, "Status: done", "Status: finished"), "'finished'"),
            "missing Verdict": (swap(RETURN_NONE, "Verdict: none\n", ""), "Verdict"),
            "two lines swapped": (swap(RETURN_NONE, "Status: done\nIssue: #198", "Issue: #198\nStatus: done"), None),
            "yes with nothing after": (swap(RETURN_NONE, "Needs the human: none", "Needs the human: yes"),
                                       "with `Needs the human: yes`"),
            "none with a request after": (swap(RETURN, "Needs the human: yes", "Needs the human: none"),
                                          "nothing may follow"),
            "a request with neither label": (swap(RETURN, "Approval needed: ", "Please approve: "),
                                             "`Approval needed: ` or `Decision needed: `"),
            "a second request with neither label": (RETURN + "\nCan you look?\n", "found 'Can you look?'"),
            "no blank line before the request": (swap(RETURN, "Checkpoint: none\n\n", "Checkpoint: none\n"),
                                                 "one blank line"),
            "Commit in capitals": (swap(RETURN_NONE, "Commit: 1a2b3c4", "Commit: 1A2B3C4"), "Commit has"),
            "Commit too short": (swap(RETURN_NONE, "Commit: 1a2b3c4", "Commit: 1a2b3c"), "Commit has"),
            "Issue without #": (swap(RETURN_NONE, "Issue: #198", "Issue: 198"), "Issue has"),
            "Verdict pass": (swap(RETURN_NONE, "Verdict: none", "Verdict: pass"), "Verdict has"),
            "Findings other grammar": (swap(RETURN_NONE, "Findings: none", "Findings: 1 fail, 2 log"), "Findings has"),
            "Decisions without the space": (swap(RETURN_NONE, "Decisions: none", "Decisions: D-1-1,D-1-2"), "Decisions has"),
            "Needs the human no": (swap(RETURN_NONE, "Needs the human: none", "Needs the human: no"), None),
            "Detail with ..": (swap(RETURN_NONE, "Detail: .scratch/engineer-198.md", "Detail: ../x.md"), "Detail has"),
            "Detail absolute": (swap(RETURN_NONE, "Detail: .scratch/engineer-198.md", "Detail: /etc/passwd"), "Detail has"),
            "Detail http": (swap(RETURN_NONE, "Detail: .scratch/engineer-198.md", "Detail: http://x.y/z"), "Detail has"),
            "Checkpoint with ..": (swap(RETURN_NONE, "Checkpoint: none", "Checkpoint: a/../b"), "Checkpoint has"),
        }
        for name, (text, reason) in cases.items():
            with self.subTest(case=name):
                self.assert_refused("return", text, reason=reason)

    def test_accepted_values(self):
        for old, new in (("Commit: 1a2b3c4", "Commit: none"), ("Commit: 1a2b3c4", "Commit: " + "a" * 40),
                         ("Findings: none", "Findings: 0 fail / 3 log"),
                         ("Decisions: none", "Decisions: D-198-1, D-12-30"),
                         ("Detail: .scratch/engineer-198.md", "Detail: https://github.com/o/r/issues/1#issuecomment-2"),
                         ("Checkpoint: none", "Checkpoint: _session-summaries/x.md"),
                         ("Status: done", "Status: stopped-early"), ("Verdict: none", "Verdict: FAIL")):
            with self.subTest(value=new):
                self.assert_ok("return", swap(RETURN_NONE, old, new))
        self.assert_ok("return", RETURN + "\nDecision needed: which option?\n- Context: x\n")

    def test_a_request_may_keep_its_diff_in_full(self):
        # F-198-4: a diff's empty context line (one space) or a blank line inside a fence
        # does not start a new request.
        diff = "diff --git a/x b/x\n@@ -1,3 +1,3 @@\n context\n{gap}\n-old\n+new\n"
        for name, gap in (("no empty context line", " same"), ("an empty context line", " "),
                          ("an empty line", "")):
            body = diff.format(gap=gap)
            with self.subTest(case=name, form="fenced"):
                self.assert_ok("return", RETURN + "\n```diff\n" + body + "```\n")
            if gap != "":
                with self.subTest(case=name, form="bare"):
                    self.assert_ok("return", RETURN + body)
        self.assert_ok("return", RETURN + "  indented line after the request\n\n    more indented\n")
        self.assert_refused("return", RETURN + "\nNot a request\n", reason="found 'Not a request'")
        self.assert_refused("return", RETURN + "\n```\nx\n```\n\n-old\n", reason="found '-old'")
        # F-198-8: a tilde fence is a fence too.
        self.assert_ok("return", RETURN + "\n~~~diff\n" + diff.format(gap="") + "~~~\n")

    def test_the_first_line_after_the_blank_is_always_a_request_header(self):
        # F-198-7: with `Needs the human: yes`, a fence or an indented line right after the
        # blank is not a request.
        yes = RETURN.split("\n\n", 1)[0] + "\n\n"
        request = RETURN.split("\n\n", 1)[1]
        cases = {
            "only a fence": yes + "```\nsome text\n```\n",
            "an indented sentence": yes + "  Please approve the commit.\n",
            "a tab-indented sentence": yes + "\tPlease approve the commit.\n",
            "a fence before the request": yes + "```\nx\n```\n" + request,
            "a tilde fence": yes + "~~~\nx\n~~~\n",
        }
        for name, text in cases.items():
            with self.subTest(case=name):
                self.assert_refused("return", text, reason="must start at column 1 with `Approval needed: `")

    def test_the_role_files_end_with_the_return(self):
        for role in ("pm", "software-engineer", "qa-engineer"):
            text = " ".join((KIT / "team" / f"{role}.md").read_text(encoding="utf-8").split())
            with self.subTest(role=role):
                self.assertIn("Your final message is the role return of `_docs/agent-kit/procedures/formats.md`, "
                              "Role return", text)


class FindingTest(Runner):
    """C3 and C4: the finding and its id."""

    def test_the_formats_example_is_accepted(self):
        self.assert_ok("finding", FINDING, FINDING_N)

    def test_labels_map_to_the_json_keys(self):
        labels = [line.split(":")[0] for line in FINDING.splitlines()]
        self.assertEqual([check_format.key_of(label) for label in labels], list(check_format.FINDING_FIELDS))
        self.assertEqual(check_format.FINDING_FIELDS,
                         ("id", "impact", "effort", "scope", "criterion", "category", "group",
                          "related", "recommendation", "what", "how_found"))
        self.assertEqual(check_format.key_of("How found"), "how_found")

    def test_refused(self):
        cases = {
            "Impact: medium": (swap(FINDING, "Impact: L", "Impact: medium"), "Impact has 'medium'"),
            "missing Scope": (swap(FINDING, "Scope: in\n", ""), "Scope"),
            "Category: style": (swap(FINDING, "Category: defect", "Category: style"), "Category has"),
            "Criterion: 3": (swap(FINDING, "Criterion: C8", "Criterion: 3"), "Criterion has"),
            "Criterion: C03": (swap(FINDING, "Criterion: C8", "Criterion: C03"), "Criterion has"),
            "Related: its own id": (swap(FINDING, "Related: none", "Related: F-198-1"), "own id"),
            "Group: Restore Checks": (swap(FINDING, "Group: check-format-usage", "Group: Restore Checks"), "Group has"),
            "Group: double hyphen": (swap(FINDING, "Group: check-format-usage", "Group: a--b"), "Group has"),
            "Group: a dot": (swap(FINDING, "Group: check-format-usage", "Group: python-3.13"), "Group has"),
            "Group: 41 characters": (swap(FINDING, "Group: check-format-usage", "Group: " + "a" * 41), "Group has"),
            "Effort: M": (swap(FINDING, "Effort: S", "Effort: M"), "Effort has"),
            "Scope: inside": (swap(FINDING, "Scope: in", "Scope: inside"), "Scope has"),
            "a twelfth line": (FINDING + "Extra: x\n", "nothing may follow"),
            "no finding": ("\n", "no finding block"),
        }
        for name, (text, reason) in cases.items():
            with self.subTest(case=name):
                self.assert_refused("finding", text, FINDING_N, reason)

    def test_ids(self):
        cases = {
            "L1": "Id: L1", "N2": "Id: N2", "leading zero": "Id: F-198-01",
            "other issue": "Id: F-196-1", "zero": "Id: F-198-0",
        }
        for name, line in cases.items():
            with self.subTest(case=name):
                self.assert_refused("finding", swap(FINDING, "Id: F-198-1", line), FINDING_N, "Id has")

    def test_ids_need_not_start_at_1_but_are_unique(self):
        self.assert_ok("finding", swap(FINDING, "Id: F-198-1", "Id: F-198-7"), FINDING_N)
        second = swap(FINDING, "Related: none", "Related: F-198-1")
        self.assert_refused("finding", FINDING + "\n" + second, FINDING_N, "used twice")
        self.assert_ok("finding", FINDING + "\n" + swap(second, "Id: F-198-1", "Id: F-198-2"), FINDING_N)

    def test_the_logged_findings_pass_the_dict_check(self):
        for number in (196, 197, 198):  # #199 C9: 198.json too
            data = json.loads((FINDINGS / f"{number}.json").read_text(encoding="utf-8"))
            for finding in data["findings"]:
                with self.subTest(finding=finding["id"]):
                    self.assertEqual(tuple(finding), check_format.FINDING_FIELDS)
                    self.assertEqual(check_format.check_finding(finding, number), [])

    def test_the_dict_check_refuses_what_the_text_check_refuses(self):
        good = {key: value for key, value in zip(check_format.FINDING_FIELDS,
                                                 [line.split(": ", 1)[1] for line in FINDING.splitlines()])}
        self.assertEqual(check_format.check_finding(good, 198), [])
        for key, value in (("impact", "medium"), ("related", "F-198-1"), ("group", "Restore Checks"),
                           ("recommendation", "none"), ("what", ""), ("what", "a\nb"), ("id", "F-197-1")):
            with self.subTest(key=key, value=value):
                bad = dict(good, **{key: value})
                self.assertEqual([k for k, _ in check_format.check_finding(bad, 198)], [key])
        missing = {k: v for k, v in good.items() if k != "scope"}
        self.assertNotEqual(check_format.check_finding(missing, 198), [])
        self.assertNotEqual(check_format.check_finding(dict(good, extra="x"), 198), [])
        self.assertNotEqual(check_format.check_finding(dict(good, impact=1), 198), [])


def qa_comment(ids, verdict="PASS", counts=None):
    # The blocks are the formats example's L/in finding, which logs under the kit defaults.
    blocks = []
    for number, finding_id in enumerate(ids):
        blocks.append(swap(FINDING, "Id: F-198-1", f"Id: {finding_id}"))
    counts = counts or f"0 fail / {len(ids)} log"
    return f"QA: {verdict}\nCommit: 1a2b3c4\nFindings: {counts}\n\n" + "\n".join(blocks) + "\nCriteria\n- [x] C1. x - PASS\n"


class QaCommentTest(Runner):
    """C4 and C5: the QA comment."""

    def test_the_qa_engineer_example_is_accepted(self):
        self.assert_ok("qa", QA, QA_N)

    def test_findings_numbered_as_in_197s_first_launch_are_refused(self):
        text = qa_comment([f"L{n}" for n in range(1, 7)], counts="0 fail / 6 log")
        done = self.assert_refused("qa", text, "197", "Id has 'L1'")
        self.assertEqual(done.stderr.count("Id has"), 6)

    def test_ids_continue_and_must_be_this_issues(self):
        self.assert_ok("qa", qa_comment(["F-197-7", "F-197-8"]), "197")
        self.assert_refused("qa", qa_comment(["F-197-01"]), "197", "Id has")
        self.assert_refused("qa", qa_comment(["F-196-1"]), "197", "Id has")
        self.assert_refused("qa", qa_comment(["F-197-1", "F-197-1"]), "197", "used twice")

    def test_refused(self):
        cases = {
            "PASS with notes": (swap(QA, "QA: FAIL", "QA: PASS (with notes)"), "line 1 must be exactly"),
            "lower case": (swap(QA, "QA: FAIL", "QA: fail"), "line 1 must be exactly"),
            "missing Commit": (swap(QA, "Commit: 1a2b3c4\n", ""), "Commit"),
            "Checked at instead": (swap(QA, "Commit: 1a2b3c4", "Checked at `1a2b3c4`."), "Commit"),
            "counts above the blocks": (swap(QA, "Findings: 1 fail / 1 log", "Findings: 1 fail / 2 log"), "do not match"),
            "counts below the blocks": (swap(QA, "Findings: 1 fail / 1 log", "Findings: 0 fail / 1 log"), "do not match"),
            "PASS with a fail": (swap(QA, "QA: FAIL", "QA: PASS"), "QA: PASS with 1 fail"),
            "a listed finding label in the detail": (QA + "- Impact: L\n", "outside a finding block"),
            "an indented label in the detail": (QA + "  What: x\n", "outside a finding block"),
            "a label at column 1 in the detail": (QA + "Recommendation: x\n", "outside a finding block"),
            "no blank line before the detail": (swap(QA, "How found: Read the diff.\n\n", "How found: Read the diff.\n"),
                                                "blank line before the detail"),
        }
        for name, (text, reason) in cases.items():
            with self.subTest(case=name):
                self.assert_refused("qa", text, QA_N, reason)

    def test_trailing_spaces_after_the_verdict_are_allowed(self):
        self.assert_ok("qa", swap(QA, "QA: FAIL\n", "QA: FAIL  \n"), QA_N)
        self.assert_ok("qa", "QA: PASS\nCommit: 1a2b3c4\nFindings: 0 fail / 0 log\n\nCriteria\n- [x] C1. x - PASS\n", QA_N)

    def test_issue_close_reads_the_new_layout(self):
        # #294 C7 (D-294-5 q1=A): the rule's code moved to the shared module issue-close.sh imports.
        script = (KIT / "scripts" / "issue_record.py").read_text(encoding="utf-8")
        self.assertIn(r're.match(r"QA: PASS\b", first)', script)
        self.assertIn("if named not in latest[2]:", script)  # the commit appears in line 2

    def test_the_layout_doc(self):
        text = " ".join(QA_DOC.read_text(encoding="utf-8").split())
        self.assertIn("make check-format KIND=qa N=<n> FILE=<file>", text)
        self.assertIn("a finding with `Criterion: none`", text)


def block(fid, impact="M", effort="S", scope="in", category="defect", related="none") -> str:
    """One finding block, in the formats layout."""
    return (f"Id: {fid}\nImpact: {impact}\nEffort: {effort}\nScope: {scope}\nCriterion: C1\n"
            f"Category: {category}\nGroup: g\nRelated: {related}\nRecommendation: Fix it.\n"
            "What: x (a.py line 1).\nHow found: Read the diff.\n")


def qa_text(verdict: str, counts: str, *blocks: str) -> str:
    """A QA comment holding the given finding blocks."""
    return (f"QA: {verdict}\nCommit: 1a2b3c4\nFindings: {counts}\n\n" + "".join(b + "\n" for b in blocks)
            + "Criteria\n- [x] C1. x - PASS\n")


def ruling_comment(*lines: str) -> dict:
    return comment("Orchestrator: Ruling\nHuman ruled: 2026-11-22\n" + "\n".join(lines))


class VerdictTest(Runner):
    """#199 C1 and C3: the verdict and counts follow from the findings under the settings."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        write_dump(cls.project, 301, comments=[ruling_comment("Ruling: QA_SCOPE_STRICT=no")])
        write_dump(cls.project, 302, comments=[ruling_comment("Ruling: QA_FAIL_AT=L")])
        write_dump(cls.project, 303, body="Overrides: QA_FAIL_AT=L\n")

    def test_kit_defaults(self):
        self.assert_ok("qa", qa_text("PASS", "0 fail / 1 log", block("F-199-1", "L", scope="in")), "199")
        self.assert_ok("qa", qa_text("FAIL", "1 fail / 0 log", block("F-199-1", "M", scope="in")), "199")
        self.assert_ok("qa", qa_text("PASS", "0 fail / 1 log", block("F-199-1", "C", scope="out")), "199")
        self.assert_refused("qa", qa_text("FAIL", "1 fail / 0 log", block("F-199-1", "C", scope="out")), "199",
                            "QA: FAIL with no fail finding")

    def test_a_ruling_applies(self):
        self.assert_ok("qa", qa_text("FAIL", "1 fail / 0 log", block("F-301-1", "C", scope="out")), "301")
        self.assert_refused("qa", qa_text("PASS", "0 fail / 1 log", block("F-301-1", "C", scope="out")), "301",
                            "QA: PASS with 1 fail")
        self.assert_ok("qa", qa_text("FAIL", "1 fail / 0 log", block("F-302-1", "L", scope="in")), "302")
        self.assert_refused("qa", qa_text("PASS", "0 fail / 1 log", block("F-302-1", "L", scope="in")), "302",
                            "QA_FAIL_AT=L")

    def test_refused_verdicts_and_counts(self):
        low = qa_text("FAIL", "0 fail / 2 log", block("F-199-1", "L"), block("F-199-2", "L", scope="out"))
        self.assert_refused("qa", low, "199", "QA: FAIL with no fail finding")
        self.assert_refused("qa", qa_text("PASS", "0 fail / 1 log", block("F-199-1", "M")), "199",
                            "QA: PASS with 1 fail")
        mixed = qa_text("FAIL", "0 fail / 2 log", block("F-199-1", "M"), block("F-199-2", "L"))
        self.assert_refused("qa", mixed, "199", "Findings counts 0 fail / 2 log, but under the settings")
        self.assert_ok("qa", swap(mixed, "0 fail / 2 log", "1 fail / 1 log"), "199")

    def test_a_missing_dump_and_a_settings_refusal(self):
        done = self.check("qa", QA, "998")
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertEqual(done.stderr, "check-format: .scratch/issue-998.json: missing or not a regular file; "
                                      "run `make settings N=998` first\n")
        done = self.check("qa", qa_text("PASS", "0 fail / 0 log"), "303")
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertTrue(done.stderr.startswith("check-format: settings: issue #303 body line 1: "), done.stderr)
        self.assertIn("overrides", done.stderr)
        self.assertEqual(len(done.stderr.splitlines()), 1)

    def test_a_dump_that_is_not_json(self):
        (self.project / ".scratch" / "issue-997.json").write_text("{", encoding="utf-8")
        done = self.check("qa", QA, "997")
        self.assertEqual(done.returncode, 1)
        self.assertIn("cannot be read as JSON; run `make settings N=997` first", done.stderr)

    def test_the_interface_function(self):
        defaults = {"QA_FAIL_AT": ("M", "kit default"), "QA_SCOPE_STRICT": ("yes", "kit default")}
        cases = [("L", "in", defaults, False), ("M", "in", defaults, True), ("C", "out", defaults, False),
                 ("C", "out", dict(defaults, QA_SCOPE_STRICT="no"), True),
                 ("L", "in", dict(defaults, QA_FAIL_AT="L"), True),
                 ("M", "in", dict(defaults, QA_FAIL_AT="C"), False)]
        for impact, scope, values, fails in cases:
            with self.subTest(impact=impact, scope=scope, values=values):
                self.assertIs(check_format.finding_fails({"impact": impact, "scope": scope}, values), fails)

    def test_the_example_counts_follow_from_the_defaults(self):
        self.assert_ok("qa", QA, QA_N)


class RelatedTest(Runner):
    """#199 C4: Related: ids of this issue must exist in this or an earlier owner QA: comment."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        earlier = qa_text("FAIL", "1 fail / 0 log", block("F-304-1"))
        write_dump(cls.project, 304, comments=[comment(earlier)])
        write_dump(cls.project, 305, comments=[comment(earlier.replace("F-304-1", "F-305-1"), author="someone")])

    def test_refused(self):
        for value, reason in (("F-199-x", "Related has"), ("4", "Related has"),
                              ("F-199-9", "Related names 'F-199-9', which no finding")):
            with self.subTest(value=value):
                text = qa_text("FAIL", "1 fail / 0 log", block("F-199-1", related=value))
                self.assert_refused("qa", text, "199", reason)

    def test_accepted(self):
        self.assert_ok("qa", qa_text("FAIL", "1 fail / 0 log", block("F-199-1", related="F-198-4")), "199")
        both = qa_text("FAIL", "2 fail / 0 log", block("F-199-1", related="F-199-2"),
                       block("F-199-2", related="F-199-1"))
        self.assert_ok("qa", both, "199")
        repeated = qa_text("FAIL", "2 fail / 0 log", block("F-304-1"), block("F-304-2", related="F-304-1"))
        self.assert_ok("qa", repeated, "304")
        self.assert_ok("qa", qa_text("FAIL", "1 fail / 0 log", block("F-304-2", related="F-304-1")), "304")

    def test_a_non_owner_comment_holds_no_ids(self):
        text = qa_text("FAIL", "1 fail / 0 log", block("F-305-2", related="F-305-1"))
        self.assert_refused("qa", text, "305", "Related names 'F-305-1'")


class CategoryTest(Runner):
    """#199 C9: the criterion category."""

    def test_criterion_is_accepted_in_both_forms(self):
        self.assert_ok("finding", swap(FINDING, "Category: defect", "Category: criterion"), FINDING_N)
        good = {key: value for key, value in zip(check_format.FINDING_FIELDS,
                                                 [line.split(": ", 1)[1] for line in FINDING.splitlines()])}
        self.assertEqual(check_format.check_finding(dict(good, category="criterion"), 198), [])
        self.assertNotEqual(check_format.check_finding(dict(good, category="style"), 198), [])
        self.assert_refused("finding", swap(FINDING, "Category: defect", "Category: style"), FINDING_N, "Category has")


class MessageTest(Runner):
    """C6: the message to the human."""

    def test_the_asking_the_human_example_is_accepted(self):
        self.assert_ok("message", MESSAGE)
        self.assert_ok("message", MESSAGE + "\nApproval needed: anything\n- Why: x\n")

    def test_refused(self):
        cases = {
            "decision without Recommended": (swap(MESSAGE, "Recommended: No; drop the log line in #14.\n", ""), "Recommended"),
            "decision without Impact": (swap(MESSAGE, "Question: Should signup log usernames at all?\nImpact: L\n",
                                             "Question: Should signup log usernames at all?\n"), "Impact"),
            "Impact: High": (swap(MESSAGE, "Impact: L", "Impact: High"), "Impact has 'High'"),
            "counts above the blocks": (swap(MESSAGE, "1 decision points", "2 decision points"), "Decision block"),
            "ship-or-fix counts": (swap(MESSAGE, "1 ship-or-fix", "0 ship-or-fix"), "Ship-or-fix block"),
            "missing Status": (MESSAGE.rsplit("\nStatus:", 1)[0], "Status"),
            "first line wording": (swap(MESSAGE, "Needs you: 1 decision points", "Needs you: 1 decisions"), "Needs you has"),
            "Effort: L": (swap(MESSAGE, "Effort: S", "Effort: L"), "Effort has"),
            "decision id": (swap(MESSAGE, "Decision: D-12-1", "Decision: D12"), "Decision has"),
            "ship-or-fix id": (swap(MESSAGE, "Ship-or-fix: F-12-2", "Ship-or-fix: L2"), "Ship-or-fix has"),
            # #199 C7: Points: after Effort:.
            "ship-or-fix without Points": (swap(MESSAGE, "Points: 4\n", ""), "missing the Points: line"),
            "Points: x": (swap(MESSAGE, "Points: 4", "Points: x"), "Points has 'x'"),
            "Points: 0": (swap(MESSAGE, "Points: 4", "Points: 0"), "Points has"),
        }
        for name, (text, reason) in cases.items():
            with self.subTest(case=name):
                self.assert_refused("message", text, reason=reason)

    # Issue #204 C9: the decision block has Effort:. Issue #242 C9: it is always a stop point, and
    # the continued points go in one review block after line 1.
    STOP = ("Decision: D-12-1\nQuestion: Should signup log usernames at all?\nImpact: L\nEffort: S\n"
            "Recommended: No; drop the log line in #14.\n")
    LINE = ("  review: D-12-3 q1=A (tests/fixtures/signup/); Effort R; commits 5e6f7a8; "
            "Rollback: move tests/fixtures/signup/ back to tests/signup/\n")
    SECOND = ("  review: D-13-1 q1=B (x (y); z), q2=A (w); Effort S; commits 1a2b3c4, 2b3c4d5; Rollback: revert both\n")
    LABEL = "Continued since the last stop"

    def message(self, *blocks: str, review: str = "") -> str:
        return (f"Needs you: {len(blocks)} decision points, 0 ship-or-fix\n\n" + (review + "\n" if review else "")
                + "".join(b + "\n" for b in blocks) + "Status: #12 waits for the points above.\n")

    def review(self, *lines: str, count=None) -> str:
        return f"{self.LABEL}: {len(lines) if count is None else count}\n" + "".join(lines)

    # The ledger entries LINE and SECOND are copied from (#325 C2: the review lines match it).
    LINE_POINT = {"effort": "R", "rollback": "move tests/fixtures/signup/ back to tests/signup/",
                  "questions": [{"q": "q1", "text": "Where?", "options": {"A": "tests/fixtures/signup/", "B": "tests/"},
                                 "recommended": "A"}]}
    SECOND_POINT = {"effort": "S", "rollback": "revert both",
                    "questions": [{"q": "q1", "text": "Which?", "options": {"A": "a", "B": "x (y); z"},
                                   "recommended": "B"},
                                  {"q": "q2", "text": "And?", "options": {"A": "w", "B": "v"}, "recommended": "A"}]}

    def ledger(self, *points, issue: int = 12) -> None:
        """A ledger file of the project; each point is (n, mode, answered), or (n, mode, answered,
        keys) with keys replacing the entry's effort, questions or rollback."""
        folder = self.project / "_docs" / "records" / "decisions"
        folder.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, folder, True)
        entries = []
        for number, mode, answered, *keys in points:
            entry = {"event": "open", "id": f"D-{issue}-{number}", "at": "2026-12-01T10:00Z",
                     "kind": "choice" if mode == "continue" else "scope", "mode": mode, "impact": "L", "effort": "R",
                     "questions": [{"q": "q1", "text": "Where?", "options": {"A": "here", "B": "there"},
                                    "recommended": "A"}], "dependents": []}
            if mode == "continue":
                entry["rollback"] = "move it back"
            for extra in keys:
                entry.update(extra)
            entries.append(entry)
            if answered:
                entries.append({"event": "answer", "id": entry["id"], "at": "2026-12-01T11:00Z", "answer": "approve"})
        (folder / f"{issue}.jsonl").write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")

    def test_the_example_holds_a_review_block_and_a_stop_block(self):
        self.assertIn(self.STOP, MESSAGE)
        self.assertIn(self.review(self.LINE) + "\n" + self.STOP, MESSAGE)

    def test_a_message_with_and_without_a_review_block(self):
        self.assert_ok("message", self.message(self.STOP))
        self.assert_ok("message", self.message(self.STOP, review=self.review(self.LINE, self.SECOND)))
        self.assert_ok("message", self.message(review=self.review(self.LINE)))  # a stop just for the review

    def test_review_block_refusals(self):  # #242 C9
        block = self.review(self.LINE)
        late = f"Needs you: 1 decision points, 0 ship-or-fix\n\n{self.STOP}\n{block}\nStatus: x\n"
        cases = {
            "count above the lines": (self.review(self.LINE, count=2), "counts 2 but there are 1 review line(s)"),
            "count below the lines": (self.review(self.LINE, self.SECOND, count=1), "counts 1 but there are 2"),
            "no lines": (self.review(count=1), "counts 1 but there are 0"),
            "count 0": (self.review(count=0), "leave the block out"),
            "a word count": (self.review(self.LINE, count="one"), "allowed: a whole number from 1"),
            "a leading zero": (self.review(self.LINE, count="01"), "allowed: a whole number from 1"),
            "a point twice": (self.review(self.LINE, self.LINE), "D-12-3 is reviewed twice"),
            "a stop point too": (self.review(swap(self.LINE, "D-12-3", "D-12-1")), "never both"),
            "an indented label": ("  " + block, "must start at column 1"),
            "another case": (swap(block, "Continued", "continued"), "must be written"),
            "no indent": (self.review(self.LINE.lstrip(" ")), "copied from `make decisions`"),
            "a list marker": (self.review("- " + self.LINE.lstrip(" ")), "copied from `make decisions`"),
            "no rollback": (self.review(self.LINE.split("; Rollback")[0] + "\n"), "copied from `make decisions`"),
            "no commits": (self.review(swap(self.LINE, "commits 5e6f7a8; ", "")), "copied from `make decisions`"),
            "Effort L": (self.review(swap(self.LINE, "Effort R", "Effort L")), "copied from `make decisions`"),
            "a bad id": (self.review(swap(self.LINE, "D-12-3", "D12")), "copied from `make decisions`"),
        }
        for name, (review, reason) in cases.items():
            with self.subTest(case=name):
                self.assert_refused("message", self.message(self.STOP, review=review), reason=reason)
        self.assert_refused("message", late, reason="goes after line 1")
        self.assert_refused("message", self.message(self.STOP, review=block + "\n" + self.review(self.SECOND)),
                            reason="write it once")

    def test_with_n_the_block_matches_the_ledger(self):  # #242 C9; #325 C2: the lines match the ledger
        self.ledger((1, "stop", False), (2, "continue", True), (3, "continue", False, self.LINE_POINT))
        self.ledger((1, "continue", False, self.SECOND_POINT), issue=13)
        both = self.review(self.LINE, self.SECOND)
        for n in ("12", "14"):  # every ledger file counts, whichever issue the message is about
            self.assert_ok("message", self.message(self.STOP, review=both), n)
        cases = {
            "a missing point": (self.review(self.LINE), "lists D-12-3, but the open continued points are D-12-3, D-13-1"),
            "another point": (self.review(self.LINE, self.SECOND, swap(self.LINE, "D-12-3", "D-12-2")), "D-12-2, but the open"),
            "no block": ("", "no `Continued since the last stop` block, but D-12-3, D-13-1 are open"),
        }
        for name, (review, reason) in cases.items():
            with self.subTest(case=name):
                text = self.message(self.STOP, review=review)
                self.assert_refused("message", text, "12", reason)
                self.assert_ok("message", text)  # without N the ledger isn't read

    def test_with_n_and_nothing_open(self):
        self.assert_ok("message", self.message(self.STOP), "12")
        self.ledger((3, "continue", True))
        self.assert_ok("message", self.message(self.STOP), "12")
        self.assert_refused("message", self.message(self.STOP, review=self.review(self.LINE)), "12",
                            "the open continued points are none")

    def test_with_n_a_bad_ledger_is_refused(self):
        self.ledger((3, "continue", False))
        path = self.project / "_docs" / "records" / "decisions" / "12.jsonl"
        path.write_text("not json\n", encoding="utf-8")
        done = self.check("message", self.message(self.STOP), "12")
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertTrue(done.stderr.startswith("check-format: _docs/records/decisions/12.jsonl line 1: not one JSON"),
                        done.stderr)

    def test_the_line_make_decisions_prints_is_accepted(self):  # #242 C8 and C9, both scripts
        self.ledger((3, "continue", False))
        self.ledger((1, "continue", False), issue=13)
        done = subprocess.run([sys.executable, "-I", "-B", str(KIT / "scripts" / "decisions.py")], cwd=self.project,
                              capture_output=True, text=True, timeout=60)
        lines = [line + "\n" for line in done.stdout.splitlines() if line.startswith("  review: ")]
        self.assertEqual(len(lines), 2, done.stdout + done.stderr)
        self.assert_ok("message", self.message(self.STOP, review=self.review(*lines)), "12")

    def test_with_n_each_review_line_matches_its_ledger_entry(self):  # #325 C1
        tricky = {"effort": "E", "rollback": "x",
                  "questions": [{"q": "q1", "text": "How?", "options": {"A": "a; commits none; Rollback: x", "B": "b"},
                                 "recommended": "A"}]}
        self.ledger((3, "continue", False, self.LINE_POINT), (4, "continue", False, tricky))
        self.ledger((1, "continue", False, self.SECOND_POINT), issue=13)
        done = subprocess.run([sys.executable, "-I", "-B", str(KIT / "scripts" / "decisions.py")], cwd=self.project,
                              capture_output=True, text=True, timeout=60)
        printed = [line + "\n" for line in done.stdout.splitlines() if line.startswith("  review: ")]
        # The project folder is no git repository, so make decisions finds no commits.
        self.assertEqual(printed, [swap(self.LINE, "commits 5e6f7a8", "commits none"),
                                   "  review: D-12-4 q1=A (a; commits none; Rollback: x); Effort E; "
                                   "commits none; Rollback: x\n",
                                   swap(self.SECOND, "commits 1a2b3c4, 2b3c4d5", "commits none")],
                         done.stdout + done.stderr)
        line, tricky_line, second = self.LINE, printed[1], self.SECOND

        def text(first=line, middle=tricky_line, last=second):
            return self.message(self.STOP, review=self.review(first, middle, last))

        accepted = {
            "the lines make decisions prints": self.message(self.STOP, review=self.review(*printed)),
            "the same lines with other commits": text(),
            "and with one other commit": text(swap(line, "commits 5e6f7a8", "commits 0a1b2c3, 9f8e7d6"),
                                              last=swap(second, "commits 1a2b3c4, 2b3c4d5", "commits abcdef0")),
            "the option text holds a commits and rollback part": text(middle=swap(tricky_line, "Effort E; commits none",
                                                                                   "Effort E; commits 1234567")),
            "spaces at the end": text(line.rstrip("\n") + "   \n"),
        }
        for name, message in accepted.items():
            with self.subTest(case=name):
                self.assert_ok("message", message, "12")
        refused = {
            "another option letter": (text(swap(line, "q1=A", "q1=B")), 4, "D-12-3"),
            "another option text": (text(swap(line, "(tests/fixtures/signup/)", "(tests/)")), 4, "D-12-3"),
            "a missing question of a point with two": (text(last=swap(second, ", q2=A (w)", "")), 6, "D-13-1"),
            "another effort": (text(swap(line, "Effort R", "Effort S")), 4, "D-12-3"),
            "another rollback": (text(swap(line, "Rollback: move", "Rollback: put")), 4, "D-12-3"),
            "a rollback with text added at its end": (text(swap(line, "tests/signup/\n", "tests/signup/ or not\n")),
                                                      4, "D-12-3"),
            "a changed line for a point of another issue": (text(last=swap(second, "revert both", "revert one")),
                                                            6, "D-13-1"),
            "the tricky point with its commits part rewritten": (
                text(middle=swap(tricky_line, "(a; commits none; Rollback: x)", "(a)")), 5, "D-12-4"),
        }
        for name, (message, number, point) in refused.items():
            with self.subTest(case=name):
                done = self.check("message", message, "12")
                self.assertEqual((done.returncode, done.stdout), (1, ""), done.stderr)
                self.assertIn(f" line {number}: the review line of {point} differs from the line `make decisions` "
                              "prints for it", done.stderr)
                self.assert_ok("message", message)  # C2: without N the ledger isn't read

    def test_with_n_review_line_of_a_rollback_ending_in_spaces(self):  # #325 F-325-1
        spaced = dict(self.LINE_POINT, rollback="move it back  ")
        self.ledger((3, "continue", False, spaced))
        done = subprocess.run([sys.executable, "-I", "-B", str(KIT / "scripts" / "decisions.py")], cwd=self.project,
                              capture_output=True, text=True, timeout=60)
        printed = [line + "\n" for line in done.stdout.splitlines() if line.startswith("  review: ")]
        self.assertEqual(len(printed), 1, done.stdout + done.stderr)
        self.assertIn("Rollback: move it back", printed[0])
        self.assert_ok("message", self.message(self.STOP, review=self.review(*printed)), "12")
        self.assert_ok("message", self.message(self.STOP, review=self.review(printed[0].rstrip() + "\n")), "12")
        other = self.message(self.STOP, review=self.review(swap(printed[0], "move it back", "put it back")))
        self.assert_refused("message", other, "12", "the review line of D-12-3 differs")

    def test_decision_block_refusals(self):
        rollback = "Rollback: move it back\n"
        cases = {
            "stop block without Effort": (swap(self.STOP, "Effort: S\n", ""), "missing the Effort: line"),
            "Effort: L": (swap(self.STOP, "Effort: S", "Effort: L"), "Effort has 'L'"),
            "Effort: 2": (swap(self.STOP, "Effort: S", "Effort: 2"), "Effort has '2'"),
            "Effort: s": (swap(self.STOP, "Effort: S", "Effort: s"), "Effort has 's'"),
            # #242 C9: the layout of a continued point until then.
            "Rollback after Effort": (swap(self.STOP, "Effort: S\n", "Effort: S\n" + rollback), "no Rollback: line"),
            "Rollback after Recommended": (self.STOP + rollback, "no Rollback: line"),
            "empty Rollback": (swap(self.STOP, "Effort: S\n", "Effort: S\nRollback:\n"), "no Rollback: line"),
            "Point: line": (swap(self.STOP, "Effort: S\n", "Effort: S\nPoint: stop\n"), "no Point: line"),
            "Weight: line": (swap(self.STOP, "Impact: L\n", "Impact: L\nWeight: 2\n"), "no Weight: line"),
            "Point: after Recommended": (self.STOP + "Point: stop\n", "no Point: line"),
            "indented point": (swap(self.STOP, "Effort: S\n", "Effort: S\n  - point: stop\n"), "no point: line"),
        }
        for name, (block, reason) in cases.items():
            with self.subTest(case=name):
                self.assert_refused("message", self.message(block), reason=reason)

    def test_the_doc_keeps_its_other_layouts(self):
        text = ASK_DOC.read_text(encoding="utf-8")
        for heading in ("## Approval request", "## Decision question", "## Message to the human", "## Spec note"):
            self.assertIn(heading, text)


class RecommendationTest(Runner):
    """C7: a recommendation is required, in each format that carries one."""

    REFUSED = ("none", "none,", "none because x", "none, because", "None, because x", "none, because   ")

    def test_refused_values(self):
        targets = (
            ("return", RETURN_NONE, "Recommendation: Approve the staged commit, then launch QA.", "Recommendation", None),
            ("finding", FINDING, "Recommendation: Name the allowed kinds in the usage line.", "Recommendation", FINDING_N),
            ("message", MESSAGE, "Recommended: No; drop the log line in #14.", "Recommended", None),
        )
        for kind, text, line, label, n in targets:
            for value in self.REFUSED:
                with self.subTest(kind=kind, value=value):
                    self.assert_refused(kind, swap(text, line, f"{label}: {value}"), n, label)

    def test_none_with_a_reason_is_accepted(self):
        self.assert_ok("return", swap(RETURN_NONE, "Recommendation: Approve the staged commit, then launch QA.",
                                      "Recommendation: none, because the work is done."))
        self.assert_ok("message", swap(MESSAGE, "Recommended: Ship; fix it with #14.", "Recommended: none, because x"))
        self.assert_ok("return", swap(RETURN_NONE, "Recommendation: Approve the staged commit, then launch QA.",
                                      "Recommendation: Nonetheless, launch QA."))


class CommandTest(Runner):
    """C8: the command, its usage errors and its output."""

    def make(self, *args):
        return subprocess.run(["make", "-s", "--no-print-directory", "-f", str(REPO / "Makefile"), "check-format",
                               *args], cwd=self.project, capture_output=True, text=True, timeout=60)

    def test_make_prints_ok_for_each_doc_example(self):
        for kind, text, n in (("return", RETURN, None), ("finding", FINDING, FINDING_N),
                              ("qa", QA, QA_N), ("message", MESSAGE, None)):
            with self.subTest(kind=kind):
                done = self.make(f"KIND={kind}", f"FILE={self.put(text)}", *([f"N={n}"] if n else []))
                self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "ok\n", ""))

    def test_make_refuses_and_reports(self):
        done = self.make("KIND=finding", f"FILE={self.put(FINDING)}", "N=197")
        self.assertEqual(done.returncode, 2)  # make's exit for a failed recipe
        self.assertIn("Id has 'F-198-1'", done.stderr)

    def test_usage_errors_exit_2_and_read_nothing(self):
        file = self.put(RETURN)
        cases = {
            "unknown kind": ("KIND=bogus", "FILE=.scratch/x"),
            "two kinds": ("KIND=qa return", f"FILE={file}", "N=1"),
            "outside scratch": ("KIND=return", "FILE=../x"),
            "dot dot inside": ("KIND=return", "FILE=.scratch/../x"),
            "not under scratch": ("KIND=return", "FILE=README.md"),
            "no file": ("KIND=return",),
            "two words": ("KIND=return", f"FILE={file} {file}"),
            "qa without N": ("KIND=qa", f"FILE={file}"),
            "finding with a bad N": ("KIND=finding", f"FILE={file}", "N=01"),
            "finding with a word N": ("KIND=finding", f"FILE={file}", "N=x"),
            "shell in N": ("KIND=qa", f"FILE={file}", "N=$(shell touch .scratch/pwned)"),
            # #242 C9: N is optional for message, and checked when given.
            "message with a bad N": ("KIND=message", f"FILE={file}", "N=01"),
            "message with a word N": ("KIND=message", f"FILE={file}", "N=x"),
            "message with a command in N": ("KIND=message", f"FILE={file}", "N=1;touch .scratch/pwned"),
            "message with shell in N": ("KIND=message", f"FILE={file}", "N=$(shell touch .scratch/pwned)"),
        }
        for name, args in cases.items():
            with self.subTest(case=name):
                done = self.make(*args)
                self.assertEqual(done.returncode, 2, done.stderr)
                self.assertIn("Usage: make check-format", done.stderr)
                self.assertEqual(done.stdout, "")
        self.assertFalse((SCRATCH / "pwned").exists())
        self.assertFalse((self.project / ".scratch" / "pwned").exists())

    def test_the_script_refuses_bad_arguments_with_2(self):
        file = self.put(RETURN)
        for args in ((), ("bogus", file), ("return", "../x"), ("return", "/etc/passwd"), ("return", ".scratch/a b"),
                     ("qa", file), ("qa", file, "0"), ("return", file, "5"), ("return", file, "5", "6"),
                     ("message", file, "0"), ("message", file, "x"), ("message", file, "")):
            with self.subTest(args=args):
                done = self.run_script(*args)
                self.assertEqual(done.returncode, 2)
                self.assertIn("Usage:", done.stderr)

    def test_unreadable_files_give_one_problem_line(self):
        cases = {
            "missing": (".scratch/no-such-file-198.md", "not found"),
            "non-UTF-8": (self.put(b"Status: \xff\n"), "cannot be read as UTF-8 text"),
            "a folder": (str(self.folder.relative_to(self.project)), "not a regular file"),
        }
        for name, (file, reason) in cases.items():
            with self.subTest(case=name):
                done = self.run_script("return", file)
                self.assertEqual(done.returncode, 1)
                self.assertEqual(done.stderr, f"check-format: {file}: {reason}\n")

    def test_a_symlink_is_not_followed(self):
        link = self.folder / "link.md"
        link.symlink_to(REPO / "README.md")
        done = self.run_script("return", str(link.relative_to(self.project)))
        self.assertEqual(done.returncode, 1)
        self.assertIn("symbolic link", done.stderr)

    def test_a_long_bad_value_gives_a_short_reason(self):
        done = self.assert_refused("finding", swap(FINDING, "Impact: L", "Impact: " + "x" * 5000), FINDING_N)
        for line in done.stderr.splitlines():
            self.assertLess(len(line), 200, line)
        done = self.assert_refused("return", swap(RETURN_NONE, "Status: done", "S" * 5000))
        for line in done.stderr.splitlines():
            self.assertLess(len(line), 200, line)

    def test_both_makefiles_define_the_target(self):
        for path, root in ((REPO / "Makefile", "agent-kit"), (KIT / "templates" / "Makefile.mk", "_docs/agent-kit")):
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertRegex(text, r"(?m)^check-format: ## ")
                self.assertIn(f'@python3 -B {root}/scripts/check-format.py "$$KIND" "$$FILE"', text)
                self.assertIn("$(call issue-file-ok,$(value FILE))", text)
        self.assertRegex((KIT / "templates" / "Makefile.mk").read_text(encoding="utf-8"), r"(?m)^issue-file-ok = ")
        self.assertNotRegex((KIT / "templates" / "Makefile.github.mk").read_text(encoding="utf-8"), r"(?m)^issue-file-ok = ")


class ParserStyleTest(unittest.TestCase):
    """C9: one parser style, standard library only."""

    def test_it_reuses_the_settings_helpers(self):
        self.assertIs(check_format.clip, check_format.settings.clip)
        self.assertIs(check_format.echo, check_format.settings.echo)
        self.assertIs(check_format.lines_of, check_format.settings.lines_of)
        self.assertEqual(Path(check_format.settings.__file__).resolve(), SETTINGS.resolve())

    def test_it_runs_isolated(self):
        done = subprocess.run([sys.executable, "-I", "-B", "-c",
                               "import importlib.util, sys; s = importlib.util.spec_from_file_location('c', sys.argv[1]);"
                               " m = importlib.util.module_from_spec(s); s.loader.exec_module(m);"
                               " print(m.clip is m.settings.clip)", str(SCRIPT)],
                              cwd="/", capture_output=True, text=True, timeout=60)
        self.assertEqual(done.stdout, "True\n", done.stderr)

    def test_imports_are_standard_library_only(self):
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                names.add((node.module or "").split(".")[0])
        self.assertEqual(names - set(sys.stdlib_module_names), set())

    def test_one_table_of_formats(self):
        self.assertEqual(set(check_format.FORMATS), {"return", "finding", "qa", "message"})
        self.assertIn("starts no process", " ".join(check_format.__doc__.split()))
        source = SCRIPT.read_text(encoding="utf-8")
        for forbidden in ("subprocess", "os.system", "eval(", "exec("):
            self.assertNotIn(forbidden, source.replace("exec_module", ""))


class DocsTest(unittest.TestCase):
    """C10: each format is defined once, and the pointers to it."""

    def flat(self, path):
        return " ".join(path.read_text(encoding="utf-8").split())

    def test_formats_doc_holds_the_return_and_the_finding(self):
        text = FORMATS_DOC.read_text(encoding="utf-8")
        self.assertIn("## Role return", text)
        self.assertIn("## Finding", text)
        self.assertNotIn("QA: PASS", text)
        self.assertNotIn("Needs you:", text)

    def test_process_says_to_read_the_fields(self):
        text = self.flat(KIT / "process.md")
        self.assertIn("Read its fields, and open `Detail:` only when", text)

    def test_readme_lists_the_new_files(self):
        text = (KIT / "README.md").read_text(encoding="utf-8")
        self.assertRegex(text, r"procedures/ .*formats\.md")
        self.assertIn("check-format.py", text)


# --- KIND=close (issue #288) -------------------------------------------------------------

CLOSE_BODY = "The groomed body of the close kind tests.\n"
CLOSE_QA = "abc1234"


def at(n: int) -> str:
    return f"2026-12-01T10:{n:02d}:00Z"


def pm_close(tier: str = "standard", n: int = 0) -> dict:
    """An owner PM: hash record for CLOSE_BODY with a tier proposal."""
    digest = hashlib.sha256(CLOSE_BODY.encode("utf-8")).hexdigest()
    return comment(f"PM: groomed\nProposed tier: {tier}\nBody sha256: {digest}", stamp=at(n))


def engineer_close(n: int) -> dict:
    return comment("Engineer: built it, commit 1a2b3c4\nVerify: PASS", stamp=at(n))


def qa_close(n: int, verdict: str = "PASS") -> dict:
    return comment(f"QA: {verdict}\n\nChecked commit {CLOSE_QA}.", stamp=at(n))


def ruling_close(n: int, gate: str) -> dict:
    return comment(f"Orchestrator: Ruling\nHuman ruled: 2026-12-01\nWaiver: {gate} - the human judged QA done", stamp=at(n))


DRAFT = ("Orchestrator: Close\n\nBuilt by the Engineer; nothing moved.\nQA PASS commit: abc1234\nMerge commit: def5678\n"
         "Verify: PASS\nSummary: _session-summaries/x.md\n")
LIGHT_DRAFT = "Orchestrator: Close\nMerge commit: def5678\nVerify: PASS\nSummary: s.md\nHuman approved diff: yes\n"
# The issue numbers of the close dumps, each with its history (labels, comments).
CLOSE_DUMPS = {
    401: (("approved",), [pm_close(), engineer_close(1), qa_close(2)]),  # Standard
    402: (("approved",), [pm_close("heavy"), engineer_close(1), qa_close(2), qa_close(3)]),  # Heavy
    403: (("approved", "tier:light"), [comment("Engineer: done.\ntier-check: PASS for light", stamp=at(1))]),
    404: (("approved",), [pm_close("heavy"), engineer_close(1), qa_close(2), ruling_close(3, "heavy-second-qa")]),
    405: ((), [pm_close(), engineer_close(1), qa_close(2)]),  # no approved label
    406: (("approved",), [pm_close(), engineer_close(1), qa_close(2), qa_close(3, "FAIL")]),  # latest FAIL
    409: (("approved",), [pm_close(), engineer_close(1), qa_close(2), comment(DRAFT, stamp=at(3))]),  # posted before
}


class CloseKindRunner(Runner):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for number, (labels, comments) in CLOSE_DUMPS.items():
            write_dump(cls.project, number, body=CLOSE_BODY, labels=labels, comments=comments)

    def close_refused(self, text, n: str):
        """Run KIND=close; assert exit 1 and nothing on standard output. Returns (file, stderr)."""
        file = self.put(text)
        done = self.run_script("close", file, n)
        self.assertEqual((done.returncode, done.stdout), (1, ""), done.stderr)
        return file, done.stderr


class CloseLineTest(CloseKindRunner):
    """#288 C1: the draft's own lines, each refusal naming its line."""

    def test_a_well_formed_draft_prints_ok(self):
        self.assert_ok("close", DRAFT, "401")

    def test_refused_lines(self):
        cases = {
            "text after the hash": (swap(DRAFT, "QA PASS commit: abc1234", "QA PASS commit: 4296d93."), 4,
                                    "QA PASS commit must hold exactly one 7 to 40 character lowercase hex hash "
                                    "with nothing after it, found '4296d93.'"),
            "an upper-case hash": (swap(DRAFT, "QA PASS commit: abc1234", "QA PASS commit: ABC1234"), 4,
                                   "QA PASS commit must hold exactly one"),
            "a 6-character hash": (swap(DRAFT, "QA PASS commit: abc1234", "QA PASS commit: abc123"), 4,
                                   "QA PASS commit must hold exactly one"),
            "a missing Verify line": (swap(DRAFT, "Verify: PASS\n", ""), 7, "no Verify: line"),
            "an indented Merge commit line": (swap(DRAFT, "Merge commit:", "  Merge commit:"), 5,
                                              "a Merge commit: line must start at column 1"),
            "two Merge commit lines": (swap(DRAFT, "Merge commit: def5678\n", "Merge commit: def5678\nMerge commit: def5678\n"),
                                       6, "a second Merge commit: line (the first is line 5)"),
            "a first line QA: PASS": (swap(DRAFT, "Orchestrator: Close", "QA: PASS"), 1,
                                      "line 1 must start `Orchestrator:`, found 'QA: PASS'"),
            "an empty Summary": (swap(DRAFT, "Summary: _session-summaries/x.md", "Summary: "), 7, "Summary has an empty value"),
            "two gates on one Waived line": (DRAFT + "Waived: qa-recheck, heavy-second-qa\n", 8,
                                             "a Waived: line names one gate"),
            "an indented Waived line": (DRAFT + "- Waived: qa-recheck\n", 8, "a Waived: line must start at column 1"),
            "a lower-case label": (swap(DRAFT, "Verify:", "verify:"), 6, "label 'verify:' must be written `Verify:`"),
        }
        for name, (text, line, reason) in cases.items():
            with self.subTest(case=name):
                file, stderr = self.close_refused(text, "401")
                self.assertIn(f"check-format: {file} line {line}: {reason}", stderr)

    def test_a_carriage_return_on_a_close_line_is_refused(self):
        # F-288-1: the close gate reads the text as posted, CRLF included, so the kind does too.
        cr = "the {label}: line holds a carriage return (a CRLF line ending)"
        cases = {
            "an all-CRLF draft": (DRAFT.replace("\n", "\r\n"), "401", [(4, "QA PASS commit"), (5, "Merge commit"),
                                                                       (6, "Verify"), (7, "Summary")]),
            "one CRLF Merge commit line": (swap(DRAFT, "Merge commit: def5678\n", "Merge commit: def5678\r\n"), "401",
                                           [(5, "Merge commit")]),
            "one CRLF Waived line": (DRAFT + "Waived: heavy-second-qa\r\n", "404", [(8, "Waived")]),
            "a CRLF Light approval": (swap(LIGHT_DRAFT, "diff: yes\n", "diff: yes\r\n"), "403",
                                      [(5, "Human approved diff")]),
        }
        for name, (text, n, lines) in cases.items():
            with self.subTest(case=name):
                file, stderr = self.close_refused(text, n)
                for line, label in lines:
                    self.assertIn(f"check-format: {file} line {line}: {cr.format(label=label)}", stderr)

    def test_the_draft_is_checked_as_posted(self):
        # F-288-1: check_close gets the exact text, so a CRLF line the gate refuses is refused here
        # through the gate's own reason as well, and trailing blank lines change nothing.
        _, stderr = self.close_refused(swap(DRAFT, "Merge commit: def5678\n", "Merge commit: def5678\r\n"), "401")
        self.assertIn("make issue-close would refuse this draft: no owner Orchestrator Close comment", stderr)
        self.assert_ok("close", DRAFT + "\n\n\n", "401")

    def test_light_needs_human_approved_diff_yes(self):
        self.assert_ok("close", LIGHT_DRAFT, "403")
        file, stderr = self.close_refused(swap(LIGHT_DRAFT, "diff: yes", "diff: no"), "403")
        self.assertIn(f"check-format: {file} line 5: Human approved diff must be `yes` on a Light close", stderr)
        file, stderr = self.close_refused(swap(LIGHT_DRAFT, "Human approved diff: yes\n", ""), "403")
        self.assertIn(f"check-format: {file} line 5: no Human approved diff: line", stderr)


class CloseRecordTest(CloseKindRunner):
    """#288 C2: the draft against the issue's record, through issue_record.check_close."""

    def assert_draft_refused(self, text, n, reason):
        file, stderr = self.close_refused(text, n)
        prefix = f"check-format: {file}: make issue-close would refuse this draft: "
        found = [line for line in stderr.splitlines() if line.startswith(prefix)]
        self.assertEqual(len(found), 1, stderr)
        self.assertIn(reason, found[0])
        return stderr

    def test_one_accepted_draft_per_tier(self):
        self.assert_ok("close", DRAFT, "401")  # Standard
        self.assert_ok("close", DRAFT, "402")  # Heavy, by the PM's proposal
        self.assert_ok("close", LIGHT_DRAFT, "403")  # Light, by its label
        self.assert_ok("close", DRAFT + "Waived: heavy-second-qa\n", "404")  # Heavy, one PASS and a waiver

    def test_a_qa_pass_commit_not_in_the_latest_pass(self):
        stderr = self.assert_draft_refused(swap(DRAFT, "QA PASS commit: abc1234", "QA PASS commit: 0badc0d"), "401",
                                           "the QA PASS commit named in the Close comment does not appear in the "
                                           "latest owner QA PASS comment")
        self.assertEqual(len(stderr.splitlines()), 1)

    def test_a_standard_or_heavy_draft_without_qa_pass_commit(self):
        for n in ("401", "402"):
            with self.subTest(n=n):
                self.assert_draft_refused(swap(DRAFT, "QA PASS commit: abc1234\n", ""), n,
                                          "no owner Orchestrator Close comment at or after the latest QA PASS with "
                                          "QA PASS commit, Merge commit, Verify and Summary lines")

    def test_a_light_draft_without_human_approved_diff(self):
        self.assert_draft_refused(swap(LIGHT_DRAFT, "Human approved diff: yes\n", ""), "403",
                                  "Summary and 'Human approved diff: yes' lines (Light)")

    def test_waived_lines(self):
        self.assert_draft_refused(DRAFT + "Waived: qa-recheck\n", "401", "the close did not need that waiver")
        self.assert_draft_refused(DRAFT, "404", "has no `Waived: heavy-second-qa` line")

    def test_an_earlier_close_comment_cannot_stand_in_for_the_draft(self):
        self.assert_ok("close", DRAFT, "409")
        self.assert_draft_refused(swap(DRAFT, "Merge commit: def5678\n", ""), "409",
                                  "no owner Orchestrator Close comment at or after the latest QA PASS")

    def test_a_record_that_refuses_whatever_the_draft_says(self):
        for n, reason in (("405", "the issue does not carry the approved label"),
                          ("406", "the latest owner QA verdict is FAIL")):
            with self.subTest(n=n):
                _, stderr = self.close_refused(DRAFT, n)
                self.assertEqual(len(stderr.splitlines()), 1, stderr)
                self.assertTrue(stderr.startswith(f"check-format: .scratch/issue-{n}.json: issue #{n}'s record refuses "
                                                  f"the close, whatever the draft says: {reason}"), stderr)

    def test_the_no_close_reasons_start_as_the_kind_reads_them(self):
        # check_format.NO_CLOSE tells a draft refusal from the issue's state: pin both forms.
        for labels, comments in (CLOSE_DUMPS[401], CLOSE_DUMPS[403]):
            with self.subTest(labels=labels):
                data = {"number": 1, "state": "OPEN", "body": CLOSE_BODY, "labels": [{"name": x} for x in labels],
                        "author": {"login": OWNER}, "comments": comments}
                with self.assertRaises(issue_record.Refused) as caught:
                    issue_record.check_close(data, {"owner": {"login": OWNER}}, "completed")
                self.assertTrue(str(caught.exception).startswith(check_format.NO_CLOSE), str(caught.exception))


class CloseEdgeTest(CloseKindRunner):
    """#288 C6: the dump and the draft's edge cases."""

    def test_no_dump(self):
        done = self.check("close", DRAFT, "998")
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertEqual(done.stderr, "check-format: .scratch/issue-998.json: missing or not a regular file; "
                                      "run `make issue-dump N=998` first\n")

    def test_a_dump_for_another_issue(self):
        data = json.loads((self.project / ".scratch" / "issue-401.json").read_text(encoding="utf-8"))
        (self.project / ".scratch" / "issue-407.json").write_text(json.dumps(dict(data, number=408)), encoding="utf-8")
        done = self.check("close", DRAFT, "407")
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertIn("check-format: .scratch/issue-407.json: holds issue '408', not #407; run `make issue-dump N=407`",
                      done.stderr)

    def test_a_not_planned_draft(self):
        text = "Orchestrator: Close as not planned\nHuman approved closure: 2026-12-01\nBacklog review: x.md\n"
        file, stderr = self.close_refused(text, "401")
        self.assertEqual(stderr, f"check-format: {file} line 1: a `Close as not planned` draft is not checked: "
                                 "KIND=close checks completed closes only\n")

    def test_a_byte_order_mark(self):
        file, stderr = self.close_refused(BOM + DRAFT, "401")
        self.assertEqual(stderr, f"check-format: {file} line 1: starts with a UTF-8 byte order mark; save the file "
                                 "without one\n")


class CloseMakeTest(unittest.TestCase):
    """#288 C5: both make targets take KIND=close, need N for it, and refuse before any script runs."""

    STUB = "import pathlib, sys\npathlib.Path('.scratch/ran').write_text(' '.join(sys.argv[1:]))\n"
    TARGETS = ((REPO / "Makefile", "agent-kit"), (KIT / "templates" / "Makefile.mk", "_docs/agent-kit"))

    @classmethod
    def setUpClass(cls):
        SCRATCH.mkdir(exist_ok=True)
        cls.work = Path(tempfile.mkdtemp(prefix="test-close-make-", dir=SCRATCH))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.work, ignore_errors=True)

    def project(self, root: str) -> Path:
        folder = Path(tempfile.mkdtemp(dir=self.work))
        (folder / root / "scripts").mkdir(parents=True)
        (folder / root / "scripts" / "check-format.py").write_text(self.STUB, encoding="utf-8")
        (folder / ".scratch").mkdir()
        (folder / ".scratch" / "d.md").write_text(DRAFT, encoding="utf-8")
        return folder

    def make(self, folder: Path, makefile: Path, *args):
        env = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL", "N", "KIND", "FILE")}
        return subprocess.run(["make", "-s", "--no-print-directory", "-f", str(makefile), "check-format", *args],
                              cwd=folder, env=env, capture_output=True, text=True, timeout=60)

    def test_refused_before_the_script_runs(self):
        for makefile, root in self.TARGETS:
            for name, extra in (("no N", ()), ("N=abc", ("N=abc",)), ("N=0", ("N=0",)), ("N=1;true", ("N=1;true",))):
                with self.subTest(makefile=makefile.name, case=name):
                    folder = self.project(root)
                    done = self.make(folder, makefile, "KIND=close", "FILE=.scratch/d.md", *extra)
                    self.assertEqual((done.returncode, done.stdout), (2, ""), done.stderr)
                    self.assertIn("Usage: make check-format KIND=<finding|qa|close> N=<issue number>", done.stderr)
                    self.assertFalse((folder / ".scratch" / "ran").exists(), "check-format.py ran")

    def test_message_passes_n_only_when_given(self):  # #242 C9
        cases = ((("KIND=message", "N=5"), "message .scratch/d.md 5"), (("KIND=message",), "message .scratch/d.md"),
                 (("KIND=return", "N=5"), "return .scratch/d.md"))
        for makefile, root in self.TARGETS:
            for args, expected in cases:
                with self.subTest(makefile=makefile.name, args=args):
                    folder = self.project(root)
                    done = self.make(folder, makefile, "FILE=.scratch/d.md", *args)
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertEqual((folder / ".scratch" / "ran").read_text(encoding="utf-8"), expected)
            folder = self.project(root)
            done = self.make(folder, makefile, "KIND=message", "FILE=.scratch/d.md", "N=1;true")
            self.assertEqual((done.returncode, done.stdout), (2, ""), done.stderr)
            self.assertFalse((folder / ".scratch" / "ran").exists(), "check-format.py ran")

    def test_close_with_n_runs_the_script_and_the_usage_lists_close(self):
        for makefile, root in self.TARGETS:
            with self.subTest(makefile=makefile.name):
                folder = self.project(root)
                done = self.make(folder, makefile, "KIND=close", "FILE=.scratch/d.md", "N=5")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual((folder / ".scratch" / "ran").read_text(encoding="utf-8"), "close .scratch/d.md 5")
                done = self.make(self.project(root), makefile, "KIND=bogus", "FILE=.scratch/d.md")
                self.assertIn("Usage: make check-format KIND=<return|finding|qa|message|close>", done.stderr)


class CloseReadOnlyTest(CloseKindRunner):
    """#288 C7: the kind reads FILE, the dump and agent-kit.conf, starts no process and writes nothing."""

    def snapshot(self, folder: Path) -> dict:
        found = {}
        for root, _, files in os.walk(folder):  # does not follow the `agent-kit` link
            for name in files:
                path = Path(root) / name
                info = path.lstat()
                found[str(path)] = (info.st_size, info.st_mtime_ns)
        return found

    def git_status(self) -> str:
        return subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True,
                              timeout=60).stdout

    def test_no_gh_no_git_and_nothing_written(self):
        tools = Path(tempfile.mkdtemp(prefix="test-close-tools-", dir=SCRATCH))
        self.addCleanup(shutil.rmtree, tools, ignore_errors=True)
        log = tools / "calls.log"
        for tool in ("gh", "git"):
            (tools / tool).write_text(f"#!/bin/sh\necho \"{tool} $*\" >> '{log}'\n", encoding="utf-8")
            (tools / tool).chmod(0o755)
        env = dict(os.environ, PATH=f"{tools}{os.pathsep}{os.environ['PATH']}")
        # Each path: an accepted draft, a draft refusal that reads the conf and the rulings, a state refusal.
        files = [(self.put(DRAFT), "401", 0), (self.put(DRAFT + "Waived: heavy-second-qa\n"), "404", 0),
                 (self.put(DRAFT + "Waived: qa-recheck\n"), "401", 1), (self.put(DRAFT), "405", 1)]
        status = self.git_status()
        before = (self.snapshot(self.project), self.snapshot(KIT / "scripts"))
        for file, n, code in files:
            with self.subTest(file=file, n=n):
                done = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "close", file, n], cwd=self.project,
                                      env=env, capture_output=True, text=True, timeout=60)
                self.assertEqual(done.returncode, code, done.stderr)
        self.assertFalse(log.exists(), "gh or git was run")
        self.assertEqual((self.snapshot(self.project), self.snapshot(KIT / "scripts")), before)
        self.assertEqual(self.git_status(), status)


class _Stop(Exception):
    """Raised by a recorder stand-in where a close test leaves comment fixtures behind."""


def recorded_close_fixtures() -> list:
    """Every comment fixture test_issue_close.py's tests hand to refuse_view or close_ok, recorded
    by running each test method with those two replaced by recorders. A test that reaches for git,
    gh or the project folder first (the close checks, the wrappers) stops there, so only the
    fixtures the comment checker decides are kept."""
    found = []
    classes = [c for c in vars(close_tests).values()
               if isinstance(c, type) and issubclass(c, close_tests.CloseBase) and c is not close_tests.CloseBase]
    for cls in sorted(classes, key=lambda c: c.__name__):
        for name in sorted(n for n in dir(cls) if n.startswith("test_")):
            case = cls(name)
            where = f"{cls.__name__}.{name}"

            def refuse_view(comments, fragment, labels=("approved",), state="OPEN", reason=None,
                            body=close_tests.BODY, record=True, cwd=None, where=where):
                found.append({"where": where, "expected": "refused", "comments": list(comments), "labels": labels,
                              "state": state, "reason": reason, "body": body, "record": record, "conf": cwd or ()})

            def close_ok(comments, labels=("approved",), reason=None, body=close_tests.BODY, record=True, cwd=None,
                         where=where):
                found.append({"where": where, "expected": "allowed", "comments": list(comments), "labels": labels,
                              "state": "OPEN", "reason": reason, "body": body, "record": record, "conf": cwd or ()})
                return types.SimpleNamespace(returncode=0, stdout="", stderr="")

            def stop(*args, **kwargs):
                raise _Stop()

            case.refuse_view, case.close_ok = refuse_view, close_ok
            case.project = lambda *lines: tuple(lines)
            case.project_merges = {}
            for attr in ("config", "run_script", "make", "git", "calls", "closes"):
                setattr(case, attr, stop)
            try:
                getattr(case, name)()
            except Exception:
                pass  # what was recorded before the stop is kept
    return found


class CloseAgreementTest(unittest.TestCase):
    """#288 C4: over test_issue_close.py's fixtures, the kind never accepts what the checker refuses.

    For each fixture closed as completed, the draft is its Close comment (the latest owner-or-not
    `Orchestrator:` comment other than a Ruling) and the dump is the rest. The checker is
    issue_record.check_close, the call issue-close.sh's checker makes, run on the dump with the
    draft appended as the latest owner comment. When the fixture's Close comment already was that
    (the latest comment, by the owner), the appended record is the fixture itself."""

    @classmethod
    def setUpClass(cls):
        SCRATCH.mkdir(exist_ok=True)
        cls.work = Path(tempfile.mkdtemp(prefix="test-close-agree-", dir=SCRATCH))
        cls.folders = {}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.work, ignore_errors=True)

    def folder(self, conf: tuple) -> Path:
        if conf not in self.folders:
            folder = self.work / f"project-{len(self.folders)}"
            (folder / ".scratch").mkdir(parents=True)
            text = f'GITHUB_REPO="{close_tests.GH_REPO}"\n' + "".join(f"{line}\n" for line in conf)
            (folder / "agent-kit.conf").write_text(text, encoding="utf-8")
            self.folders[conf] = folder
        return self.folders[conf]

    @staticmethod
    @contextlib.contextmanager
    def inside(folder: Path):
        old = os.getcwd()
        os.chdir(folder)
        try:
            yield
        finally:
            os.chdir(old)

    def test_the_checker_is_issue_close_shs(self):
        self.assertIn("merge = issue_record.check_close(issue, repo, reason)",
                      close_tests.SCRIPT.read_text(encoding="utf-8"))

    def test_the_kind_never_accepts_what_the_checker_refuses(self):
        owner = close_tests.OWNER
        repo = {"owner": {"login": owner}}
        compared = {"allowed": 0, "refused": 0}
        disagree, literal = [], []
        for fixture in recorded_close_fixtures():
            if fixture["reason"] not in (None, "completed"):
                continue
            data = json.loads(close_tests.issue(fixture["comments"], labels=fixture["labels"], state=fixture["state"],
                                                body=fixture["body"], record=fixture["record"]))
            comments = data["comments"]
            picks = [i for i, c in enumerate(comments) if isinstance(c, dict) and isinstance(c.get("body"), str)
                     and c["body"].startswith("Orchestrator:") and not c["body"].startswith("Orchestrator: Ruling")]
            if not picks:
                continue
            pick = max(picks, key=lambda i: (str(comments[i].get("createdAt")), i))
            rest = comments[:pick] + comments[pick + 1:]
            dump = dict(data, comments=rest, repositoryOwner={"login": owner})
            folder = self.folder(tuple(fixture["conf"]))
            (folder / ".scratch" / "issue-7.json").write_text(json.dumps(dump), encoding="utf-8")
            # F-288-1: each draft also with CRLF endings, as a file saved on Windows would post it.
            for crlf, draft in ((False, comments[pick]["body"]), (True, comments[pick]["body"].replace("\n", "\r\n"))):
                appended = dict(dump, comments=rest + [{"author": {"login": owner}, "body": draft,
                                                        "createdAt": check_format.LATEST}])
                (folder / ".scratch" / "draft.md").write_bytes(draft.encode("utf-8"))
                with self.inside(folder):
                    try:
                        issue_record.check_close(appended, repo, "completed")
                        checker = "allowed"
                    except (issue_record.Refused, issue_record.CannotTell):
                        checker = "refused"
                    out, err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        code = check_format.main(["close", ".scratch/draft.md", "7"])
                kind = "allowed" if code == 0 else "refused"
                compared[checker] += 1
                if kind == "allowed" and checker == "refused":
                    disagree.append((fixture["where"], crlf, checker, kind, err.getvalue()))
                elif kind != checker and not crlf:
                    disagree.append((fixture["where"], crlf, checker, kind, err.getvalue()))
                if crlf:
                    continue  # stricter on CRLF is allowed (C4); the literal check is for the fixture's own text
                stamps = [str(c.get("createdAt")) for c in rest if isinstance(c, dict)]
                last = (comments[pick].get("author") == {"login": owner}
                        and all(s < comments[pick]["createdAt"] for s in stamps))
                if last and kind != fixture["expected"]:
                    literal.append((fixture["where"], fixture["expected"], kind, err.getvalue()))
        self.assertEqual(disagree, [])
        self.assertEqual(literal, [])
        self.assertGreaterEqual(compared["allowed"], 20, compared)
        self.assertGreaterEqual(compared["refused"], 40, compared)


if __name__ == "__main__":
    unittest.main()
