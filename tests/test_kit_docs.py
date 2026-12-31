"""Tests for issue #287: the kit's writing standard and the rules it places.

The doc tests pin where each rule is stated or linked (grading, the PM's tier line, the
Reads lists, the checklist), with whitespace normalised. The check tests run the functions
of agent-kit/scripts/doc-words.py (the cap table, the duplication register, repeats within a
role's load set) on the real kit and on small fixture kits under .scratch/, and run the script
itself on a throwaway git repository under .scratch/.
"""
from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "agent-kit"
SCRATCH = REPO / ".scratch"
SCRIPTS = KIT / "scripts"
DOC_WORDS = SCRIPTS / "doc-words.py"
STANDARD = KIT / "procedures" / "writing-kit-docs.md"
REGISTER = KIT / "procedures" / "duplication-register.md"

sys.dont_write_bytecode = True


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


dw = _load("doc_words_under_test", DOC_WORDS)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_standards  # noqa: E402  (its label and cap rules, reused for C16)

GRADE_REASON = re.compile(r"Impact ([LMC]): [^.]+\. Effort ([SRE]): [^.]+\.$")
TIER_LINE = re.compile(r"^Proposed tier: (light|standard|heavy)$")
FIVE_QUESTIONS = [
    "Where each rule lives, and who reads it there.",
    "Is the rule linked directly, and does any role's path now load it twice? If so, is it in the register?",
    "What enforces it, and do doc and script agree?",
    "What moved, and were the references updated?",
    "The word and load delta.",
]
PART_HEADINGS = ["Priorities", "Placement", "Direct links", "No repeats within a path", "Measured", "Naming",
                 "Layered loading", "Doc and script name each other", "Writing limits", "The checklist"]


def flat(text: str) -> str:
    return " ".join(text.split())


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def section(path: Path, name: str) -> str:
    text = dw.claims.section_text(read(path), name)
    assert text is not None, f"{path.name} has no section {name}"
    return flat(text)


def example_findings(text: str):
    """Every finding block (Id: F-... to How found:) inside fenced code, as dicts of label to value."""
    blocks, current, fence = [], None, False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            current = None
            continue
        if not fence:
            continue
        if line.startswith("Id: F-"):
            current = {}
            blocks.append(current)
        if current is not None and ": " in line:
            label, value = line.split(": ", 1)
            current[label] = value
    return blocks


def reason_problem(block: dict):
    """None when the block's What: ends with the grade reason matching its Impact: and Effort:."""
    match = GRADE_REASON.search(block.get("What", ""))
    if not match:
        return "What: does not end with the grade reason"
    if (match.group(1), match.group(2)) != (block.get("Impact"), block.get("Effort")):
        return "the reason's letters differ from Impact: and Effort:"
    return None


def tier_lines(text: str):
    """Every line that starts `Proposed tier:`, after indentation and a list marker."""
    out = []
    for line in text.splitlines():
        stripped = re.sub(r"^\s*(?:[-*+] +)?", "", line)
        if stripped.startswith("Proposed tier:"):
            out.append(stripped)
    return out


def tier_line_ok(line: str) -> bool:
    return "<light|standard|heavy>" in line or bool(TIER_LINE.match(line))


def close_script_tier_rule():
    """The PROPOSED pattern and TIERS of scripts/issue-close.sh, read from its source."""
    # #294 C7 (D-294-5 q1=A): the rule's code moved to the shared module issue-close.sh imports.
    source = read(SCRIPTS / "issue_record.py")
    pattern = re.search(r'^PROPOSED = re\.compile\((r"[^"]*")\)$', source, re.M).group(1)
    tiers = re.search(r"^TIERS = (\([^)]*\))$", source, re.M).group(1)
    return re.compile(ast.literal_eval(pattern)), ast.literal_eval(tiers)


def close_accepts(line: str) -> bool:
    proposed, tiers = close_script_tier_rule()
    match = proposed.fullmatch(line)
    return bool(match) and match.group(1) in tiers


class GradingTest(unittest.TestCase):
    """C1 and C2."""

    def test_qa_and_formats_link_the_grades_section(self):
        for path in (KIT / "team" / "qa-engineer.md", KIT / "procedures" / "formats.md"):
            with self.subTest(path=path.name):
                self.assertIn("`customizing.md`, Grades", flat(read(path)))

    def test_qa_grading_says_test_tie_break_and_reason_form(self):
        text = section(KIT / "team" / "qa-engineer.md", "Grading a finding")
        for needle in ("by the level whose Test the finding meets (`customizing.md`, Grades)",
                       "the higher level for Impact, the lower for Effort",
                       "Every finding ends its `What:` with the one-line reason, in the form "
                       "`Impact <L|M|C>: <the test met>. Effort <S|R|E>: <the test met>.`"):
            self.assertIn(needle, text)

    def test_formats_lines_link_tests_and_tie_break(self):
        text = flat(read(KIT / "procedures" / "formats.md"))
        self.assertIn("Grade letters, and the Test and tie-break rule that choose one, are in "
                      "`customizing.md`, Grades.", text)
        self.assertIn("`Impact:` `L`, `M` or `C`: the level whose Test the finding meets "
                      "(`customizing.md`, Grades), the higher one when unsure", text)
        self.assertIn("`Effort:` `S`, `R` or `E`: the level whose Test the fix meets "
                      "(`customizing.md`, Grades), the lower one when unsure", text)
        self.assertIn("ending with the grade reason `Impact <L|M|C>: <the test met>. "
                      "Effort <S|R|E>: <the test met>.`", text)

    def test_every_example_finding_ends_its_what_with_the_reason(self):
        for path in (KIT / "team" / "qa-engineer.md", KIT / "procedures" / "formats.md"):
            blocks = example_findings(read(path))
            self.assertGreaterEqual(len(blocks), 1, path.name)
            for block in blocks:
                with self.subTest(path=path.name, finding=block.get("Id")):
                    self.assertIsNone(reason_problem(block))

    def test_a_finding_without_the_reason_or_with_other_letters_is_refused(self):
        good = {"Impact": "M", "Effort": "S", "What": "x (a.py line 1). Impact M: a wrong output. Effort S: one line."}
        self.assertIsNone(reason_problem(good))
        self.assertIsNotNone(reason_problem(dict(good, What="x (a.py line 1).")))
        self.assertIsNotNone(reason_problem(dict(good, Impact="C")))
        self.assertIsNotNone(reason_problem(dict(good, What="x. Impact M: a wrong output. Effort S: one line. More.")))

    def test_other_grading_places_link_grades_and_ask_for_the_reason(self):
        pm = flat(read(KIT / "team" / "pm.md"))
        self.assertIn("by the level whose Test it meets, with the tie-break (`customizing.md`, Grades), and give "
                      "each grade its one-line reason in the full question that follows the block", pm)
        self.assertIn("Grade each question's `Impact:` and `Effort:`, and the Effort and Reasoning you give an issue",
                      pm)
        points = section(KIT / "process.md", "Decision points")
        self.assertIn("by the Impact tests of `customizing.md`, Grades", points)
        self.assertIn("by the Effort tests of `customizing.md`, Grades", points)
        self.assertIn("each with its one-line reason in the full question that follows the block", points)
        message = section(KIT / "procedures" / "asking-the-human.md", "Message to the human")
        self.assertIn("In both blocks, grade `Impact:` and `Effort:` by the level whose Test applies, with the "
                      "tie-break (`customizing.md`, Grades), and give each grade its one-line reason", message)

    def test_the_tier_stays_under_the_tier_rules_and_pm_links_them(self):
        tier = section(KIT / "team" / "pm.md", "Tier line")
        self.assertIn("(`process.md`, Tiers; the escalation list in `scripts/check-tier.sh`)", tier)


