"""Behaviour tests for agent-kit/scripts/verify.sh.

Run as `bash agent-kit/scripts/verify.sh <BASE>` in a throwaway repo with a base
commit, then a second commit holding the change under test.

The skip and focus markers the script looks for are built from pieces below, so
this file does not itself contain them (verify.sh reads added lines in test
files, this one included).
"""
from __future__ import annotations

import unittest

from kit_repo import KitTestCase

ZERO = "0" * 40
SKIPS = {
    "unittest": "@unittest" + ".sk" + "ip('later')\n",
    "pytest": "@pytest.mark" + ".skip\n",
    "focus": "describe" + ".on" + "ly('a', fn)\n",
    "go": "t" + ".Skip(\"later\")\n",
}
BASE_TEST = "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_a(self):\n        assert 1 == 1\n        assert 2 == 2\n"


class VerifyCase(KitTestCase):
    def setUp(self):
        super().setUp()
        self.add_project()
        self.write("tests/test_a.py", BASE_TEST)
        self.write("src.txt", "one\n")
        self.base = self.commit_all("base")

    def conf(self, **settings):
        text = "".join('%s="%s"\n' % (k, v) for k, v in settings.items())
        self.write("agent-kit.conf",
                   'KIT_DIR="agent-kit"\nLINT_CMD=""\nTYPECHECK_CMD=""\nTEST_FILES=( \'tests/*\' )\n' + text)
        self.git("add", "agent-kit.conf")
        self.git("commit", "-q", "--no-verify", "-m", "conf")

    def verify(self, base=None):
        args = ["bash", "agent-kit/scripts/verify.sh"]
        if base is not None:
            args.append(base)
        return self.run_cmd(args)

    def change(self, rel, content, message="change"):
        self.write(rel, content)
        self.git("--literal-pathspecs", "add", "--", rel)
        self.git("commit", "-q", "--no-verify", "-m", message)


class OutcomeTest(VerifyCase):
    def test_a_clean_change_passes(self):
        self.change("src.txt", "two\n")
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("VERIFY: PASS", r.stdout)
        self.assertNotIn("WARNINGS", r.stdout)

    def test_a_failing_test_command_fails(self):
        self.conf(TEST_CMD="false")
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("FAIL: Tests", r.stdout)

    def test_a_passing_test_command_is_run(self):
        self.conf(TEST_CMD="echo ran-the-tests")
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("ran-the-tests", r.stdout)

    def test_an_empty_test_command_passes_with_a_warning(self):
        self.conf(TEST_CMD="")
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("WARN: no TEST_CMD", r.stdout)
        self.assertIn("PASS WITH WARNINGS", r.stdout)

    def test_a_whitespace_error_fails(self):
        self.conf(TEST_CMD="true")
        self.change("src.txt", "trailing space \n")
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("FAIL: whitespace errors", r.stdout)

    def test_a_deleted_test_file_fails(self):
        self.conf(TEST_CMD="true")
        self.git("rm", "-q", "tests/test_a.py")
        self.git("commit", "-q", "--no-verify", "-m", "delete")
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("FAIL: test files deleted", r.stdout)
        self.assertIn("  tests/test_a.py\n", r.stdout)

    def test_each_skip_or_focus_marker_fails(self):
        self.conf(TEST_CMD="true")
        self.slate_ref = self.git("rev-parse", "HEAD").stdout.strip()
        for label, line in SKIPS.items():
            with self.subTest(marker=label):
                self.change("tests/test_a.py", BASE_TEST + line, "add " + label)
                r = self.verify(self.base)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("FAIL: skip, xfail or focus markers added", r.stdout)

    def test_removed_assert_lines_warn_but_pass(self):
        self.conf(TEST_CMD="true")
        self.change("tests/test_a.py", BASE_TEST.replace("        assert 2 == 2\n", ""))
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("WARN: assertions removed or rewritten", r.stdout)
        self.assertIn("PASS WITH WARNINGS", r.stdout)

    def test_a_changed_test_file_without_weakening_passes(self):
        self.conf(TEST_CMD="true")
        self.change("tests/test_a.py", BASE_TEST + "        assert 3 == 3\n")
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("VERIFY: PASS", r.stdout)


