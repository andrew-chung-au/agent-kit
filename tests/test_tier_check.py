"""check-tier.sh, the escalation check for the tiers (issue #16).

TIER=light passes only when every changed path is in LIGHT_ALLOWED, none is on the
fixed escalation list, and the changed lines stay within LIGHT_MAX_LINES. Standard
and heavy have no path limit. Any other TIER value exits 2 before git runs.
"""
from __future__ import annotations

import unittest

from kit_repo import KitTestCase, DEFAULT_CONF, UNUSUAL_NAMES

ALLOW = DEFAULT_CONF + "LIGHT_ALLOWED=( 'agent-kit/README.md' 'agent-kit/environments.md' 'docs/*.md' )\n"
# An allowance that matches everything: the fixed list must still win.
ALLOW_ALL = DEFAULT_CONF + "LIGHT_ALLOWED=( '*' )\n"
SCRIPT = "agent-kit/scripts/check-tier.sh"


class TierCheckBase(KitTestCase):
    conf = ALLOW

    def setUp(self):
        super().setUp()
        self.add_project(conf=self.conf)
        self.write("agent-kit/README.md", "intro\n")
        self.write("agent-kit/environments.md", "envs\n")
        self.write("agent-kit/claude-code/hooks/guard_git.py", "x = 1\n")
        self.write("agent-kit/claude-code/settings.json", "{}\n")
        self.write("docs/a.md", "".join("line %d\n" % i for i in range(60)))
        self.write("docs/outside.txt", "t\n")
        self.write("notes/other.md", "o\n")
        self.write("tests/notes.md", "n\n")
        self.write("Makefile", "a:\n")
        self.write(".github/workflows/x.yml", "a: 1\n")
        self.write(".claude/settings.json", "{}\n")
        for label, base in UNUSUAL_NAMES.items():
            self.write("docs/" + base + ".md", "one\n")
        self.base = self.commit_all("base")
        self.slate_ref = self.base

    def tier(self, tier="light", base=None):
        return self.run_cmd(["bash", SCRIPT, tier, base or self.base])

    def append(self, rel, n):
        p = self.repo / rel
        # A comment line, not a bare word: agent-kit.conf is sourced as shell by check-tier.sh,
        # and a line like `more 0` there ran the pager, which waited on stdin forever (#59).
        p.write_text(p.read_text(encoding="utf-8") + "".join("# more %d\n" % i for i in range(n)), encoding="utf-8")

    def refused(self, r, *names, absent=()):
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("needs at least Standard", r.stdout)
        for n in names:
            self.assertIn("  " + n + "\n", r.stdout)
        for n in absent:
            self.assertNotIn(n, r.stdout)


