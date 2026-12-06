"""agent-kit/claude-code/hooks/verify_on_stop.py measures its skip from the branch point (issue #255).

Run as the Stop hook runs it: JSON on stdin, CLAUDE_PROJECT_DIR set, cwd elsewhere.
The project's `verify` target is a stub that appends a line to a record file kept
outside the repo, so each test counts real runs (as tests/test_verify_on_stop_names.py).
The parity cases compare the hook's base() with the BASE line of agent-kit/scripts/verify.sh.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
import unittest
from unittest import mock

from kit_repo import KitTestCase, KIT

HOOK = KIT / "claude-code" / "hooks" / "verify_on_stop.py"
MAKEFILE = 'verify:\n\t@echo run >> "$(RECORD)"\n'
FAILING_MAKEFILE = 'verify:\n\t@echo run >> "$(RECORD)"\n\t@echo stub-verify-failed\n\t@exit 1\n'


def load_hook():
    spec = importlib.util.spec_from_file_location("verify_on_stop_under_test", HOOK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class StopHookCase(KitTestCase):
    def setUp(self):
        super().setUp()
        self.record = self.work / "verify-record"
        self.write(".gitignore", ".scratch/\n")
        self.write("Makefile", MAKEFILE)
        self.write("README.md", "base\n")
        self.write("src.txt", "one\n")
        self.commit_all("base")

    def stop(self, project=None):
        return self.run_cmd(
            [sys.executable, HOOK], cwd=self.work,
            env={"CLAUDE_PROJECT_DIR": str(project or self.repo), "RECORD": str(self.record)},
            stdin=json.dumps({"session_id": "s1"}))

    def runs(self):
        if not self.record.exists():
            return 0
        return len(self.record.read_text(encoding="utf-8").splitlines())

    def commit_file(self, rel, content, message="change"):
        self.write(rel, content)
        self.git("--literal-pathspecs", "add", "--", rel)
        self.git("commit", "-q", "--no-verify", "-m", message)

    def push(self, branch, at="HEAD"):
        """Make `branch` look pushed: origin/<branch> at `at`, and the branch tracking it."""
        self.git("update-ref", "refs/remotes/origin/" + branch, at)
        self.git("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        self.git("config", "branch.%s.remote" % branch, "origin")
        self.git("config", "branch.%s.merge" % branch, "refs/heads/" + branch)

    def assert_stop(self, runs):
        r = self.stop()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.runs(), runs)
        return r


class PushedBranchTest(StopHookCase):
    def test_c1_a_pushed_branch_with_a_committed_change_runs_verify(self):
        # F-223-2: the upstream equals HEAD, so the old base saw no change and skipped.
        self.git("checkout", "-q", "-b", "feature")
        self.commit_file("feature.txt", "x\n")
        self.push("feature")
        self.assert_stop(1)

    def test_c2_main_ahead_of_origin_main_runs_verify(self):
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.commit_file("src.txt", "two\n")
        self.assert_stop(1)

    def test_c2_a_pushed_branch_with_no_change_skips(self):
        self.git("checkout", "-q", "-b", "feature")
        self.push("feature")
        self.assert_stop(0)

    def test_c2_a_pushed_branch_with_only_a_markdown_change_skips(self):
        self.git("checkout", "-q", "-b", "feature")
        self.commit_file("notes.md", "x\n")
        self.push("feature")
        self.assert_stop(0)

    def test_c2_after_main_is_merged_in_the_base_is_the_new_merge_base(self):
        self.git("checkout", "-q", "-b", "feature")
        self.commit_file("notes.md", "x\n")
        self.git("checkout", "-q", "main")
        self.commit_file("main-only.txt", "from main\n")
        self.git("checkout", "-q", "feature")
        self.git("merge", "-q", "--no-edit", "--no-verify", "main")
        self.push("feature")
        self.assert_stop(0)


class FallbackTest(StopHookCase):
    def setUp(self):
        super().setUp()
        # No main branch anywhere: no local main, no origin/main, no origin/HEAD.
        self.git("branch", "-m", "main", "old-main")
        self.commit_file("src.txt", "two\n")

    def test_c3_an_upstream_equal_to_head_is_the_fallback_and_skips(self):
        self.push("old-main")
        self.assert_stop(0)

    def test_c3_an_upstream_behind_head_runs_verify(self):
        self.push("old-main", at="HEAD~1")
        self.assert_stop(1)


class FailurePathTest(StopHookCase):
    def test_c5_a_failing_verify_blocks_three_times_then_lets_the_stop(self):
        self.git("checkout", "-q", "-b", "feature")
        self.commit_file("Makefile", FAILING_MAKEFILE)
        self.push("feature")
        for attempt in (1, 2, 3):
            r = self.stop()
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn("make verify failed", r.stderr)
            self.assertIn("stub-verify-failed", r.stderr)
            self.assertEqual(self.runs(), attempt)
        r = self.stop()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("systemMessage", json.loads(r.stdout))
        self.assertEqual(self.runs(), 4)

    def test_c5_an_unborn_head_with_an_untracked_file_runs_verify(self):
        fresh = self.work / "fresh"
        fresh.mkdir()
        self.git("init", "-q", "-b", "main", cwd=fresh)
        self.write("Makefile", MAKEFILE, base=fresh)
        self.write("new.txt", "x\n", base=fresh)
        r = self.stop(project=fresh)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.runs(), 1)

    def test_c5_an_unborn_head_with_only_markdown_skips(self):
        fresh = self.work / "fresh"
        fresh.mkdir()
        self.git("init", "-q", "-b", "main", cwd=fresh)
        self.write("new.md", "x\n", base=fresh)
        r = self.stop(project=fresh)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.runs(), 0)


class BaseSelectionTest(KitTestCase):
    """C3: names that aren't commits are never handed to git; a merge base of HEAD is skipped."""

    def setUp(self):
        super().setUp()
        self.write("src.txt", "one\n")
        self.first = self.commit_all("base")
        self.hook = load_hook()

    def base(self):
        cwd = os.getcwd()
        try:
            with mock.patch.dict(os.environ, self.env, clear=True):
                os.chdir(self.repo)
                return self.hook.base()
        finally:
            os.chdir(cwd)

    def test_a_ref_that_names_no_commit_is_skipped(self):
        # origin/main names a tree, not a commit: skipped, then local main's merge base is HEAD.
        tree = self.git("rev-parse", "HEAD^{tree}").stdout.strip()
        self.git("update-ref", "refs/remotes/origin/main", tree)
        self.assertEqual(self.base(), self.first)

    def test_an_option_like_branch_name_is_never_passed_as_an_option(self):
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/--output=x")
        self.assertEqual(self.base(), self.first)
        self.assertFalse((self.repo / "x").exists())

    def test_the_result_is_a_full_commit_id(self):
        self.git("checkout", "-q", "-b", "feature")
        self.write("b.txt", "b\n")
        self.commit_all("b")
        self.assertEqual(self.base(), self.first)
        self.assertRegex(self.base(), r"^[0-9a-f]{40}$")