class BaseTest(VerifyCase):
    def test_a_pushed_branch_compares_against_its_merge_base_with_main(self):
        # A pushed branch whose upstream equals HEAD used to compare HEAD with itself,
        # hiding a removed assertion. The default base is the branch point with main.
        self.conf(TEST_CMD="true")
        self.git("checkout", "-q", "-b", "feature")
        self.change("tests/test_a.py", BASE_TEST.replace("        assert 2 == 2\n", ""))
        self.git("update-ref", "refs/remotes/origin/feature", "HEAD")
        self.git("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        self.git("config", "branch.feature.remote", "origin")
        self.git("config", "branch.feature.merge", "refs/heads/feature")
        r = self.verify()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("BASE:", r.stdout)
        self.assertIn("merge base with", r.stdout)
        self.assertIn("main", r.stdout)
        self.assertIn("WARN: assertions removed or rewritten", r.stdout)
        self.assertNotIn("No test files changed.", r.stdout)

    def test_no_main_branch_falls_back_to_upstream_and_says_it_covers_no_change(self):
        self.conf(TEST_CMD="true")
        self.git("branch", "-m", "main", "old-main")
        self.git("update-ref", "refs/remotes/origin/old-main", "HEAD")
        self.git("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        self.git("config", "branch.old-main.remote", "origin")
        self.git("config", "branch.old-main.merge", "refs/heads/old-main")
        r = self.verify()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("BASE:", r.stdout)
        self.assertIn("upstream of", r.stdout)
        self.assertIn("covers no change", r.stdout)

    def test_no_base_no_upstream_and_detached_head_compares_head_with_head(self):
        # Pins the CI problem (a shallow, detached checkout with no BASE): there is
        # nothing to compare, so a deleted test is not seen. The base is HEAD and the
        # run says so, instead of silently covering no change.
        self.conf(TEST_CMD="true")
        self.git("rm", "-q", "tests/test_a.py")
        self.git("commit", "-q", "--no-verify", "-m", "delete")
        self.git("checkout", "-q", "--detach")
        r = self.verify()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("BASE:", r.stdout)
        self.assertIn("(HEAD)", r.stdout)
        self.assertIn("covers no change", r.stdout)
        self.assertIn("No test files changed.", r.stdout)

    def test_an_all_zero_base_takes_the_same_fallback(self):
        self.conf(TEST_CMD="true")
        self.git("checkout", "-q", "--detach")
        r = self.verify(ZERO)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("BASE:", r.stdout)
        self.assertIn("(HEAD)", r.stdout)
        self.assertIn("covers no change", r.stdout)

    def test_a_base_that_is_not_a_commit_never_passes(self):
        self.conf(TEST_CMD="true")
        for bad in ("1" * 40, "no-such-branch"):
            with self.subTest(base=bad):
                r = self.verify(bad)
                self.assertNotEqual(r.returncode, 0, r.stdout)
                self.assertNotIn("VERIFY: PASS", r.stdout)


class UnresolvedBaseTest(VerifyCase):
    """#269 C19: a BASE that names no commit fails under its own name, before any check."""

    def test_an_unresolvable_base_is_named_and_stops_before_any_check(self):  # case 1
        self.conf(TEST_CMD="echo RAN-THE-TESTS")
        self.change("src.txt", "two\n")
        for bad in ("1" * 40, "origin/nope"):
            with self.subTest(base=bad):
                r = self.verify(bad)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("BASE %s is not a commit in this clone" % bad, r.stdout)
                self.assertIn("VERIFY: FAIL", r.stdout)
                for absent in ("whitespace errors", "No test files changed", "RAN-THE-TESTS", "Weakened tests",
                               "bad object", "Changes in this folder"):
                    self.assertNotIn(absent, r.stdout)

    def test_a_resolving_base_is_unchanged(self):  # case 2
        self.conf(TEST_CMD="true")
        self.change("src.txt", "two\n")
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("VERIFY: PASS", r.stdout)
        self.assertIn("PASS: no whitespace errors", r.stdout)
        self.assertIn("No test files changed.", r.stdout)
        self.assertNotIn("is not a commit", r.stdout)

    def test_an_all_zero_base_is_unchanged(self):  # case 3
        self.conf(TEST_CMD="true")
        self.git("checkout", "-q", "--detach")
        r = self.verify(ZERO)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("BASE:", r.stdout)
        self.assertIn("PASS: no whitespace errors", r.stdout)
        self.assertNotIn("is not a commit", r.stdout)


class UntrackedTest(VerifyCase):
    """C9 of #293: an untracked, non-ignored file is checked as a new file."""

    def setUp(self):
        super().setUp()
        self.conf(TEST_CMD="true")
        self.change("src.txt", "two\n")  # so BASE is a real earlier commit, not HEAD

    def test_a_marker_in_an_untracked_test_file_fails(self):
        for label, line in SKIPS.items():
            with self.subTest(marker=label):
                self.write("tests/test_new.py", BASE_TEST + line)
                r = self.verify(self.base)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("Untracked test files, read as added:\n  tests/test_new.py\n", r.stdout)
                self.assertIn("FAIL: skip, xfail or focus markers added", r.stdout)
                self.assertIn("VERIFY: FAIL", r.stdout)

    def test_an_untracked_test_file_with_an_unusual_name_is_read(self):
        # -z: a space, a quote or a non-ASCII name is not quoted out of the scan.
        self.write('tests/test new "é".py', BASE_TEST + SKIPS["go"])
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('  tests/test new "é".py\n', r.stdout)
        self.assertIn("FAIL: skip, xfail or focus markers added", r.stdout)

    def test_a_whitespace_error_in_an_untracked_file_fails(self):
        for rel in ("tests/test_new.py", "notes.txt"):
            with self.subTest(path=rel):
                self.write(rel, "trailing space \n")
                r = self.verify(self.base)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("%s:1: trailing whitespace." % rel, r.stdout)
                self.assertIn("FAIL: whitespace errors", r.stdout)
                (self.repo / rel).unlink()

    def test_a_clean_untracked_test_file_passes_and_its_assertions_count_as_added(self):
        self.write("tests/test_new.py", BASE_TEST)
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("Untracked test files, read as added:\n  tests/test_new.py\n", r.stdout)
        self.assertIn("Assertion lines: 2 added, 0 removed", r.stdout)
        self.assertIn("PASS: no whitespace errors", r.stdout)
        self.assertIn("VERIFY: PASS\n", r.stdout)

    def test_ignored_files_are_not_checked(self):
        # .scratch/ in this repo is git-ignored: an ignored file is neither a new test
        # nor a whitespace error, even when its path matches TEST_FILES.
        self.change(".gitignore", "tests/.scratch/\n.scratch/\n")
        self.write("tests/.scratch/test_tmp.py", BASE_TEST + SKIPS["unittest"] + "x \n")
        self.write(".scratch/notes.txt", "trailing space \n")
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertNotIn("Untracked", r.stdout)
        self.assertNotIn(".scratch", r.stdout)
        self.assertIn("VERIFY: PASS\n", r.stdout)

    def test_a_modified_tracked_test_file_behaves_as_before(self):
        self.write("tests/test_a.py", BASE_TEST + SKIPS["pytest"])
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertNotIn("Untracked test files", r.stdout)
        self.assertIn("FAIL: skip, xfail or focus markers added", r.stdout)
        self.write("tests/test_a.py", BASE_TEST + "        assert 3 == 3\n")
        r = self.verify(self.base)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("Assertion lines: 1 added, 0 removed", r.stdout)
        self.assertIn("VERIFY: PASS\n", r.stdout)


class HeadBaseTest(VerifyCase):
    """C10 of #293: a run whose base is HEAD is never a plain VERIFY: PASS."""

    def setUp(self):
        super().setUp()
        self.conf(TEST_CMD="true")
        self.head = self.git("rev-parse", "HEAD").stdout.strip()

    def default_head_run(self):
        self.git("checkout", "-q", "--detach")  # no upstream, merge base with main is HEAD
        return self.verify()

    def assert_head_warning(self, r):
        self.assertIn("BASE: %s (HEAD)" % self.head, r.stdout)
        self.assertIn("WARN: BASE is HEAD (%s)" % self.head, r.stdout)
        self.assertNotIn("VERIFY: PASS\n", r.stdout)

    def test_untracked_and_uncommitted_files_warn_and_name_what_was_compared(self):
        self.write("src.txt", "changed\n")
        self.write("tests/test_new.py", BASE_TEST)
        r = self.default_head_run()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assert_head_warning(r)
        self.assertIn("compared only uncommitted changes and 1 untracked file(s) with HEAD", r.stdout)
        self.assertNotIn("covers no change", r.stdout)
        self.assertIn("VERIFY: PASS WITH WARNINGS", r.stdout)

    def test_an_untracked_file_alone_is_named_too(self):
        self.write("notes.txt", "a note\n")
        r = self.default_head_run()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assert_head_warning(r)
        self.assertIn("1 untracked file(s)", r.stdout)
        self.assertNotIn("covers no change", r.stdout)

    def test_a_marker_in_an_untracked_test_file_still_fails(self):
        self.write("tests/test_new.py", BASE_TEST + SKIPS["focus"])
        r = self.default_head_run()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assert_head_warning(r)
        self.assertIn("FAIL: skip, xfail or focus markers added", r.stdout)
        self.assertIn("VERIFY: FAIL", r.stdout)

    def test_a_clean_tree_warns_that_nothing_was_compared(self):
        r = self.default_head_run()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assert_head_warning(r)
        self.assertIn("covers no change", r.stdout)
        self.assertIn("no uncommitted changes or untracked files to compare", r.stdout)
        self.assertIn("VERIFY: PASS WITH WARNINGS", r.stdout)

    def test_an_explicit_base_of_head_warns_too(self):
        for base in ("HEAD", self.head):
            with self.subTest(base=base):
                self.write("notes.txt", "a note\n")  # each sub-case starts from a clean slate
                r = self.verify(base)
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertIn("WARN: BASE is HEAD (%s)" % self.head, r.stdout)
                self.assertIn("1 untracked file(s)", r.stdout)
                self.assertIn("VERIFY: PASS WITH WARNINGS", r.stdout)


if __name__ == "__main__":
    unittest.main()