class TierCheckTest(TierCheckBase):
    def test_a_typo_in_an_allowed_markdown_path_passes(self):
        self.write("agent-kit/README.md", "intr0\n")
        r = self.tier()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("PASS for light", r.stdout)

    def test_a_committed_change_since_base_counts(self):
        self.write("agent-kit/README.md", "intr0\n")
        self.git("add", "--all")
        self.git("commit", "-q", "--no-verify", "-m", "typo")
        self.assertEqual(self.tier().returncode, 0)
        self.write("agent-kit/claude-code/hooks/guard_git.py", "x = 2\n")
        self.git("add", "--all")
        self.git("commit", "-q", "--no-verify", "-m", "hook")
        self.refused(self.tier(), "agent-kit/claude-code/hooks/guard_git.py")

    def test_escalating_paths_are_refused(self):
        cases = [
            "agent-kit/claude-code/hooks/guard_git.py",
            "agent-kit/scripts/verify.sh",
            "agent-kit.conf",
            "Makefile",
            ".github/workflows/x.yml",
            ".claude/settings.json",
            "agent-kit/claude-code/settings.json",
        ]
        for path in cases:
            with self.subTest(path=path):
                self.append(path, 1)
                self.refused(self.tier(), path)

    def test_appended_lines_are_comments_so_the_sourced_conf_runs_nothing(self):
        # check-tier.sh sources agent-kit.conf as shell; a bare word there ran a command (#59).
        before = (self.repo / "agent-kit.conf").read_text(encoding="utf-8")
        self.append("agent-kit.conf", 3)
        added = (self.repo / "agent-kit.conf").read_text(encoding="utf-8")[len(before):].splitlines()
        self.assertEqual(len(added), 3)
        for line in added:
            self.assertTrue(line.startswith("#"), line)

    def test_a_markdown_test_file_is_refused(self):
        self.append("tests/notes.md", 1)
        self.refused(self.tier(), "tests/notes.md")

    def test_a_markdown_path_outside_the_allowance_is_refused(self):
        self.append("notes/other.md", 1)
        r = self.tier()
        self.refused(r, "notes/other.md")
        self.assertIn("not in LIGHT_ALLOWED", r.stdout)

    def test_a_mixed_diff_names_only_the_escalating_path(self):
        self.append("docs/a.md", 1)
        self.append("agent-kit/scripts/verify.sh", 1)
        r = self.tier()
        self.refused(r, "agent-kit/scripts/verify.sh", absent=("docs/a.md",))

    def test_twenty_lines_pass_and_twenty_one_are_refused(self):
        self.append("docs/a.md", 20)
        self.assertEqual(self.tier().returncode, 0)
        self.git("reset", "-q", "--hard", self.base)
        self.append("docs/a.md", 21)
        r = self.tier()
        self.refused(r)
        self.assertIn("21 changed lines", r.stdout)

    def test_deleted_lines_count(self):
        self.write("docs/a.md", "")
        r = self.tier()
        self.refused(r)
        self.assertIn("60 changed lines", r.stdout)

    def test_a_new_untracked_file_is_counted(self):
        self.write("docs/new.md", "".join("n %d\n" % i for i in range(21)))
        r = self.tier()
        self.refused(r)
        self.assertIn("21 changed lines", r.stdout)
        self.write("docs/new.md", "".join("n %d\n" % i for i in range(20)))
        self.assertEqual(self.tier().returncode, 0)

    def test_tracked_and_untracked_lines_add_up(self):
        self.append("docs/a.md", 15)
        self.write("docs/new.md", "".join("n %d\n" % i for i in range(6)))
        self.refused(self.tier())

    def test_a_new_untracked_escalating_file_is_refused(self):
        self.write("agent-kit/claude-code/hooks/new_hook.py", "x = 1\n")
        self.refused(self.tier(), "agent-kit/claude-code/hooks/new_hook.py")

    def test_unusual_file_names_are_handled_like_ascii_names(self):
        for label, base in UNUSUAL_NAMES.items():
            with self.subTest(name=label):
                self.write("docs/" + base + ".md", "two\n")
                r = self.tier()
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("PASS for light (2 changed lines", r.stdout)
        self.write("docs/ünï.md", "new\n")
        self.assertEqual(self.tier().returncode, 0)

    def test_an_unusual_escalating_name_is_refused_by_its_real_name(self):
        self.write("agent-kit/scripts/café.sh", "x\n")
        self.refused(self.tier(), "agent-kit/scripts/café.sh")

    def test_standard_and_heavy_have_no_path_limit(self):
        self.append("agent-kit/scripts/verify.sh", 50)
        for tier in ("standard", "heavy"):
            with self.subTest(tier=tier):
                r = self.tier(tier)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("no path limit", r.stdout)