class TierLineTest(unittest.TestCase):
    """C5."""

    def test_pm_states_the_rule_where_it_writes_the_line_and_names_the_script(self):
        tier = section(KIT / "team" / "pm.md", "Tier line")
        for needle in ("`scripts/issue-close.sh`",
                       "the line is exactly `Proposed tier: light`, `Proposed tier: standard` or "
                       "`Proposed tier: heavy`, alone on its line, with nothing after the word: no period, "
                       "no reason, no \"unchanged\"",
                       "the one-line reason and the expected paths go on the next lines",
                       "`make issue-close` reads the first owner `PM:` comment that names the current body hash "
                       "and has a `Proposed tier:` line, and refuses the close when that line's value is "
                       "anything else",
                       "a later `PM:` comment for the same hash can't repair it; only a new hash record after a "
                       "body change, or a tier label, can"):
            self.assertIn(needle, tier)

    def test_pm_shows_one_correct_example_and_the_light_launch_links_the_step(self):
        pm = read(KIT / "team" / "pm.md")
        exact = [line for line in tier_lines(pm) if TIER_LINE.match(line)]
        self.assertEqual(exact, ["Proposed tier: heavy"])
        self.assertIn("the tier line (Tier line), and do not rewrite the body", flat(pm))

    def test_process_and_template_link_the_step_and_do_not_restate_it(self):
        proposals = section(KIT / "process.md", "Proposals")
        self.assertIn("(`team/pm.md`, Tier line)", proposals)
        self.assertNotIn("one-line reason", proposals)
        light = section(KIT / "process.md", "Light issues get a short PM launch")
        self.assertIn("the tier line (`team/pm.md`, Tier line)", light)
        template = read(KIT / "templates" / "task-template.md")
        constraints = flat(template[template.index("## Constraints"):])
        self.assertIn("(`team/pm.md`, Tier line)", constraints)
        self.assertNotIn("with a one-line reason", constraints)

    def test_every_tier_line_in_the_three_files_is_a_placeholder_or_exact(self):
        for path in (KIT / "team" / "pm.md", KIT / "process.md", KIT / "templates" / "task-template.md"):
            for line in tier_lines(read(path)):
                with self.subTest(path=path.name, line=line):
                    self.assertTrue(tier_line_ok(line))

    def test_the_line_check_refuses_a_reason_on_the_line(self):
        for line in ("Proposed tier: heavy, unchanged", "Proposed tier: heavy. It adds refusals.",
                     "Proposed tier: light, standard or heavy, with a reason"):
            self.assertFalse(tier_line_ok(line), line)

    def test_pm_names_the_column_1_rule_in_the_first_sub_item(self):  # #289 C8, F-287-25
        lines = read(KIT / "team" / "pm.md").splitlines()
        first = lines[lines.index(next(l for l in lines if l.startswith("- **Tier line.**"))) + 1]
        self.assertTrue(first.startswith("  - the line starts at column 1, with no list marker, bold or indent "
                                         "(`- Proposed tier: heavy` or `**Proposed tier:** heavy` is not read at all), "
                                         "and the line is exactly `Proposed tier: light`"), first)

    def test_pm_has_the_cap_reset_grooming_line(self):  # #289 C4
        self.assertIn("When the issue changes a kit doc, write its `Cap reset:` line in Constraints, graded by "
                      "`procedures/writing-kit-docs.md`, Writing limits; the human confirms it with the groomed body",
                      read(KIT / "team" / "pm.md"))
        limits = section(STANDARD, "Writing limits")
        for needle in ("`Cap reset:` line in its Constraints", "`none`:", "`files: <file>, ...`:", "`all`:",
                       "changes by 20% or more", "rounded up to the next 100 words",
                       "a row lowered, or raised without a reason, in a file the line doesn't name is a finding"):
            self.assertIn(needle, limits)

    def test_the_close_script_refuses_what_the_docs_refuse(self):
        self.assertTrue(close_accepts("Proposed tier: heavy"))
        self.assertTrue(close_accepts("Proposed tier: standard"))
        for line in ("Proposed tier: heavy, unchanged", "Proposed tier: heavy. It adds refusals.",
                     "- Proposed tier: heavy", "**Proposed tier:** heavy", "  Proposed tier: heavy"):  # C8
            with self.subTest(line=line):
                self.assertFalse(close_accepts(line))


class StandardTest(unittest.TestCase):
    """C8, C16 and C17's word caps."""

    @classmethod
    def setUpClass(cls):
        cls.text = read(STANDARD)
        cls.flat = flat(cls.text)

    def test_part_headings_in_order(self):
        headings = [line[3:] for line in self.text.splitlines() if line.startswith("## ")]
        self.assertEqual(headings[:len(PART_HEADINGS)], PART_HEADINGS)

    def test_the_five_questions(self):
        for question in FIVE_QUESTIONS:
            self.assertIn(question, self.flat)
        self.assertIn("The Engineer answers five questions in the comment of every doc-changing issue, "
                      "and QA checks them", self.flat)

    def test_word_cap(self):  # #289: the cap is the table's row, raised with its reason, not a second number here
        caps = {m.group(1): int(m.group(2)) for m in map(dw.CAP_ROW.match, self.text.splitlines()) if m}
        self.assertLessEqual(len(self.text.split()), caps["procedures/writing-kit-docs.md"])

    def test_priorities_in_the_human_order(self):  # #289 C5
        priorities = section(STANDARD, "Priorities")
        order = ["1. **Reachable first:**", "2. **No repeats** within a role's path",
                 "3. **What a role loads beats file size:**", "4. **Make links cheap, don't remove them:**",
                 "5. **Word caps last:**"]
        places = [priorities.find(item) for item in order]
        self.assertNotIn(-1, places, priorities)
        self.assertEqual(places, sorted(places))
        for needle in ("A missed rule costs more than any word count", "a file's word cap is only a proxy for it",
                       "Don't drop the link or restate the rule", "not a hard limit",
                       "never `AGENTS.md`, the process or the human"):
            self.assertIn(needle, priorities)
        limits = section(STANDARD, "Writing limits")
        self.assertIn("Caps come last (Priorities)", limits)
        self.assertNotRegex(limits, r"(?<!not )a hard limit")

    def test_it_names_the_checks_and_the_grading(self):
        checks = section(STANDARD, "Checks and grading")
        for needle in ("`scripts/check-claims.py`, check 4", "`scripts/check-claims.py`, check 5",
                       "`tests/test_kit_docs.py` fails a file over its cap",
                       "`tests/test_kit_docs.py` checks the register's rows",
                       "normalised as `scripts/dup-report.py` normalises it", "`make dup-report` stays a report",
                       "Judged at review, not checked: Placement, Naming",
                       "#289 assesses Placement and Naming for the kit already written",
                       "graded like any other by `customizing.md`, Grades"):
            self.assertIn(needle, checks)

    def test_registered_standard_follows_the_template(self):
        path = REPO / "_docs" / "standards" / "kit-docs.md"
        text = read(path)
        self.assertTrue(text.startswith("# Standard: "))
        self.assertEqual(test_standards.labels(text), test_standards.LABELS)
        self.assertTrue(test_standards.within_cap(text), len(text.split()))
        for needle in ("a change to a kit doc follows `agent-kit/procedures/writing-kit-docs.md`",
                       "every issue that changes a file under `agent-kit/` ending in `.md`",
                       "`make test`", "#287"):
            self.assertIn(needle, flat(text))

    def test_index_names_the_standard_and_the_decision_record(self):
        index = read(REPO / "_docs" / "index.md")
        self.assertIn("`kit-docs.md`", index)
        self.assertIn("_docs/decisions/287-kit-docs-standard.md", index)
        self.assertTrue((REPO / "_docs" / "decisions" / "287-kit-docs-standard.md").is_file())


class ReadsListTest(unittest.TestCase):
    """C12: each role file opens with a Reads list under the AGENTS.md line."""

    ROLE_NEEDS = {
        "pm.md": ["`customizing.md`, Grades", "`process.md`, Tiers"],
        "software-engineer.md": ["`customizing.md`, Grades", "`process.md`, Heavy gates",
                                 "`procedures/writing-kit-docs.md`, The checklist"],
        "qa-engineer.md": ["`customizing.md`, Grades", "`process.md`, Heavy gates",
                           "`procedures/writing-kit-docs.md`, The checklist"],
    }

    def test_each_role_file_opens_with_a_capped_reads_list(self):
        for name, needs in self.ROLE_NEEDS.items():
            lines = read(KIT / "team" / name).splitlines()
            with self.subTest(role=name):
                agents = next(i for i, line in enumerate(lines) if "read `AGENTS.md`" in line)
                self.assertTrue(lines[agents + 2].startswith("**Reads**"), lines[agents + 2])
                entries = dw.claims.reads_list(lines)
                self.assertGreaterEqual(len(entries), len(needs))
                listed = "\n".join([lines[agents + 2]] + [line for _, line in entries])
                self.assertLessEqual(len(listed.split()), 80)
                for need in needs:
                    self.assertIn(need, listed)
                for _, line in entries:
                    self.assertTrue(list(dw.claims.references(line)), line)