class ParityTest(KitTestCase):
    """C4: base() names the same commit as verify.sh's `BASE: <commit> (<reason>)` line."""

    def setUp(self):
        super().setUp()
        self.add_project()
        self.write("src.txt", "one\n")
        self.commit_all("base")
        self.hook = load_hook()

    def commit_file(self, rel, content):
        self.write(rel, content)
        self.git("--literal-pathspecs", "add", "--", rel)
        self.git("commit", "-q", "--no-verify", "-m", "change " + rel)

    def push(self, branch, at="HEAD"):
        self.git("update-ref", "refs/remotes/origin/" + branch, at)
        self.git("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        self.git("config", "branch.%s.remote" % branch, "origin")
        self.git("config", "branch.%s.merge" % branch, "refs/heads/" + branch)

    def hook_base(self):
        cwd = os.getcwd()
        try:
            with mock.patch.dict(os.environ, self.env, clear=True):
                os.chdir(self.repo)
                name = self.hook.base()
        finally:
            os.chdir(cwd)
        return self.git("rev-parse", "--verify", name + "^{commit}").stdout.strip()

    def verify_base(self):
        r = self.run_cmd(["bash", "agent-kit/scripts/verify.sh"])
        m = re.search(r"^BASE: ([0-9a-f]{40}) \(", r.stdout, re.M)
        self.assertIsNotNone(m, r.stdout)
        return m.group(1)

    def assert_parity(self):
        self.assertEqual(self.hook_base(), self.verify_base())

    def test_a_pushed_feature_branch(self):
        self.git("checkout", "-q", "-b", "feature")
        self.commit_file("feature.txt", "x\n")
        self.push("feature")
        self.assert_parity()

    def test_main_with_a_commit_origin_main_lacks(self):
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.commit_file("src.txt", "two\n")
        self.assert_parity()

    def test_no_main_branch_with_an_upstream_behind_head(self):
        self.git("branch", "-m", "main", "old-main")
        self.commit_file("src.txt", "two\n")
        self.push("old-main", at="HEAD~1")
        self.assert_parity()

    def test_a_detached_head_with_no_upstream(self):
        self.commit_file("src.txt", "two\n")
        self.git("checkout", "-q", "--detach")
        self.assert_parity()

    def test_origin_head_naming_the_default_branch(self):
        self.git("update-ref", "refs/remotes/origin/trunk", "HEAD")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        self.commit_file("src.txt", "two\n")
        self.assert_parity()


if __name__ == "__main__":
    unittest.main()