class TierCheckBaseTest(TierCheckBase):
    """A bad BASE, or a failing git command, must never end in PASS."""

    def assertNoPass(self, r, code):
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        self.assertNotIn("PASS", r.stdout)

    def test_a_nonexistent_base_exits_2(self):
        r = self.tier(base="nosuchrev")
        self.assertNoPass(r, 2)
        self.assertIn("not a commit", r.stderr)

    def test_a_base_that_is_not_a_commit_exits_2(self):
        r = self.tier(base="HEAD:docs/a.md")
        self.assertNoPass(r, 2)

    def test_a_base_with_a_leading_dash_is_not_an_option(self):
        for base in ("--output=injected.txt", "-p", "--stat"):
            with self.subTest(base=base):
                r = self.tier(base=base)
                self.assertNoPass(r, 2)
                self.assertIn("must not start with '-'", r.stderr)
                self.assertFalse((self.repo / "injected.txt").exists(), "BASE reached git as an option")

    def test_a_valid_base_by_name_and_by_hash_still_passes(self):
        self.append("docs/a.md", 1)
        self.assertEqual(self.tier(base="HEAD").returncode, 0)
        self.assertEqual(self.tier(base=self.base).returncode, 0)

    def _failing_git(self, fail_on):
        import shutil
        real = shutil.which("git", path=self.env["PATH"])
        stubs = self.work / "failgit"
        stubs.mkdir(exist_ok=True)
        stub = stubs / "git"
        stub.write_text(
            '#!/bin/sh\nfor a in "$@"; do [ "$a" = "%s" ] && { echo "fatal: forced failure" >&2; exit 128; }; done\n'
            'exec "%s" "$@"\n' % (fail_on, real), encoding="utf-8")
        stub.chmod(0o755)
        return {"PATH": str(stubs) + ":" + self.env["PATH"]}

    def test_a_failing_git_diff_is_a_failure_not_a_pass(self):
        r = self.run_cmd(["bash", SCRIPT, "light", self.base], env=self._failing_git("diff"))
        self.assertNoPass(r, 1)
        self.assertIn("could not list the changes", r.stderr)

    def test_a_failing_git_ls_files_is_a_failure_not_a_pass(self):
        r = self.run_cmd(["bash", SCRIPT, "light", self.base], env=self._failing_git("ls-files"))
        self.assertNoPass(r, 1)
        self.assertIn("could not list the changes", r.stderr)


VERIFY = "agent-kit/scripts/verify.sh"
ZERO = "0" * 40


