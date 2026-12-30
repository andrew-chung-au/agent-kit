"""Pins the Claude Code PM and QA role definitions (issue #28).

The PM may use the Edit tool (limited to .scratch/ by role text only, not by a
hook); NotebookEdit stays disallowed. QA keeps both disallowed. The OpenCode PM
keeps edits denied except under .scratch/.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

AGENTS = Path(__file__).resolve().parent.parent / "agent-kit"


def front_matter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, flags=re.DOTALL)
    if match is None:
        raise AssertionError(f"{path} has no front matter")
    fields = {}
    for line in match.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields


ARTIFACT_TOOLS = ("Artifact", "ArtifactComments", "ArtifactData")


def disallowed(role: str) -> list:
    fields = front_matter(AGENTS / "claude-code" / "agents" / f"{role}.md")
    return [t.strip() for t in fields.get("disallowedTools", "").split(",") if t.strip()]


class RoleDefinitionTest(unittest.TestCase):
    def test_pm_may_edit_but_not_edit_notebooks(self):
        tools = disallowed("pm")
        self.assertNotIn("Edit", tools)
        self.assertIn("NotebookEdit", tools)

    def test_qa_cannot_edit_or_edit_notebooks(self):
        tools = disallowed("qa-engineer")
        self.assertIn("Edit", tools)
        self.assertIn("NotebookEdit", tools)

    def test_no_claude_code_role_may_use_the_artifact_tools(self):  # #269 C18
        # The definition is pinned here; Claude Code applies disallowedTools when it launches
        # the subagent, and no test can launch one.
        for path in self.six_files():
            with self.subTest(path=str(path.relative_to(AGENTS.parent))):
                self.assertEqual(self.missing_artifact_tools(path.read_text(encoding="utf-8")), [])

    def test_the_artifact_check_refuses_a_copy_with_one_tool_removed(self):  # #269 C18
        for path in self.six_files():
            text = path.read_text(encoding="utf-8")
            for tool in ARTIFACT_TOOLS:
                with self.subTest(path=str(path.relative_to(AGENTS.parent)), removed=tool):
                    # ", ArtifactComments" must go whole: "Artifact" alone is a prefix of the others.
                    broken = re.sub(r"(?m)^(disallowedTools:.*?)\b%s\b(,\s*)?" % tool, r"\1", text)
                    self.assertNotEqual(broken, text)
                    self.assertEqual(self.missing_artifact_tools(broken), [tool])

    def test_edit_stays_denied_for_qa_and_allowed_for_the_pm(self):  # #269 C18
        for base in (AGENTS / "claude-code" / "agents", AGENTS.parent / ".claude" / "agents"):
            with self.subTest(base=str(base.relative_to(AGENTS.parent))):
                self.assertIn("Edit", self.tools_of(base / "qa-engineer.md"))
                self.assertNotIn("Edit", self.tools_of(base / "pm.md"))

    def test_the_other_roles_keep_what_they_denied(self):  # #269 C18
        for base in (AGENTS / "claude-code" / "agents", AGENTS.parent / ".claude" / "agents"):
            for role in ("pm", "qa-engineer"):
                with self.subTest(base=str(base.relative_to(AGENTS.parent)), role=role):
                    self.assertIn("NotebookEdit", self.tools_of(base / f"{role}.md"))

    @staticmethod
    def six_files():
        return [base / f"{role}.md"
                for base in (AGENTS / "claude-code" / "agents", AGENTS.parent / ".claude" / "agents")
                for role in ROLES]

    @staticmethod
    def tools_of(path: Path) -> list:
        fields = front_matter(path)
        return [t.strip() for t in fields.get("disallowedTools", "").split(",") if t.strip()]

    @classmethod
    def missing_artifact_tools(cls, text: str) -> list:
        match = re.search(r"(?m)^disallowedTools:(.*)$", text)
        listed = [t.strip() for t in match.group(1).split(",")] if match else []
        return [t for t in ARTIFACT_TOOLS if t not in listed]

    def test_pm_text_limits_writes_to_scratch(self):
        text = (AGENTS / "claude-code" / "agents" / "pm.md").read_text(encoding="utf-8")
        self.assertIn("edit only under `.scratch/`", text)

    def test_opencode_pm_edits_only_under_scratch(self):
        text = (AGENTS / "opencode" / "agents" / "pm.md").read_text(encoding="utf-8")
        self.assertRegex(text, r'"\*": deny\n\s+"\.scratch/\*": allow')


# Tool layers with role prompts (#198 ruling). Adding a layer is one line here.
LAYERS = ("claude-code", "opencode", "codebuddy", "antigravity")
ROLES = ("pm", "software-engineer", "qa-engineer")
POINTER = re.compile(r"Read `_docs/agent-kit/team/([a-z-]+\.md)` and follow it\.")


class LayersInStepTest(unittest.TestCase):
    def test_every_layer_points_each_role_at_its_own_team_file(self):
        for layer in LAYERS:
            for role in ROLES:
                with self.subTest(layer=layer, role=role):
                    text = (AGENTS / layer / "agents" / f"{role}.md").read_text(encoding="utf-8")
                    self.assertEqual(POINTER.findall(text), [f"{role}.md"])

    def test_the_team_files_name_the_role_return(self):
        # The return format lives in the team files, so no prompt needs its own line.
        for role in ROLES:
            text = " ".join((AGENTS / "team" / f"{role}.md").read_text(encoding="utf-8").split())
            with self.subTest(role=role):
                self.assertIn("the role return of `_docs/agent-kit/procedures/formats.md`, Role return", text)


if __name__ == "__main__":
    unittest.main()
