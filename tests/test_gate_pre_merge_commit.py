"""Behaviour tests for agent-kit/githooks/pre-merge-commit.

The kit's hooks are installed the way `make hooks` installs them, then a merge is
run the way git runs it: `git merge --no-ff` on a diverged history records a merge
commit and runs pre-merge-commit. Setup commits skip the hook (--no-verify), so each
case tests only the merge.
"""
from __future__ import annotations

import shutil
import unittest

from kit_repo import KIT, KitTestCase


class PreMergeCommitCase(KitTestCase):
    def setUp(self):
        super().setUp()
        self.add_project()
        self.write("README.md")
        self.commit_all("setup")
        # Install into .git/hooks (as test_gate_pre_commit.py does) so the hooks
        # are not staged by the setup commits; install-hooks.sh has its own test.
        for name in ("pre-commit", "pre-merge-commit"):
            dst = self.repo / ".git" / "hooks" / name
            shutil.copyfile(KIT / "githooks" / name, dst)
            dst.chmod(0o755)

    def head(self):
        return self.git("rev-parse", "HEAD").stdout.strip()

    def diverge(self, branch, branch_path, branch_text="branch\n", main_path="main.txt"):
        """Branch off and commit branch_path there; commit a different file on main."""
        self.git("checkout", "-q", "-b", branch)
        self.write(branch_path, branch_text)
        self.commit_all("branch change")
        self.git("checkout", "-q", "main")
        self.write(main_path, "main\n")
        self.commit_all("main change")

    def merge(self, branch, *extra, approved=None):
        env = {} if approved is None else {"HUMAN_APPROVED": approved}
        return self.git("merge", *extra, "-m", "merge " + branch, branch, env=env, check=False)

    def refused(self, r, *names, merge_message=True):
        self.assertNotEqual(r.returncode, 0, r.stderr)
        self.assertIn("human approval", r.stderr)
        if merge_message:
            self.assertIn("the merge was refused and is still in progress", r.stderr)
            self.assertIn("git merge --abort", r.stderr)
        for name in names:
            self.assertIn(name, r.stderr)


class RefusedMergeTest(PreMergeCommitCase):
    def test_a_protected_change_in_an_unapproved_merge_is_refused_and_left_in_progress(self):
        self.diverge("feature", "docs/guide.md")
        before = self.head()

        r = self.merge("feature", "--no-ff")

        self.refused(r, "docs/guide.md")
        self.assertEqual(self.head(), before, "a refused merge must not move HEAD")
        self.assertNotEqual(self.git("rev-parse", "HEAD^2", check=False).returncode, 0,
                            "a refused merge must not create a merge commit")
        self.assertEqual(self.git("rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode, 0,
                         "the refused merge is left in progress, with MERGE_HEAD")
        self.assertIn("docs/guide.md", self.git("status", "--porcelain").stdout)

        self.git("merge", "--abort")

        self.assertEqual(self.head(), before, "merge --abort restores HEAD")
        self.assertEqual(self.git("status", "--porcelain").stdout, "", "merge --abort restores the tree")
        self.assertNotEqual(self.git("rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode, 0,
                            "merge --abort clears MERGE_HEAD")
        self.assertFalse((self.repo / "docs" / "guide.md").exists())

    def test_the_advised_approved_commit_completes_the_refused_merge(self):
        self.diverge("feature", "docs/guide.md")
        before = self.head()

        r = self.merge("feature", "--no-ff")

        self.refused(r, "docs/guide.md")
        self.assertIn("HUMAN_APPROVED=1 git commit --no-edit", r.stderr,
                      "the message must name the command that completes the merge")

        done = self.git("commit", "--no-edit", env={"HUMAN_APPROVED": "1"}, check=False)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD^2", check=False).returncode, 0,
                         "the advised approved commit created a merge commit")
        self.assertEqual(self.git("rev-parse", "HEAD^1").stdout.strip(), before,
                         "the first parent is the pre-merge HEAD")
        self.assertEqual((self.repo / "docs" / "guide.md").read_text(encoding="utf-8"), "branch\n")
        self.assertNotEqual(self.git("rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode, 0,
                            "the commit concluded the merge")

    def test_a_repo_root_protected_path_in_the_merge_is_refused(self):
        for name in (".githooks/x", ".github/x"):
            with self.subTest(name=name):
                branch = "feature-root-" + name.replace("/", "-").replace(".", "")
                self.diverge(branch, name, main_path="main-" + branch + ".txt")
                before = self.head()
                r = self.merge(branch, "--no-ff")
                self.refused(r, name)
                self.assertEqual(self.head(), before)
                self.git("merge", "--abort")

    def test_the_merge_is_refused_without_approval_even_after_a_no_commit_merge(self):
        self.diverge("feature", "docs/guide.md")

        r = self.merge("feature", "--no-ff", "--no-commit")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.git("rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode, 0)

        self.refused(self.try_commit(), "docs/guide.md", merge_message=False)
        self.assertEqual(self.git("rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode, 0)

        self.assertEqual(self.try_commit(approved="1").returncode, 0, "an approved commit completes the merge")
        self.assertEqual(self.git("rev-parse", "HEAD^2", check=False).returncode, 0)
        self.assertEqual((self.repo / "docs" / "guide.md").read_text(encoding="utf-8"), "branch\n")


class ApprovedMergeTest(PreMergeCommitCase):
    def test_a_protected_change_is_accepted_with_approval(self):
        self.diverge("feature", "docs/guide.md")

        r = self.merge("feature", "--no-ff", approved="1")

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.git("rev-parse", "-q", "--verify", "HEAD^2", check=False).returncode, 0,
                         "the merge created a merge commit")
        self.assertEqual((self.repo / "docs" / "guide.md").read_text(encoding="utf-8"), "branch\n")


class ControlMergeTest(PreMergeCommitCase):
    def test_a_merge_without_protected_changes_is_allowed_without_approval(self):
        self.diverge("feature", "feature.txt")

        r = self.merge("feature", "--no-ff")

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.git("rev-parse", "-q", "--verify", "HEAD^2", check=False).returncode, 0)
        self.assertEqual((self.repo / "feature.txt").read_text(encoding="utf-8"), "branch\n")

    def test_a_fast_forward_merge_of_a_protected_change_is_not_gated(self):
        # Documented gap (#58): no commit is recorded, so no hook runs. If a later
        # decision gates fast-forwards, this test fails visibly.
        self.git("checkout", "-q", "-b", "feature")
        self.write("docs/guide.md", "branch\n")
        self.commit_all("branch protected")
        self.git("checkout", "-q", "main")

        r = self.merge("feature", "--ff-only")

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotEqual(self.git("rev-parse", "HEAD^2", check=False).returncode, 0,
                            "a fast-forward creates no merge commit")
        self.assertEqual((self.repo / "docs" / "guide.md").read_text(encoding="utf-8"), "branch\n")


if __name__ == "__main__":
    unittest.main()