class TierCheckDefaultBaseTest(TierCheckBase):
    """With no BASE, the tier check picks make verify's base and prints it the same way (#254).

    No case here uses subTest, so the reset-to-slate never meets the branches, refs and
    config these cases add.
    """

    def auto(self, *base):
        return self.run_cmd(["bash", SCRIPT, "light", *base])

    def base_line(self, out):
        lines = [l for l in out.splitlines() if l.startswith("BASE: ")]
        self.assertEqual(len(lines), 1, out)
        return lines[0]

    def sha(self, rev="HEAD"):
        return self.git("rev-parse", rev).stdout.strip()

    # The repository states of C1 and C2.

    def pushed_feature_branch(self, n):
        self.git("checkout", "-q", "-b", "feature")
        self.append("docs/a.md", n)
        self.git("commit", "-q", "--no-verify", "-am", "feature lines")
        self.git("update-ref", "refs/remotes/origin/feature", "HEAD")
        self.git("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        self.git("config", "branch.feature.remote", "origin")
        self.git("config", "branch.feature.merge", "refs/heads/feature")

    def main_ahead_of_origin_main(self):
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.append("docs/a.md", 3)
        self.git("commit", "-q", "--no-verify", "-am", "unpushed")

    def upstream_only(self):
        self.git("branch", "-m", "main", "old-main")
        self.git("update-ref", "refs/remotes/origin/old-main", "HEAD")
        self.git("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        self.git("config", "branch.old-main.remote", "origin")
        self.git("config", "branch.old-main.merge", "refs/heads/old-main")

    def detached_no_main(self):
        self.git("branch", "-m", "main", "old-main")
        self.git("checkout", "-q", "--detach")

    def uncommitted_on_main(self):
        self.append("docs/a.md", 4)

    # C1

    def test_a_pushed_branch_with_21_lines_fails(self):
        self.pushed_feature_branch(21)
        r = self.auto()
        self.refused(r)
        self.assertIn("21 changed lines", r.stdout)
        self.assertIn("merge base with main", self.base_line(r.stdout))

    def test_a_pushed_branch_with_20_lines_passes_and_names_its_base(self):
        self.pushed_feature_branch(20)
        r = self.auto()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("PASS for light (20 changed lines", r.stdout)
        self.assertEqual(self.base_line(r.stdout), "BASE: %s (merge base with main)" % self.base)
        self.assertIn("since %s)" % self.base, r.stdout)
        self.assertNotIn("covers no change", r.stdout)

    # C2

    def test_main_ahead_of_origin_main_counts_the_unpushed_commit(self):
        self.main_ahead_of_origin_main()
        r = self.auto()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.base_line(r.stdout), "BASE: %s (merge base with origin/main)" % self.base)
        self.assertIn("PASS for light (3 changed lines", r.stdout)

    def test_no_main_branch_falls_back_to_the_upstream_and_says_it_covers_no_change(self):
        self.upstream_only()
        r = self.auto()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("(upstream of old-main)", self.base_line(r.stdout))
        self.assertIn("covers no change", r.stdout)
        self.assertIn("PASS for light (0 changed lines", r.stdout)

    def test_a_detached_head_with_no_upstream_uses_head_and_says_so(self):
        self.detached_no_main()
        r = self.auto()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.base_line(r.stdout), "BASE: %s (HEAD)" % self.sha())
        self.assertIn("covers no change", r.stdout)
        self.assertIn("PASS for light (0 changed lines", r.stdout)

    def test_an_uncommitted_change_on_main_with_no_remote_is_still_counted(self):
        self.uncommitted_on_main()
        r = self.auto()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("(HEAD)", self.base_line(r.stdout))
        self.assertIn("PASS for light (4 changed lines", r.stdout)
        self.append("docs/a.md", 17)
        r = self.auto()
        self.refused(r)
        self.assertIn("21 changed lines", r.stdout)

    # C3

    def test_tier_check_and_verify_print_the_same_base_line(self):
        states = [
            ("pushed feature branch", lambda: self.pushed_feature_branch(20)),
            ("main ahead of origin/main", self.main_ahead_of_origin_main),
            ("upstream only", self.upstream_only),
            ("detached, no main", self.detached_no_main),
            ("uncommitted on main", self.uncommitted_on_main),
        ]
        for label, build in states:
            # A fresh repository per state: subTest's reset would not undo branches and config.
            with self.subTest(state=label):
                self.tearDown()
                self.setUp()
                build()
                tier = self.auto()
                verify = self.run_cmd(["bash", VERIFY])
                self.assertEqual(self.base_line(tier.stdout), self.base_line(verify.stdout))
                self.assertEqual("covers no change" in tier.stdout, "covers no change" in verify.stdout)

    # C4

    def test_an_explicit_base_prints_no_base_line(self):
        self.pushed_feature_branch(21)
        r = self.auto("HEAD")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("BASE: ", r.stdout)
        self.assertIn("PASS for light (0 changed lines since %s)" % self.sha(), r.stdout)

    def test_an_all_zero_base_on_a_pushed_branch_takes_the_selection(self):
        self.pushed_feature_branch(21)
        r = self.auto(ZERO)
        self.refused(r)
        self.assertIn("21 changed lines", r.stdout)
        self.assertIn("merge base with main", self.base_line(r.stdout))


class TierCheckUnbornHeadTest(KitTestCase):
    """A fresh git init has no commit to compare with: exit 2, never PASS (#254 C4)."""

    def test_an_unborn_head_with_an_untracked_allowed_file_exits_2(self):
        self.add_project(conf=ALLOW)
        self.write("docs/a.md", "one\n")
        for base in ((), ("",), (ZERO,), ("HEAD",)):
            r = self.run_cmd(["bash", SCRIPT, "light", *base])
            self.assertEqual(r.returncode, 2, (base, r.stdout + r.stderr))
            self.assertNotIn("PASS", r.stdout)


