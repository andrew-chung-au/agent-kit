"""Behaviour tests for agent-kit/githooks/pre-commit and scripts/check-staged.sh.

The hook is installed in a throwaway repo and run the way `git commit` runs it.
Plain names only here; names git quotes are in test_gate_check_staged_names.py
and test_gate_pre_commit_names.py.
"""
from __future__ import annotations

import unittest

from kit_repo import KitTestCase

ROOT_PROTECTED = (
    ".githooks/pre-commit",
    ".github/workflows/ci.yml",
    ".devcontainer/devcontainer.json",
    ".devcontainer.json",
    ".vscode/settings.json",
    ".envrc",
    ".gitmodules",
)


class RootProjectCase(KitTestCase):
    def setUp(self):
        super().setUp()
        self.add_project()
        self.write("README.md")
        self.commit_all()
        self.install_precommit()

    def refused(self, r, *names):
        self.assertNotEqual(r.returncode, 0, r.stderr)
        for name in names:
            self.assertIn(name, r.stderr)

    def accepted(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)


class ForbiddenTest(RootProjectCase):
    def test_forbidden_files_are_refused_with_the_path_named(self):
        for name in (".env", "config/.env.local", "data.db", "a.pem"):
            with self.subTest(name=name):
                self.write(name)
                self.stage(name)
                self.refused(self.try_commit(), name)
                self.unstage_all()

    def test_forbidden_is_refused_even_with_approval(self):
        self.write("a.pem")
        self.stage("a.pem")
        self.refused(self.try_commit(approved="1"), "a.pem")

    def test_env_example_is_allowed(self):
        for name in (".env.example", "config/.env.example"):
            with self.subTest(name=name):
                self.write(name)
                self.stage(name)
                self.accepted(self.try_commit())

    def test_deleting_a_committed_forbidden_file_is_accepted(self):
        self.write("data.db")
        self.git("add", "--force", "data.db")
        self.git("commit", "-q", "--no-verify", "-m", "committed before the hook existed")
        self.git("rm", "-q", "data.db")
        self.accepted(self.try_commit())


class ProtectedTest(RootProjectCase):
    def test_protected_change_is_refused_without_approval(self):
        self.write("docs/guide.md")
        self.stage("docs/guide.md")
        self.refused(self.try_commit(), "docs/guide.md")

    def test_protected_change_is_accepted_with_approval(self):
        self.write("docs/guide.md")
        self.stage("docs/guide.md")
        self.accepted(self.try_commit(approved="1"))

    def test_only_the_exact_value_1_approves(self):
        for value in ("0", "yes", "true", "11", ""):
            with self.subTest(value=value):
                self.write("docs/guide.md")
                self.stage("docs/guide.md")
                self.refused(self.try_commit(approved=value), "docs/guide.md")
                self.unstage_all()

    def test_a_rename_of_a_protected_file_is_refused_without_approval(self):
        self.write("docs/guide.md")
        self.commit_all("add protected file")
        self.git("mv", "docs/guide.md", "notes.md")
        self.refused(self.try_commit(), "docs/guide.md")
        self.accepted(self.try_commit(approved="1"))

    def test_a_rename_into_a_protected_path_is_refused_without_approval(self):
        self.write("notes.md")
        self.commit_all("add file")
        (self.repo / "docs").mkdir()
        self.git("mv", "notes.md", "docs/notes.md")
        self.refused(self.try_commit(), "docs/notes.md")


class HeadConfTest(RootProjectCase):
    """#327 C1: the protected list and the project folders come from HEAD, not the working tree."""

    def each_shape(self, prepare):
        prepare()
        self.write("docs/guide.md")
        self.stage("docs/guide.md")
        self.refused(self.try_commit(), "docs/guide.md")
        self.accepted(self.try_commit(approved="1"))

    def test_an_unstaged_edit_that_empties_protected(self):
        def prepare():
            conf = self.repo / "agent-kit.conf"
            conf.write_text(conf.read_text(encoding="utf-8") + "PROTECTED=( )\n", encoding="utf-8")
        self.each_shape(prepare)

    def test_a_moved_conf(self):
        self.each_shape(lambda: (self.repo / "agent-kit.conf").rename(self.repo / "moved.conf"))

    def test_a_second_conf_in_a_subfolder(self):
        self.each_shape(lambda: self.add_project("docs", conf='KIT_DIR="agent-kit"\nPROTECTED=( )\n'))

    def test_a_second_conf_does_not_stop_the_forbidden_check_of_the_real_project(self):
        self.add_project("docs", conf='KIT_DIR="agent-kit"\nFORBIDDEN=( )\nPROTECTED=( )\n')
        self.write("docs/a.pem")
        self.stage("docs/a.pem")
        self.refused(self.try_commit(approved="1"), "docs/a.pem")

    def test_a_deleted_conf_is_still_refused(self):  # C2, next to the existing deletion tests of test_gate_commit_msg.py
        self.git("rm", "-q", "agent-kit.conf")
        self.refused(self.try_commit(), "agent-kit.conf")
        self.accepted(self.try_commit(approved="1"))