class ChecklistDutyTest(unittest.TestCase):
    """C15."""

    def test_engineer_answers_the_five_questions_with_both_outputs(self):
        self.assertIn("On an issue that changes a kit doc, your `Engineer:` comment answers the five questions of "
                      "`procedures/writing-kit-docs.md`, The checklist, with the `make doc-words BASE=<branch point>` "
                      "output and the `make doc-words ROLE=<role>` output, before and after, for each role whose path "
                      "changed", flat(read(KIT / "team" / "software-engineer.md")))

    def test_qa_checks_each_answer_and_grades_a_bad_one(self):
        self.assertIn("On an issue that changes a kit doc, check each answer of the Engineer's checklist "
                      "(`procedures/writing-kit-docs.md`, The checklist) against the diff. A missing or wrong answer "
                      "is a finding, graded by `customizing.md`, Grades", flat(read(KIT / "team" / "qa-engineer.md")))


class FixtureKit(unittest.TestCase):
    """A small kit under .scratch/ with the three role files, a standard and a register."""

    REGISTER_HEAD = "# Register\n\n| Source | Repeated at | Readers | Reason |\n|---|---|---|---|\n"
    # Every role file needs a Reads label (#289 C9); this short list loads only the fixture's Grades.
    READS = "**Reads** (sections):\n- `customizing.md`, Grades\n\n"

    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.root = Path(tempfile.mkdtemp(prefix="kit-docs-", dir=SCRATCH))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.kit = self.root / "agent-kit"
        self.write("process.md", "# Process\n\n## Tiers\n\nTiers text with five words.\n\n## Other\n\nOther.\n")
        self.write("customizing.md", "# Customizing\n\n## Grades\n\nThe grade words here.\n")
        self.write("team/pm.md", "PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n\nPM body.\n")
        self.write("team/software-engineer.md", f"Engineer.\n\n{self.READS}")
        self.write("team/qa-engineer.md", f"QA.\n\n{self.READS}")
        self.write("procedures/writing-kit-docs.md", "# Standard\n\n| File | Cap |\n|---|---|\n| `team/pm.md` | 100 |\n")
        self.write("procedures/duplication-register.md", self.REGISTER_HEAD)

    def write(self, rel, text):
        path = self.kit / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