class TierCheckNoAllowanceTest(TierCheckBase):
    conf = DEFAULT_CONF  # LIGHT_ALLOWED unset

    def test_unset_light_allowed_refuses_everything(self):
        self.append("docs/a.md", 1)
        r = self.tier()
        self.refused(r, "docs/a.md")
        self.assertIn("not in LIGHT_ALLOWED", r.stdout)


class TierCheckAllowanceOnFixedListTest(TierCheckBase):
    conf = ALLOW_ALL

    def test_an_allowance_entry_on_the_fixed_list_is_ignored(self):
        self.append("docs/a.md", 1)
        self.assertEqual(self.tier().returncode, 0)
        for path in ("agent-kit/scripts/verify.sh", "agent-kit/claude-code/hooks/guard_git.py",
                     "agent-kit.conf", "Makefile", ".github/workflows/x.yml", ".claude/settings.json",
                     "tests/notes.md"):
            with self.subTest(path=path):
                self.append(path, 1)
                self.refused(self.tier(), path)


class TierCheckMaxLinesTest(TierCheckBase):
    conf = ALLOW + "LIGHT_MAX_LINES=5\n"

    def test_light_max_lines_is_overridable(self):
        self.append("docs/a.md", 5)
        self.assertEqual(self.tier().returncode, 0)
        self.append("docs/a.md", 1)
        r = self.tier()
        self.refused(r)
        self.assertIn("at most 5", r.stdout)


class TierCheckUsageTest(KitTestCase):
    def test_any_other_tier_value_exits_2_before_git_runs(self):
        stubs = self.work / "gitstub"
        stubs.mkdir()
        git = stubs / "git"
        git.write_text('#!/bin/sh\necho called >> "%s"\nexit 99\n' % (self.work / "git-called"), encoding="utf-8")
        git.chmod(0o755)
        self.add_project()
        self.slate_ref = self.commit_all("base")  # subTest resets to a clean slate
        script = self.repo / SCRIPT
        env = {"PATH": str(stubs) + ":" + self.env["PATH"]}
        for value in ("", "Light", "light;ls", "$(x)", "light heavy", "LIGHT", "lights"):
            with self.subTest(value=value):
                r = self.run_cmd(["bash", script, value], env=env)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertIn("Usage: make tier-check", r.stderr)
        r = self.run_cmd(["bash", script], env=env)
        self.assertEqual(r.returncode, 2)
        self.assertFalse((self.work / "git-called").exists(), "git ran before the usage check")


class RunCmdGuardTest(KitTestCase):
    """The shared helper cannot hang a test (#59): a timeout, and stdin from /dev/null."""

    def test_a_command_over_the_timeout_fails_naming_the_command(self):
        with self.assertRaises(self.failureException) as caught:
            self.run_cmd(["sleep", "5"], timeout=1)
        message = str(caught.exception)
        self.assertIn("timed out after 1", message)
        self.assertIn("sleep 5", message)
        self.assertNotIn(str(self.env["HOME"]), message, "the environment must not be shown")

    def test_the_timeout_message_carries_what_the_command_printed(self):
        with self.assertRaises(self.failureException) as caught:
            self.run_cmd(["sh", "-c", "echo partial-output; sleep 5"], timeout=1)
        self.assertIn("partial-output", str(caught.exception))

    def test_the_default_timeout_is_sixty_seconds(self):
        self.assertEqual(self.CMD_TIMEOUT, 60)

    def test_a_command_that_reads_stdin_ends_instead_of_waiting(self):
        r = self.run_cmd(["cat"])
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_explicit_stdin_still_works(self):
        r = self.run_cmd(["cat"], stdin="given text\n")
        self.assertEqual((r.returncode, r.stdout), (0, "given text\n"))



if __name__ == "__main__":
    unittest.main()