class FirstCommitTest(KitTestCase):
    """#327 C3: with no HEAD the working tree's agent-kit.conf is read, as before."""

    def setUp(self):
        super().setUp()
        self.add_project()
        self.install_precommit()
        self.write("docs/guide.md")

    def test_a_first_commit_of_a_protected_file_needs_approval(self):
        self.stage("docs/guide.md")
        r = self.try_commit()
        self.assertNotEqual(r.returncode, 0, r.stderr)
        self.assertIn("docs/guide.md", r.stderr)
        self.assertEqual(self.try_commit(approved="1").returncode, 0)

    def test_a_first_commit_is_judged_by_the_working_tree_conf(self):
        (self.repo / "agent-kit.conf").write_text('KIT_DIR="agent-kit"\nPROTECTED=( )\n', encoding="utf-8")
        self.stage("docs/guide.md")
        r = self.try_commit()
        self.assertEqual(r.returncode, 0, r.stderr)


class NestedHeadConfTest(KitTestCase):
    """#327 F-327-1: a project in a subfolder is judged by the agent-kit.conf HEAD holds at that path."""

    PATHS = ("proj/AGENTS.md", "proj/docs/guide.md", "proj/protected/live.txt")

    def setUp(self):
        super().setUp()
        self.write("README.md")
        self.add_project("proj")
        self.commit_all()
        self.install_precommit()

    def empty_protected(self, base=None):
        conf = (base or self.repo) / "proj" / "agent-kit.conf"
        conf.write_text(conf.read_text(encoding="utf-8") + "PROTECTED=( )\n", encoding="utf-8")

    def check_each_path(self, base=None, edit=False):
        for name in self.PATHS:
            with self.subTest(name=name):  # a sub-case resets the repo, so the edit is made inside it
                if edit:
                    self.empty_protected(base)
                self.write(name, "changed\n", base=base)
                self.git("add", "--", name, cwd=base)
                r = self.git("commit", "-q", "-m", "change", cwd=base, check=False)
                self.assertNotEqual(r.returncode, 0, r.stderr)
                self.assertIn("  " + name.removeprefix("proj/") + "\n", r.stderr)  # listed relative to the project
                r = self.git("commit", "-q", "-m", "change", cwd=base, env={"HUMAN_APPROVED": "1"}, check=False)
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_control_with_no_edit(self):
        self.check_each_path()

    def test_an_unstaged_edit_that_empties_protected(self):
        self.check_each_path(edit=True)

    def test_an_unstaged_edit_in_a_linked_worktree(self):
        tree = self.work / "tree"
        self.git("worktree", "add", "-q", "-b", "other", str(tree))
        self.check_each_path(tree, edit=True)


class NewlineFolderTest(KitTestCase):
    """#327 F-327-7: a staged folder name holding a newline must not make another folder look conf-less."""

    def setUp(self):
        super().setUp()
        self.write("README.md")
        self.add_project()
        self.add_project("sub", conf='KIT_DIR="agent-kit"\nFORBIDDEN=( )\nPROTECTED=( \'*.secretx\' )\n')
        self.commit_all()
        self.install_precommit()

    # PROTECTED, not FORBIDDEN: a forbidden path is refused even with approval, and the case needs both answers.
    def test_the_conf_of_sub_still_applies_beside_a_folder_named_a_newline_sub(self):
        self.write("a\nsub/f.txt")
        self.write("sub/data.secretx")
        self.stage("a\nsub/f.txt", "sub/data.secretx")
        r = self.try_commit()
        self.assertNotEqual(r.returncode, 0, r.stderr)
        self.assertIn("data.secretx", r.stderr)
        r = self.try_commit(approved="1")
        self.assertEqual(r.returncode, 0, r.stderr)


class HandSetGitDirTest(RootProjectCase):
    """#327 C4: a GIT_DIR set by hand with no work tree is refused; git's own export is not."""

    def test_a_commit_from_a_subfolder_is_refused(self):
        sub = self.repo / "notes"
        sub.mkdir()
        self.write("docs/guide.md", base=sub)
        env = {"GIT_DIR": str(self.repo / ".git")}
        self.git("add", "docs/guide.md", cwd=sub, env=env)
        before = self.git("rev-parse", "HEAD").stdout
        r = self.git("commit", "-q", "-m", "change", cwd=sub, env=env, check=False)
        self.refused(r, "GIT_DIR")
        self.assertEqual(self.git("rev-parse", "HEAD").stdout, before, "a refused commit moved HEAD")

    def test_the_same_commit_without_git_dir_a_work_tree_and_a_linked_worktree(self):
        self.write("docs/guide.md")
        self.stage("docs/guide.md")
        self.refused(self.try_commit(), "docs/guide.md")
        self.accepted(self.try_commit(approved="1"))
        tree = self.work / "tree"
        self.git("worktree", "add", "-q", "-b", "other", str(tree))
        self.write("docs/guide.md", "changed\n", base=tree)
        self.git("add", "docs/guide.md", cwd=tree)
        r = self.git("commit", "-q", "-m", "change", cwd=tree, check=False)
        self.refused(r, "docs/guide.md")
        r = self.git("commit", "-q", "-m", "change", cwd=tree, env={"HUMAN_APPROVED": "1"}, check=False)
        self.accepted(r)
        self.write("docs/guide.md", "again\n")
        self.stage("docs/guide.md")
        env = {"GIT_DIR": str(self.repo / ".git"), "GIT_WORK_TREE": str(self.repo)}
        self.accepted(self.git("commit", "-q", "-m", "change", env={**env, "HUMAN_APPROVED": "1"}, check=False))