class CapTest(FixtureKit):
    """C14: the cap table."""

    def test_the_kit_is_within_its_caps(self):
        self.assertEqual(dw.check_caps(KIT), [])

    def test_the_cap_table_lists_every_changed_doc(self):
        caps = {m.group(1) for m in map(dw.CAP_ROW.match, read(STANDARD).splitlines()) if m}
        for name in ("process.md", "team/pm.md", "team/software-engineer.md", "team/qa-engineer.md",
                     "procedures/formats.md", "procedures/asking-the-human.md",
                     "procedures/orchestrator-comments.md", "templates/task-template.md", "blueprints.md",
                     "README.md", "CHANGELOG.md", "procedures/writing-kit-docs.md",
                     "procedures/duplication-register.md"):
            self.assertIn(name, caps)

    def test_every_kit_doc_has_a_cap_row(self):  # #289 C4
        self.assertEqual(dw.check_cap_rows(KIT), [])

    def test_a_kit_doc_with_no_row_is_refused(self):  # #289 C4, refused case
        problems = dw.check_cap_rows(self.kit)
        self.assertIn("procedures/duplication-register.md: no row in the cap table", "\n".join(problems))
        self.assertNotIn("team/pm.md:", "\n".join(problems))
        self.write("procedures/new.md", "A new doc.\n")
        self.write("scripts/__pycache__/x.md", "Not a doc.\n")
        names = [p.split(":")[0] for p in dw.check_cap_rows(self.kit)]
        self.assertIn("procedures/new.md", names)
        self.assertNotIn("scripts/__pycache__/x.md", names)
        self.write("procedures/writing-kit-docs.md", "# Standard\n\n| File | Cap |\n|---|---|\n"
                   + "".join(f"| `{name}` | 100 |\n" for name in names + ["team/pm.md"]))
        self.assertEqual(dw.check_cap_rows(self.kit), [])

    def test_a_file_one_word_over_its_cap_fails(self):
        self.write("team/pm.md", "word " * 100)
        self.assertEqual(dw.check_caps(self.kit), [])
        self.write("team/pm.md", "word " * 101)
        problems = dw.check_caps(self.kit)
        self.assertEqual(len(problems), 1)
        self.assertIn("team/pm.md: 101 words, over its cap of 100", problems[0])

    def test_a_row_with_extra_or_trailing_spaces_still_applies(self):  # F-287-3
        self.write("team/pm.md", "word " * 101)
        for row in ("|  `team/pm.md`  |  100 |", "| `team/pm.md` | 100 | ", "| `team/pm.md` | 100 |\t"):
            with self.subTest(row=row):
                self.write("procedures/writing-kit-docs.md", f"# Standard\n\n| File | Cap |\n|---|---|\n{row}\n")
                problems = dw.check_caps(self.kit)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("team/pm.md: 101 words, over its cap of 100", problems[0])

    def test_any_line_in_the_table_that_is_not_a_row_is_refused(self):  # F-287-10
        for row in (" | `process.md` | 7200 |", "  | `process.md` | 7200 |", "   | `process.md` | 7200 |",
                    "`process.md` | 7200", "| `process.md` | 7200", "`process.md` | 7200 |",
                    "A line of prose inside the table", "| `process.md` | 7,200 |"):
            with self.subTest(row=row):
                self.write("procedures/writing-kit-docs.md",
                           f"# Standard\n\n| File | Cap |\n|---|---|\n| `team/pm.md` | 100 |\n{row}\n")
                problems = dw.check_caps(self.kit)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("procedures/writing-kit-docs.md:6: malformed cap table row", problems[0])

    def test_an_indented_or_barless_header_still_opens_the_table(self):  # F-287-10
        for head, rule in ((" | File | Cap |", " |---|---|"), ("File | Cap", "---|---"), ("|File|Cap|", "|:---|---:|")):
            with self.subTest(head=head):
                self.write("procedures/writing-kit-docs.md",
                           f"# Standard\n\n{head}\n{rule}\n| `team/pm.md` | 100 |\n  | `process.md` | 1 |\n")
                problems = dw.check_caps(self.kit)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("procedures/writing-kit-docs.md:6: malformed cap table row", problems[0])

    def test_a_blank_line_ends_the_table(self):  # F-287-10
        self.write("procedures/writing-kit-docs.md",
                   "# Standard\n\n| File | Cap |\n|---|---|\n| `team/pm.md` | 100 |\n\nProse after the table.\n"
                   "  | an indented line outside it |\n")
        self.assertEqual(dw.check_caps(self.kit), [])

    def test_a_malformed_row_is_refused_by_name(self):  # F-287-3
        for row in ("| team/pm.md | 100 |", "| `team/pm.md` | a hundred |", "| `team/pm.md` |"):
            with self.subTest(row=row):
                self.write("procedures/writing-kit-docs.md",
                           f"# Standard\n\n| File | Cap |\n|---|---|\n| `team/pm.md` | 100 |\n{row}\n")
                problems = dw.check_caps(self.kit)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("procedures/writing-kit-docs.md:6: malformed cap table row", problems[0])

    def test_a_missing_file_or_an_empty_table_fails(self):
        self.write("procedures/writing-kit-docs.md", "| File | Cap |\n|---|---|\n| `team/nope.md` | 100 |\n")
        self.assertIn("does not exist", dw.check_caps(self.kit)[0])
        self.write("procedures/writing-kit-docs.md", "# Standard\n\n| File | Cap |\n|---|---|\n")
        self.assertEqual(dw.check_caps(self.kit),
                         ["procedures/writing-kit-docs.md: no cap table rows (| `<file>.md` | <cap> |)"])

    def test_a_standard_with_no_header_is_refused(self):  # F-287-14
        self.write("procedures/writing-kit-docs.md", "# Standard\n")
        self.assertIn("procedures/writing-kit-docs.md: no cap table header", dw.check_caps(self.kit)[0])

    def test_a_reworded_header_hides_no_row(self):  # F-287-14, QA's cap-p2 and h1 to h3
        self.write("process.md", "word " * 2)
        self.write("team/pm.md", "word " * 101)
        for head in ("| file | cap |", "| File | Cap (words) |", "| File | Word cap |", "| **File** | **Cap** |",
                     "| Doc | Cap |", "| File | Limit |"):
            for row in (" | `team/pm.md` | 100 |", "| `team/pm.md` | 100 |"):
                with self.subTest(head=head, row=row):
                    self.write("procedures/writing-kit-docs.md", f"# Standard\n\n{head}\n|---|---|\n{row}\n")
                    problems = dw.check_caps(self.kit)
                    joined = "\n".join(problems)
                    self.assertIn("procedures/writing-kit-docs.md:5: a table row naming a .md file outside the cap table",
                                  joined)
                    self.assertIn("no cap table header", joined)
                    self.assertNotIn("over its cap", joined)
                    if dw.CAP_WORD.search(head):
                        self.assertIn("procedures/writing-kit-docs.md:3: a table header naming a cap", joined)

    def test_the_exact_header_refuses_the_same_row_by_its_line(self):  # F-287-14, QA's h4 (the control)
        self.write("team/pm.md", "word " * 101)
        self.write("procedures/writing-kit-docs.md", "# Standard\n\n| File | Cap |\n|---|---|\n | `team/pm.md` | 100 |\n")
        problems = dw.check_caps(self.kit)
        self.assertEqual(len(problems), 2, problems)
        self.assertIn("procedures/writing-kit-docs.md:5: malformed cap table row", problems[0])
        self.assertIn("no cap table rows", problems[1])

    def test_a_second_header_is_refused_by_its_line(self):  # F-287-14
        for second in ("| File | Cap |", "  File | Cap"):
            with self.subTest(second=second):
                self.write("procedures/writing-kit-docs.md",
                           f"# Standard\n\n| File | Cap |\n|---|---|\n| `team/pm.md` | 100 |\n\n{second}\n|---|---|\n"
                           "| `process.md` | 1 |\n")
                problems = dw.check_caps(self.kit)
                self.assertIn("procedures/writing-kit-docs.md:7: a second cap table header; the standard has one "
                              "cap table, under the `| File | Cap |` header at line 3", problems[0])

    def test_a_table_like_row_outside_the_table_is_refused(self):  # F-287-14, QA's cap-q and neighbours
        self.write("process.md", "word " * 2)
        for before, after in (("", "\n   \n | `process.md` | 1 |"), ("", "\n\n| `process.md` | 1 |"),
                              ("", "\n\nProse.\n`process.md` | 1"), ("| `process.md` | 1 |\n\n", ""),
                              ("", "\n\n| File | Word cap |\n|---|---|\n| `process.md` | 1 |")):
            with self.subTest(before=before, after=after):
                self.write("procedures/writing-kit-docs.md",
                           f"# Standard\n\n{before}| File | Cap |\n|---|---|\n| `team/pm.md` | 100 |{after}\n")
                problems = dw.check_caps(self.kit)
                self.assertTrue(problems, "a cap row outside the table passed without a message")
                self.assertTrue(all("outside the cap table" in p or "a table header naming a cap" in p
                                    for p in problems), problems)
                self.assertNotIn("over its cap", "\n".join(problems))

    def test_prose_with_a_bar_only_inside_inline_code_passes(self):  # F-287-15, QA's p1 to p3 and neighbours
        self.write("process.md", "word " * 2)
        for prose in ("`make doc-words ROLE=<pm|engineer|qa>` prints it, starting from `team/pm.md`.",
                      "`make doc-words ROLE=<pm|engineer|qa>` prints it, with the cap table below.",
                      "`make doc-words ROLE=<pm|engineer|qa>` prints it, later.",
                      "Read `process.md` and the cap table.", "The `a|b` form and `team/pm.md`, under its cap.",
                      "``a|b`` and ``c ` | d`` name `process.md`, and cap.", "An escaped a \\| b names `process.md`.",
                      "A row ``| `process.md` | 1 |`` quoted whole in code.", "- `| File | Cap |` names a cap in code."):
            with self.subTest(prose=prose):
                self.write("procedures/writing-kit-docs.md",
                           f"# Standard\n\n{prose}\n\n| File | Cap |\n|---|---|\n| `team/pm.md` | 100 |\n\n{prose}\n")
                self.assertEqual(dw.check_caps(self.kit), [])

    def test_a_bar_outside_inline_code_still_makes_a_table_line(self):  # F-287-15, F-287-14 kept
        self.write("process.md", "word " * 2)
        for line in ("`process.md` | 1", "`a|b` | `process.md` | 1", "`process.md | 1", "``x`` | `process.md` |",
                     "| `process.md` | 1 |", "| File | Word cap |", "`ROLE=<pm|qa>` | cap", "A cap | b in prose."):
            with self.subTest(line=line):
                self.write("procedures/writing-kit-docs.md",
                           f"# Standard\n\n| File | Cap |\n|---|---|\n| `team/pm.md` | 100 |\n\nProse.\n{line}\n")
                problems = dw.check_caps(self.kit)
                self.assertEqual(len(problems), 1, problems)
                self.assertRegex(problems[0], r"^procedures/writing-kit-docs\.md:8: a table (row naming a \.md file "
                                              r"outside the cap table|header naming a cap)")

    def test_table_cells_split_only_at_bars_outside_code(self):  # F-287-15
        self.assertEqual(dw.table_cells("no bar"), ["no bar"])
        self.assertEqual(dw.table_cells("`a|b` text"), ["`a|b` text"])
        self.assertEqual(dw.table_cells("a \\| b"), ["a \\| b"])
        self.assertEqual(dw.table_cells("| `a|b` | c |"), ["", " `a|b` ", " c ", ""])
        self.assertEqual(dw.table_cells("``x ` y|z`` | w"), ["``x ` y|z`` ", " w"])
        self.assertEqual(dw.table_cells("`open | x"), ["`open ", " x"])

    CAP_TABLE = "# Standard\n\n| File | Cap |\n|---|---|\n| `team/pm.md` | 100 |\n\n"
    ROW_OUTSIDE = "a table row naming a .md file outside the cap table"

    def test_an_escaped_backtick_opens_no_code_span(self):  # F-287-16, C6
        self.write("procedures/writing-kit-docs.md", self.CAP_TABLE + "Prose.\n\\`x | `process.md` 7200\n")
        problems = dw.check_caps(self.kit)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(f"procedures/writing-kit-docs.md:8: {self.ROW_OUTSIDE}", problems[0])

    def test_a_bar_after_an_escaped_backslash_is_real(self):  # F-287-16, C6
        self.write("procedures/writing-kit-docs.md", self.CAP_TABLE + "Prose.\n`process.md` \\\\| 7200\n")
        problems = dw.check_caps(self.kit)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(f"procedures/writing-kit-docs.md:8: {self.ROW_OUTSIDE}", problems[0])

    def test_a_bar_in_code_splits_a_row_of_a_gfm_table(self):  # F-287-16, C6
        for head, rule in (("| Doc | Limit |", "|---|---|"), ("Doc | Limit", ":--|--:")):
            with self.subTest(head=head):
                self.write("procedures/writing-kit-docs.md",
                           self.CAP_TABLE + f"{head}\n{rule}\n`process.md` `|` 7200\n")
                problems = dw.check_caps(self.kit)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(f"procedures/writing-kit-docs.md:9: {self.ROW_OUTSIDE}", problems[0])

    def test_a_bar_only_in_code_and_not_under_a_table_still_passes(self):  # F-287-16, C6
        for text in ("Prose.\n`process.md` `|` 7200\n", "`process.md` `|` 7200\n",
                     "| Doc | Limit |\n|---|---|\n| a | b |\n\n`process.md` `|` 7200\n",
                     "| Doc | Limit |\nNot a rule line.\n`process.md` `|` 7200\n",
                     "| Doc | Limit |\n|---|---|---|\n`process.md` `|` 7200\n",
                     "| Doc | Limit |\n|---|---|\n| a | b |\n- `process.md` `|` 7200, a list item after it\n",
                     "An escaped \\`x\\` and `a|b` name `process.md`.\n", "A literal `\\` then `a|b` in `process.md`.\n"):
            with self.subTest(text=text):
                self.write("procedures/writing-kit-docs.md", self.CAP_TABLE + text)
                self.assertEqual(dw.check_caps(self.kit), [])

    def test_table_cells_follow_commonmark_escapes_and_gfm_rows(self):  # F-287-16
        self.assertEqual(dw.table_cells("\\`x | `p.md` 1"), ["\\`x ", " `p.md` 1"])
        self.assertEqual(dw.table_cells("`p.md` \\\\| 1"), ["`p.md` \\\\", " 1"])
        self.assertEqual(dw.table_cells("`p.md` \\\\\\| 1"), ["`p.md` \\\\\\| 1"])
        self.assertEqual(dw.table_cells("`a\\` | b"), ["`a\\` ", " b"])  # a backslash inside code is literal
        self.assertEqual(dw.table_cells("\\``a|b`"), ["\\``a|b`"])  # an escaped backtick, then a span
        self.assertEqual(dw.table_cells("`p.md` `|` 1"), ["`p.md` `|` 1"])
        self.assertEqual(dw.table_cells("`p.md` `|` 1", table=True), ["`p.md` `", "` 1"])
        self.assertEqual(dw.table_cells("a \\| b", table=True), ["a \\| b"])
        self.assertEqual(dw.gfm_table_lines(["x", "| a | b |", "|---|---|", "`c` `|` d", "", "e | f"]), {1, 2, 3})
        self.assertEqual(dw.gfm_table_lines(["| a | b |", "|---|", "c"]), set())

    def test_a_table_line_naming_no_file_or_cap_outside_the_table_passes(self):  # F-287-14
        self.write("procedures/writing-kit-docs.md",
                   "# Standard\n\n| File | Cap |\n|---|---|\n| `team/pm.md` | 100 |\n\n| Part | Check |\n|---|---|\n"
                   "| Links | check 4 |\n")
        self.assertEqual(dw.check_caps(self.kit), [])


