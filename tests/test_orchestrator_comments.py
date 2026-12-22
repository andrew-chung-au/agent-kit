"""Wording checks for agent-kit/procedures/orchestrator-comments.md and its Read-when lines (issue #67).

Limit: this checks the wording of the procedure and the two trigger lines, not what the
orchestrator actually writes on an issue.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "agent-kit"
DOC = KIT / "procedures" / "orchestrator-comments.md"
AGENTS = ROOT / "AGENTS.md"
TEMPLATE = KIT / "templates" / "AGENTS.md.template"

HEADINGS = ("## Claim", "## Release", "## Confirm", "## Ruling", "## Close")
# Raised from 300 by issue #197 for the Ruling layout and the rule for lines scripts read,
# from 420 by issue #203 for the two `Approved by:` lines (Claim and Confirm), and from 450
# by issue #218 for the `Waived:` line in the Close layout and what `make issue-close` does
# with a waiver (the human approved the raised cap with #218's commit), and from 480 by issue
# #287 (C6) by the 158 words of the list of every rule `make issue-close` applies to the Close
# comment, with the records-only pull request rule of C7, and from 638 by issue #298 (C5,
# F-298-1, D-298-1 q1=A) for the Second QA launch message section, to match its cap-table row,
# and from 700 by issue #294 (C3, D-294-3 q1=A) for the Assert clean record section, to match
# its reset cap-table row.
WORD_CAP = 800
LINE_RULE = ("Lines scripts read: each is `<Label>: <value>` alone on its line from column 1, the label worded "
             "exactly, in an owner comment with the named first line.")
PREFIX_RULE = "start with `Orchestrator:`"
POST_RULE = "`make issue-comment N=<n> FILE=.scratch/<name>.md`, never a raw `gh` write"
REST_RULE = "REST fallback for reads; writes still use `make issue-comment`"
READ_WHEN = re.compile(r"(?m)^- Before writing a claim, release, confirm or close comment on an issue -> "
                       r"`(?:_docs/)?agent-kit/procedures/orchestrator-comments\.md`.*$")


def words(text):
    return len(text.split())


def sections(text):
    """Map each layout heading to its body."""
    parts = re.split(r"(?m)^(## .*)$", text)
    return {parts[i]: parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def check_doc(text):
    """Return a list of problems with the procedure text (empty when it is fine)."""
    problems = []
    if not 1 <= words(text) <= WORD_CAP:
        problems.append("word cap")
    found = sections(text)
    for heading in HEADINGS:
        if heading not in found:
            problems.append("missing " + heading)
        elif "**Fact:**" not in found[heading] and heading in HEADINGS:
            problems.append("no per-issue facts in " + heading)
    flat = " ".join(text.split())
    if PREFIX_RULE not in flat:
        problems.append("prefix rule")
    if POST_RULE not in flat:
        problems.append("post rule")
    close = " ".join(found.get("## Close", "").split())
    if "Never close without QA PASS" not in close or "approved that closure" not in close:
        problems.append("close do-not")
    claim = " ".join(found.get("## Claim", "").split())
    if "Never name an env file" not in claim:
        problems.append("claim env do-not")
    if REST_RULE not in claim:
        problems.append("claim rest rule")
    return problems


def read_when_line(path):
    match = READ_WHEN.search(path.read_text(encoding="utf-8"))
    return match.group(0) if match else None


class OrchestratorCommentsTest(unittest.TestCase):
    def test_doc_passes_its_own_checks(self):
        self.assertEqual(check_doc(DOC.read_text(encoding="utf-8")), [])

    def test_doc_word_cap(self):
        self.assertLessEqual(words(DOC.read_text(encoding="utf-8")), WORD_CAP)

    def test_rule_for_lines_scripts_read(self):
        self.assertIn(LINE_RULE, " ".join(DOC.read_text(encoding="utf-8").split()))

    def test_ruling_layout_names_both_gates_and_its_lines(self):
        ruling = " ".join(sections(DOC.read_text(encoding="utf-8"))["## Ruling"].split())
        for needle in ("`Orchestrator: Ruling`", "`Human ruled: <YYYY-MM-DD>`", "`Ruling: NAME=value`",
                       "`Waiver: <gate> - <reason>`", "`heavy-second-qa`", "`qa-recheck`", "`WAIVABLE_GATES`",
                       "`make issue-close` accepts a waiver only when the Close comment names it with "
                       "`Waived: <gate>`"):
            self.assertIn(needle, ruling)

    def test_close_layout_names_the_waived_line_and_keeps_the_qa_rule(self):
        # #218 C6: the Close comment names each waiver it relies on, and QA PASS is still required.
        close = " ".join(sections(DOC.read_text(encoding="utf-8"))["## Close"].split())
        self.assertIn("`Waived: <gate>`", close)
        self.assertIn("`WAIVABLE_GATES`", close)
        self.assertIn("Never close without QA PASS", close)

    def test_every_layout_lists_fixed_and_fact_fields(self):
        found = sections(DOC.read_text(encoding="utf-8"))
        for heading in HEADINGS:
            self.assertIn("Fixed:", found[heading])
            self.assertIn("**Fact:**", found[heading])

    def test_read_when_lines_exist_with_cap_and_match(self):
        lines = []
        for path in (AGENTS, TEMPLATE):
            line = read_when_line(path)
            self.assertIsNotNone(line, path)
            self.assertLessEqual(words(line), 30, path)
            lines.append(line)
        self.assertEqual(lines[0], lines[1])

    def test_read_when_lines_sit_in_the_read_when_list(self):
        for path in (AGENTS, TEMPLATE):
            text = path.read_text(encoding="utf-8")
            self.assertLess(text.index("## Read when"), text.index("Before writing a claim, release"))

    def test_mutation_missing_layout_fails(self):
        text = DOC.read_text(encoding="utf-8")
        for heading in HEADINGS:
            self.assertTrue(check_doc(text.replace(heading, "## Other")), heading)

    def test_mutation_missing_rules_fail(self):
        text = DOC.read_text(encoding="utf-8")
        self.assertTrue(check_doc(text.replace(PREFIX_RULE, "begin however you like")))
        self.assertTrue(check_doc(text.replace("`make issue-comment", "`gh issue comment")))
        self.assertTrue(check_doc(text.replace("Never close without QA PASS.", "")))
        self.assertTrue(check_doc(text.replace("Never name an env file in a claim.", "")))
        self.assertTrue(check_doc(text.replace(REST_RULE, "the REST fallback")))
        self.assertTrue(check_doc(text.replace("writes still use", "writes may also use")))
        self.assertTrue(check_doc(text + " word" * WORD_CAP))

    def test_mutation_missing_read_when_line_fails(self):
        for path in (AGENTS, TEMPLATE):
            text = path.read_text(encoding="utf-8")
            line = read_when_line(path)
            self.assertIsNone(READ_WHEN.search(text.replace(line, "")))


if __name__ == "__main__":
    unittest.main()
