"""Pins the properties of agent-kit/templates/ci-verify.yml.template (issue #1)
and of this repository's own workflow, .github/workflows/verify.yml (#266).

The template is the kit's pattern for a CI backstop that runs the weakened-test
check against a real base. The repository's workflow follows it with the same
problems() check: full history, the template's BASE expression, exactly
`contents: read`, no write permission, no `secrets.` reference, and both
triggers. Comments are ignored, because the template's comments mention secrets
in order to forbid them.
"""
from __future__ import annotations

import re
import unittest

from kit_repo import KIT, REPO

TEMPLATE = KIT / "templates" / "ci-verify.yml.template"
WORKFLOW = REPO / ".github" / "workflows" / "verify.yml"
BASE_RUN = ("make verify BASE=\"${{ github.event_name == 'pull_request' && "
            "format('origin/{0}', github.base_ref) || github.event.before }}\"")


def code_lines(text):
    return [re.sub(r"\s+#.*$", "", ln) for ln in text.splitlines() if not ln.lstrip().startswith("#")]


def problems(text):
    code = "\n".join(code_lines(text))
    found = []
    if not re.search(r"^\s+fetch-depth: 0\s*$", code, re.M):
        found.append("checkout has no fetch-depth: 0")
    if BASE_RUN not in code:
        found.append("verify step does not pass the template's BASE expression")
    if not re.search(r"^permissions:\n  contents: read\s*$", code, re.M):
        found.append("permissions is not exactly contents: read")
    if re.search(r"(:\s*write\b|write-all)", code):
        found.append("a write permission is present")
    if "secrets." in code:
        found.append("a secrets. reference is present")
    return found


class CiTemplateTest(unittest.TestCase):
    def setUp(self):
        self.text = TEMPLATE.read_text(encoding="utf-8")

    def test_the_template_keeps_its_properties(self):
        self.assertEqual(problems(self.text), [])

    def test_the_template_triggers_on_push_and_pull_request(self):
        code = "\n".join(code_lines(self.text))
        self.assertRegex(code, r"(?m)^on:\n  push:")
        self.assertRegex(code, r"(?m)^  pull_request:")

    def test_a_missing_fetch_depth_is_refused(self):
        self.assertIn("checkout has no fetch-depth: 0", problems(self.text.replace("fetch-depth: 0", "fetch-depth: 1")))

    def test_a_missing_base_is_refused(self):
        self.assertTrue(problems(self.text.replace("BASE=", "NOBASE=")))

    def test_a_wider_permission_is_refused(self):
        wider = self.text.replace("contents: read", "contents: write")
        found = problems(wider)
        self.assertIn("permissions is not exactly contents: read", found)
        self.assertIn("a write permission is present", found)

    def test_a_secrets_reference_is_refused(self):
        bad = self.text + "      - run: echo ${{ secrets.TOKEN }}\n"
        self.assertIn("a secrets. reference is present", problems(bad))

    def test_a_secrets_mention_in_a_comment_is_not_a_reference(self):
        self.assertIn("secrets.", self.text)  # the template's own comment
        self.assertNotIn("a secrets. reference is present", problems(self.text))


def triggers(text):
    """The workflow's event names, from `on: [a, b]` or a block `on:` with two-space keys."""
    code = "\n".join(code_lines(text))
    flow = re.search(r"(?m)^on:\s*\[([^\]]*)\]\s*$", code)
    if flow:
        return {name.strip() for name in flow.group(1).split(",") if name.strip()}
    block = re.search(r"(?m)^on:\s*\n((?:  .*\n?)+)", code)
    if block:
        return set(re.findall(r"(?m)^  ([A-Za-z_]+):", block.group(1)))
    return set()


class RepoWorkflowTest(unittest.TestCase):
    """This repository's own CI workflow keeps the template's properties (#266)."""

    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def test_the_workflow_keeps_the_template_properties(self):
        self.assertEqual(problems(self.text), [])

    def test_the_workflow_triggers_on_push_and_pull_request(self):
        self.assertTrue({"push", "pull_request"} <= triggers(self.text), triggers(self.text))

    def test_the_trigger_reader_reads_both_yaml_forms(self):
        self.assertEqual(triggers("on: [push, pull_request]\n"), {"push", "pull_request"})
        self.assertEqual(triggers("on:\n  push:\n    paths: ['x/**']\n  pull_request:\njobs:\n"),
                         {"push", "pull_request"})
        self.assertEqual(triggers("on: [push]\n"), {"push"})

    def test_a_shallow_checkout_is_refused(self):
        self.assertIn("fetch-depth: 0", self.text)
        shallow = self.text.replace("fetch-depth: 0", "fetch-depth: 1")
        self.assertIn("checkout has no fetch-depth: 0", problems(shallow))

    def test_a_verify_line_without_base_is_refused(self):
        no_base = self.text.replace(BASE_RUN, "make verify")
        self.assertNotEqual(no_base, self.text)
        self.assertIn("verify step does not pass the template's BASE expression", problems(no_base))

    def test_a_wider_permission_is_refused(self):
        found = problems(self.text.replace("contents: read", "contents: write"))
        self.assertIn("permissions is not exactly contents: read", found)
        self.assertIn("a write permission is present", found)

    def test_a_secrets_reference_is_refused(self):
        bad = self.text + "      - run: echo ${{ secrets.TOKEN }}\n"
        self.assertIn("a secrets. reference is present", problems(bad))

    def test_a_dropped_trigger_is_refused(self):
        one = self.text.replace("on: [push, pull_request]", "on: [push]")
        self.assertNotEqual(one, self.text)
        self.assertFalse({"push", "pull_request"} <= triggers(one))


if __name__ == "__main__":
    unittest.main()