class RegisterTest(FixtureKit):
    """C18: the duplication register."""

    ROW = "| `process.md`, Tiers | `team/pm.md`, Tier line | pm | reminder: the PM writes it here |\n"

    def setUp(self):
        super().setUp()
        self.write("team/pm.md", "PM.\n\n- **Tier line.** The line.\n")

    def test_the_kit_register_passes(self):
        self.assertEqual(dw.check_register(KIT), [])

    def test_a_good_row_passes(self):
        self.write("procedures/duplication-register.md", self.REGISTER_HEAD + self.ROW)
        self.assertEqual(dw.check_register(self.kit), [])

    def assert_refused(self, row, needle):
        self.write("procedures/duplication-register.md", self.REGISTER_HEAD + row)
        problems = dw.check_register(self.kit)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(needle, problems[0])

    def test_a_missing_column_is_refused(self):
        self.assert_refused("| `process.md`, Tiers | `team/pm.md`, Tier line | pm |\n", "four filled columns")
        self.assert_refused("| `process.md`, Tiers | `team/pm.md`, Tier line |  | reminder: x |\n",
                            "four filled columns")

    def test_a_reference_that_does_not_resolve_is_refused(self):
        self.assert_refused(self.ROW.replace("Tiers", "Nope"), "Source")
        self.assert_refused(self.ROW.replace("`team/pm.md`", "`team/missing.md`"), "Repeated at")

    def test_an_unknown_reader_is_refused(self):
        self.assert_refused(self.ROW.replace("| pm |", "| pm, reviewer |"), "unknown reader(s) reviewer")

    def test_another_reason_is_refused(self):
        self.assert_refused(self.ROW.replace("reminder: ", "because: "), "Reason must start")
        self.assert_refused(self.ROW.replace("reminder: the PM writes it here", "reminder"), "Reason must start")

    def test_the_wrong_columns_are_refused(self):
        self.write("procedures/duplication-register.md", "| Source | Where | Readers | Reason |\n|---|---|---|---|\n")
        self.assertIn("must have the columns", dw.check_register(self.kit)[0])

    def test_a_row_whose_sections_are_the_same_or_overlap_is_refused(self):  # F-287-13, QA's g5 to g7
        self.write("process.md", "# Process\n\n## Tiers\n\nTiers text.\n\n- **Tier rule.** The rule.\n\n"
                                 "**Tier note.** A note.\n\n## Other\n\nOther.\n")
        for source, repeated in (("`process.md`, Tiers", "`process.md`, Tiers"),          # g5: one section twice
                                 ("`process.md`, Tiers", "`../process.md`, Tiers"),       # the same, spelled twice
                                 ("`process.md`, Tiers", "`process.md`, Tier rule"),      # g6: a label inside it
                                 ("`process.md`, Tier rule", "`process.md`, Tiers"),      # the same, the other way
                                 ("`process.md`, Tiers", "`process.md`, Tier note")):     # g7: a paragraph label
            with self.subTest(source=source, repeated=repeated):
                self.assert_refused(f"| {source} | {repeated} | pm | reminder: x |\n",
                                    "duplication-register.md:5: Source and Repeated at are the same section, "
                                    "or one lies inside the other")

    def test_two_separate_sections_of_one_file_pass(self):  # F-287-13
        self.write("procedures/duplication-register.md",
                   self.REGISTER_HEAD + "| `process.md`, Tiers | `process.md`, Other | pm | reminder: x |\n")
        self.assertEqual(dw.check_register(self.kit), [])

    SITUATION = "## Situation 1: new project, local sandbox\n\nSteps.\n"

    def test_an_opening_and_a_section_with_a_comma_or_colon_pass(self):  # #298 C4
        self.write("process.md", "# Process\n\n## Tiers\n\nTiers text.\n\n" + self.SITUATION)
        self.write("procedures/duplication-register.md", self.REGISTER_HEAD
                   + "| `team/software-engineer.md`, (opening) | `team/qa-engineer.md`, (opening) | engineer, qa "
                     "| across paths: x |\n"
                   + "| `process.md`, Situation 1: new project, local sandbox | `process.md`, Tiers | human "
                     "| across paths: x |\n")
        self.assertEqual(dw.check_register(self.kit), [])
        rows, _ = dw.register_rows(self.kit)
        self.assertEqual([u.text() for u in rows[0]["units"]], ["Engineer.\n", "QA.\n"])
        self.assertTrue(rows[1]["units"][0].text().startswith("## Situation 1: new project, local sandbox"))

    def test_the_new_forms_refuse_a_missing_file_opening_or_section(self):  # #298 C4
        self.write("process.md", "# Process\n\n## Tiers\n\nTiers text.\n\n" + self.SITUATION)
        self.write("procedures/headed.md", "# Headed\n\nText under the title.\n")
        for cell, needle in (("`team/missing.md`, (opening)", "no such kit file"),
                             ("`procedures/headed.md`, (opening)", "no text above the first section"),
                             ("`process.md`, Situation 9: none, here", "no heading"),
                             ("`process.md`,", "must be `<file>.md`, <Section>")):
            with self.subTest(cell=cell):
                self.assert_refused(f"| {cell} | `process.md`, Tiers | human | across paths: x |\n",
                                    f"duplication-register.md:5: Source")
                self.assertIn(needle, dw.check_register(self.kit)[0])

    def test_the_register_holds_the_opening_sentence_rows(self):  # #298 C4, D-289-1 q3
        text = read(REGISTER)
        for pair in ("| `team/software-engineer.md`, (opening) | `team/qa-engineer.md`, (opening) | engineer, qa |",
                     "| `team/pm.md`, (opening) | `team/software-engineer.md`, (opening) | pm, engineer |",
                     "| `team/pm.md`, (opening) | `team/qa-engineer.md`, (opening) | pm, qa |"):
            with self.subTest(pair=pair):
                self.assertIn(pair, text)
        for role in ("pm", "software-engineer", "qa-engineer"):
            self.assertIn("Its Non-negotiables apply to you, including when you run as a subagent.",
                          read(KIT / "team" / f"{role}.md").split("**Reads**")[0])


