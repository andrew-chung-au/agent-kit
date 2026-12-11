"""Tests for agent-kit/scripts/check-claims.py.

Unit tests cover how a make target is read; the other tests build small kits
under .scratch/ and run the checker on them. The last test runs it on the
real kit, which must pass.
"""
from __future__ import annotations

import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CHECKER = REPO / "agent-kit" / "scripts" / "check-claims.py"
SCRATCH = REPO / ".scratch"

sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("check_claims", CHECKER)
claims = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(claims)

MAKEFILE_MK = """\
help: ## List targets
\t@echo help

verify: ## Verify: make verify [BASE=<commit>]
\t@echo verify

install: ## Install
\t<the project's install command(s)>

test-one: ## One file: make test-one FILE=path
\t@echo one

<name>-start: ## Start <name>
\t@echo start
"""
BLUEPRINTS = """\
# Blueprints

| Blueprint | Source |
|---|---|
| Templates | `templates/Makefile.mk` |
| Scripts | `scripts/` |
| Roles and procedures | `team/`, `procedures/` |
| Claude Code layer | `claude-code/START.md`, with `claude-code/agents/` and `claude-code/hooks/` |
"""


class MakeTargetTest(unittest.TestCase):
    def targets(self, code):
        return list(claims.make_claims(code))

    def test_skips_options_values_and_assignments(self):
        self.assertEqual(self.targets("make -C <project> install verify"), ["install"])
        self.assertEqual(self.targets("make test-one FILE=path"), ["test-one"])
        self.assertEqual(self.targets("make verify BASE=<commit>"), ["verify"])
        self.assertEqual(self.targets("make -f other.mk --directory=x -s lint"), ["lint"])
        self.assertEqual(self.targets("make --file x.mk VAR=1 e2e"), ["e2e"])
        self.assertEqual(self.targets("make .SHELLFLAGS=-c help"), ["help"])
        for opt in ("-I", "-o", "-W", "--include", "--old-file", "--assume-old", "--directory"):
            self.assertEqual(self.targets(f"make {opt} value hooks"), ["hooks"], opt)

    def test_skips_placeholders_and_bare_make(self):
        self.assertEqual(self.targets("make <name>-start"), [])
        self.assertEqual(self.targets("make <target>"), [])
        self.assertEqual(self.targets("make"), [])
        self.assertEqual(self.targets("make -C dir VAR=1"), [])
        self.assertEqual(self.targets("Bash(make *)"), [])

    def test_finds_make_after_operators_and_prefixes(self):
        self.assertEqual(self.targets("VAR=x make run"), ["run"])
        self.assertEqual(self.targets("make install && make verify"), ["install", "verify"])