class RepoRootProtectionTest(RootProjectCase):
    def test_each_root_path_is_refused_without_approval_and_accepted_with_it(self):
        for name in ROOT_PROTECTED:
            with self.subTest(name=name):
                self.write(name)
                self.stage(name)
                self.refused(self.try_commit(), name)
                self.accepted(self.try_commit(approved="1"))

    def test_root_protection_needs_the_exact_value_1(self):
        for value in ("0", "yes", ""):
            with self.subTest(value=value):
                self.write(".github/workflows/ci.yml")
                self.stage(".github/workflows/ci.yml")
                self.refused(self.try_commit(approved=value), ".github/workflows/ci.yml")

    def test_a_lookalike_root_path_is_not_protected(self):
        for name in (".githubx/a.yml", ".envrc.bak", ".vscodex/a.json", "sub/.github/a.yml"):
            with self.subTest(name=name):
                self.write(name)
                self.stage(name)
                self.accepted(self.try_commit())


class OtherChecksTest(RootProjectCase):
    def test_whitespace_error_in_staged_content_is_refused(self):
        self.write("notes.txt", "trailing space \n")
        self.stage("notes.txt")
        r = self.try_commit()
        self.refused(r)
        self.assertIn("whitespace", r.stderr)

    def test_clean_change_is_accepted(self):
        self.write("notes.txt", "clean\n")
        self.stage("notes.txt")
        self.accepted(self.try_commit())


class ProjectsTest(KitTestCase):
    def setUp(self):
        super().setUp()
        self.write("README.md")

    def test_folder_without_agent_kit_conf_is_left_alone(self):
        self.add_project("proj")
        self.commit_all()
        self.install_precommit()
        self.write("other/a.pem")
        self.write("other/docs/a.md")
        self.stage("other/a.pem", "other/docs/a.md")
        self.assertEqual(self.try_commit().returncode, 0)

    def test_conf_without_check_staged_script_is_refused(self):
        self.add_project("proj", with_scripts=False)
        self.commit_all()
        self.install_precommit()
        self.write("proj/notes.txt")
        self.stage("proj/notes.txt")
        r = self.try_commit()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("has agent-kit.conf but no agent-kit/scripts/check-staged.sh", r.stderr)

    def test_only_the_touched_projects_patterns_apply(self):
        conf_a = 'KIT_DIR="agent-kit"\nFORBIDDEN=( \'*.aaa\' )\nPROTECTED=( )\n'
        conf_b = 'KIT_DIR="agent-kit"\nFORBIDDEN=( \'*.bbb\' )\nPROTECTED=( )\n'
        self.add_project("a", conf=conf_a)
        self.add_project("b", conf=conf_b)
        self.commit_all()
        self.install_precommit()
        cases = (("a/x.aaa", False), ("a/x.bbb", True), ("b/x.bbb", False), ("b/x.aaa", True))
        for name, ok in cases:
            with self.subTest(name=name):
                self.write(name)
                self.stage(name)
                r = self.try_commit()
                if ok:
                    self.assertEqual(r.returncode, 0, r.stderr)
                else:
                    self.assertNotEqual(r.returncode, 0)
                    self.assertIn("x.", r.stderr)
                    self.unstage_all()

    def test_nearest_project_wins_for_a_nested_project(self):
        self.add_project(".", conf='KIT_DIR="agent-kit"\nFORBIDDEN=( \'*.rootonly\' )\nPROTECTED=( )\n')
        self.add_project("proj", conf='KIT_DIR="agent-kit"\nFORBIDDEN=( \'*.projonly\' )\nPROTECTED=( )\n')
        self.commit_all()
        self.install_precommit()
        self.write("proj/a.rootonly")
        self.stage("proj/a.rootonly")
        self.assertEqual(self.try_commit().returncode, 0)
        self.write("proj/a.projonly")
        self.stage("proj/a.projonly")
        self.assertNotEqual(self.try_commit().returncode, 0)


if __name__ == "__main__":
    unittest.main()