class RepeatTest(FixtureKit):
    """C19: no repeats within one role's load set."""

    SENTENCE = "The tier line is exactly one word after the colon and nothing else at all."

    def setUp(self):
        super().setUp()
        self.write("process.md", f"# Process\n\n## Tiers\n\n{self.SENTENCE} More.\n\n## Other\n\nOther.\n")

    def test_the_kit_has_no_unregistered_repeat(self):
        self.assertEqual(dw.check_repeats(KIT), [])

    def test_a_sentence_twice_in_one_roles_path_is_refused(self):
        self.write("team/pm.md", "PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n\n"
                                 f"- **Tier line.** {self.SENTENCE} Done.\n")
        problems = dw.check_repeats(self.kit)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("pm: repeated in team/pm.md and `process.md`, Tiers", problems[0])

    def test_it_passes_once_registered_as_a_reminder_for_that_role(self):
        self.test_a_sentence_twice_in_one_roles_path_is_refused()
        row = "| `process.md`, Tiers | `team/pm.md`, Tier line | pm | reminder: the PM writes it here |\n"
        self.write("procedures/duplication-register.md", self.REGISTER_HEAD + row)
        self.assertEqual(dw.check_repeats(self.kit), [])
        self.write("procedures/duplication-register.md", self.REGISTER_HEAD + row.replace("| pm |", "| qa |"))
        self.assertEqual(len(dw.check_repeats(self.kit)), 1)
        self.write("procedures/duplication-register.md",
                   self.REGISTER_HEAD + row.replace("reminder: ", "across paths: "))
        self.assertEqual(len(dw.check_repeats(self.kit)), 1)

    ROW = "| `process.md`, Tiers | `team/pm.md`, Tier line | pm | reminder: the PM writes it here |\n"

    def registered(self, pm_body: str, tiers: str = None):
        """The registered pair (process.md Tiers and pm.md Tier line), with pm_body after the Tier line."""
        tiers = tiers if tiers is not None else f"{self.SENTENCE} More."
        self.write("process.md", f"# Process\n\n## Tiers\n\n{tiers}\n\n## Other\n\nOther. {self.SENTENCE}\n")
        self.write("team/pm.md", "PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n\n"
                                 f"- **Tier line.** {self.SENTENCE} Done.\n{pm_body}")
        self.write("procedures/duplication-register.md", self.REGISTER_HEAD + self.ROW)
        return dw.check_repeats(self.kit)

    def test_the_registered_pair_alone_passes(self):  # F-287-9, QA's g0
        self.assertEqual(self.registered(""), [])

    def test_a_third_copy_in_the_role_file_is_refused(self):  # F-287-9, QA's g1
        problems = self.registered(f"\nLater. {self.SENTENCE}\n")
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("pm: repeated in", problems[0])

    def test_a_third_copy_in_another_loaded_section_is_refused(self):  # F-287-9, QA's g2
        problems = self.registered("")
        self.assertEqual(problems, [])
        self.write("team/pm.md", "PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n- `process.md`, Other\n\n"
                                 f"- **Tier line.** {self.SENTENCE} Done.\n")
        problems = dw.check_repeats(self.kit)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("`process.md`, Other", problems[0])

    def test_a_second_copy_inside_a_registered_section_is_refused(self):  # F-287-9
        for pm_body, tiers in ((f"  {self.SENTENCE}\n", None), ("", f"{self.SENTENCE}\n\n- {self.SENTENCE}")):
            with self.subTest(pm_body=pm_body, tiers=tiers):
                problems = self.registered(pm_body, tiers)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("pm: repeated in", problems[0])

    def test_two_copies_in_one_registered_section_are_not_the_pair(self):  # F-287-9
        self.write("process.md", f"# Process\n\n## Tiers\n\n{self.SENTENCE}\n\n- {self.SENTENCE}\n\n## Other\n\nOther.\n")
        self.write("team/pm.md", "PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n\n- **Tier line.** The line.\n")
        self.write("procedures/duplication-register.md", self.REGISTER_HEAD + self.ROW)
        problems = dw.check_repeats(self.kit)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("pm: repeated in `process.md`, Tiers, 2 times", problems[0])

    def test_an_overlapping_row_never_excuses_two_copies_in_one_section(self):  # F-287-13, QA's g5 to g7
        self.write("process.md", f"# Process\n\n## Tiers\n\nIntro.\n\n- **Tier rule.** {self.SENTENCE} {self.SENTENCE}\n\n"
                                 "## Other\n\nOther.\n")
        for repeated in ("Tiers", "Tier rule"):
            with self.subTest(repeated=repeated):
                row = f"| `process.md`, Tiers | `process.md`, {repeated} | pm | reminder: x |\n"
                self.write("procedures/duplication-register.md", self.REGISTER_HEAD + row)
                problems = dw.check_repeats(self.kit)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("Source and Repeated at are the same section", problems[0])

    def test_the_pair_check_alone_needs_one_copy_in_each_section_and_outside_the_other(self):  # F-287-13
        self.write("process.md", f"# Process\n\n## Tiers\n\nIntro.\n\n- **Tier rule.** {self.SENTENCE} {self.SENTENCE}\n\n"
                                 f"## Other\n\n{self.SENTENCE}\n")
        text = (self.kit / "process.md").read_text(encoding="utf-8")
        tiers = dw.section_unit("process.md", "Tiers", self.kit / "team" / "pm.md", self.kit, "test")
        rule = dw.section_unit("process.md", "Tier rule", self.kit / "team" / "pm.md", self.kit, "test")
        other = dw.section_unit("process.md", "Other", self.kit / "team" / "pm.md", self.kit, "test")
        rule_line = text.splitlines().index(f"- **Tier rule.** {self.SENTENCE} {self.SENTENCE}")
        other_line = text.splitlines().index(self.SENTENCE)
        two_in_rule = [(tiers, rule_line), (tiers, rule_line)]
        for units in ((tiers, tiers), (tiers, rule), (rule, tiers), (rule, rule)):
            with self.subTest(units=[u.label for u in units]):
                row = {"reason": "reminder", "readers": ["pm"], "units": list(units)}
                self.assertFalse(dw.registered_pair(row, "pm", two_in_rule))
        row = {"reason": "reminder", "readers": ["pm"], "units": [tiers, other]}
        self.assertTrue(dw.registered_pair(row, "pm", [(tiers, rule_line), (other, other_line)]))
        self.assertTrue(dw.registered_pair(row, "pm", [(other, other_line), (tiers, rule_line)]))
        self.assertFalse(dw.registered_pair(row, "pm", two_in_rule))

    def test_the_same_sentence_in_two_roles_paths_passes(self):
        self.write("team/qa-engineer.md", f"QA.\n\n{self.READS}{self.SENTENCE}\n")
        self.assertEqual(dw.check_repeats(self.kit), [])

    def test_a_sentence_twice_in_one_role_file_is_refused(self):  # F-287-2
        self.write("team/qa-engineer.md", f"QA.\n\n{self.READS}{self.SENTENCE}\n\nLater.\n\n- {self.SENTENCE}\n")
        problems = dw.check_repeats(self.kit)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("qa: repeated in team/qa-engineer.md, 2 times", problems[0])

    def test_a_sentence_twice_in_one_paragraph_is_refused(self):  # F-287-2
        self.write("team/qa-engineer.md", f"{self.READS}QA. {self.SENTENCE} {self.SENTENCE}\n")
        self.assertEqual(len(dw.check_repeats(self.kit)), 1)

    def test_a_sentence_twice_in_one_listed_section_is_refused(self):  # F-287-2
        self.write("process.md", f"# Process\n\n## Tiers\n\n{self.SENTENCE}\n\n- {self.SENTENCE}\n\n## Other\n\nOther.\n")
        problems = dw.check_repeats(self.kit)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("pm: repeated in `process.md`, Tiers, 2 times", problems[0])

    def test_a_hard_wrapped_copy_is_refused(self):  # F-287-2
        first, second = self.SENTENCE.split(" after ")
        for body in (f"Intro. {first}\nafter {second}\n", f"- **Tier line.** {first}\n  after {second} Done.\n"):
            with self.subTest(body=body):
                self.write("team/pm.md", f"PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n\n{body}")
                problems = dw.check_repeats(self.kit)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("pm: repeated in team/pm.md and `process.md`, Tiers", problems[0])

    def test_a_reads_list_check_4_refuses_is_reported_not_measured_shorter(self):  # F-287-22, C2
        self.write("process.md", f"# Process\n\n## Tiers\n\nTiers.\n\n## Other\n\n{self.SENTENCE}\n")
        for reads, line in (("- `process.md`, Tiers and\n  wrapped\n- `process.md`, Other\n", 5),
                            ("* `process.md`, Tiers\n* `process.md`, Other\n", 4),
                            ("- `process.md`, Tiers\n\n**Reads** (more):\n- `process.md`, Other\n", 6)):
            with self.subTest(reads=reads):
                self.write("team/pm.md", f"PM.\n\n**Reads** (sections):\n{reads}\n{self.SENTENCE}\n")
                problems = dw.check_repeats(self.kit)
                self.assertEqual(len(problems), 1, problems)
                self.assertRegex(problems[0], rf"^pm: \S*team/pm\.md:{line}: ")
                self.assertNotIn("repeated in", problems[0])
        self.write("team/pm.md", "PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n"
                                 f"- `process.md`, Other\n\n{self.SENTENCE}\n")
        problems = dw.check_repeats(self.kit)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("pm: repeated in team/pm.md and `process.md`, Other", problems[0])

    def test_a_heading_does_not_run_into_the_sentence_under_it(self):
        self.write("team/pm.md", f"PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n\n## Heading words\n{self.SENTENCE}\n")
        self.assertEqual(len(dw.check_repeats(self.kit)), 1)

    def test_a_short_sentence_is_not_a_repeat(self):
        self.write("process.md", "# Process\n\n## Tiers\n\nThe tier line is one word.\n")
        self.write("team/pm.md", "PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n\nThe tier line is one word.\n")
        self.assertEqual(dw.check_repeats(self.kit), [])