class KitCase(unittest.TestCase):
    """Builds a minimal passing kit under .scratch/ for each test."""

    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.root = Path(tempfile.mkdtemp(prefix="claims-", dir=SCRATCH))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.kit = self.root / "agent-kit"
        self.write("templates/Makefile.mk", MAKEFILE_MK)
        self.write("templates/task-template.md", "# Task\n")
        self.write("scripts/verify.sh", "#!/bin/sh\n")
        self.write("blueprints.md", BLUEPRINTS)
        self.write("claude-code/START.md", "Start.\n")
        self.write("claude-code/agents/pm.md", "PM.\n")
        self.write("claude-code/hooks/guard_git.py", "\n")
        self.write("team/pm.md", "PM role.\n")
        self.write("procedures/verify.md", "Verify.\n")

    def write(self, rel, text):
        path = self.kit / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def check(self):
        result = subprocess.run([sys.executable, "-B", str(CHECKER), "--kit", str(self.kit)],
                                cwd=self.root, capture_output=True, text=True, timeout=60)
        return result.returncode, result.stdout + result.stderr

    def assert_passes(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("claims: OK", out)
        return out

    def assert_fails(self, *expected):
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("claims: FAIL", out)
        for text in expected:
            self.assertIn(text, out)
        return out


class MakeClaimsTest(KitCase):
    def test_minimal_kit_passes(self):
        self.assert_passes()

    def test_prose_is_not_a_claim(self):
        self.write("team/qa.md", "Make the change, then make sure it works. Run make nope.\n")
        self.assert_passes()

    def test_unknown_target_in_inline_code_fails_with_doc_line_and_claim(self):
        self.write("team/qa.md", "Intro.\n\nRun `make run`, then `make stop`.\n")
        out = self.assert_fails("agent-kit/team/qa.md:3:", "`run`", "`stop`")
        self.assertIn("make run", out)

    def test_unknown_target_in_fenced_block_fails(self):
        self.write("procedures/x.md", "Text\n\n```\n- `make probe URL=...` wrapper\nmake verify\n```\n")
        self.assert_fails("agent-kit/procedures/x.md:4:", "`probe`")

    def test_fenced_block_text_after_fence_is_prose(self):
        self.write("procedures/x.md", "```\nmake verify\n```\nmake nope outside code\n")
        self.assert_passes()

    def test_known_and_skipped_forms_pass(self):
        self.write("team/qa.md", "`make -C <project> install verify`, `make test-one FILE=path`, "
                                 "`make verify BASE=<commit>`, `make <name>-start`, `make <target>`, `make`.\n")
        self.assert_passes()

    def test_option_value_is_not_the_target(self):
        self.write("team/qa.md", "`make -C nope missing-target`\n")
        self.assert_fails("`missing-target`")

    def test_root_makefile_is_not_a_source(self):
        (self.root / "Makefile").write_text("only-root:\n\t@echo root\n", encoding="utf-8")
        self.write("team/qa.md", "Run `make only-root`.\n")
        self.assert_fails("agent-kit/team/qa.md:1:", "`only-root`")

    def test_named_mk_fragment_adds_targets(self):
        self.write("templates/extra.mk", "extra: ## Extra\n\t@echo extra\n")
        self.write("team/qa.md", "Merge `templates/extra.mk`, then run `make extra`.\n")
        self.assert_passes()

    def test_fragment_targets_are_only_for_the_doc_naming_it(self):
        self.write("templates/extra.mk", "extra: ## Extra\n\t@echo extra\n")
        self.write("team/qa.md", "Merge `templates/extra.mk`.\n")
        self.write("team/pm.md", "Run `make extra`.\n")
        self.assert_fails("agent-kit/team/pm.md:1:", "`extra`")

    def test_missing_mk_fragment_fails_path_check(self):
        self.write("team/qa.md", "Merge `templates/missing.mk`, then run `make extra`.\n")
        self.assert_fails("kit path `templates/missing.mk` does not exist", "`extra`")


class PathClaimsTest(KitCase):
    def test_doc_relative_path_resolves(self):
        self.write("claude-code/START.md", "Copy `agents/pm.md` into place.\n")
        self.assert_passes()

    def test_kit_root_path_resolves(self):
        self.write("team/pm.md", "Use `templates/task-template.md`.\n")
        self.assert_passes()

    def test_kit_prefixed_paths_resolve_to_kit_root(self):
        self.write("team/pm.md", "See `_docs/agent-kit/team/pm.md` and `agent-kit/scripts/verify.sh`.\n")
        self.assert_passes()

    def test_missing_path_fails_with_doc_line_and_span(self):
        self.write("team/pm.md", "Line one.\nRun `scripts/nope.sh`.\n")
        self.assert_fails("agent-kit/team/pm.md:2: kit path `scripts/nope.sh` does not exist")

    def test_missing_kit_prefixed_path_fails(self):
        self.write("team/pm.md", "See `_docs/agent-kit/team/nope.md`.\n")
        self.assert_fails("`_docs/agent-kit/team/nope.md`")

    def test_trailing_slash_must_be_a_directory(self):
        self.write("team/pm.md", "See `templates/` and `claude-code/hooks/`.\n")
        self.assert_passes()
        self.write("team/pm.md", "See `scripts/verify.sh/`.\n")
        self.assert_fails("kit directory `scripts/verify.sh/` does not exist")

    def test_placeholders_globs_anchors_and_bare_names_are_skipped(self):
        spans = ["templates/<name>.md", "scripts/*.sh", "scripts/$NAME", "team/~x",
                 "templates/...", "scripts/x.sh FOO=1", "templates/a=b", "team/pm.md#",
                 "templates/two words.md", "agent-kit/https://x", "nope.md", "settings.json",
                 "src/app/nope.py", ".claude/agents/nope.md"]
        self.write("team/pm.md", "".join(f"`{s}`\n" for s in spans))
        self.assert_passes()

    def test_paths_in_prose_are_not_checked(self):
        self.write("team/pm.md", "Read scripts/nope.sh in prose.\n")
        self.assert_passes()


class CoverageTest(KitCase):
    def test_new_top_level_module_without_row_fails(self):
        self.write("newmodule/run.sh", "#!/bin/sh\n")
        self.assert_fails("no row or path names installable `newmodule/`")

    def test_new_first_level_directory_without_row_fails(self):
        self.write("claude-code/newdir/file.py", "\n")
        self.assert_fails("no row or path names installable `claude-code/newdir/`")

    def test_new_file_in_documented_directory_passes(self):
        self.write("claude-code/hooks/new_hook.py", "\n")
        self.write("claude-code/hooks/nested/deeper.py", "\n")
        self.assert_passes()

    def test_row_naming_new_module_passes(self):
        self.write("newmodule/run.sh", "#!/bin/sh\n")
        self.write("blueprints.md", BLUEPRINTS + "| New module | `newmodule/` |\n")
        self.assert_passes()

    def test_kit_docs_are_not_installable(self):
        for name in ("README.md", "environments.md", "CHANGELOG.md", "releasing.md", "setup.md", "process.md",
                     "customizing.md"):
            self.write(name, "Doc.\n")
        self.assert_passes()

    def test_new_top_level_file_without_row_fails(self):
        self.write("newtool.sh", "#!/bin/sh\n")
        self.assert_fails("installable `newtool.sh`")


class TemplateFilesTest(KitCase):
    def test_missing_new_template_path_fails_with_doc_line_and_span(self):
        self.write("team/pm.md", "Line one.\nCopy `templates/source.md`.\n")
        self.assert_fails("agent-kit/team/pm.md:2: kit path `templates/source.md` does not exist")

    def test_filename_pattern_and_example_names_are_not_flagged(self):
        procedure = (REPO / "agent-kit" / "procedures" / "session-summary.md").read_text(encoding="utf-8")
        lines = procedure.splitlines()
        start = lines.index("Examples:") + 1
        examples = []
        for line in lines[start:]:
            if not line.strip():
                break
            examples += re.findall(r"`([^`]+\.md)`", line)
        self.assertGreaterEqual(len(examples), 3)
        kinds = re.findall(r"^\| `([a-z]+)` \|", procedure, re.MULTILINE)
        self.assertIn("issue", kinds)
        convention = re.compile(
            r"^\d{4}-\d{2}-\d{2}T\d{4}Z-(?P<kind>[a-z]+)-(?:\d{3}-)?"
            r"(?:(?:orchestrator|pm|engineer|qa)-)?[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
        for name in examples:
            match = convention.match(name)
            self.assertIsNotNone(match, name)
            self.assertIn(match.group("kind"), kinds, name)
        # A name with a colon in the timestamp breaks the convention.
        self.assertIsNone(convention.match("2026-10-31T06:42Z-issue-022-engineer-x.md"))

        # A kit whose procedure holds the pattern and those names passes.
        self.write("procedures/verify.md",
                   "Name it `<timestamp>-<kind>-<id>-<role>-<slug>.md`.\n"
                   "Pattern `templates/<timestamp>-<kind>-x.md` is a placeholder.\n"
                   + "".join(f"- `{name}`\n" for name in examples))
        self.assert_passes()

        # Negative control: the same names under templates/ are read as kit paths and fail.
        self.write("procedures/verify.md", "".join(f"- `templates/{name}`\n" for name in examples))
        out = self.assert_fails()
        for name in examples:
            self.assertIn(f"templates/{name}", out)


PROCESS_MD = """\
# Process

## Tiers

- **Heavy gates.** Two launches.
  - **Second QA launch.** The close counts them.

## Lifecycle

1. Pick.
2. Groom.
6. On FAIL, route.
   - nested item
7. On PASS.

## Fallback: the human pushes

Text.
"""


class SectionReferenceTest(KitCase):
    """Check 4 (#287 C9): `file.md`, Section references resolve."""

    def setUp(self):
        super().setUp()
        self.write("process.md", PROCESS_MD)

    def test_heading_bold_label_and_lifecycle_step_pass(self):
        self.write("team/qa.md", "See `process.md`, Tiers. See `process.md`, Heavy gates; and "
                                 "(`process.md`, Second QA launch) and `process.md`, Lifecycle step 6.\n"
                                 "Also `_docs/agent-kit/process.md`, Lifecycle step 2, and `process.md`, Fallback.\n")
        out = self.assert_passes()
        self.assertIn("6 section references", out)

    def test_a_missing_section_is_refused(self):
        self.write("team/qa.md", "Intro.\nSee `process.md`, Nope here.\n")
        self.assert_fails("agent-kit/team/qa.md:2: reference `process.md`, Nope here: no heading, bold label or "
                          "Lifecycle step called Nope here in process.md")

    def test_a_missing_lifecycle_step_is_refused(self):
        self.write("team/qa.md", "See `process.md`, Lifecycle step 5.\n")
        self.assert_fails("agent-kit/team/qa.md:1: reference `process.md`, Lifecycle step 5: no heading")

    def test_a_missing_file_is_refused(self):
        self.write("team/qa.md", "See `procedures/missing.md`, Tiers.\n")
        self.assert_fails("agent-kit/team/qa.md:1: reference `procedures/missing.md`, Tiers: no such kit file")

    def test_a_reference_to_its_own_file_is_refused(self):
        self.write("team/qa.md", "## Intro\n\nSee `team/qa.md`, Intro.\n")
        self.assert_fails("agent-kit/team/qa.md:3: reference `team/qa.md`, Intro names the file it is written in")

    def test_a_bare_file_reads_entry_is_refused(self):
        self.write("team/qa.md", "QA.\n\n**Reads** (sections):\n- `process.md`, Tiers\n- `process.md`\n\nBody.\n")
        self.assert_fails("agent-kit/team/qa.md:5: Reads entry names `process.md` without a section")

    def test_a_reads_entry_with_a_section_passes(self):
        self.write("team/qa.md", "QA.\n\n**Reads** (sections):\n- `process.md`, Tiers\n\nBody `process.md` here.\n")
        self.assert_passes()

    def test_a_lower_case_missing_section_is_refused(self):  # F-287-1
        self.write("team/qa.md", "See `process.md`, nonexistent section.\n")
        self.assert_fails("agent-kit/team/qa.md:1: reference `process.md`, nonexistent section: no heading")

    def test_a_backticked_missing_section_is_refused(self):  # F-287-1, the shape of process.md line 124
        self.write("team/qa.md", "See `process.md`, `NOPE_SETTING`.\n")
        self.assert_fails("agent-kit/team/qa.md:1: reference `process.md`, NOPE_SETTING: no heading")

    def test_a_table_row_is_not_a_section(self):  # F-287-1
        self.write("customizing.md", "# Customizing\n\n## Settings\n\n| Name | Default |\n|---|---|\n"
                                     "| `WAIVABLE_GATES` | none |\n")
        self.write("team/qa.md", "See `customizing.md`, `WAIVABLE_GATES`.\n")
        self.assert_fails("reference `customizing.md`, WAIVABLE_GATES: no heading")
        self.write("team/qa.md", "See `customizing.md`, Settings.\n")
        self.assert_passes()

    def test_backticked_sections_that_resolve_and_lists_of_names_pass(self):  # F-287-1
        self.write("team/qa.md", "See `process.md`, `Tiers`. Expect `process.md`, `scripts`, `procedures` and more.\n"
                                 "Copy `process.md`, `x.json` or `process.md` and `team/`.\n")
        out = self.assert_passes()
        self.assertIn("1 section references", out)

    def test_a_dot_slash_self_reference_is_refused(self):  # F-287-1
        self.write("process.md", PROCESS_MD + "\nSee `./process.md`, Nonexistent.\n")
        self.assert_fails("agent-kit/process.md:20: reference `./process.md`, Nonexistent names the file it is "
                          "written in")
        self.write("process.md", PROCESS_MD)
        self.write("team/qa.md", "See `./qa-other.md`, Intro.\n")
        self.assert_fails("reference `./qa-other.md`, Intro: no such kit file")

    def test_a_dot_dot_reference_is_checked(self):  # F-287-8
        self.write("team/qa.md", "## Intro\n\nSee `../process.md`, Nonexistent.\n")
        self.assert_fails("agent-kit/team/qa.md:3: reference `../process.md`, Nonexistent: no heading")
        self.write("team/qa.md", "## Intro\n\nSee `../process.md`, Tiers; and `../team/../process.md`, Heavy gates.\n")
        out = self.assert_passes()
        self.assertIn("2 section references", out)

    def test_a_dot_dot_self_reference_is_refused(self):  # F-287-8
        for path in ("../team/qa.md", "./qa.md", "../team/./qa.md", "team/../team/qa.md"):
            with self.subTest(path=path):
                self.write("team/qa.md", f"## Intro\n\nSee `{path}`, Intro.\n")
                self.assert_fails(f"agent-kit/team/qa.md:3: reference `{path}`, Intro names the file it is written in")

    def test_a_nested_relative_path_to_a_missing_section_is_refused(self):  # F-287-8
        for path in ("team/../process.md", "./../process.md", "../procedures/../process.md"):
            with self.subTest(path=path):
                self.write("team/qa.md", f"See `{path}`, Nope.\n")
                self.assert_fails(f"agent-kit/team/qa.md:1: reference `{path}`, Nope: no heading")

    def test_a_relative_path_resolves_against_its_own_doc_only(self):  # F-287-8
        self.write("team/qa.md", "See `./process.md`, Tiers.\n")  # kit/process.md exists, team/process.md doesn't
        self.assert_fails("agent-kit/team/qa.md:1: reference `./process.md`, Tiers: no such kit file")
        self.write("team/qa-other.md", "## Re-checks\n\nText.\n")
        self.write("team/qa.md", "See `./qa-other.md`, Re-checks.\n")
        self.assert_passes()
        self.write("team/qa.md", "See `./qa-other.md`, Nonexistent.\n")
        self.assert_fails("reference `./qa-other.md`, Nonexistent: no heading")

    def test_a_relative_path_outside_the_kit_is_skipped(self):  # F-287-8
        (self.root / "outside.md").write_text("# Outside\n", encoding="utf-8")
        self.write("team/qa.md", "See `../../outside.md`, Nope and `../../_docs/specs.md`, Goals.\n")
        out = self.assert_passes()
        self.assertIn("0 section references", out)

    def test_a_dot_dot_reads_entry_is_checked(self):  # F-287-8
        self.write("team/qa.md", "QA.\n\n**Reads** (sections):\n- `../process.md`, Tiers\n\nBody.\n")
        self.assert_passes()
        self.write("team/qa.md", "QA.\n\n**Reads** (sections):\n- `../process.md`, Tiers\n- `../process.md`\n\nBody.\n")
        self.assert_fails("agent-kit/team/qa.md:5: Reads entry names `../process.md` without a section")
        self.write("team/qa.md", "QA.\n\n**Reads** (sections):\n- `../process.md`, Nonexistent\n\nBody.\n")
        self.assert_fails("agent-kit/team/qa.md:4: reference `../process.md`, Nonexistent: no heading")

    def test_a_reads_entry_without_backticks_is_refused(self):  # F-287-1
        for entry in ("- process.md", "- process.md, Nonexistent"):
            with self.subTest(entry=entry):
                self.write("team/qa.md", f"QA.\n\n**Reads** (sections):\n- `process.md`, Tiers\n{entry}\n\nBody.\n")
                self.assert_fails(f"agent-kit/team/qa.md:5: Reads entry is not `<file>.md`, <Section>: {entry}")

    NOT_ENTRY = "Reads list line is not a one-line `- ` entry"
    NO_ENTRY = "`**Reads**` label with no `- ` entry under it"
    SECOND = "a second `**Reads**` label; a role file has one Reads list, under the label at line 3"
    # (name, what follows the `**Reads** (sections):` label on line 3, refused line, refusal, shown text)
    REFUSED_READS = (
        ("wrapped entry, then a bare file", "- `process.md`, Tiers and\n  more words\n- `process.md`\n\nBody.\n",
         5, NOT_ENTRY, "more words"),
        ("star bullets", "* `process.md`, Tiers\n* `process.md`\n\nBody.\n", 4, NOT_ENTRY, "* `process.md`, Tiers"),
        ("plus bullets", "+ `process.md`, Tiers\n+ `process.md`\n\nBody.\n", 4, NOT_ENTRY, "+ `process.md`, Tiers"),
        ("switch to star", "- `process.md`, Tiers\n* `process.md`\n\nBody.\n", 5, NOT_ENTRY, "* `process.md`"),
        ("nested dash", "- `process.md`, Tiers\n  - `process.md`\n\nBody.\n", 5, NOT_ENTRY, "- `process.md`"),
        ("lazy continuation", "- `process.md`, Tiers\nBody straight after.\n", 5, NOT_ENTRY, "Body straight after."),
        ("label, then prose", "\nBody.\n", 5, NOT_ENTRY, "Body."),
        ("label at the end of the file", "\n\n", 3, NO_ENTRY, ""),
        ("second label", "- `process.md`, Tiers\n\nBody.\n\n**Reads** (more):\n- `process.md`\n", 8, SECOND, ""),
    )

    def test_a_reads_list_line_that_is_not_a_one_line_dash_entry_is_refused(self):  # F-287-22, D-293-1
        for name, after, line, refusal, shown in self.REFUSED_READS:
            with self.subTest(case=name):
                self.write("team/qa.md", f"QA.\n\n**Reads** (sections):\n{after}")
                out = self.assert_fails(f"agent-kit/team/qa.md:{line}: {refusal}", shown)
                self.assertNotIn("without a section", out)  # refused whole, not read up to the bad line

    def test_the_reads_reader_raises_on_the_same_cases(self):  # F-287-22, D-293-1
        for name, after, line, refusal, shown in self.REFUSED_READS:
            with self.subTest(case=name):
                lines = f"QA.\n\n**Reads** (sections):\n{after}".splitlines()
                with self.assertRaises(claims.ReadsError) as caught:
                    claims.reads_list(lines)
                self.assertEqual(caught.exception.index, line - 1)
                self.assertTrue(str(caught.exception).startswith(refusal), str(caught.exception))
                self.assertIn(shown, str(caught.exception))
                self.assertTrue(caught.exception.at("team/qa.md").startswith(f"team/qa.md:{line}: {refusal}"))

    def test_a_reads_list_ends_at_its_blank_line_or_the_end_of_the_file(self):  # F-287-22
        for text in ("QA.\n\n**Reads** (sections):\n\n- `process.md`, Tiers\n- `process.md`, Heavy gates\n\n"
                     "* a later list\n+ and more\nBody.\n",
                     "QA.\n\n**Reads** (sections):\n- `process.md`, Tiers\n- `process.md`, Heavy gates\n"):
            with self.subTest(text=text):
                self.write("team/qa.md", text)
                self.assert_passes()
        lines = ["QA.", "", "**Reads**:", "- `a.md`, A", "- `b.md`, B", "", "* later", "Body."]
        self.assertEqual(claims.reads_list(lines), [(3, "- `a.md`, A"), (4, "- `b.md`, B")])
        self.assertEqual(claims.reads_list(["No label.", "- `a.md`, A"]), [])

    def test_agents_md_project_files_and_prose_are_skipped(self):
        self.write("team/qa.md", "See `AGENTS.md`, Issues. See `_docs/specs.md`, Goals. See `.claude/x.md`, Y.\n"
                                 "See `process.md`, then the rest. A list `process.md`, `customizing.md`.\n"
                                 "Write it as `` `file.md`, Section ``. A placeholder `team/<role>.md`, Reads.\n"
                                 "```\nSee `process.md`, Nope.\n```\n")
        self.assert_passes()


class DocLineTest(KitCase):
    """Check 5 (#287 C13): a script's Doc: line names a section that names the script."""

    def setUp(self):
        super().setUp()
        self.write("process.md", PROCESS_MD.replace("The close counts them.", "`make issue-close` counts them."))
        self.write("templates/Makefile.mk", MAKEFILE_MK + "issue-close: ## Close\n\t@bash scripts/issue-close.sh\n")

    def test_resolving_doc_lines_pass(self):
        self.write("scripts/issue-close.sh", "#!/bin/sh\n# Close.\n# Doc: `process.md`, Second QA launch\nexit 0\n")
        self.write("scripts/check-claims.py", '"""Claims.\n\nDoc: `process.md`, Tiers\n"""\n')
        self.write("scripts/doc-words.py", "#!/usr/bin/env python3\n# Doc: `process.md`, Tiers\n")
        self.write("process.md", PROCESS_MD.replace("Two launches.", "Two launches; check-claims.py and doc-words.py.")
                   .replace("The close counts them.", "`make issue-close` counts them."))
        out = self.assert_passes()
        self.assertIn("3 Doc: lines", out)

    def test_an_unresolved_doc_line_is_refused(self):
        self.write("scripts/issue-close.sh", "#!/bin/sh\n# Doc: `process.md`, Nope\n")
        self.assert_fails("scripts/issue-close.sh:2: Doc: reference `process.md`, Nope: no heading")

    def test_a_section_that_does_not_name_the_script_is_refused(self):
        self.write("scripts/issue-close.sh", "#!/bin/sh\n# Doc: `process.md`, Fallback\n")
        self.assert_fails("scripts/issue-close.sh:2: Doc: section Fallback of process.md does not mention "
                          "issue-close.sh or make issue-close")

    def test_a_required_script_with_no_doc_line_is_refused(self):
        for name in ("issue-close.sh", "check-claims.py", "doc-words.py"):
            with self.subTest(name=name):
                self.write(f"scripts/{name}", "#!/bin/sh\n# No doc line here.\necho '# Doc: `process.md`, Tiers'\n")
                self.assert_fails(f"scripts/{name}: no `Doc:` line in its header comment")
                (self.kit / "scripts" / name).unlink()

    NOT_EXACT = "`Doc:` line is not exactly Doc: `<file>.md`, <Section>, with nothing after the section"

    def test_a_doc_line_with_text_after_the_section_is_refused(self):  # F-287-20, C4
        for line in ("# Doc: `process.md`, Second QA launch; and anything else here",
                     "# Doc: `process.md`, Second QA launch.", "# Doc: `process.md`, Second QA launch (see below)",
                     "# Doc:  `process.md`, Second QA launch", "# Doc: `process.md`, Second QA launch, and more"):
            with self.subTest(line=line):
                self.write("scripts/issue-close.sh", f"#!/bin/sh\n{line}\n")
                self.assert_fails(f"scripts/issue-close.sh:2: {self.NOT_EXACT}: {line[2:]}")
        self.write("scripts/check-claims.py", '"""Claims.\n\nDoc: `process.md`, Tiers.\n"""\n')
        self.assert_fails(f"scripts/check-claims.py:3: {self.NOT_EXACT}: Doc: `process.md`, Tiers.")

    def test_a_doc_line_with_no_backticked_file_is_refused(self):  # F-287-4, C5, D-293-2
        for line in ("# Doc: process.md, Nonexistent", "# Doc:", "#Doc: process.md", "## Doc: `process`, Tiers"):
            with self.subTest(line=line):
                self.write("scripts/issue-close.sh", f"#!/bin/sh\n{line}\n")
                self.assert_fails(f"scripts/issue-close.sh:2: {self.NOT_EXACT}")
        self.write("scripts/check-claims.py", '"""Claims.\n\n    Doc: process.md, Tiers\n"""\n')
        self.assert_fails(f"scripts/check-claims.py:3: {self.NOT_EXACT}: Doc: process.md, Tiers")

    def test_a_well_formed_doc_line_and_a_sentence_mentioning_doc_pass(self):  # C4, C5
        self.write("scripts/issue-close.sh", "#!/bin/sh\n# Doc: `process.md`, Second QA launch\n"
                                             "# The Doc: line above names the section, as Doc: lines do.\n")
        self.write("scripts/other.py", '"""Other.\n\nIts header has no Doc: line, only this mention of Doc: lines.\n"""\n')
        out = self.assert_passes()
        self.assertIn("1 Doc: lines", out)

    def test_another_script_needs_no_doc_line(self):
        self.write("scripts/other.sh", "#!/bin/sh\necho hi\n")
        self.assert_passes()


class RealKitTest(unittest.TestCase):
    def test_every_loose_template_has_a_blueprints_row(self):
        kit = REPO / "agent-kit"
        blueprints = (kit / "blueprints.md").read_text(encoding="utf-8")
        missing = [f"templates/{p.name}" for p in sorted((kit / "templates").iterdir())
                   if p.is_file() and f"templates/{p.name}" not in blueprints]
        self.assertEqual(missing, [], "templates with no blueprints.md row")

    def test_todays_kit_passes(self):
        result = subprocess.run([sys.executable, "-B", str(CHECKER)], cwd=REPO,
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("claims: OK", result.stdout)


class ScopeTest(KitCase):
    def test_docs_outside_the_kit_are_not_read(self):
        other = self.root / "vuln-triage" / "agent-kit" / "team"
        other.mkdir(parents=True)
        (other / "pm.md").write_text("Run `make nope` and read `scripts/nope.sh`.\n", encoding="utf-8")
        (self.root / "README.md").write_text("Run `make nope`.\n", encoding="utf-8")
        self.assert_passes()


if __name__ == "__main__":
    unittest.main()
