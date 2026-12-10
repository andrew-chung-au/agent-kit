"""A branch per issue, one landing flow and the sandbox's push rulesets (issue #257).

C1: the template's Branching line and the issue-branch name grammar, through the guard's own
function. C3: one landing flow, with no per-profile no-push text left in process.md or the
team files. C4: the landing-flow text is shorter than at grooming. C8: the ruleset JSON files.
C10: the changelog entry. Reading checks, and the grammar run through guard_git.py.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "agent-kit"
GUARD = KIT / "claude-code" / "hooks" / "guard_git.py"
RULESETS = KIT / "environments" / "local-sandbox" / "rulesets"

ACCEPTED = ("issue-223", "issue-12-maintain-docs")
REFUSED = ("issue-0", "issue-12/x", "issue-12-Main", "feature")
# C4: whitespace-separated words of the landing-flow text at grooming (f3aa6bc).
WORDS_AT_GROOMING = 1149
# The count #257 itself reached, as its CHANGELOG entry records it. Later issues may change the
# text (#287, D-287-11 A), so the entry is checked against #257's own figures and the live count
# only against the ceiling above: a guard against unintended growth, not an exact pin.
WORDS_AFTER_257 = 1107


def load_guard():
    spec = importlib.util.spec_from_file_location("guard_git_branch_flow", GUARD)
    module = importlib.util.module_from_spec(spec)
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


def section(text: str, heading: str) -> str:
    match = re.search(r"(?m)^## " + re.escape(heading) + r"\n(.*?)(?=^## |\Z)", text, re.S)
    if not match:
        raise AssertionError(f"no section {heading!r}")
    return match.group(1)


def lifecycle_step(text: str, number: int) -> str:
    match = re.search(r"(?m)^" + str(number) + r"\. .*?(?=^\d+\. |^### |\Z)", section(text, "Lifecycle"), re.S)
    if not match:
        raise AssertionError(f"no Lifecycle step {number}")
    return match.group(0)


def landing_flow_words() -> int:
    """C4's measure: Commits and pushes, Lifecycle steps 9 and 10, and the Engineer's push lines."""
    process = (KIT / "process.md").read_text(encoding="utf-8")
    engineer = (KIT / "team" / "software-engineer.md").read_text(encoding="utf-8")
    lines = " ".join(line for line in engineer.splitlines() if re.search(r"push|pull request", line, re.I))
    return sum(len(part.split()) for part in (section(process, "Commits and pushes"),
                                               lifecycle_step(process, 9), lifecycle_step(process, 10), lines))


class BranchNameTest(unittest.TestCase):  # C1
    def test_template_branching_line(self):
        text = (KIT / "templates" / "AGENTS.md.template").read_text(encoding="utf-8")
        line = next(l for l in text.splitlines() if l.startswith("- **Branching:**"))
        for phrase in ("one branch per issue, named `issue-<n>` or `issue-<n>-<slug>`",
                       "`issue-[1-9][0-9]*(-[a-z0-9]+)*`", "a cloud session keeps its tool-given `claude/...` name",
                       "only the human merges into `main`", "Or: commit directly to `main`",
                       "#242's continue rules don't apply", "Commits and pushes"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, line)

    def test_the_grammar_through_the_guard(self):
        guard = load_guard()
        self.assertEqual(guard.ISSUE_BRANCH.pattern, "issue-[1-9][0-9]*(-[a-z0-9]+)*")
        for name in ACCEPTED:
            with self.subTest(name=name):
                self.assertTrue(guard.issue_branch_name_ok(name))
        for name in REFUSED:
            with self.subTest(name=name):
                self.assertFalse(guard.issue_branch_name_ok(name))

    def test_the_template_names_the_guards_expression(self):
        guard = load_guard()
        template = (KIT / "templates" / "AGENTS.md.template").read_text(encoding="utf-8")
        self.assertIn(guard.ISSUE_BRANCH.pattern, template)


class OneLandingFlowTest(unittest.TestCase):  # C3, C4
    GONE = ("without the opt-in", "no agent pushes or opens a pull request",
            "(the local sandbox, codespaces, opencode, codebuddy, antigravity, kiro)")

    def docs(self):
        yield KIT / "process.md"
        yield from sorted((KIT / "team").glob("*.md"))

    def test_no_per_profile_no_push_text(self):
        for path in self.docs():
            text = " ".join(path.read_text(encoding="utf-8").split()).lower()
            for phrase in self.GONE:
                with self.subTest(path=path.name, phrase=phrase):
                    self.assertNotIn(phrase, text)

    def test_the_engineer_keeps_dont_push_and_drops_the_human_push(self):
        text = (KIT / "team" / "software-engineer.md").read_text(encoding="utf-8")
        self.assertIn("Don't push. The orchestrator pushes the issue branch", text)
        self.assertNotIn("The human reviews the diff and pushes", text)

    def test_landing_flow_text_is_shorter_than_at_grooming(self):
        self.assertLess(landing_flow_words(), WORDS_AT_GROOMING)

    def test_the_changelog_gives_both_counts(self):
        text = (KIT / "CHANGELOG.md").read_text(encoding="utf-8")
        release = text.split("## Changes in 1.11", 1)[1].split("\n## ", 1)[0]
        entry = release.split("#257):", 1)[1].split("\n- **", 1)[0]
        self.assertIn(f"went from {WORDS_AT_GROOMING} to {WORDS_AFTER_257} words", entry)
        self.assertLess(WORDS_AFTER_257, WORDS_AT_GROOMING)
        for step in ("rename `AGENT_KIT_CLOUD_PUSH` to `AGENT_KIT_PUSH`", "copy `scripts/issue-close.sh`",
                     "`claude-code/settings.json`, `codebuddy/settings.json`, `opencode/opencode.json`",
                     "Antigravity's global rules from its START file", "Agent push setup"):
            with self.subTest(step=step):
                self.assertIn(step, entry)


class RulesetTest(unittest.TestCase):  # C8
    def load(self, name):
        return json.loads((RULESETS / name).read_text(encoding="utf-8"))

    NAMES = ["default-branch.json", "issue-branches.json", "other-branches.json", "tags.json"]

    def test_exactly_four_rulesets(self):  # the fourth from D-257-3
        self.assertEqual(sorted(p.name for p in RULESETS.iterdir()), self.NAMES)

    def test_no_bypass_actors_and_active(self):
        for name in self.NAMES:
            with self.subTest(name=name):
                data = self.load(name)
                self.assertEqual(data["bypass_actors"], [])
                self.assertEqual(data["enforcement"], "active")

    def test_default_branch(self):
        data = self.load("default-branch.json")
        self.assertEqual(data["target"], "branch")
        self.assertEqual(data["conditions"]["ref_name"], {"include": ["~DEFAULT_BRANCH"], "exclude": []})
        rules = {rule["type"]: rule for rule in data["rules"]}
        self.assertEqual(sorted(rules), ["deletion", "non_fast_forward", "pull_request"])
        self.assertEqual(rules["pull_request"]["parameters"]["allowed_merge_methods"], ["merge"])

    def test_other_branches(self):
        data = self.load("other-branches.json")
        self.assertEqual(data["target"], "branch")
        self.assertEqual(data["conditions"]["ref_name"]["include"], ["~ALL"])
        self.assertEqual(sorted(data["conditions"]["ref_name"]["exclude"]),
                         sorted(["~DEFAULT_BRANCH", "refs/heads/issue-*", "refs/heads/claude/*"]))
        self.assertEqual(sorted(rule["type"] for rule in data["rules"]), ["creation", "deletion", "update"])

    def test_tags(self):
        data = self.load("tags.json")
        self.assertEqual(data["target"], "tag")
        self.assertEqual(data["conditions"]["ref_name"], {"include": ["~ALL"], "exclude": []})
        self.assertEqual(sorted(rule["type"] for rule in data["rules"]), ["creation", "deletion", "update"])

    def test_issue_branches_refuse_force_push(self):  # D-257-3
        data = self.load("issue-branches.json")
        self.assertEqual(data["target"], "branch")
        self.assertEqual(data["conditions"]["ref_name"],
                         {"include": ["refs/heads/issue-*", "refs/heads/claude/*"], "exclude": []})
        self.assertEqual([rule["type"] for rule in data["rules"]], ["non_fast_forward"])

    def test_environments_names_each_ruleset_command(self):
        text = (KIT / "environments.md").read_text(encoding="utf-8")
        for name in self.NAMES:
            with self.subTest(name=name):
                self.assertIn(f"gh api --method POST repos/<owner>/<repo>/rulesets --input "
                              f"_docs/agent-kit/environments/local-sandbox/rulesets/{name}", text)


class FallbackDocTest(unittest.TestCase):  # C9
    def test_fallback_pushes_the_issue_branch(self):
        text = " ".join((KIT / "environments.md").read_text(encoding="utf-8").split())
        for phrase in ("`git fetch sandbox`", "`git diff origin/main...sandbox/<branch>`",
                       "`git push origin sandbox/<branch>:refs/heads/<branch>`", "never `main`",
                       "| Can the agent push? |"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