class DocWordsScriptTest(FixtureKit):
    """C14: the script itself, on a throwaway git repository under .scratch/."""

    def setUp(self):
        super().setUp()
        folder = self.kit / "scripts"
        folder.mkdir(parents=True, exist_ok=True)
        for name in ("doc-words.py", "check-claims.py", "dup-report.py"):
            shutil.copyfile(SCRIPTS / name, folder / name)
        self.env = {"PATH": "/usr/bin:/bin", "HOME": str(self.root), "GIT_CONFIG_GLOBAL": str(self.root / "none"),
                    "GIT_CONFIG_SYSTEM": str(self.root / "none"), "GIT_CONFIG_NOSYSTEM": "1"}
        (self.root / "none").write_text("", encoding="utf-8")
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                 "commit", "-q", "-m", "base")
        self.base = self.git("rev-parse", "HEAD").stdout.strip()

    def git(self, *args):
        result = subprocess.run(["git", *args], cwd=self.root, env=self.env, capture_output=True, text=True,
                                timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def run_script(self, *args):
        return subprocess.run([sys.executable, "-B", str(self.kit / "scripts" / "doc-words.py"), *args],
                              cwd=self.root, env=self.env, capture_output=True, text=True, timeout=60)

    def test_delta_shows_before_after_delta_and_total(self):
        self.write("customizing.md", "# Customizing\n\n## Grades\n\nThe grade words here, and more.\n")
        self.write("procedures/new.md", "one two three\n")
        (self.kit / "team" / "qa-engineer.md").unlink()
        done = self.run_script(f"--base={self.base}")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("agent-kit/customizing.md: 8 -> 10 (+2)", done.stdout)
        self.assertIn("agent-kit/procedures/new.md: 0 -> 3 (+3)", done.stdout)
        self.assertIn("agent-kit/team/qa-engineer.md: 6 -> 0 (-6)", done.stdout)  # QA. plus FixtureKit.READS
        self.assertIn("total: 14 -> 13 (-1) in 3 file(s)", done.stdout)
        self.assertNotIn("process.md", done.stdout)

    def test_a_bad_base_or_role_exits_non_zero_with_a_message(self):
        for args, needle in ((["--base=nope"], "is not a commit"),
                             (["--base=-x"], "is not a commit"), (["--role=boss"], "ROLE must be one of"),
                             ([], "give BASE=<commit> or ROLE=<pm|engineer|qa>")):
            with self.subTest(args=args):
                done = self.run_script(*args)
                self.assertEqual(done.returncode, 2, done.stdout)
                self.assertIn(needle, done.stderr)
                self.assertEqual(done.stdout, "")

    def test_role_total_is_the_role_file_plus_listed_and_linked_sections(self):
        self.write("process.md", "# Process\n\n## Tiers\n\nTiers link (`customizing.md`, Grades).\n\n"
                                 "## Other\n\nOther words that are not loaded.\n")
        tiers = len("## Tiers\n\nTiers link (`customizing.md`, Grades).\n".split())
        grades = len("## Grades\n\nThe grade words here.".split())
        role = len(read(self.kit / "team" / "pm.md").split())
        (self.root / "AGENTS.md").write_text("four words of triggers\n", encoding="utf-8")
        done = self.run_script("--role=pm")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("counted by section", done.stdout)
        self.assertRegex(done.stdout, rf"\n\s+{tiers}  `process.md`, Tiers \(Reads\)")
        self.assertRegex(done.stdout, rf"\n\s+{grades}  `customizing.md`, Grades \(linked from `process.md`, Tiers\)")
        self.assertRegex(done.stdout, rf"\n\s+{role + tiers + grades}  total\n")
        self.assertRegex(done.stdout, r"\n\s+4  AGENTS.md \(every session loads it; not in the total\)")
        self.assertNotIn("Other", done.stdout)

    def test_a_section_already_loaded_is_not_counted_twice(self):
        self.write("team/pm.md", "PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n- `process.md`, Tiers\n")
        done = self.run_script("--role=pm")
        self.assertEqual(done.stdout.count("`process.md`, Tiers"), 1, done.stdout)

    def test_a_reads_list_check_4_refuses_exits_2_with_its_message(self):  # F-287-22, C2
        for reads in ("- `process.md`, Tiers and\n  wrapped\n- `process.md`, Other\n",
                      "* `process.md`, Tiers\n* `process.md`, Other\n", "+ `process.md`, Tiers\n",
                      "- `process.md`, Tiers\nPM body straight after.\n", "\n",
                      "- `process.md`, Tiers\n\n**Reads** (more):\n- `process.md`, Other\n"):
            with self.subTest(reads=reads):
                text = f"PM.\n\n**Reads** (sections):\n{reads}\nPM body.\n"
                self.write("team/pm.md", text)
                with self.assertRaises(dw.claims.ReadsError) as caught:
                    dw.claims.reads_list(text.splitlines())
                done = self.run_script("--role=pm")
                self.assertEqual(done.returncode, 2, done.stdout)
                self.assertEqual(done.stderr, f"doc-words: {caught.exception.at('agent-kit/team/pm.md')}\n")
                self.assertEqual(done.stdout, "")
        self.write("team/pm.md", "PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n- `process.md`, Other\n\n"
                                 "PM body.\n")
        done = self.run_script("--role=pm")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("`process.md`, Tiers (Reads)", done.stdout)
        self.assertIn("`process.md`, Other (Reads)", done.stdout)

    SETTINGS = ("# Customizing\n\n## Grades\n\nThe grade words here.\n\n## Settings\n\n" + "Long intro. " * 100 +
                "\n\n| Setting | Default |\n|---|---|\n| `GATES` | a b c |\n| `OTHER` | d |\n")
    HEAD_AND_ROW = len("| Setting | Default |\n| `GATES` | a b c |".split())

    def loaded(self, tiers: str) -> dict:
        self.write("customizing.md", self.SETTINGS)
        self.write("process.md", f"# Process\n\n## Tiers\n\n{tiers}\n\n## Other\n\nOther.\n")
        return {unit.label: unit.words() for unit in dw.load_units(self.kit, "pm")}

    def test_a_row_link_counts_the_row_and_its_header_only(self):  # #289 C6
        units = self.loaded("Tiers link (`customizing.md`, `GATES`) and (`customizing.md`, Grades).")
        self.assertEqual(units["`customizing.md`, `GATES`"], self.HEAD_AND_ROW)
        self.assertEqual(units["`customizing.md`, Grades"], len("## Grades\n\nThe grade words here.".split()))
        self.assertNotIn("`customizing.md`, Settings", units)

    def test_a_whole_section_link_still_counts_in_full(self):  # #289 C6, must not under-count
        units = self.loaded("Tiers link (`customizing.md`, `GATES`) and (`customizing.md`, Settings).")
        settings = dw.claims.section_text(self.SETTINGS, "Settings")
        self.assertEqual(units["`customizing.md`, Settings"], len(settings.split()))
        self.assertNotIn("`customizing.md`, `GATES`", units)  # the row lies inside Settings: counted once

    def test_two_row_links_into_one_table_count_its_header_once(self):  # F-289-4
        units = self.loaded("Tiers link (`customizing.md`, `GATES`) and (`customizing.md`, `OTHER`).")
        self.assertEqual(units["`customizing.md`, `GATES`"], self.HEAD_AND_ROW)
        self.assertEqual(units["`customizing.md`, `OTHER`"], len("| `OTHER` | d |".split()))

    def test_a_long_header_shared_by_two_row_links_is_no_repeat(self):  # F-289-4, QA's qa289b_probe2
        head = "| Setting name in the kit | Default value and what it changes for every role |"
        self.write("customizing.md", self.SETTINGS.replace("| Setting | Default |", head))
        self.write("process.md", "# Process\n\n## Tiers\n\nSee (`customizing.md`, `GATES`), (`customizing.md`, `OTHER`).\n")
        self.write("team/pm.md", "PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n")
        self.assertGreaterEqual(len(head.replace("|", " ").split()), 12)
        self.assertEqual(dw.check_repeats(self.kit), [])
        units = {unit.label: unit.words() for unit in dw.load_units(self.kit, "pm")}
        self.assertEqual(units["`customizing.md`, `OTHER`"], len("| `OTHER` | d |".split()))
        self.write("process.md", "# Process\n\n## Tiers\n\nSee (`customizing.md`, `GATES`).\n\n"
                                 f"{head.replace('|', ' ').strip()}\n")
        self.assertEqual(len(dw.check_repeats(self.kit)), 1)  # a real second copy is still refused

    def test_a_row_link_narrows_the_repeat_check_too(self):  # #289 C6: check_repeats reads the same units
        sentence = "This sentence of more than twelve words sits in the Settings intro and in the role file."
        self.write("customizing.md", self.SETTINGS.replace("## Settings\n\n", f"## Settings\n\n{sentence} "))
        self.write("process.md", "# Process\n\n## Tiers\n\nSee (`customizing.md`, `GATES`).\n")
        self.write("team/pm.md", f"PM.\n\n**Reads** (sections):\n- `process.md`, Tiers\n\n{sentence}\n")
        self.assertEqual(dw.check_repeats(self.kit), [])
        self.write("process.md", "# Process\n\n## Tiers\n\nSee (`customizing.md`, Settings).\n")
        self.assertEqual(len(dw.check_repeats(self.kit)), 1)

    def test_a_row_reads_entry_matching_nothing_or_two_targets_exits_2(self):  # #289 C6, refused cases
        self.write("customizing.md", self.SETTINGS + "\n| Setting | Note |\n|---|---|\n| `OTHER` | again |\n")
        for name, needle in (("NOPE", "no heading, bold label, Lifecycle step or table row called NOPE"),
                             ("OTHER", "`OTHER` matches 2 targets")):
            with self.subTest(name=name):
                self.write("team/pm.md", f"PM.\n\n**Reads** (sections):\n- `customizing.md`, `{name}`\n")
                done = self.run_script("--role=pm")
                self.assertEqual(done.returncode, 2, done.stdout)
                self.assertIn(needle, done.stderr)
                self.assertEqual(done.stdout, "")

    def test_a_label_written_another_way_or_missing_exits_2(self):  # #289 C9
        for text, needle in (("PM.\n\n  **Reads** (sections):\n- `process.md`, Tiers\n",
                              "agent-kit/team/pm.md:3: a line holding `**Reads` that is not the Reads label"),
                             ("PM.\n\n- **Reads** (sections):\n- `process.md`, Tiers\n",
                              "agent-kit/team/pm.md:3: a line holding `**Reads`"),
                             ("PM.\n\n**Reads:** sections\n- `process.md`, Tiers\n",
                              "agent-kit/team/pm.md:3: a line holding `**Reads`"),
                             ("PM.\n\nNo list.\n", "agent-kit/team/pm.md: no Reads label")):
            with self.subTest(text=text):
                self.write("team/pm.md", text)
                done = self.run_script("--role=pm")
                self.assertEqual(done.returncode, 2, done.stdout)
                self.assertIn(needle, done.stderr)
                self.assertEqual(done.stdout, "")
                problems = dw.check_repeats(self.kit)
                self.assertEqual(len(problems), 1, problems)
                self.assertTrue(problems[0].startswith("pm: "), problems[0])
                self.assertNotIn("repeated in", problems[0])

    def test_an_unresolved_reads_entry_exits_2(self):
        self.write("team/pm.md", "PM.\n\n**Reads** (sections):\n- `process.md`, Nope\n")
        done = self.run_script("--role=pm")
        self.assertEqual(done.returncode, 2)
        self.assertIn("no heading, bold label or Lifecycle step called Nope", done.stderr)

    def assert_loop_exit_2(self, code, out, err):
        self.assertEqual(code, 2, (out, err))
        self.assertEqual(out, "")
        self.assertEqual(len(err.splitlines()), 1, err)
        self.assertTrue(err.startswith("doc-words:"), err)
        self.assertTrue(err.endswith("\n"), err)
        self.assertNotIn("Traceback", err)

    def test_a_symlink_loop_kit_with_role_exits_2(self):
        loop = self.root / "loop"
        loop.symlink_to("loop")
        done = self.run_script("--kit", str(loop), "--role", "pm")
        self.assert_loop_exit_2(done.returncode, done.stdout, done.stderr)

    def test_a_symlink_loop_kit_with_base_exits_2(self):
        loop = self.root / "loop"
        loop.symlink_to("loop")
        done = self.run_script("--kit", str(loop), "--base", "HEAD")
        self.assert_loop_exit_2(done.returncode, done.stdout, done.stderr)

    def test_a_resolve_runtime_error_on_the_loop_exits_2(self):
        loop = self.root / "loop"
        loop.symlink_to("loop")
        original = Path.resolve

        def resolve(path_self, *args, **kwargs):
            if str(path_self) == str(loop):
                raise RuntimeError(f"Symlink loop from {str(loop)!r}")
            return original(path_self, *args, **kwargs)

        before = os.getcwd()
        os.chdir(self.root)
        try:
            for args in (["--kit", str(loop), "--role", "pm"],
                         ["--kit", str(loop), "--base", "HEAD"]):
                with self.subTest(args=args), mock.patch.object(Path, "resolve", resolve):
                    out, err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        code = dw.main(args)
                    self.assert_loop_exit_2(code, out.getvalue(), err.getvalue())
        finally:
            os.chdir(before)


class MakeTargetTest(unittest.TestCase):
    """C14: the target in this repo's Makefile and the template."""

    def make(self, *args):
        # `make verify BASE=...` exports BASE to the tests; a stray BASE or ROLE must not reach this make.
        env = {k: v for k, v in os.environ.items()
               if k not in ("BASE", "ROLE", "MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
        return subprocess.run(["make", "-s", "-C", str(REPO), "doc-words", *args], capture_output=True, text=True,
                              timeout=120, env=env)

    def test_the_target_refuses_no_variable_and_a_bad_role(self):
        for args in ((), ("ROLE=boss",), ("ROLE=pm qa",), ("BASE=$$x",)):
            with self.subTest(args=args):
                done = self.make(*args)
                self.assertNotEqual(done.returncode, 0)
                self.assertIn("Usage: make doc-words", done.stderr)

    def test_the_target_measures_a_role(self):
        done = self.make("ROLE=qa")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("team/qa-engineer.md (role file)", done.stdout)

    def test_both_makefiles_have_the_target(self):
        for path in (REPO / "Makefile", KIT / "templates" / "Makefile.mk"):
            self.assertIn("\ndoc-words: ##", read(path))


if __name__ == "__main__":
    unittest.main()
