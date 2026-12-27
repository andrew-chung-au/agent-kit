"""Behaviour tests for agent-kit/claude-code/hooks/guard_git.py.

Each case pipes a PreToolUse payload to the hook, as Claude Code does, from
inside a throwaway git repo under .scratch/ whose current branch is set with a
real checkout. Push env vars inherited from the session are removed first.

Push is blocked except for the opt-in agent push (#257 C7): AGENT_KIT_PUSH=1, an
environment marker (CLAUDE_CODE_REMOTE=true, CODESPACES=true or AGENT_KIT_SANDBOX=1),
the exact form `git push [-u|--set-upstream] origin <branch>` as the whole command, and
<branch> the current branch, not the default branch, matching the issue-branch
expression in full (or claude/... with CLAUDE_CODE_REMOTE=true only). Every other push
stays blocked: no opt-in, no marker, the old variable only, main, HEAD, refspecs, force,
delete, tags, all, mirror, another branch, a bad name, extra options, git global options,
a prefix before git or a chained second push. `gh pr merge` and a `gh api` `/merge` path
are refused at any setting.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GUARD = REPO / "agent-kit" / "claude-code" / "hooks" / "guard_git.py"
SCRATCH = REPO / ".scratch"
PUSH_VARS = ("AGENT_KIT_CLOUD_PUSH", "AGENT_KIT_PUSH", "CLAUDE_CODE_REMOTE", "CODESPACES",
             "AGENT_KIT_SANDBOX")
BOTH = {"AGENT_KIT_PUSH": "1", "CLAUDE_CODE_REMOTE": "true"}
MARKERS = ({"CLAUDE_CODE_REMOTE": "true"}, {"CODESPACES": "true"}, {"AGENT_KIT_SANDBOX": "1"})
SANDBOX = {"AGENT_KIT_PUSH": "1", "AGENT_KIT_SANDBOX": "1"}
GIT_TEST_CONFIG = [
    "-c", "user.name=Guard Test", "-c", "user.email=guard-test@example.invalid",
    "-c", "commit.gpgsign=false", "-c", "core.hooksPath=.git/no-hooks",
]


class GuardGitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        SCRATCH.mkdir(exist_ok=True)
        cls.workdir = Path(tempfile.mkdtemp(prefix="guard-git-", dir=SCRATCH))
        cls.repo = cls.workdir / "repo"
        cls.repo.mkdir()
        cls.git("init", "-q", "-b", "main")
        (cls.repo / "README.md").write_text("guard test\n", encoding="utf-8")
        cls.git("add", "README.md")
        cls.git("commit", "-q", "-m", "initial")
        for branch in ("claude/x", "feature", "issue-12-x", "issue-12-maintain-docs",
                       "issue-12/x", "issue-0", "issue-7", "issue-1"):
            cls.git("branch", branch)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.workdir, ignore_errors=True)

    @classmethod
    def git(cls, *args):
        subprocess.run(["git", *GIT_TEST_CONFIG, *args], cwd=cls.repo, check=True,
                       capture_output=True, text=True)

    def checkout(self, branch):
        self.git("checkout", "-q", branch)
        current = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=self.repo,
                                 check=True, capture_output=True, text=True).stdout.strip()
        self.assertEqual(current, branch)

    def run_guard(self, stdin, extra_env=None):
        env = {k: v for k, v in os.environ.items() if k not in PUSH_VARS}
        env.update(extra_env or {})
        return subprocess.run([sys.executable, "-B", str(GUARD)], input=stdin, cwd=self.repo,
                              env=env, capture_output=True, text=True, timeout=30)

    def run_command(self, command, extra_env=None):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
        return self.run_guard(payload, extra_env)

    def assert_push_blocked(self, result):
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Blocked by the agent kit", result.stderr)
        self.assertIn("Don't push", result.stderr)

    # Push cases: blocked.

    def test_push_blocked_without_cloud_env(self):
        self.checkout("claude/x")
        self.assert_push_blocked(self.run_command("git push -u origin claude/x"))

    def test_push_blocked_with_opt_in_but_no_marker(self):
        # The "Local, no sandbox" profile: a push would use the human's own login.
        for branch in ("claude/x", "issue-12-x"):
            with self.subTest(branch=branch):
                self.checkout(branch)
                result = self.run_command(f"git push -u origin {branch}", {"AGENT_KIT_PUSH": "1"})
                self.assert_push_blocked(result)

    def test_push_blocked_with_only_the_old_variable(self):
        self.checkout("issue-12-x")
        for env in ({"AGENT_KIT_CLOUD_PUSH": "1", "CLAUDE_CODE_REMOTE": "true"},
                    {"AGENT_KIT_CLOUD_PUSH": "1", "AGENT_KIT_SANDBOX": "1"}):
            with self.subTest(env=env):
                result = self.run_command("git push -u origin issue-12-x", env)
                self.assert_push_blocked(result)
                self.assertIn("AGENT_KIT_CLOUD_PUSH is no longer read", result.stderr)
                self.assertIn("AGENT_KIT_PUSH", result.stderr)

    def test_rename_note_only_when_the_new_variable_is_unset(self):
        self.checkout("feature")
        result = self.run_command("git push -u origin feature",
                                  {"AGENT_KIT_CLOUD_PUSH": "1", "AGENT_KIT_PUSH": "1", "AGENT_KIT_SANDBOX": "1"})
        self.assert_push_blocked(result)
        self.assertNotIn("no longer read", result.stderr)

    def test_claude_branch_needs_the_cloud_marker(self):
        self.checkout("claude/x")
        for marker in ({"CODESPACES": "true"}, {"AGENT_KIT_SANDBOX": "1"}):
            with self.subTest(marker=marker):
                env = {"AGENT_KIT_PUSH": "1", **marker}
                self.assert_push_blocked(self.run_command("git push -u origin claude/x", env))

    def test_push_blocked_on_branch_names_outside_the_expression(self):
        for branch in ("feature", "issue-12/x", "issue-0"):
            with self.subTest(branch=branch):
                self.checkout(branch)
                self.assert_push_blocked(self.run_command(f"git push -u origin {branch}", SANDBOX))

    def test_push_of_another_issue_branch_is_blocked(self):
        self.checkout("issue-12-x")
        self.assert_push_blocked(self.run_command("git push -u origin issue-12-maintain-docs", SANDBOX))

    def test_push_of_the_default_branch_is_blocked_even_when_issue_shaped(self):
        self.checkout("issue-7")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/issue-7")
        try:
            self.assert_push_blocked(self.run_command("git push -u origin issue-7", SANDBOX))
        finally:
            self.git("symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
        result = self.run_command("git push -u origin issue-7", SANDBOX)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_push_blocked_with_both_vars_on_main(self):
        self.checkout("main")
        self.assert_push_blocked(self.run_command("git push origin main", BOTH))

    def test_push_blocked_with_both_vars_on_feature_branch(self):
        self.checkout("feature")
        self.assert_push_blocked(self.run_command("git push -u origin feature", BOTH))

    def test_force_push_blocked_with_both_vars_on_claude_branch(self):
        self.checkout("claude/x")
        self.assert_push_blocked(self.run_command("git push --force origin claude/x", BOTH))

    def test_push_of_main_blocked_with_both_vars_on_claude_branch(self):
        self.checkout("claude/x")
        self.assert_push_blocked(self.run_command("git push origin main", BOTH))

    def test_push_blocked_with_remote_but_no_opt_in(self):
        self.checkout("claude/x")
        result = self.run_command("git push -u origin claude/x", {"CLAUDE_CODE_REMOTE": "true"})
        self.assert_push_blocked(result)

    def test_push_blocked_with_wrong_var_values(self):
        self.checkout("claude/x")
        for env in ({"AGENT_KIT_PUSH": "true", "CLAUDE_CODE_REMOTE": "true"},
                    {"AGENT_KIT_PUSH": "1", "CLAUDE_CODE_REMOTE": "1"},
                    {"AGENT_KIT_PUSH": "1", "CODESPACES": "1"},
                    {"AGENT_KIT_PUSH": "1", "AGENT_KIT_SANDBOX": "true"}):
            with self.subTest(env=env):
                self.assert_push_blocked(self.run_command("git push -u origin claude/x", env))

    ISSUE_PUSH_REFUSED = [
        "git push origin main",
        "git push -u origin HEAD",
        "git push -u origin issue-12-x:main",
        "git push -u origin issue-12-x:issue-12-x",
        "git push origin :issue-12-x",
        "git push --force origin issue-12-x",
        "git push -f origin issue-12-x",
        "git push -u origin issue-12-x --force",
        "git push origin +issue-12-x",
        "git push --delete origin issue-12-x",
        "git push --tags origin issue-12-x",
        "git push --all origin",
        "git push --mirror origin",
        "git push -u origin issue-12-x main",
        "git push -u upstream issue-12-x",
        "git push -u origin issue-1/../main",
        "FOO=1 git push -u origin issue-12-x",
        "git push -u origin issue-12-x && git push -u origin issue-12-x",
        "git status; git push -u origin issue-12-x",
    ]

    def test_other_push_forms_blocked_on_issue_branch(self):
        self.checkout("issue-12-x")
        for env in ({"AGENT_KIT_PUSH": "1", **marker} for marker in MARKERS):
            for command in self.ISSUE_PUSH_REFUSED:
                with self.subTest(command=command, env=env):
                    self.assert_push_blocked(self.run_command(command, env))

    CLOUD_PUSH_REFUSED = [
        "git push",
        "git push origin",
        "git push -u origin claude/y",
        "git push -u origin claude/x:main",
        "git push -u origin HEAD",
        "git push -f origin claude/x",
        "git push --force-with-lease origin claude/x",
        "git push -u origin claude/x --force",
        "git push --delete origin claude/x",
        "git push origin :claude/x",
        "git push -u upstream claude/x",
        "git push --mirror origin",
        "git push --all origin",
        "git push --tags origin claude/x",
        "git push -u origin claude/x main",
        "git -C .. push -u origin claude/x",
        "git -c x=y push -u origin claude/x",
        "FOO=1 git push -u origin claude/x",
        "env git push -u origin claude/x",
        "git push -u origin claude/../main",
    ]

    def test_other_push_forms_blocked_on_claude_branch(self):
        self.checkout("claude/x")
        for command in self.CLOUD_PUSH_REFUSED:
            with self.subTest(command=command):
                self.assert_push_blocked(self.run_command(command, BOTH))

    def test_chained_push_still_checks_each_part(self):
        self.checkout("claude/x")
        result = self.run_command("git push -u origin claude/x && git push origin main", BOTH)
        self.assert_push_blocked(result)

    # The opt-in agent push: let through.

    def test_cloud_push_of_current_claude_branch_allowed(self):
        self.checkout("claude/x")
        for command in ("git push -u origin claude/x", "git push --set-upstream origin claude/x",
                        "git push origin claude/x"):
            with self.subTest(command=command):
                result = self.run_command(command, BOTH)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")

    def test_issue_branch_push_allowed_under_each_marker(self):
        for branch in ("issue-12-x", "issue-12-maintain-docs"):
            self.checkout(branch)
            for marker in MARKERS:
                for command in (f"git push -u origin {branch}", f"git push --set-upstream origin {branch}",
                                f"git push origin {branch}"):
                    with self.subTest(command=command, marker=marker):
                        result = self.run_command(command, {"AGENT_KIT_PUSH": "1", **marker})
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(result.stderr, "")

    def test_hook_docstring_describes_the_push(self):
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        for text in ("AGENT_KIT_PUSH=1", "CLAUDE_CODE_REMOTE=true", "CODESPACES=true",
                     "AGENT_KIT_SANDBOX=1", "claude/", "issue-[1-9][0-9]*(-[a-z0-9]+)*",
                     "`AGENT_KIT_CLOUD_PUSH`", "no longer read", "gh pr merge",
                     "merge its own pull request through the API", "OpenCode and Kiro run no guard",
                     "mergePullRequest", "enablePullRequestAutoMerge", "remote.origin.push",
                     "the default-branch ruleset is the boundary",
                     # #257 fix round 3: redirections refused.
                     "gh pr 2>/dev/null merge"):
            self.assertIn(text, doc)
        # #264 C13 ("docstring as source, via #264"): the gaps #264 closes are gone; the
        # open ones are pinned in test_hook_docstring_lists_the_known_gaps.
        self.assertNotIn("#264 covers these", doc)
        self.assertNotIn("a follow-up issue", doc)
        self.assertNotIn("F-257-14", doc)
        self.assertNotIn("never misses one", GUARD.read_text(encoding="utf-8"))
        # F-257-15: the glued separator is split, not read as "leaning to refusing".
        self.assertNotIn("glued to `;`, `|` or `)` is read as a redirection",
                         " ".join(GUARD.read_text(encoding="utf-8").split()))

    # Merging a pull request: refused at any setting.

    MERGE_REFUSED = [
        "gh pr merge 12", "gh pr merge --merge 12", "gh -R o/r pr merge 12", "FOO=1 gh pr merge",
        "gh api repos/o/r/pulls/12/merge -X PUT", "gh api --method PUT repos/o/r/pulls/12/merge",
        "gh api repos/o/r/pulls/12/merge/", "git status && gh pr merge 12",
        # #257 fix round (F-257-3): a URL fragment or query after /merge, and GraphQL mutations.
        "gh api -X PUT repos/o/r/pulls/5/merge#x", "gh api -X PUT 'repos/o/r/pulls/5/merge?x=1'",
        "gh api graphql -f query='mutation { mergePullRequest(input: {pullRequestId: \"x\"}) { clientMutationId } }'",
        "gh api graphql -f query='mutation { enablePullRequestAutoMerge(input: {pullRequestId: \"x\"}) { clientMutationId } }'",
        "gh api graphql -f 'query=mutation{MERGEPULLREQUEST(input:{})}'",
        # #257 fix round 2 (F-257-9): options between `pr` and `merge`.
        "gh pr -R o/r merge 5", "gh pr --repo o/r merge 5", "gh pr --repo=o/r merge 5",
        "gh pr -Ro/r merge 5", "gh pr --repo o/r --help merge", "gh -R o/r pr -R o/r merge 5",
        "git status && gh pr --repo o/r merge 5",
        # #257 fix round 3 (F-257-13): a redirection between or glued to `pr` and `merge`.
        "gh pr 2>/dev/null merge 5", "gh pr > out.txt merge 5", "gh pr -R o/r 2>&1 merge 5",
        "gh pr>out.txt merge 5", "gh pr merge>out.txt 5", "gh pr<<<y merge 5",
        "gh pr <<< y merge 5", "gh pr >> log merge 5", "gh pr &>/dev/null merge 5",
        "gh pr {fd}>x merge 5", "gh pr 2>&1 merge", "gh 2>x pr merge 5", "gh>x pr merge 5",
        "gh pr >|x merge 5", "gh pr 2>&- merge 5", "gh pr <in merge 5", ">x gh pr merge 5",
        "gh pr --repo o/r >x merge 5", "gh pr 'merge'>x 5",
        "git status && gh pr 2>/dev/null merge 5",
        # #257 fix round 4 (F-257-15): a redirection glued to the separator before `gh`.
        "true;>x gh pr merge 5", "true&&>x gh pr merge 5", "true|>x gh pr merge 5",
        "true\n>x gh pr merge 5", "true||>x gh pr merge 5", "true;2>x gh pr merge 5",
        "true;<in gh pr merge 5", "true;&>x gh pr merge 5", "true&>x;>y gh pr merge 5",
        "(true)>x;>y gh pr merge 5",
    ]

    def test_pull_request_merge_refused_at_any_setting(self):
        self.checkout("issue-12-x")
        for env in (None, BOTH, SANDBOX, {"AGENT_KIT_PUSH": "1", "CODESPACES": "true"}):
            for command in self.MERGE_REFUSED:
                with self.subTest(command=command, env=env):
                    result = self.run_command(command, env)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("Don't merge a pull request", result.stderr)

    def test_merge_refused_in_the_raw_scan(self):
        for command in ('gh pr merge 12 "', 'gh api repos/o/r/pulls/12/merge "',
                        'gh api repos/o/r/pulls/12/merge#x "',
                        "gh api graphql -f query='mutation { mergePullRequest(x) } \"",
                        'gh pr -R o/r merge 5 "', 'gh pr --repo o/r merge 5 "',
                        'gh pr --repo=o/r merge 5 "',
                        # F-257-13: redirections, separate or glued.
                        'gh pr 2>/dev/null merge 5 "', 'gh pr>x merge 5 "',
                        'gh pr merge>x 5 "', 'gh pr<<<y merge 5 "'):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("Don't merge a pull request", result.stderr)

    def test_other_gh_calls_are_not_merges(self):
        for command in ("gh pr view 12", "gh pr list", "gh api repos/o/r/pulls/12",
                        "gh api repos/o/r/merges-report", "gh issue view 12",
                        "gh api graphql -f query='{ viewer { login } }'",
                        "gh api 'repos/o/r/pulls/12#merge'",
                        # The subcommand isn't `merge` (F-257-9's widening keeps these).
                        "gh pr -R o/r view 5", "gh pr --repo=o/r view 5 --json merge",
                        "gh pr list --search merge", "gh pr view 5 --repo o/r merge",
                        "gh issue view 12 --repo o/r",
                        # F-257-13's redirection handling keeps these: the subcommand isn't
                        # `merge`, or `merge` is a redirection's target or a quoted word.
                        "gh pr view 5 2>&1 | grep merge", "gh pr view 5 > out.txt",
                        "gh pr view 5 --json 'a>merge'", "gh pr > merge 5", "gh pr view 5 >merge",
                        "gh pr list 2>/dev/null", "gh pr -R o/r view 5 2>&1",
                        # F-257-15's split keeps a separator glued to a redirection apart.
                        "true;>x gh pr view 5", "true&&>x gh pr list --search merge",
                        "gh pr view 5|>x grep merge", "make test&>x;gh pr view 5"):
            with self.subTest(command=command):
                self.assertEqual(self.run_command(command).returncode, 0, command)

    def test_issue_branch_name_grammar(self):
        # C1's accepted and refused names, through the guard's own function.
        spec = importlib.util.spec_from_file_location("guard_git_under_test", GUARD)
        guard_git = importlib.util.module_from_spec(spec)
        before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec.loader.exec_module(guard_git)
        finally:
            sys.dont_write_bytecode = before
        for name in ("issue-223", "issue-12-maintain-docs", "issue-1", "issue-12-a1-b2"):
            self.assertTrue(guard_git.issue_branch_name_ok(name), name)
        for name in ("issue-0", "issue-12/x", "issue-12-Main", "feature", "issue-", "issue-12-",
                     "issue-012", "issue-1/../main", "xissue-1", "issue-1 ", "issue-1--x"):
            self.assertFalse(guard_git.issue_branch_name_ok(name), name)

    # Happy path and unparseable input: let through.

    def test_git_status_allowed(self):
        self.checkout("main")
        for env in (None, BOTH):
            result = self.run_command("git status", env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")

    def test_explicit_git_add_allowed(self):
        self.checkout("main")
        for env in (None, BOTH):
            result = self.run_command("git add agent-kit/README.md", env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")

    def test_malformed_json_blocked(self):
        result = self.run_guard('{"tool_name": "Bash", "tool_input": ')
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("could not check this command", result.stderr)

    def test_broad_add_still_blocked(self):
        result = self.run_command("git add .")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Stage explicit paths only", result.stderr)

    def test_broad_add_variants_blocked(self):
        for command in ("git add -Av", "git add -uA", "git add --al", "git add --update"):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("Stage explicit paths only", result.stderr)

    def test_commit_all_variants_blocked(self):
        for command in ("git commit -a", "git commit --all", "git commit --al", "git commit -am x"):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("git commit -a", result.stderr)

    def test_no_verify_prefixes_blocked(self):
        for command in ("git commit --no-verify", "git commit --no-ver", "git commit -n", "git commit -nm x"):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("Never skip git hooks", result.stderr)

    def test_merge_no_verify_prefixes_blocked(self):
        for command in ("git merge --no-verify feature", "git merge --no-ver feature",
                        "git merge --no-v feature", "git merge feature --no-verify"):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("Never skip git hooks", result.stderr)

    def test_message_values_are_not_read_as_flags(self):
        for command in ('git commit -m "--no-verify"', 'git commit -m "-a"', 'git commit -m "-n"'):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_hooks_path_override_blocked(self):
        for command in (
            "git -c core.hooksPath=/dev/null commit -m x",
            "git -c core.hooksPath /dev/null commit -m x",
            "git -c CORE.HOOKSPATH=/dev/null commit -m x",
            "git --config-env=core.hooksPath=/dev/null commit -m x",
        ):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("core.hooksPath", result.stderr)

    def test_config_reads_are_allowed_and_writes_blocked(self):
        for command in ("git config core.hooksPath /dev/null",
                        "git config --unset core.hooksPath"):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("core.hooksPath", result.stderr)
        for command in ("git config --get core.hooksPath", "git config --get-all core.hooksPath"):
            with self.subTest(command=command):
                self.assertEqual(self.run_command(command).returncode, 0)

    def test_raw_scan_blocks_high_risk_unparseable_commands(self):
        for command in ('git push "', 'git commit --no-ver "',
                        'git -c core.hooksPath=/dev/null commit "', 'cat ".env'):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)

    def test_non_bash_tool_allowed(self):
        payload = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "x"}})
        self.assertEqual(self.run_guard(payload).returncode, 0)

    def test_non_dict_payload_blocked(self):
        result = self.run_guard("[]")
        self.assertEqual(result.returncode, 2, result.stderr)

    def test_non_string_tool_name_blocked(self):
        result = self.run_guard(json.dumps({"tool_name": 123, "tool_input": {"command": "ls"}}))
        self.assertEqual(result.returncode, 2, result.stderr)

    def test_settings_wrap_the_guard_to_fail_closed(self):
        for path in (REPO / "agent-kit" / "claude-code" / "settings.json",
                     REPO / ".claude" / "settings.json"):
            with self.subTest(path=path):
                settings = json.loads(path.read_text(encoding="utf-8"))
                commands = [hook["command"]
                            for entry in settings["hooks"]["PreToolUse"]
                            for hook in entry["hooks"]]
                self.assertTrue(any("guard_git.py" in c and c.rstrip().endswith("|| exit 2")
                                    for c in commands), commands)

    # Issue #39: shell commands naming .env files.

    ENV_REFUSED = [
        "cat .env", "less .env", "grep x .env", "cp .env .scratch/x", "cp .env.example .env",
        "echo x > .env", "cat < .env", "cat <.env",
        "cat ./.env", "cat sub/dir/.env", 'cat "/workspaces/proj/.env"', "cat '.env'",
        "cat .env.local", "cat .env.production.local", "cat .env.example.bak",
        "echo hi && cat .env", "cat .env | head", "echo $(cat .env)", "echo `cat .env`",
        "FOO=1 cat .env", "sudo cat .env",
        "grep -f .env x", "cat --file=.env",
        "ls .env", "git check-ignore .env",
        # option-like and odd shapes
        "cat -- .env", "cat -n .env", "cat .env;", "cat >>.env", "cat 2>.env", "cat --file='.env'",
        "echo ok; cat .env.local", "git add .env", "f=.env", "FILE=.env cat",
    ]
    ENV_ALLOWED = [
        "cat .env.example", "grep x .env.example", "cat ./.env.example", "git add .env.example",
        "cat environment.txt", "ls .envrc.d", "cat my.env.txt", "cat .environment", "cat env",
        "cat .env_notes", "ls .envrc", "cat .ENV", "cat .env/", "cat -- ",
        'git commit -m "document the .env rule"', 'gh issue comment 39 --body "never cat .env"',
        "git status", "git add agent-kit/README.md", "make verify", "gh issue view 39",
        "", "   ", '""', "cat --", "cat -",
    ]

    def test_env_commands_refused(self):
        for command in self.ENV_REFUSED:
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                for text in ("Blocked by the agent kit", ".env", ".env.example", "ask the human"):
                    self.assertIn(text, result.stderr)

    def test_env_lookalikes_and_ordinary_commands_allowed(self):
        for command in self.ENV_ALLOWED:
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")

    def test_env_example_allowed_and_env_local_refused(self):
        self.assertEqual(self.run_command("cat .env.example").returncode, 0)
        self.assertEqual(self.run_command("cat .env.local").returncode, 2)

    def test_env_check_runs_on_non_git_commands_and_before_git_check(self):
        self.assertEqual(self.run_command("git add .env.local").returncode, 2)
        self.assertEqual(self.run_command("cat .env").returncode, 2)

    def test_unparseable_env_command_blocked_by_raw_scan(self):
        self.assertEqual(self.run_command("cat '.env").returncode, 2)

    def test_empty_or_null_payload_allowed(self):
        self.assertEqual(self.run_guard("{}").returncode, 0)
        self.assertEqual(self.run_guard('{"tool_input": null}').returncode, 0)
        self.assertEqual(self.run_guard('{"tool_input": {"command": null}}').returncode, 0)

    def test_missing_input_blocked(self):
        result = self.run_guard("")
        self.assertEqual(result.returncode, 2, result.stderr)

    def test_env_known_gaps_still_pass(self):
        # Documented gaps (decision 1): indirection the parser can't see.
        for command in ('bash -c "cat .env"', "cat .e*","cat $f", "cat *"):
            with self.subTest(command=command):
                self.assertEqual(self.run_command(command).returncode, 0)

    def test_hook_docstring_lists_env_block_and_gaps(self):
        text = GUARD.read_text(encoding="utf-8")
        doc = text.split('"""')[1]
        self.assertIn(".env", doc)
        self.assertIn("Known gaps", doc)
        self.assertIn("bash -c", doc)

    # Issue #266: a backslash-newline line continuation is joined, as bash joins it.
    # `\\\n` below is a backslash followed by a newline in the command text.

    NO_VERIFY = "Never skip git hooks"
    BROAD_ADD = "Stage explicit paths only"
    COMMIT_ALL = "git commit -a"
    HOOKS_PATH = "core.hooksPath"
    PUSH = "Don't push"
    MERGE = "Don't merge a pull request"

    CONTINUED_REFUSED = [
        # C1: a continuation between words.
        ("git commit -m x \\\n  --no-verify", NO_VERIFY),
        ("git commit \\\n  --no-verify -m x", NO_VERIFY),
        ("git commit -m x \\\n  -n", NO_VERIFY),
        ("git commit \\\n  -am x", COMMIT_ALL),
        ("git add \\\n  -A", BROAD_ADD),
        ("git add \\\n  .", BROAD_ADD),
        ("git -c \\\n  core.hooksPath=/x commit -m x", HOOKS_PATH),
        ("git \\\n  push origin main", PUSH),
        ("git push \\\n  origin main", PUSH),
        ("gh pr \\\n  merge 5", MERGE),
        ("gh \\\n  pr merge 5", MERGE),
        ("gh pr -R o/r \\\n  merge 5", MERGE),
        ("gh api -X PUT \\\n  repos/o/r/pulls/5/merge", MERGE),
        # C2: a continuation inside a word joins it, also inside double quotes.
        ("git com\\\nmit --no-verify -m x", NO_VERIFY),
        ("git commit --no-\\\nverify -m x", NO_VERIFY),
        ("git ad\\\nd -A", BROAD_ADD),
        ("gh pr mer\\\nge 5", MERGE),
        ("git pu\\\nsh origin main", PUSH),
        ('git "com\\\nmit" --no-verify -m x', NO_VERIFY),
        # C3: several continuations, chains, a subshell and a redirection.
        ("git commit \\\n  -m x \\\n  --no-verify", NO_VERIFY),
        ("true && \\\n  git add -A", BROAD_ADD),
        ("git status; \\\n  gh pr merge 5", MERGE),
        ("(gh pr \\\n  merge 5)", MERGE),
        ("gh pr 2>/dev/null \\\n  merge 5", MERGE),
        # C4: a plain newline separates; an escaped backslash before a newline isn't a continuation.
        ("git status\ngit add -A", BROAD_ADD),
        ("echo x \\\\\ngit add -A", BROAD_ADD),
        # C11: a backslash-newline ending a comment is not a continuation; `#` inside a word
        # or quotes doesn't start a comment.
        ("echo a # note \\\ngit add -A", BROAD_ADD),
        ("true # x \\\ngh pr merge 5", MERGE),
        ("git commit -m a#b \\\n  --no-verify", NO_VERIFY),
        ("true;# x \\\ngit add -A", BROAD_ADD),
        ("echo a # note \\\n  git add -A", BROAD_ADD),
        ("git commit -m a\\ #b \\\n  --no-verify", NO_VERIFY),
        ('git commit -m "a #b" \\\n  --no-verify', NO_VERIFY),
        ("git commit -m a\\\n#b \\\n  --no-verify", NO_VERIFY),
    ]

    def test_continued_commands_refused(self):
        self.checkout("issue-12-x")
        for command, message in self.CONTINUED_REFUSED:
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("Blocked by the agent kit", result.stderr)
                self.assertIn(message, result.stderr)
                self.assertNotIn("could not be parsed", result.stderr)

    CONTINUED_ALLOWED = [
        # C4: inside single quotes bash keeps both characters; a plain newline separates.
        "git commit -m 'a \\\n --no-verify'",
        "echo 'gh pr \\\n merge 5'",
        "git status\ngit log",
        # C6: commands allowed today stay allowed when continued.
        "git commit \\\n  -m x",
        "git log \\\n  --oneline",
        "gh pr view 5 \\\n  --json state",
        "make verify \\\n  > .scratch/x.log 2>&1",
        "HUMAN_APPROVED=1 git commit \\\n  -m x",
    ]

    def test_continued_commands_allowed(self):
        self.checkout("issue-12-x")
        for command in self.CONTINUED_ALLOWED:
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")

    def test_raw_scan_joins_continuations(self):
        # C5: an unclosed quote sends the command to the raw scan, which reads the joined text.
        for command, message in (("git add \\\n  -A 'x", self.BROAD_ADD),
                                 ("gh pr \\\n  merge 5 'x", self.MERGE),
                                 ("git \\\n  push origin main 'x", self.PUSH)):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(message, result.stderr)
                self.assertIn("could not be parsed", result.stderr)
        result = self.run_command("git status \\\n  --short 'x")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_raw_scan_sees_a_continuation_after_an_apostrophe_heredoc(self):
        # F-266-1: an apostrophe in a heredoc body left a single quote open, so the join
        # stopped. Since #273 the body is read apart, so the parsed check refuses; with a line
        # that still can't be parsed, the raw scan refuses the same commands.
        heredoc = "cat <<EOF\nit's done\nEOF\n"
        message = "git commit -F - <<'EOF'\ndon't\nEOF\n"
        for command, reason in ((heredoc + "git \\\n  push origin main", self.PUSH),
                                (heredoc + "git add \\\n  -A", self.BROAD_ADD),
                                (heredoc + "git commit -m x \\\n  --no-verify", self.NO_VERIFY),
                                (message + "git add \\\n  -A", self.BROAD_ADD),
                                (message + "gh pr \\\n  merge 5", self.MERGE)):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(reason, result.stderr)
            with self.subTest(command=command, check="raw scan"):
                result = self.assert_refused(command + self.UNPARSEABLE, message=reason)
                self.assertIn("could not be parsed", result.stderr)
        # After such a heredoc the continued form gets exactly the one-line form's result
        # (both refused since #264 C8 gave the raw scan a `git commit -n` pattern).
        continued = heredoc + "git commit -m x \\\n  -n"
        self.assertEqual(self.run_command(continued).returncode,
                         self.run_command(heredoc + "git commit -m x -n").returncode)
        for command in (message + "git log \\\n  --oneline",
                        message + "git status --short",
                        heredoc + "git add \\\n  README.md"):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")

    def test_continued_push_gets_the_one_line_result(self):
        # C7: the opt-in stays exactly as narrow; a continued push matches its one-line form.
        self.checkout("issue-1")
        for command, allowed in (("git push -u origin \\\n  issue-1", True),
                                 ("git push origin \\\n  main", False),
                                 ("git push --force \\\n  origin issue-1", False),
                                 ("git push origin issue-1 \\\n  && git push origin main", False)):
            with self.subTest(command=command):
                one_line = " ".join(command.replace("\\\n", " ").split())
                result = self.run_command(command, SANDBOX)
                self.assertEqual(result.returncode, self.run_command(one_line, SANDBOX).returncode)
                if allowed:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, "")
                else:
                    self.assert_push_blocked(result)

    def test_env_file_refused_across_a_continuation(self):
        # C8
        for command in ("cat \\\n.env", "cat \\\n  .env"):
            with self.subTest(command=command):
                result = self.run_command(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("don't open, print or copy `.env` files", result.stderr)
        for command in ("cat \\\n.env.example", "cat \\\n  .env.example"):
            with self.subTest(command=command):
                self.assertEqual(self.run_command(command).returncode, 0)

    def test_hook_docstring_describes_continuations(self):
        # C12: the docstring states the join and names the continuation forms left open.
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        for text in ("a backslash-newline outside single quotes and comments is joined before any check, as bash does",
                     "A line continuation inside a heredoc body"):
            self.assertIn(text, doc)
        known_gaps = doc[doc.index("Known gaps"):]
        self.assertIn("A line continuation inside a heredoc body", known_gaps)

    # Issue #264: the guard checks the git or gh command bash runs, from every `git` or
    # `gh` word (D-264-1 B), with ANSI-C quoting decoded, redirections read both ways,
    # substitutions checked and the push opt-in's branches read in the payload's `cwd`.

    def assert_refused(self, command, env=None, message="Blocked by the agent kit"):
        result = self.run_command(command, env)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Blocked by the agent kit", result.stderr)
        self.assertIn(message, result.stderr)
        return result

    def assert_allowed(self, command, env=None):
        result = self.run_command(command, env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")

    KEYWORD_REFUSED = [  # C1; each with its rule's message (#281 C5, F-264-21)
        ("time git push origin main", PUSH), ("time -p git push origin main", PUSH),
        ("if true; then git push origin main; fi", PUSH), ("if git push origin main; then :; fi", PUSH),
        ("if false; then :; elif git push origin main; then :; fi", PUSH),
        ("if false; then :; else git push origin main; fi", PUSH),
        ("for x in 1; do git push origin main; done", PUSH),
        ("while true; do git push origin main; done", PUSH),
        ("until false; do git push origin main; done", PUSH), ("{ git push origin main; }", PUSH),
        ("f() { git push origin main; }; f", PUSH), ("! git push origin main", PUSH),
        ("coproc git push origin main", PUSH),
        ("if true; then git add -A; fi", BROAD_ADD), ("if true; then gh pr merge 5; fi", MERGE),
    ]

    def test_shell_keywords_dont_hide_the_command(self):
        self.checkout("issue-12-x")
        for command, message in self.KEYWORD_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)

    WRAPPERS = ["nohup", "exec", "nice", "nice -n 5", "timeout 5", "timeout -s KILL 5", "env -i",
                "env -u HOME", "env -i FOO=1", "sudo -u someone", "command -p", "stdbuf -o0", "setsid"]
    WRAPPED = [
        ("git push origin main", PUSH), ("git commit --no-verify -m x", NO_VERIFY),
        ("git commit -am x", COMMIT_ALL), ("git add -A", BROAD_ADD),
        ("git -c core.hooksPath=/dev/null commit -m x", HOOKS_PATH), ("gh pr merge 5", MERGE),
        ("gh api -X PUT repos/o/r/pulls/5/merge", MERGE),
    ]

    def test_wrappers_dont_hide_the_command(self):  # C2
        self.checkout("issue-12-x")
        for prefix in self.WRAPPERS:
            for command, message in self.WRAPPED:
                with self.subTest(prefix=prefix, command=command):
                    self.assert_refused(f"{prefix} {command}", message=message)

    ANSI_C_REFUSED = [  # C3
        ("git $'push' origin main", PUSH), ('git $"push" origin main', PUSH),
        ("gh pr $'merge' 5", MERGE), ("git $'add' -A", BROAD_ADD),
        ("git commit $'--no-verify' -m x", NO_VERIFY), ("$'git' push origin main", PUSH),
        ("git $'\\x70ush' origin main", PUSH), ("git $'\\160ush' origin main", PUSH),
        ("gh pr $'\\x6derge' 5", MERGE),
    ]

    def test_ansi_c_and_locale_quoting_dont_hide_a_word(self):
        self.checkout("issue-12-x")
        for command, message in self.ANSI_C_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)

    def test_ansi_c_escapes_decode_as_bash_decodes_them(self):  # C3
        spec = importlib.util.spec_from_file_location("guard_git_ansi_c", GUARD)
        guard_git = importlib.util.module_from_spec(spec)
        before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec.loader.exec_module(guard_git)
        finally:
            sys.dont_write_bytecode = before
        for body, decoded in (("\\x70ush", "push"), ("\\160ush", "push"), ("\\u0070ush", "push"),
                              ("\\U00000070ush", "push"), ("a\\nb", "a\nb"), ("a\\tb", "a\tb"),
                              ("it\\'s", "it's"), ("\\\\", "\\"), ("\\e", "\x1b"), ("\\cA", "\x01"),
                              ("\\q", "\\q"), ("\\x7", "\x07")):
            with self.subTest(body=body):
                self.assertEqual(guard_git.decode_ansi_c(body), decoded)

    GLUED_REDIRECTION_REFUSED = [  # C4
        ("git push>log origin main", PUSH), ("git push>>log origin main", PUSH),
        ("git add -A>log", BROAD_ADD), ("git commit --no-verify>log -m x", NO_VERIFY),
    ]
    LEADING_REDIRECTION_REFUSED = [  # C5 (F-257-16)
        (">x git push origin main", PUSH), ("true;>x git push origin main", PUSH),
        ("true; >x git push origin main", PUSH), ("2>/dev/null git push origin main", PUSH),
        (">x git commit --no-verify -m x", NO_VERIFY), (">x git commit -am x", COMMIT_ALL),
        ("2>/dev/null git add -A", BROAD_ADD), ("<y git add .", BROAD_ADD),
        (">x git -c core.hooksPath=/dev/null commit -m x", HOOKS_PATH),
        (">x VAR=1 git push origin main", PUSH), ("VAR=1 >x git push origin main", PUSH),
        (">x env git push origin main", PUSH),
    ]
    LEADING_REDIRECTION_ALLOWED = [">x git status", "2>/dev/null git log --oneline",
                                   ">x git commit -m x", "git status 2>/dev/null"]

    def test_redirections_dont_hide_the_command(self):
        self.checkout("issue-12-x")
        for command, message in self.GLUED_REDIRECTION_REFUSED + self.LEADING_REDIRECTION_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        for command in self.LEADING_REDIRECTION_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command)

    SUBSTITUTION_REFUSED = [  # C6 (F-257-19)
        ("echo `gh pr merge 5`", MERGE), ("echo `git push origin main`", PUSH),
        ("echo `git commit --no-verify -m x`", NO_VERIFY), ("echo `git add -A`", BROAD_ADD),
        ("x=`gh api -X PUT repos/o/r/pulls/5/merge`", MERGE), ("echo `gh pr -R o/r merge 5`", MERGE),
        ("true; echo `git push origin main`", PUSH), ('echo "`git push origin main`"', PUSH),
        ('git commit -m "fix `git push origin main`"', PUSH), ("echo `>x git push origin main`", PUSH),
        ("echo a`git push origin main`b", PUSH), ('echo "$(gh pr merge 5)"', MERGE),
        ('echo "$(git push origin main)"', PUSH), ('x="$(git add -A)"', BROAD_ADD),
        ('git commit -m "fix $(git push origin main)"', PUSH),
    ]
    SUBSTITUTION_ALLOWED = [
        "echo 'a `gh pr merge` b'", "git commit -m 'use `git push` later'", "echo '$(gh pr merge 5)'",
        "echo \\`gh pr merge 5\\`", "echo `git status`", 'echo "$(git status)"',
        'git commit -m "see `make test`"',
    ]

    def test_substitutions_dont_hide_the_command(self):
        self.checkout("issue-12-x")
        for command, message in self.SUBSTITUTION_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        for command in self.SUBSTITUTION_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command)
        # In the raw scan of a command that can't be parsed, a backtick before gh matches.
        result = self.assert_refused("x; echo `gh pr merge 5` 'x", message=self.MERGE)
        self.assertIn("could not be parsed", result.stderr)

    def test_a_backticked_command_in_a_quoted_heredoc_is_data(self):
        # C6's either-result case: refused by #264 (D-264-5 A), data since #273 C1, since git
        # reads the body as its commit message; cat's body is still read as commands.
        self.assert_allowed("git commit -F - <<'EOF'\nsee `gh pr merge 5`\nEOF")
        self.assert_refused("cat <<'EOF'\nsee `gh pr merge 5`\nEOF", message=self.MERGE)

    RAW_PATH_REFUSED = [  # C7
        ("x; /usr/bin/gh pr -R o/r merge 5 'x", MERGE), ("x; /usr/bin/git push origin main 'x", PUSH),
        ("x; ./git push origin main 'x", PUSH), ("x; /usr/bin/gh api repos/o/r/pulls/5/merge 'x", MERGE),
        ("x; /usr/bin/git add -A 'x", BROAD_ADD),
    ]

    def test_raw_scan_matches_a_path_before_the_command(self):
        for command, message in self.RAW_PATH_REFUSED:
            with self.subTest(command=command):
                result = self.assert_refused(command, message=message)
                self.assertIn("could not be parsed", result.stderr)
        self.assert_allowed("x; /usr/bin/git status 'x")

    APOSTROPHE_HEREDOC = "git commit -F - <<'EOF'\ndon't\nEOF\n"
    RAW_COMMIT_N_REFUSED = [  # C8, each before UNPARSEABLE
        "git commit -m x -n", "git commit -n -m x", "git commit -nm x", "git commit -nmx",
        "git commit -vn -m x", "git commit -qn -m x", "git commit -an -m x", "git -C . commit -n -m x",
        "git commit -m x \\\n  -n", "git commit --no-verify -m x", "git commit --no-veri -m x",
        # The raw scan can't trust quotes, so it fails closed on a message naming `-n`.
        "git commit -m 'fix -n handling'",
    ]
    RAW_COMMIT_N_ALLOWED = [
        "git commit -m note", "git commit -mnote", "git commit -mn", "git commit -m x -uno",
        "git commit -Fnotes.txt", "git commit -m x; git log -n 5", "git log -n 5",
        "head -n 5 README.md", "git status --short",
    ]

    def test_raw_scan_refuses_commit_n(self):
        # The suffix must stay unparseable for these cases to reach the raw scan (C8).
        spec = importlib.util.spec_from_file_location("guard_git_raw_n", GUARD)
        guard_git = importlib.util.module_from_spec(spec)
        before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec.loader.exec_module(guard_git)
        finally:
            sys.dont_write_bytecode = before
        joined = guard_git.join_continuations("git status" + self.UNPARSEABLE)
        self.assertIsNone(guard_git.segments(guard_git.normalize(joined)))
        for command in self.RAW_COMMIT_N_REFUSED:
            with self.subTest(command=command):
                result = self.assert_refused(command + self.UNPARSEABLE, message=self.NO_VERIFY)
                self.assertIn("could not be parsed", result.stderr)
        result = self.assert_refused("x; git commit -n -m y 'x", message=self.NO_VERIFY)
        self.assertIn("could not be parsed", result.stderr)
        for command in self.RAW_COMMIT_N_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command + self.UNPARSEABLE)
        # After a commit message holding an apostrophe, a command gets the result it has on a
        # line of its own (#273 C8): attached option values are still over-refused (#272).
        for command in self.RAW_COMMIT_N_REFUSED + self.RAW_COMMIT_N_ALLOWED:
            with self.subTest(command=command, after="an apostrophe message"):
                self.assertEqual(self.run_command(self.APOSTROPHE_HEREDOC + command).returncode,
                                 self.run_command(command).returncode)
        self.assert_allowed(self.APOSTROPHE_HEREDOC + "git commit -m 'fix -n handling'")
        for command in ("git commit -mnote", "git commit -mn", "git commit -m x -uno",
                        "git commit -Fnotes.txt"):
            with self.subTest(command=command, after="an apostrophe message"):
                self.assert_refused(self.APOSTROPHE_HEREDOC + command, message=self.NO_VERIFY)

    OPT_IN_REFUSED = [  # C9
        "time git push origin issue-1", "nohup git push -u origin issue-1", "{ git push origin issue-1; }",
        "env -i git push origin issue-1", "git $'push' origin issue-1", "git $'\\x70ush' origin issue-1",
        "git push>log origin issue-1", ">x git push origin issue-1", "echo `git push origin issue-1`",
        'echo "$(git push origin issue-1)"',
    ]

    def test_push_opt_in_stays_exactly_as_narrow(self):
        self.checkout("issue-1")
        for command in ("git push origin issue-1", "git push -u origin issue-1"):
            with self.subTest(command=command):
                self.assert_allowed(command, SANDBOX)
        for command in self.OPT_IN_REFUSED:
            with self.subTest(command=command):
                self.assert_push_blocked(self.run_command(command, SANDBOX))

    def make_repo(self, name, branch, extra_branch=None, origin_head=None):
        path = self.workdir / name
        path.mkdir()
        config = GIT_TEST_CONFIG
        for args in (["init", "-q", "-b", "main"], ["commit", "-q", "--allow-empty", "-m", "x"]):
            subprocess.run(["git", *config, *args], cwd=path, check=True, capture_output=True)
        if extra_branch:
            subprocess.run(["git", "branch", extra_branch], cwd=path, check=True, capture_output=True)
        if branch != "main":
            subprocess.run(["git", "checkout", "-q", "-b", branch], cwd=path, check=True, capture_output=True)
        if origin_head:
            subprocess.run(["git", "symbolic-ref", "refs/remotes/origin/HEAD",
                            f"refs/remotes/origin/{origin_head}"], cwd=path, check=True, capture_output=True)
        return path

    def run_in(self, hook_dir, command, payload_cwd="absent"):
        payload = {"tool_name": "Bash", "tool_input": {"command": command}}
        if payload_cwd != "absent":
            payload["cwd"] = payload_cwd
        env = {k: v for k, v in os.environ.items() if k not in PUSH_VARS}
        env.update(SANDBOX)
        return subprocess.run([sys.executable, "-B", str(GUARD)], input=json.dumps(payload),
                              cwd=hook_dir, env=env, capture_output=True, text=True, timeout=30)

    def test_push_opt_in_reads_branches_in_the_payload_cwd(self):  # C10 (F-257-23)
        repo_a = self.make_repo("cwd-a", "issue-12-x")
        repo_b = self.make_repo("cwd-b", "main", extra_branch="issue-12-x")
        repo_c = self.make_repo("cwd-c", "issue-12-x", origin_head="issue-12-x")
        missing = str(self.workdir / "no-such-folder")
        pushes = ("git push -u origin issue-12-x", "git push origin issue-12-x")
        for payload_cwd in (str(repo_b), missing, str(repo_c)):
            for command in pushes:
                with self.subTest(cwd=payload_cwd, command=command):
                    self.assert_push_blocked(self.run_in(repo_a, command, payload_cwd))
        for hook_dir, payload_cwd in ((repo_b, str(repo_a)), (repo_a, "absent")):
            with self.subTest(hook_dir=hook_dir, cwd=payload_cwd):
                result = self.run_in(hook_dir, "git push -u origin issue-12-x", payload_cwd)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
        for command in ("git push -u origin issue-12-x", "git status"):
            with self.subTest(command=command, cwd=5):
                result = self.run_in(repo_a, command, 5)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("could not check this command", result.stderr)

    ALLOWED_264 = [  # C11
        "git status", "time make verify", "nohup make test", "env -i git status", "time git commit -m x",
        "if true; then git status; fi", "{ git log --oneline; }", "timeout 5 git fetch origin",
        "HUMAN_APPROVED=1 git commit -m x", "time gh pr view 5", "nohup gh pr list --search merge",
        "echo push", "git log --grep=push", 'git commit -m "time git push origin main"',
        "git commit -m $'line one\\nline two'",
    ]

    COMMENT_IN_SUBSTITUTION_REFUSED = [  # #264 fix 1 (F-264-1): `#` there is not a comment
        ("x=`echo a;#`;git push origin main", PUSH), ("x=`echo #`;gh pr merge 5", MERGE),
        ("echo ${x:- #};git push origin main", PUSH),
        ("x=`echo #`;git commit -m x \\\n  --no-verify", NO_VERIFY),
    ]
    COMMENT_IN_SUBSTITUTION_ALLOWED = [
        "x=`echo #`; git status", "echo ${x:- #}; git log --oneline",
    ]

    def test_a_hash_inside_backticks_or_braces_is_not_a_comment(self):
        self.checkout("issue-12-x")
        for command, message in self.COMMENT_IN_SUBSTITUTION_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        for command in self.COMMENT_IN_SUBSTITUTION_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command)

    NESTED_QUOTE_COMMENT_REFUSED = [  # #264 fix 2 (F-264-5): no comment after a substitution
        ('echo "$(echo " #")";git push origin main', PUSH),
        ('git commit -m "$(printf "%s #1" x)"; git push origin main', PUSH),
        ('echo "`echo " #"`";gh pr merge 5', MERGE),
        ('x="$(echo " #")"; gh pr merge 5', MERGE),
        ("echo ${x:-$(echo }) #};git push origin main", PUSH),
        ("echo ${x:-`echo }` #};git push origin main", PUSH),
        # The continuation read with the same rule, and a kept comment that can't be parsed.
        ('echo "$(echo " #")"; git commit -m x \\\n  --no-verify', NO_VERIFY),
        ("x=$(date) # it's\ngit -C . push origin main", PUSH),
    ]
    NESTED_QUOTE_COMMENT_ALLOWED = [
        'echo "$(echo " #")"; git status', 'git commit -m "$(printf "%s #1" x)"',
        "x=$(git rev-parse HEAD) # note", "echo ${x:-a} # note", "x=`date` # note",
    ]

    def test_no_comment_is_dropped_after_a_substitution_opens(self):
        self.checkout("issue-12-x")
        for command, message in self.NESTED_QUOTE_COMMENT_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        for command in self.NESTED_QUOTE_COMMENT_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command)
        # The over-refusal this causes, failing closed, is named in the docstring. The last
        # two were fix 1's allowed controls; fix 2 keeps comments after a substitution.
        for command, message in (("x=$(date) # then git push origin main", self.PUSH),
                                 ("x=`echo a`; true # git push origin main", self.PUSH),
                                 ("echo ${x}; true # gh pr merge 5", self.MERGE)):
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        over_refused = doc[doc.index("Over-refused by design"):doc.index("Line continuations")]
        self.assertIn("x=$(date) # then git push origin main", over_refused)

    # #264 fix 3 (F-264-7): places where bash reads a `#` at the start of a word as text.
    HASH_AS_TEXT_REFUSED = [
        ("(( 1 #)); gh pr merge 5", MERGE), ("(( 1 #)); git push origin main", PUSH),
        ("for (( i=0 #; i<1; i++ )); do :; done; gh pr merge 5", MERGE),
        ("let '1'; (( #)) ; gh pr merge 5", MERGE),
        ("if (( #)); then :; fi; gh pr merge 5", MERGE), ("f() (( #)); gh pr merge 5", MERGE),
        ("echo $[ 1 #]; gh pr merge 5", MERGE), ('echo "$[ 1 #]"; gh pr merge 5', MERGE),
        # Array subscripts: an associative array's key may hold `#` and blanks.
        ("declare -A a; a[x #]=1; gh pr merge 5", MERGE),
        ("declare -A a; a[ #]+=1; git push origin main", PUSH),
        ("declare -A a=([x #]=1); gh pr merge 5", MERGE),
        # The regex word after `=~`, and extglob patterns (always on inside `[[ ]]`).
        ("[[ x =~ ( #) ]]; gh pr merge 5", MERGE), ("[[ x =~ a( #) ]]; gh pr merge 5", MERGE),
        ("[[ x == @( #) ]]; gh pr merge 5", MERGE), ("echo !( #); gh pr merge 5", MERGE),
        ("echo *( #); gh pr merge 5", MERGE), ("echo ?( #); gh pr merge 5", MERGE),
        ("echo +( #); gh pr merge 5", MERGE),
        # The continuation read with the same rule.
        ("for (( i=0 #; i<1; i++ )); do :; done; git commit -m x \\\n  --no-verify", NO_VERIFY),
    ]
    HASH_AS_TEXT_ALLOWED = [
        "(( n++ )) # note", "(( n++ )); git status", "for (( i=0; i<3; i++ )); do git status; done",
        "[[ x =~ ^a ]] # note", "a[1]=x # note",
    ]

    def test_no_comment_is_dropped_where_bash_reads_a_hash_as_text(self):
        self.checkout("issue-12-x")
        for command, message in self.HASH_AS_TEXT_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        for command in self.HASH_AS_TEXT_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command)
        # The over-refusal this causes, failing closed, is named in the docstring.
        self.assert_refused("(( n++ )) # then git push origin main", message=self.PUSH)
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        over_refused = doc[doc.index("Over-refused by design"):doc.index("Line continuations")]
        self.assertIn("(( n++ )) # then git push origin main", over_refused)

    # #264 fix 4 (D-264-9 B): the command is also read with no comment dropped, so a `#`
    # bash reads as text in a place the guard doesn't know can't hide what follows it.
    C = "\\\n"  # a backslash-newline line continuation
    NO_DROP_REFUSED = [
        # F-264-10: the regex word glued to `=~`.
        ("[[ x =~( #) ]]; gh pr merge 5", MERGE), ("[[ x =~( #) ]]; git push origin main", PUSH),
        ("[[ x =~( #) ]]; git commit --no-verify -m x", NO_VERIFY),
        ("[[ x =~|( #) ]]; gh pr merge 5", MERGE), ("[[ (x =~( #)) ]]; gh pr merge 5", MERGE),
        ("if [[ x =~( #) ]]; then :; fi; gh pr merge 5", MERGE),
        ("[[ x\t=~( #) ]]; gh pr merge 5", MERGE), ("[[ x =~" + C + "( #) ]]; gh pr merge 5", MERGE),
        ("[[ x =~( #) ]]; cat .env", ".env"),
        # F-264-11: an opener split by a continuation, the command continued after the `#`.
        ("(" + C + "( #)); gh pr" + C + " merge 5", MERGE),
        ("(" + C + "( #)); git commit -m x" + C + " --no-verify", NO_VERIFY),
        ("for (" + C + "( i=0 #; i<1; i++ )); do :; done; gh pr" + C + " merge 5", MERGE),
        ("declare -A a; a" + C + "[x #]=1; gh pr" + C + " merge 5", MERGE),
        ("declare -A a=" + C + "([x #]=1); gh pr" + C + " merge 5", MERGE),
        ("[[ x == @" + C + "( #) ]]; gh pr" + C + " merge 5", MERGE),
        ("echo $" + C + "{x:- #}; gh pr" + C + " merge 5", MERGE),
        ("[[ x =" + C + "~ ( #) ]]; gh pr" + C + " merge 5", MERGE),
        # The no-drop reading can't be parsed (a later comment holds an apostrophe): the
        # comments whose quotes close stay kept, and the rest gets the raw scan.
        ("[[ x =~( #) ]]; \"git\" push origin main # it's", PUSH),
        ("[[ x =~( #) ]]; git $'push' origin main # it's", PUSH),
        ("[[ x =~( #) ]]; echo it's\n'; git push origin main #'", PUSH),
    ]
    NO_DROP_ALLOWED = [
        "git status # it's fine", "git log --oneline -5 # what's new", "echo done # don't push",
        "make test # runs the suite", "(( n++ )) # it's ok\ngit status", "a[1]=x # don't",
        "git commit -m 'fix -n handling' # it's done", 'git commit -m "$(cat m.txt)" # it\'s done',
        "make verify BASE=$(git merge-base HEAD origin/main) # don't worry",
        'echo "it\'s" # a "quoted" note', 'git status # "unbalanced', "git status # it's\ngit log # don't",
        "echo push # push it later", "for f in $(ls); do echo \"$f\"; done # loop",
    ]
    # Amended C11 (D-264-9 B): a comment naming a forbidden git or gh command is refused,
    # failing closed, even with no opener before it. The first was an ALLOWED_264 case;
    # the next were fix 2's and fix 3's allowed controls.
    COMMENT_NAMING_REFUSED = [
        ("true\n# then git push origin main", PUSH), ("true # git push origin main\nx=$(date)", PUSH),
        ("let n=1 # git push origin main", PUSH), ("[ -f x ] # gh pr merge 5", MERGE),
        ('echo "((" # git push origin main', PUSH), ("echo '@(' # gh pr merge 5", MERGE),
        ("x=~/bin # gh pr merge 5", MERGE), ("true # git push origin main\n(( n++ ))", PUSH),
        ("true # git push origin main", PUSH), ("echo hi # don't git push origin main", PUSH),
        ("git status # it's\ngit commit -m 'fix -n handling'", NO_VERIFY),
    ]

    def test_comments_are_also_read_with_none_dropped(self):
        self.checkout("issue-12-x")
        for command, message in self.NO_DROP_REFUSED + self.COMMENT_NAMING_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        for command in self.NO_DROP_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command)
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        over_refused = doc[doc.index("Over-refused by design"):doc.index("Line continuations")]
        for text in ("D-264-9", "true # git push origin main", "# then git push origin main",
                     "git commit -m 'fix -n handling'"):
            self.assertIn(text, over_refused)

    # #264 fix 5 (D-264-10 B, F-264-12): bash ignores the quotes in a real comment, but
    # every reading pairs them, so a quote in one comment can pair with a later one and
    # hide the lines between. When a kept comment holds a quote, the whole text also gets
    # the raw scan.
    @staticmethod
    def comment_quotes_swallow(command, opener="=~("):
        """F-264-12 shape 1: every reading parses, and `command` sits inside a quote in each."""
        return ("[[ x %s #'\n') ]]; x=1 #'\n[[ x %s #'\n') ]]\n%s\n#'"
                % (opener, opener, command))

    @staticmethod
    def comment_quotes_two_lines(command):
        """F-264-12 shape 2: the no-drop reading can't be parsed (the fallback)."""
        return "[[ x =~( #) ]]; echo it's\n'; %s #'" % command

    COMMENT_QUOTE_REFUSED = [
        ("git push origin main", PUSH), ("gh pr merge 5", MERGE),
        ("git commit --no-verify -m x", NO_VERIFY), ("git add -A", BROAD_ADD),
        ("git commit -n -m x", NO_VERIFY), ("git -c core.hooksPath=/x commit -m x", HOOKS_PATH),
    ]
    # The forms with a quoted word are in UNWRAPPED_REFUSED (#286).
    COMMENT_QUOTE_ALLOWED = [
        "git status # it's fine", "make verify BASE=$(git merge-base HEAD main) # don't worry",
        'git commit -m "$(cat .scratch/msg.txt)"', 'git commit -m "$(cat .scratch/msg.txt)" # it\'s done',
        "git commit -F - <<'EOF'\nDon't drop comments (#264)\n\nAI assisted\nEOF",
        "git commit -F - <<EOF\nFix #264: it's read\nEOF",
        "git commit -F - <<'EOF'\nFix the guard (#264): it's read, \"quoted\"\n\nAI assisted\nEOF",
        "HUMAN_APPROVED=1 git commit -F - <<'EOF'\nFix #264: don't drop it\n\nAI assisted\nEOF",
        'git diff --stat # "quoted" words', 'git add a.py # the "new" file\ngit commit -m "Add a"',
        "make verify BASE=90bcbf7 # it's 'quoted'",
    ]
    # Over-refused by design (D-264-10): after a comment whose quotes close, the raw scan
    # reads the whole text and can't trust quotes.
    COMMENT_QUOTE_OVER_REFUSED = [
        ('git commit -m "Fix --no-verify docs" # see "notes"', NO_VERIFY),
        ("git config --get core.hooksPath # the 'value'", HOOKS_PATH),
    ]

    def test_a_quote_in_a_kept_comment_raw_scans_the_whole_text(self):
        self.checkout("issue-12-x")
        for command, message in self.COMMENT_QUOTE_REFUSED:
            for text in (self.comment_quotes_swallow(command), self.comment_quotes_two_lines(command)):
                with self.subTest(command=text):
                    self.assert_refused(text, message=message)
        for opener in ("=~|(", "=~ ("):
            with self.subTest(opener=opener):
                self.assert_refused(self.comment_quotes_swallow("gh pr merge 5", opener),
                                    message=self.MERGE)
        double = '[[ x =~( #"\n") ]]; x=1 #"\n[[ x =~( #"\n") ]]\ngit push origin main\n#"'
        self.assert_refused(double, message=self.PUSH)
        for command in self.COMMENT_QUOTE_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command)
        for command, message in self.COMMENT_QUOTE_OVER_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        over_refused = doc[doc.index("Over-refused by design"):doc.index("Line continuations")]
        for text in ("D-264-10", 'git commit -m "Fix --no-verify docs" # see "notes"',
                     "git config --get core.hooksPath # the 'value'"):
            self.assertIn(text, over_refused)

    # #264 fix 6: the raw scan's multi-word patterns took cubic or quadratic time, and a
    # hook that runs past the tool's hook timeout may let the command through. Each large
    # command below gets the raw scan (a quote in a kept comment) and must finish quickly.
    # The bounds are generous: at 6aa5fc9 the first took over two minutes.
    RAW_SCAN_SLOW_BEFORE = [
        ("gh pr view 5 # 'x'\n" * 3000, None),
        ("gh api x # 'x'\n" * 3000, None),
        ("echo '" + "git commit " * 3000 + "' # 'x'", None),
        ("gh " * 600 + "pr " * 600 + "# 'x'", None),
        ("gh pr view 5 # 'x'\n" * 3000 + "gh pr merge 5", MERGE),
        ("git commit -m x # 'x'\n" * 3000 + "git commit -n -m x", NO_VERIFY),
        # #281 C9: the raw scan's rewrite of git's global options and `git-<sub>` words.
        ("git -C git " * 3000 + "# 'x'", None),
        ("git " + "-C " * 6000 + "# 'x'", None),
        ("git-x -c " * 3000 + "# 'x'", None),
        ("git --attr-source x " * 3000 + "# 'x'\n/usr/lib/git-core/git-push origin main", PUSH),
        # #283 C8: `git subtree` then `push`, a section action then `core`, and the names.
        ("git subtree " * 3000 + "# 'x'\ngit subtree -P d push origin main", PUSH),
        ("git config --remove-section foo " * 3000 + "# 'x'\ngit config --remove-section core",
         "or remove `core`"),
        ("git config --remove-section foo # 'x'\n" * 3000, None),
        ("git-" * 30000 + " # 'x'", None),
        ("GIT-X.exe Git remote " * 3000 + "# 'x'\nGIT remote-https origin x",
         "Don't run a git remote helper"),
        # #310 C6: `git for-each-repo` and an in-command help.autocorrect.
        ("git for-each-ref " * 3000 + "# 'x'\ngit for-each-repo --config=kit.r status",
         "Don't run git for-each-repo"),
        ("git -c help.format=man " * 3000 + "# 'x'\ngit -c help.autocorrect=1 pus",
         "Don't set help.autocorrect in the command"),
        # #286 C7: quoted and escaped words, unwrapped.
        ("\"gh\" pr view 5 # 'x'\n" * 3000, None),
        ("$'\\x61' " * 40000 + "# 'x'", None),
        ("\\a" * 100000 + " # 'x'", None),
        ("$'" * 100001 + "\n\"git\" push", PUSH),
        # F-286-1: one long word of escapes with a wide character, which only the unwrapping
        # decodes, since the double quote never closes.
        ("\"\n$'" + "\\101" * 80000 + "\U0001f600'", None),
        ("\"\n$'" + "\\x41" * 80000 + "\U0001f600'", None),
    ]

    def test_the_raw_scan_runs_in_linear_time(self):
        for command, message in self.RAW_SCAN_SLOW_BEFORE:
            with self.subTest(command=command[:40]):
                start = time.monotonic()
                result = self.run_command(command)
                self.assertLess(time.monotonic() - start, 10)
                if message:
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn(message, result.stderr)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)

    # #264 fix 7: every git or gh word starts a command (D-264-1 B), and the parsed checks
    # read every later word again for each start: quadratic time, cubic for `gh pr` options,
    # in the number of git or gh words in one simple command. Each command below is parsed
    # (no raw scan) and must finish quickly. The bounds are generous: at 7fc93e3 the first
    # took about a minute and the others 10 to 20 seconds.
    MANY_STARTS_SLOW_BEFORE = [
        ("gh pr -x " * 3000, None),
        ("git commit " * 6000, None),
        ("git status " * 8000 + "git commit -n", NO_VERIFY),
        ("git -c x " * 8000 + "git -c core.hooksPath=/x status", HOOKS_PATH),
        # #281: `git-<sub>` starts, the new value-taking options and the alias check.
        ("/usr/lib/git-core/git-status " * 8000 + "git-commit -n", NO_VERIFY),
        ("git --attr-source x " * 8000 + "git status", None),
        ("git --config-env x " * 8000 + "git -c alias.p=push p", "Don't define a git alias"),
        # #280 C8: the reading of `git config` options.
        ("git config --get " * 8000 + "git config core.hooksPath /x", HOOKS_PATH),
        # #283 C8: `push` after `subtree`, and `core` after a section action.
        ("git subtree -x " * 8000 + "git subtree push -P d origin main", PUSH),
        ("git subtree -x " * 8000, None),
        ("git config --remove-section foo " * 8000, None),
        ("git config --remove-section foo " * 8000 + "git config --remove-section core",
         "or remove `core`"),
        # #310 C6: `git for-each-repo` and an in-command help.autocorrect.
        ("git -c help.format=man for-each-ref " * 8000 + "git for-each-repo --config=kit.r status",
         "Don't run git for-each-repo"),
        ("git -C . " * 8000 + "-c help.autocorrect=1 pus", "Don't set help.autocorrect in the command"),
        # #273 C9: the heredoc readers, at every level, with each body read once.
        ("cat <<E\n" * 5000, None),
        ("cat <<E\n" * 5000 + "git push origin main", PUSH),
        ("git commit -F - <<'E'\nx\nE\n" * 3000 + "git push origin main", PUSH),
        ("git commit -F - <<'E'\nx git push\nE\n" * 3000, None),
        ("bash <<'E'\n" * 200 + "git push origin main", PUSH),
        ("cat " + "<<E " * 3000 + "\n" + "E\n" * 3000 + "git push origin main", PUSH),
        ("cat <<E\n$(\nE\n" * 3000, "could not check this command"),
        ("x $(cat <<'E'\nx\nE\n) " * 3000 + "git push origin main", PUSH),
        # F-273-5, D-273-6: the readings of a body from its first substitution with an unsure end.
        ("cat <<E\n" + "$(echo 'x') it's\n" * 5000 + "E", None),
        ("cat <<E\n" + "`echo $(date)` $(date) it's\n" * 5000 + "$(case x in x) git push origin main;; esac)\nE", PUSH),
        ("cat <<E\n" + "$(cat <<'X'\n1) one\nX\nx\n) it's\n" * 3000 + "E", None),
        ("cat <<E\ndon't $(cat <<'X'\n1) one\nX\n" + "echo it's\n" * 5000 + "git push origin main\n) it's\nE", PUSH),
        ("cat <<E\n" + "$(date) `x` " * 5000 + "$(cat <<X\nX\n)\nE", None),
        # F-273-6: the same from a `${` that isn't a plain `${name}`.
        ("cat <<E\n" + "${x#'`'} it's `date`\n" * 5000 + "`git push origin main`\nE", PUSH),
        ("cat <<E\n" + "${x} `echo ${x}` " * 5000 + "${x:-y}\nE", None),
    ]
    # #273 C9: bodies nested in bodies and in substitutions: read once each, or refused past
    # MAX_DEPTH, and never read twice at each depth (2^depth).
    NESTED_BODIES = [
        "".join(f"bash <<'E{n}x'\n" for n in range(depth)) + "git push origin main\n"
        + "".join(f"E{n}x\n" for n in reversed(range(depth))) for depth in (10, 19, 200)
    ] + ["".join(f"echo $(cat <<E{n}x\n" for n in range(depth)) + "git push origin main\n"
         + "".join(f"E{n}x\n)\n" for n in reversed(range(depth))) for depth in (10, 19, 200)]

    def test_nested_heredoc_bodies_are_read_in_linear_time(self):
        for command in self.NESTED_BODIES:
            with self.subTest(length=len(command)):
                start = time.monotonic()
                self.assert_refused(command)
                self.assertLess(time.monotonic() - start, 10)

    def test_the_parsed_checks_run_in_linear_time(self):
        for command, message in self.MANY_STARTS_SLOW_BEFORE:
            with self.subTest(command=command[:40]):
                start = time.monotonic()
                result = self.run_command(command)
                self.assertLess(time.monotonic() - start, 10)
                if message:
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn(message, result.stderr)
                    self.assertNotIn("could not be parsed", result.stderr)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_commands_allowed_today_stay_allowed_wrapped_or_not(self):
        self.checkout("issue-12-x")
        for command in self.ALLOWED_264:
            with self.subTest(command=command):
                self.assert_allowed(command)

    OVER_REFUSED_264 = [  # D-264-1 B fails closed; the docstring lists these
        ("echo git push origin main", PUSH), ("man git push", PUSH), ("rg git push", PUSH),
        ("git log --grep git push", PUSH),
        # bash reads `&>` as a redirection of `true`, so gh never runs, but `gh` is a plain
        # argument of `true`; allowed before #264, refused by the human's answer to D-264-8 (A).
        ("true&>x gh pr merge 5", MERGE),
    ]

    def test_documented_over_refusals(self):
        self.checkout("issue-12-x")
        for command, message in self.OVER_REFUSED_264:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)

    def test_hook_docstring_lists_the_known_gaps(self):  # C13
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        known_gaps = doc[doc.index("Known gaps"):]
        for text in ("bash -c", "eval", "env -S", "scripts", "aliases", "functions", "a variable",
                     "GIT_CONFIG_*", "remote.origin.push", "Antigravity"):
            self.assertIn(text, known_gaps)
        self.assertNotIn("#264 covers these", doc)
        self.assertNotIn("xargs git push", known_gaps)
        over_refused = doc[doc.index("Over-refused by design"):doc.index("Line continuations")]
        for text in ("echo git push origin main", "man git push", "rg git push",
                     "git log --grep git push", "true &>x gh pr merge 5"):
            self.assertIn(text, over_refused)
        raw = doc[doc.index("raw scan still blocks"):doc.index("Agent push")]
        self.assertIn("`--no-ver`, `git commit -n`", raw)
        self.assertIn("git commit -m 'fix -n handling'", raw)

    # Issue #281: git run under another name (`git-<sub>`), through an alias defined in the
    # command, or after a global option that takes the next word; git's plumbing push.

    ALIAS = "Don't define a git alias in the command"

    DASHED_REFUSED = [  # C1
        ("/usr/lib/git-core/git-commit --no-verify -m x", NO_VERIFY),
        ("/usr/lib/git-core/git-commit -n -m x", "Never skip git hooks (git commit -n)"),
        ("/usr/lib/git-core/git-commit -am x", COMMIT_ALL),
        ("/usr/lib/git-core/git-push origin main", PUSH), ("git-push origin main", PUSH),
        ('"$(git --exec-path)"/git-push origin main', PUSH),
        ("/usr/lib/git-core/git-add -A", BROAD_ADD),
        ("/usr/lib/git-core/git-config core.hooksPath /x", HOOKS_PATH),
        ("time /usr/lib/git-core/git-push origin main", PUSH),
        ("env -i /usr/lib/git-core/git-push origin main", PUSH),
    ]

    def test_git_dashed_programs_are_read_as_git_subcommands(self):
        self.checkout("issue-12-x")
        for command, message in self.DASHED_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        # The push opt-in reads only the plain `git push`.
        self.checkout("issue-1")
        self.assert_push_blocked(self.run_command("git-push origin issue-1", SANDBOX))
        self.assert_push_blocked(self.run_command("/usr/lib/git-core/git-push -u origin issue-1",
                                                  SANDBOX))

    IN_COMMAND_ALIAS_REFUSED = [  # C2 (D-281-1 option 1: the alias message for every case)
        'git -c alias.ci="commit --no-verify" ci -m x', "git -c alias.ci='commit -n' ci -m x",
        "git -c alias.p=push p origin main", "git -calias.p=push p origin main",
        "git -c alias.aa='add -A' aa", "git -c alias.m='!gh pr merge 5' m",
        "git -c Alias.P=push p origin main", "git -c alias.p=push -c user.name=x p origin main",
        "git --config-env=alias.p=VAR p", "git --config-env alias.p=VAR p",
        "git -C . -c alias.p=push p origin main", "time git -c alias.p=push p origin main",
    ]

    def test_a_git_alias_defined_in_the_command_is_refused(self):
        self.checkout("issue-12-x")
        for command in self.IN_COMMAND_ALIAS_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=self.ALIAS)

    GLOBAL_OPTION_REFUSED = [  # C3
        ("git --attr-source HEAD push origin main", PUSH),
        ("git --attr-source HEAD commit -n -m x", "Never skip git hooks (git commit -n)"),
        ("git --attr-source HEAD add -A", BROAD_ADD), ("git --attr-source HEAD commit -am x", COMMIT_ALL),
        ("git --config-env core.editor=VAR push origin main", PUSH),
        ("git --config-env core.editor=VAR commit -n -m x", "Never skip git hooks (git commit -n)"),
        ("git --attr-source=HEAD push origin main", PUSH),
        # Found for C3: git 2.43 also reads `--shallow-file <file>` (not in its usage text).
        ("git --shallow-file x push origin main", PUSH),
        ("git --shallow-file x commit -n -m x", "Never skip git hooks (git commit -n)"),
    ]

    def test_global_options_that_take_a_value_dont_hide_the_subcommand(self):
        self.checkout("issue-12-x")
        for command, message in self.GLOBAL_OPTION_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)

    ALLOWED_281 = [  # C4
        "/usr/lib/git-core/git-status", "git-lfs ls-files", "ls /usr/lib/git-core",
        "git --attr-source HEAD status", "git --attr-source HEAD log -n 3",
        "git --config-env core.editor=VAR status", "git -c user.name=x commit -m x",
        "git -c core.editor=true commit -m x", "git --exec-path",
        "git --shallow-file x status", "git -c include.path=x status",
    ]

    def test_ordinary_commands_stay_allowed_281(self):
        self.checkout("issue-12-x")
        for command in self.ALLOWED_281:
            with self.subTest(command=command):
                self.assert_allowed(command)

    PLUMBING_PUSH_REFUSED = [  # C10 (D-281-2 option 1)
        "git send-pack origin main", "/usr/lib/git-core/git-send-pack origin main",
        "git http-push https://example.invalid/r.git main",
        "/usr/lib/git-core/git-http-push https://example.invalid/r.git main",
        "git -C . send-pack origin main",
    ]

    def test_git_plumbing_push_is_refused(self):
        self.checkout("issue-12-x")
        for command in self.PLUMBING_PUSH_REFUSED:
            for env in (None, SANDBOX):
                with self.subTest(command=command, env=env):
                    self.assert_push_blocked(self.run_command(command, env))

    RAW_281_REFUSED = [  # C9, each unparseable (an unclosed double quote)
        ('/usr/lib/git-core/git-push origin main; echo "x', PUSH),
        ('git-commit --no-verify -m x; echo "x', NO_VERIFY),
        ('/usr/lib/git-core/git-add -A; echo "x', BROAD_ADD),
        ('git -c alias.p=push p origin main; echo "x', ALIAS),
        ('git --attr-source HEAD push origin main; echo "x', PUSH),
        ('git push origin main; echo "x', PUSH),
        # The other alias forms, the plumbing push and other value-taking options.
        ('git --config-env alias.p=VAR p; echo "x', ALIAS), ('git -calias.p=push p; echo "x', ALIAS),
        ('git -c "Alias.p=push" p; echo "x', ALIAS),
        ('git send-pack origin main; echo "x', PUSH), ('git-send-pack origin main; echo "x', PUSH),
        ('git -C . --config-env core.editor=VAR push origin main; echo "x', PUSH),
        ('git --attr-source HEAD commit -n -m x; echo "x', NO_VERIFY),
        ('/usr/lib/git-core/git-commit -n -m x; echo "x', NO_VERIFY),
        ('git --attr-source HEAD add -A; echo "x', BROAD_ADD),
        ("gh api graphql -f query='mutation { enqueuePullRequest(x) }' \"", MERGE),
    ]
    RAW_281_ALLOWED = [
        'git --attr-source HEAD status; echo "x', '/usr/lib/git-core/git-status; echo "x',
        'git-lfs ls-files; echo "x', 'git -c user.name=x commit -m x; echo "x',
        'ls /usr/lib/git-core; echo "x',
    ]

    def test_raw_scan_refuses_the_281_forms(self):
        for command, message in self.RAW_281_REFUSED:
            with self.subTest(command=command):
                result = self.assert_refused(command, message=message)
                self.assertIn("could not be parsed", result.stderr)
        for command in self.RAW_281_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command)

    MERGE_QUEUE_REFUSED = [  # C6: refused rather than named as a gap
        "gh api graphql -f query='mutation { enqueuePullRequest(input: {pullRequestId: \"x\"}) { clientMutationId } }'",
        "gh api graphql -f 'query=mutation{ENQUEUEPULLREQUEST(input:{})}'",
    ]

    def test_the_merge_queue_mutation_is_refused(self):
        self.checkout("issue-12-x")
        for command in self.MERGE_QUEUE_REFUSED:
            for env in (None, BOTH):
                with self.subTest(command=command, env=env):
                    self.assert_refused(command, env, message=self.MERGE)

    OVER_REFUSED_281 = [  # C6: failing closed; the docstring's over-refused paragraph names them
        ("man git-push", PUSH), ("ls /usr/lib/git-core/git-push", PUSH),
        ("git -c alias.st=status st", ALIAS),
    ]
    # C6: the gaps left open stay allowed; the docstring's Known gaps names them.
    GAPS_281 = [
        "$(echo git) push origin main", "`echo git` push origin main", "git $(echo push) origin main",
        "git add ':(top)'", "git config include.path .scratch/x.cfg",
    ]

    def test_281_over_refusals_and_gaps_are_documented(self):
        self.checkout("issue-12-x")
        for command, message in self.OVER_REFUSED_281:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        for command in self.GAPS_281:
            with self.subTest(gap=command):
                self.assertEqual(self.run_command(command).returncode, 0)
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        over_refused = doc[doc.index("Over-refused by design"):doc.index("Line continuations")]
        for text in ("man git-push", "ls /usr/lib/git-core/git-push", "git -c alias.st=status st"):
            self.assertIn(text, over_refused)
        known_gaps = doc[doc.index("Known gaps"):]
        for text in ("$(echo git) push", "`echo git` push", "git $(echo push)", "git add ':(top)'",
                     "include.path", ".git/config", "core.hooksPath", "defined outside the command"):
            self.assertIn(text, known_gaps)
        # Refused now, so no longer gaps; the blocked list names them.
        for text in ("enqueuePullRequest", "git send-pack", "git http-push", "alias.<name>"):
            self.assertIn(text, doc[:doc.index("Finding the command")])
        # C7: the joined-text reading as run_checks() does it.
        self.assertIn("Every reading is then taken again on the text joined as if no `#` started "
                      "a comment (run_checks(), F-264-11)", doc)
        self.assertIn("one inside single quotes stays", doc)
        self.assertNotIn("The last reading is also taken on the text joined", doc)
        # C3: the value-taking options the subcommand lookup reads.
        for option in ("`--attr-source`", "`--config-env`", "`--shallow-file`"):
            self.assertIn(option, doc[doc.index("Finding the command"):doc.index("Over-refused")])

    # Issue #280: `--get` marks a `git config` read of core.hooksPath only where git reads it
    # as an option. No form below runs in git here; each is only text given to the guard.

    HOOKS_PATH_REFUSAL = "Don't change core.hooksPath"

    CONFIG_WRITE_REFUSED = [
        # C1: `--get` after the key is a value.
        "git config core.hooksPath /x --get", "git config core.hooksPath --get",
        "git config core.hooksPath --get-all", "git config core.hooksPath /x --get-regexp",
        "git config -- core.hooksPath --getx", "git config --local core.hooksPath /x --get",
        "git config core.hooksPath --get /x", "git config CORE.HOOKSPATH /x --get",
        # C2: `--get` as the value of an option, for each option that takes one.
        "git config --file --get core.hooksPath /x", "git config -f --get core.hooksPath /x",
        "git config --blob --get core.hooksPath /x", "git config --default --get core.hooksPath /x",
        "git config -zf --get core.hooksPath /x", "git config --type --get core.hooksPath /x",
        "git config -t --get core.hooksPath /x", "git config -zt --get core.hooksPath /x",
        "git config --comment --get core.hooksPath /x",
        # The Goal: a message option's name as the file doesn't hide the key either.
        "git config -f --file core.hooksPath /x", "git config --fil --file core.hooksPath /x",
        "git config -f -m core.hooksPath /x",
        # C3: after `--`, and subcommand-style writes.
        "git config -- --get core.hooksPath", "git config --end-of-options core.hooksPath --get",
        "git config set core.hooksPath /x", "git config set core.hooksPath /x --get",
        "git config unset core.hooksPath",
        # C4, C5: refused before #280 too.
        "git config get core.hooksPath", "git config core.hooksPath",
        "git config -f --file --get core.hooksPath",
        # C7: options the guard can't place, and words that only start like a read option.
        "git config --fil --get core.hooksPath /x", "git config --defa --get core.hooksPath /x",
        "git config --some-future-option --get core.hooksPath /x",
        "git config --fil=x --get core.hooksPath /x", "git config --getx core.hooksPath /x",
        "git config --get- core.hooksPath /x", "git config --get=x core.hooksPath /x",
        "git config -x --get core.hooksPath /x", "git config --get --add core.hooksPath /x",
        # C9: a negated read option, in any order.
        "git config --get --no-get core.hooksPath /x",
        "git config --get-all --no-get-all core.hooksPath /x",
        "git config --get-regexp --no-get-regexp core.hooksPath /x",
        "git config --get-urlmatch --no-get-urlmatch core.hooksPath /x",
        "git config --get-color --no-get-color core.hooksPath /x",
        "git config --get-colorbool --no-get-colorbool core.hooksPath /x",
        "git config --get --local --no-get core.hooksPath /x",
        "git config --get-urlmatch --no-get-u core.hooksPath /x",
        "git config --no-get --get core.hooksPath /x",
        "git config --get 2>/dev/null --no-get core.hooksPath /x",
        # C10: git's dashed program.
        "/usr/lib/git-core/git-config core.hooksPath /x --get", "git-config core.hooksPath /x --get",
        "git-config --get --no-get core.hooksPath /x",
        "time git -C . config core.hooksPath /x --get",
    ]
    CONFIG_READ_ALLOWED = [
        # C4
        "git config --get core.hooksPath", "git config --get-all core.hooksPath",
        "git config --get-regexp hookspath", "git config --local --get core.hooksPath",
        "git config --show-origin --get core.hooksPath", "git config -f some.cfg --get core.hooksPath",
        "git config --file some.cfg --get core.hooksPath",
        "git config --type=path --get core.hooksPath", "git config --default /x --get core.hooksPath",
        # The other read options, a unique prefix, the order, clusters and attached values.
        "git config --get-regexp core.hooksPath", "git config --get-urlmatch core.hooksPath x",
        "git config --get-color core.hooksPath", "git config --get-colorbool core.hooksPath",
        "git config --get-a core.hooksPath", "git config --loc --get core.hooksPath",
        "git config --get --local core.hooksPath", "git config --get --no-local core.hooksPath",
        "git config --get --default /x core.hooksPath", "git config -zfsome.cfg --get core.hooksPath",
        "git config -zf some.cfg --get core.hooksPath", "git config --get -- core.hooksPath",
        "git config --path --get core.hooksPath 2>/dev/null",
        # C10
        "git-config --get core.hooksPath",
        # Commands that don't name the key are not this rule's.
        "git config user.name x --get", "git config --list",
    ]

    def test_a_config_get_is_a_read_only_where_git_reads_an_option(self):
        self.checkout("issue-12-x")
        for command in self.CONFIG_WRITE_REFUSED:
            with self.subTest(command=command):
                result = self.assert_refused(command, message=self.HOOKS_PATH_REFUSAL)
                self.assertNotIn("could not be parsed", result.stderr)
        for command in self.CONFIG_READ_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command)

    def test_hook_docstring_describes_the_config_reads(self):  # C6
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        blocked = doc[:doc.index("Finding the command")]
        for text in ("`git config` writes to core.hooksPath are refused", "before the key",
                     "no negated form (`--no-get`) turns it off"):
            self.assertIn(text, blocked)

    # Issue #283: pushes under other git commands, other spellings of git and gh, and changes
    # to the core section. No form below runs in git here; each is only text for the guard.

    HELPER = "Don't run a git remote helper"
    SECTION = "or remove `core`: it holds core.hooksPath"
    UNPARSEABLE = "\necho 'x"  # a line with an unclosed quote: the whole command gets the raw scan

    def assert_refused_both_ways(self, command, message):
        """Refused by the parsed check, and by the raw scan once the command can't be parsed."""
        with self.subTest(command=command, check="parsed"):
            self.assertNotIn("could not be parsed", self.assert_refused(command, message=message).stderr)
        with self.subTest(command=command, check="raw scan"):
            self.assertIn("could not be parsed",
                          self.assert_refused(command + self.UNPARSEABLE, message=message).stderr)

    SUBTREE_PUSH_REFUSED = [  # C1
        "git subtree push --prefix=d origin main", "git subtree push -P d origin main",
        "git subtree --prefix=d push origin main", "git subtree -P d push origin main",
        "git -C . subtree push --prefix=d origin main",
        "/usr/lib/git-core/git-subtree push --prefix=d origin main",
        "time git subtree push --prefix=d origin main", "git-subtree -P d push origin main",
        "git subtree>log push -P d origin main", "(git subtree push -P d origin main)",
    ]

    def test_git_subtree_push_is_refused(self):
        self.checkout("claude/x")
        for command in self.SUBTREE_PUSH_REFUSED:
            self.assert_refused_both_ways(command, self.PUSH)
        # The opt-in covers only the plain `git push`.
        for command in ("git subtree push --prefix=d origin claude/x", "GIT push origin claude/x",
                        "git.exe push -u origin claude/x", "git PUSH origin claude/x"):
            with self.subTest(command=command, env="opt-in"):
                self.assert_push_blocked(self.run_command(command, BOTH))
        self.assert_allowed("git push origin claude/x", BOTH)

    REMOTE_HELPER_REFUSED = [  # C2
        "git remote-https origin https://example.invalid/r",
        "git-remote-https origin https://example.invalid/r",
        "/usr/lib/git-core/git-remote-https origin https://example.invalid/r",
        "git remote-http origin https://example.invalid/r",
        "git remote-ftp origin ftp://example.invalid/r", "git remote-ftps origin ftps://example.invalid/r",
        "git remote-ext origin 'sh -c true'", "git remote-fd origin 0", "git remote-gcrypt origin x",
        "GIT -C . Remote-HTTPS origin https://example.invalid/r", "git-remote-https.exe origin x",
    ]

    def test_remote_helpers_run_directly_are_refused(self):
        self.checkout("issue-12-x")
        for command in self.REMOTE_HELPER_REFUSED:
            self.assert_refused_both_ways(command, self.HELPER)
            self.assert_refused_both_ways(
                f"printf 'push refs/heads/x:refs/heads/main\\n\\n' | {command}", self.HELPER)

    OTHER_NAMES_REFUSED = [  # C3
        ("GIT push origin main", PUSH), ("Git push origin main", PUSH),
        ("/usr/bin/GIT push origin main", PUSH), ("GH pr merge 5", MERGE),
        ("Gh api repos/o/r/pulls/1/merge", MERGE), ("git SUBTREE push --prefix=d origin main", PUSH),
        ("git HTTP-PUSH origin", PUSH), ("/usr/lib/git-core/GIT-HTTP-PUSH origin", PUSH),
        ("GIT -c core.hooksPath=/x status", HOOKS_PATH), ("GIT commit --no-verify -m x", NO_VERIFY),
        ("GIT config core.hooksPath /x --get", HOOKS_PATH), ("git CONFIG core.hooksPath /x", HOOKS_PATH),
        ("git-config.exe core.hooksPath /x", HOOKS_PATH), ("git.exe push origin main", PUSH),
        ("gh.exe pr merge 5", MERGE), ("git-push.exe origin main", PUSH),
        # The same names with options, a path and a wrapper, and the other rules under them.
        ("/mnt/c/Git/cmd/git.EXE -C . push origin main", PUSH), ("time Git-Send-Pack.exe origin main", PUSH),
        ("GIT --attr-source HEAD push origin main", PUSH), ("GIT add -A", BROAD_ADD),
        ("git.exe ADD -A", BROAD_ADD), ("GIT COMMIT -n -m x", "Never skip git hooks (git commit -n)"),
        ("GIT -c alias.p=push p origin main", ALIAS), ("GH.EXE pr -R o/r merge 5", MERGE),
        ("gh.exe api -X PUT repos/o/r/pulls/1/merge", MERGE),
    ]

    def test_git_and_gh_in_another_case_or_with_exe_are_refused(self):
        self.checkout("issue-12-x")
        for command, message in self.OTHER_NAMES_REFUSED:
            self.assert_refused_both_ways(command, message)
        for command in ("GIT config --get core.hooksPath", "git.exe config --get core.hooksPath",
                        "git-config.exe --get core.hooksPath"):
            with self.subTest(command=command):
                self.assert_allowed(command)

    ALLOWED_283 = [  # C4
        "git subtree split --prefix=d", "git subtree add --prefix=d origin main",
        "git subtree pull --prefix=d origin main", "git subtree merge --prefix=d main", "git remote -v",
        "git remote add origin https://example.invalid/r", "git remote show origin",
        "git remote set-url origin https://example.invalid/r", "git status", "gitk",
        "git-lfs ls-files", "GIT_DIR=.git git status", "echo GITHUB",
        "git subtree split --prefix=d; echo push", "GIT status", "git.exe log -n 3", "GH pr view 5",
        "gh.exe pr list", "git commit -m 'Refuse git subtree push'", "echo github.exe", "ls digit push",
    ]

    def test_ordinary_commands_stay_allowed_283(self):
        self.checkout("issue-12-x")
        for command in self.ALLOWED_283:
            for text in (command, command + self.UNPARSEABLE):
                if "'Refuse" in command and text != command:
                    continue  # the raw scan can't trust quotes, so it refuses the message
                with self.subTest(command=text):
                    self.assert_allowed(text)

    CORE_SECTION_REFUSED = [  # C10
        "git config --rename-section foo core", "git config --rename-section core foo",
        "git config --remove-section core", "git config --remove-section CORE",
        "git config --ren foo Core", "git config --rem core", "git config --local --remove-section core",
        "git config --remove-section -- core", "git config -f .git/config --rename-section foo core",
        "git-config --remove-section core", "/usr/lib/git-core/git-config --rename-section foo core",
        "GIT config --remove-section core", "time git -C . config --remove-section core",
        "git config rename-section foo core", "git config remove-section core",
        "git config --remove-section core>log",
        "git config foo.hooksPath /x && git config --rename-section foo core",
        # Longer prefixes, a quoted name, the subcommand's case and one negated option.
        "git config --rename-s foo core", "git config --remove-sectio core",
        "git config --remove-section 'core'", "git.exe CONFIG --remove-section core",
        "git config --no-rename-section --remove-section core",
    ]
    CORE_SECTION_ALLOWED = [
        "git config --rename-section foo bar", "git config --remove-section foo",
        "git config --remove-section core.foo", "git config --remove-section foo; echo core",
        "git config core.editor vim", "git config --get core.editor", "git config user.name core",
        "git config --list", "git commit -m 'Refuse remove-section core'",
        "git config --rename-section core-x y", "git config --remove-section foo\necho core",
        "git config --re foo core",  # git refuses an ambiguous prefix
    ]

    def test_config_section_changes_naming_core_are_refused(self):
        self.checkout("issue-12-x")
        for command in self.CORE_SECTION_REFUSED:
            self.assert_refused_both_ways(command, self.SECTION)
        for command in self.CORE_SECTION_ALLOWED:
            for text in (command, command + self.UNPARSEABLE):
                with self.subTest(command=text):
                    self.assert_allowed(text)

    OVER_REFUSED_283 = [  # C6: failing closed; the docstring's over-refused paragraph names them
        ("git subtree split -P push", PUSH), ("git subtree merge -P d push", PUSH),
        ("printf 'list\\n\\n' | git remote-https origin https://example.invalid/r", HELPER),
        ("ls /usr/lib/git-core/git-remote-https", HELPER), ("echo GIT push", PUSH),
        ("git commit -m 'Refuse GIT push here' # see \"notes\"", PUSH),
        ("git config --file x --remove-section core", SECTION),
        ("git config --remove-section foo # not core", SECTION),
    ]
    GAPS_283 = [  # C3, C11: named in Known gaps, still allowed
        ".scratch/g push origin main", "git http-push.exe origin", "git config --edit",
        "GIT_EDITOR=.scratch/ed git config --edit", "git -c core.editor=.scratch/ed config -e",
        "git config edit",
    ]

    def test_283_over_refusals_and_gaps_are_documented(self):
        self.checkout("issue-12-x")
        for command, message in self.OVER_REFUSED_283:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        for command in self.GAPS_283:
            with self.subTest(gap=command):
                self.assert_allowed(command)
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        blocked = doc[:doc.index("Finding the command")]
        for text in ("`git subtree push`", "git remote-<name>", "git-remote-<name>",
                     "`--rename-section`", "`--remove-section`"):
            self.assertIn(text, blocked)
        finding = doc[doc.index("Finding the command"):doc.index("Over-refused by design")]
        for text in ("in any case and with or without a trailing `.exe`", "`git-<sub>`"):
            self.assertIn(text, finding)
        over_refused = doc[doc.index("Over-refused by design"):doc.index("Line continuations")]
        for text in ("git subtree split -P push", "a branch named `push`", "fed `list`",
                     "ls /usr/lib/git-core/git-remote-https", "git remote-tracking", "echo GIT push",
                     "git config --file x --remove-section core",
                     "git config --remove-section foo # not core"):
            self.assertIn(text, over_refused)
        known_gaps = doc[doc.index("Known gaps"):]
        for text in ("symlink, hard link or copy", "under another basename", ".scratch/g push origin main",
                     "git http-push.exe", "`git config --edit`", "`git config edit`", "GIT_EDITOR=",
                     "core.editor="):
            self.assertIn(text, known_gaps)

    # Issue #273: a heredoc body git reads as its commit message is data; every other body is
    # checked as commands, as its own text. No form below runs here: each is text for the guard.

    HELD_COMMANDS = [  # one line for each refusal of #264, #280, #281 and #283
        ("git push origin main", PUSH), ("GIT push origin main", PUSH), ("git.exe push origin main", PUSH),
        ("git remote-https o u", HELPER), ("git subtree -P d push origin main", PUSH),
        ("git config --remove-section core", SECTION), ("git config core.hooksPath /x --get", HOOKS_PATH),
    ]
    QUOTED_COMMANDS = [  # F-264-9: hidden before #273 between two quotes that pair
        ("git push origin main", PUSH), ('"git" push origin main', PUSH), ('gh pr "merge" 5', MERGE),
        ("git commit --no-v''erify -m x", NO_VERIFY), ('git add "-A"', BROAD_ADD),
        *HELD_COMMANDS[1:2], *HELD_COMMANDS[3:],
    ]
    FORM_1 = "git commit -F - <<'EOF'\n%s\nEOF"
    FORM_2 = "git commit -m \"$(cat <<'EOF'\n%s\nEOF\n)\""
    TOLD_BY_280_AND_283 = [
        "Read git remote-tracking branches", "Refuse GIT push and git.exe push",
        "Move the git subtree docs before the push", "Refuse git config --remove-section core",
        "Refuse git config core.hooksPath /x --get",
    ]
    MESSAGE_ALLOWED = [  # C1
        FORM_1 % "Refuse time git push origin main", FORM_1 % "see `gh pr merge 5`",
        FORM_1 % "don't\nname --no-verify or .env",
        'git commit -F - <<"EOF"\nRefuse git push origin main\nEOF',
        "git commit -F - <<\\EOF\nRefuse git push origin main\nEOF",
        "git commit --file=- <<'EOF'\nRefuse git push origin main\nEOF",
        "git commit --file - <<'EOF'\nRefuse git push origin main\nEOF",
        "git -C . commit -F - <<'EOF'\nRefuse git push origin main\nEOF",
        "HUMAN_APPROVED=1 git commit -F - <<'EOF'\nRefuse git push origin main\nEOF",
        *(form % line for form, line in itertools.product((FORM_1, FORM_2), TOLD_BY_280_AND_283)),
        "git commit -F - <<-'EOF'\n\tRefuse git push origin main\n\tEOF",
        "git commit -F - <<EOF\nRefuse git push origin main, don't\nEOF",
        FORM_1 % 'Guard fix (#264, "fix 5")\n\nNames --no-verify',
        FORM_2 % ("Guard fix (#264): don't read git push origin main (or --no-verify) as a command\n\n"
                  "AI assisted"),
        "git add a.py && " + FORM_2 % "Guard fix (#264): don't git push origin main" + " && git status",
        "git add a.py && git commit -F - <<'EOF' && git status\nRefuse git push origin main\nEOF",
        "cat <<'A'; git commit -F - <<'B'\nx\nA\nRefuse git push origin main\nB",
        # C3: escaped, so bash prints them; and a harmless substitution in a message.
        "git commit -F - <<EOF\nsee \\`gh pr merge 5\\` and \\$(gh pr merge 5)\nEOF",
        "git commit -F - <<EOF\nBuilt $(date), `git status`: don't git push origin main\nEOF",
        # The options run with real git (C10), and the rest of the command.
        "git commit -q -s --amend --author='A <a@example.invalid>' -F - <<'EOF' -- a.py\nRefuse git push x\nEOF",
        "git add a.py\n" + FORM_1 % "Refuse git push x" + "\ngit log -n 1 | cat; if true; then git status; fi",
        FORM_1 % "x\\\n# it's a \"note" + "\ngit status",
    ]

    def test_a_commit_message_in_a_heredoc_is_data(self):
        self.checkout("issue-12-x")
        for command in self.MESSAGE_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command)

    B = "\ngit push origin main\nEOF"
    SUB_B = B + "\n)\""
    NOT_A_MESSAGE_REFUSED = [  # C2
        *((f"{runner} <<'EOF'{body}", message) for runner, body, message in itertools.product((
            "bash", "bash -s", "sudo bash", "env bash", "time bash", "exec bash", "zsh", "source /dev/stdin",
            ". /dev/stdin", "at now", "ssh host"), (B,), (PUSH,))),
        ("sh <<EOF\ngh pr merge 5\nEOF", MERGE),
        *((f"bash <<'EOF'\n{line}\nEOF", message) for line, message in HELD_COMMANDS),
        ("git stripspace <<'EOF' | bash" + B, PUSH), ("eval \"$(git stripspace <<'EOF'" + SUB_B, PUSH),
        ("git bisect run bash <<'EOF'" + B, PUSH), ("GIT_EDITOR='bash -s' git commit <<'EOF'" + B, PUSH),
        ("git submodule foreach \"$(cat <<'EOF'" + SUB_B, PUSH),
        ("git rebase --exec \"$(cat <<'EOF'" + SUB_B, PUSH),
        ("git commit -m \"$(cat <<'EOF' | bash" + SUB_B, PUSH),
        ("git commit -m \"$(cat <<'EOF' > >(bash)" + SUB_B, PUSH),
        ("git commit -F - <<'EOF' 3< <(bash)" + B, PUSH),
        ("git() { bash; }; git commit -F - <<'EOF'" + B, PUSH),
        ("cat() { bash; }; git commit -m \"$(cat <<'EOF'" + SUB_B, PUSH),
        (".scratch/git commit -F - <<'EOF'" + B, PUSH), ("GIT commit -F - <<'EOF'" + B, PUSH),
        ("bash <<'A'\ngit commit -F - <<'B'\nRefuse git push origin main\nB\nA", PUSH),
        ("cat <<'EOF' | bash" + B, PUSH), ("cat <<'EOF' |& sh" + B, PUSH),
        ("cat <<'EOF' > >(bash)" + B, PUSH), ("bash <(cat <<'EOF'" + B + "\n)", PUSH),
        ("eval \"$(cat <<'EOF'" + SUB_B, PUSH), ("bash -c \"$(cat <<'EOF'" + SUB_B, PUSH),
        ("$(cat <<'EOF'" + B + "\n)", PUSH),
        # What C1 leaves out: a commit that sends its output on (bash runs the summary line git
        # prints), or that lets another program read the message (real git runs, C10).
        ("git commit -F - <<'EOF' | bash\nx; git push origin main\nEOF", PUSH),
        ("git commit -F - <<'EOF' > >(bash)\nx; git push origin main\nEOF", PUSH),
        ("git commit -F - <<'EOF' > x" + B, PUSH), ("git commit -F - <<'EOF' &" + B, PUSH),
        ("{\ngit commit -F - <<'EOF'\nx; git push origin main\nEOF\n} | bash", PUSH),
        ("eval \"$(git commit -F - <<'EOF'\nx; git push origin main\nEOF\n)\"", PUSH),
        ("git config core.fsmonitor 'bash -s'\ngit commit -F - <<'EOF'" + B, PUSH),
        ("git -c core.fsmonitor='bash -s' commit -F - <<'EOF'" + B, PUSH),
        ("cat > .git/config <<'A'\n[core]\nA\ngit commit -F - <<'EOF'" + B, PUSH),
        # F-273-1: the same, set by a command that only seems plain (more in NOT_PLAIN_WORDS).
        *((f"{command}\ngit commit -F - <<'EOF'{body}", message) for command, body, message in itertools.product((
            "git log -1 --format='[core]%n fsmonitor=bash -s' --output=.git/config",
            "git show -s --format='[core]%n fsmonitor=bash -s' --output=.git/config",
            "make --eval='x:;git config core.fsmonitor \"bash -s\"' x",
            "make -E 'x:;git config core.fsmonitor \"bash -s\"' x",
            "make -f - <<'A'\nx:\n\tgit config core.fsmonitor 'bash -s'\nA"), (B,), (PUSH,))),
        ("git commit -p -F - <<'EOF'" + B, PUSH), ("git commit -e -F - <<'EOF'" + B, PUSH),
        ("git commit '-p' -F - <<'EOF'" + B, PUSH), ("git commit -m -F - <<'EOF'" + B, PUSH),
        ("git commit -- -F - <<'EOF'" + B, PUSH), ("git commit $X -F - <<'EOF'" + B, PUSH),
        ("git commit -F - <<'A' <<'EOF'\nx\nA" + B, PUSH), ("git tag -F - v1 <<'EOF'" + B, PUSH),
        ("PATH=.scratch/bin; git commit -F - <<'EOF'" + B, PUSH), ("X=1 git commit -F - <<'EOF'" + B, PUSH),
        ("alias git=bash; git commit -F - <<'EOF'" + B, PUSH), ("git commit -F - <<'EOF'" + B + "\ngit() { :; }", PUSH),
        ("hash -p .scratch/x git; git commit -F - <<'EOF'" + B, PUSH),
        ("git commit -m \"$(cat <<'EOF'\nx\nEOF\n)$(cat <<'EOF'" + SUB_B, PUSH),
        ("git commit -m x\"$(cat <<'EOF'" + SUB_B, PUSH), ("git commit \"$(cat <<'EOF'" + SUB_B, PUSH),
        ("git commit -m $(cat <<'EOF'" + B + "\n)", PUSH),
        ("git commit --author -m \"$(cat <<'EOF'" + SUB_B, PUSH),
        ("git commit -m \"$(/bin/cat <<'EOF'" + SUB_B, PUSH), ("git commit -m \"$(cat - <<'EOF'" + SUB_B, PUSH),
        # bash reads the regex word up to its `)`, over the newline, so the push runs.
        ("[[ x =~( git commit -F - <<'A'\n) ]]\ngit push origin main\nA", PUSH),
        ("[[ x =~( cat <<'A'\n) ]]\n\"git\" push origin main '\nA\n'", PUSH),
        # F-264-9 (D-273-2), its quoted-word variants and the commands of #280 and #283.
        *((f"cat <<{end}\ndon't\nEOF\n{line}\n# that's it", message)
          for end, (line, message) in itertools.product(("'EOF'", "EOF"), QUOTED_COMMANDS)),
        # The same where the heredoc is in a subshell, a substitution or another body.
        ("(cat <<'EOF'\ndon't\nEOF\n\"git\" push origin main\n# that's it\n)", PUSH),
        ("x=$(cat <<'EOF'\ndon't\nEOF\n\"git\" push origin main\n# that's it\n)", PUSH),
        ("x=`cat <<'EOF'\ndon't\nEOF\n\"git\" push origin main\n# that's it\n`", PUSH),
        ("bash <<'A'\ncat <<'EOF'\ndon't\nEOF\n\"git\" push origin main\n# that's it\nA", PUSH),
    ]

    def test_every_other_heredoc_body_is_read_as_commands(self):
        self.checkout("issue-12-x")
        for command, message in self.NOT_A_MESSAGE_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        # The push opt-in never applies in a body or beside one.
        self.checkout("issue-1")
        for command in ("bash <<'EOF'\ngit push origin issue-1\nEOF",
                        "git commit -F - <<'EOF'\nx\nEOF\ngit push origin issue-1",
                        "git push origin issue-1 <<'EOF'\nx\nEOF"):
            with self.subTest(command=command, env="opt-in"):
                self.assert_push_blocked(self.run_command(command, SANDBOX))

    # F-273-1, F-273-2: what may stand in the same text as a commit whose message is data. git
    # hands the message to bash once core.fsmonitor is set, so a command that could set it, or
    # change a hook or the Makefile used, isn't plain. The first list has no quotes, so each also
    # fits a message's substitution.
    CONFIG_FORMAT = "--format=%x5bcore%x5d%nfsmonitor=bash%x20-s"
    NOT_PLAIN_WORDS = [
        *(f"git {sub} {words} {output}" for sub, words, output in itertools.product(
            ("log -1", "show -s", "diff", "-C . log"), (CONFIG_FORMAT,),
            ("--output=.git/config", "--output .git/config", "--outp=.git/config", "-- a --output=.git/config"))),
        "git config core.fsmonitor ex", "git -c core.fsmonitor=ex status", "git status --no-optional-locks -x",
        "git diff --no-index --output=.git/config a b", "git diff --ext-diff", "git log --show-signature",
        "git mv -f a .git/config", "git mv a Makefile", "git restore .githooks/commit-msg", "git rm -f GNUmakefile",
        "git branch --edit-description", "git branch x origin/x", "git branch -u origin/x", "git branch --list -m x",
        "git add -p", "git add -i", "git add -e", "git add --edit", "git add --pathspec-from-file=x",
        "git rev-parse --parseopt", "git init", "git stash", "git checkout x", "git",
        "git commit", "git commit --amend", "git commit -t x", "git commit -c HEAD", "git commit -e -F x",
        "git commit -p -m x", "git commit --interactive -m x", "git commit --fixup=amend:HEAD",
        "make", "make hooks", "make x", "make -f x.mk test", "make -f - test", "make -fx.mk test", "make --file=x.mk test",
        "make --makefile=x.mk test", "make -C x test", "make -I x test", "make -E x test", "make --eval=x test",
        "make --ev=x test", "make -e test", "make SHELL=x test", "make MAKEFLAGS=-fx.mk test", "make test X=y",
        "make verify BASE=aa8d5bc", "make a/test", "date 01010000", "date -s x", "date -f x", "date +%F -s x",
        "sort -o .git/config x", "tee .git/config", "cp x .git/config", "env make test", "bash x.sh", "npm test",
    ]
    NOT_PLAIN_QUOTED = [
        *(f"git {sub} --format='[core]%n fsmonitor=bash -s' {output}" for sub, output in itertools.product(
            ("log -1", "show -s"), ("--output=.git/config", "'--output=.git/config'", "\"--output\" .git/config"))),
        "make --eval='x:;git config core.fsmonitor \"bash -s\"' x", "make -E 'x:;git config core.fsmonitor \"bash -s\"' x",
        "make test X='$(shell git config core.fsmonitor \"bash -s\")'", "make '--eval=x' test",
        "make 'X=$(shell git config core.fsmonitor \"bash -s\")' -E '$(X)' -E x: x",
        "git log -m \"$(cat <<'A'\n--output=.git/config\nA\n)\"",
        # A heredoc or a pipe that something other than a plain reader could run.
        "make -f - <<'A'\nx:\n\tgit config core.fsmonitor 'bash -s'\nA", "make test <<'A'\ngit config core.fsmonitor ex\nA",
        "cat <<'A' | make -f -\nx:\n\tgit config core.fsmonitor 'bash -s'\nA", "echo x | make test",
        "cat <<'A' |\nx\nA\nmake test", "git commit --amend <<'A'\ngit config core.fsmonitor ex\nA",
        "git commit <<'A'\ngit config core.fsmonitor ex\nA", "git status <<'A'\nx\nA",
        "git commit -m x <<'A'\nx\nA", "git commit -F /dev/stdin <<'A'\nx\nA",
        # bash runs a substitution in any unquoted body, whoever reads it.
        "cat <<A\n$(git config core.fsmonitor ex)\nA", "git commit -F - <<A\n`git config core.fsmonitor ex`\nA",
        "git commit -m \"$(cat <<A\n$(git config core.fsmonitor ex)\nA\n)\"",
        "cat <<A\n${X:=$(git config core.fsmonitor ex)}\nA",
        # A substitution shares the standard input of the command whose body holds it.
        "echo x | cat <<A\n$(make test)\nA", "cat <<'A' <<B\nx\nA\n`git status`\nB",
    ]
    PLAIN_WORDS = [
        "git add a.py", "git add -- a.py tests/b.py", "git add -f a.py", "git status", "git status --short", "git -C . status -sb",
        "git diff --cached --stat", "git diff --check", "git diff HEAD^ -- a.py", "git log --oneline -5", "git log -n 5",
        "git log -1 --format=%h", "git show --stat HEAD", "git rev-parse --short HEAD", "git rev-parse --abbrev-ref HEAD",
        "git branch --show-current", "git branch -vv", "git commit -m x", "git commit -F .scratch/msg.txt",
        "HUMAN_APPROVED=1 git commit --amend --no-edit", "make verify", "make test", "make assert-clean", "make verify test",
        "cd sub", "date +%F", "date -u", "date", "echo --output=.git/config", "ls -la", "pwd", "true",
        "cat .scratch/msg.txt", "grep -rn x tests", "head -n 3 a.py", "tail -5 a.py",
    ]

    def test_only_plain_commands_may_share_the_text_of_a_message(self):  # C4, C11
        self.checkout("issue-12-x")
        spec = importlib.util.spec_from_file_location("guard_git_plain", GUARD)
        guard_git = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(guard_git)
        push = "git push origin main"
        message, option = self.FORM_1 % push, self.FORM_2 % push
        # The command, `@`, on lines of its own; then where only one line fits; then in a substitution.
        lines = ["@\n" + message, "@\n" + option, self.FORM_1 % "x" + "\n@\n" + message]
        in_line = ["@ && " + message, "git add a.py && @; " + option, self.FORM_2 % "x" + " && @\n" + message,
                   f"git commit -F - <<'EOF' && @\n{push}\nEOF"]
        inside = [f"git commit -F - <<EOF\n{push}\n$(@)\nEOF", f"git commit -F - <<EOF\n`@`\n{push}\nEOF",
                  f"git commit -m \"$(cat <<EOF\n{push}, $(@)\nEOF\n)\"", "cat <<EOF\n$(@)\nEOF\n" + message,
                  f"cat <<A && git commit -F - <<'B'\n`@`\nA\n{push}\nB", "git commit -F - <<A\n$(@)\nA\n" + message]
        for commands, plain in ((self.NOT_PLAIN_WORDS, False), (self.NOT_PLAIN_QUOTED, False), (self.PLAIN_WORDS, True)):
            for command in commands:
                forms = lines + ([] if "\n" in command else in_line)
                forms += [] if commands is self.NOT_PLAIN_QUOTED else inside
                for text in (form.replace("@", command) for form in forms):
                    stderr = io.StringIO()
                    with self.subTest(command=text), contextlib.redirect_stderr(stderr):
                        with self.assertRaises(SystemExit) as stop:
                            guard_git.run_checks(text)
                        self.assertEqual(stop.exception.code, 0 if plain else 2, stderr.getvalue())
                        self.assertEqual(self.PUSH in stderr.getvalue(), not plain)

    BODY_SUBSTITUTION_REFUSED = [  # C3
        ("cat <<EOF\n`gh pr merge 5`\nEOF", MERGE), ("git commit -F - <<EOF\nsee $(gh pr merge 5)\nEOF", MERGE),
        ("git commit -F - <<EOF\ndon't `gh pr merge 5` it's\nEOF", MERGE),
        ("bash <<EOF\necho don't $(gh pr \"merge\" 5)\nEOF", MERGE),
        ("git commit -F - <<EOF\nsee $\\\n(gh pr merge 5)\nEOF", MERGE),
        ("git commit -F - <<EOF\nsee `gh pr mer\\\nge 5`\nEOF", MERGE),
        # In form 2, and substitutions whose end the guard can't be sure of.
        ("git commit -m \"$(cat <<EOF\ndon't $(gh pr merge 5)\nEOF\n)\"", MERGE),
        ("git commit -F - <<EOF\n\\\\$(gh pr merge 5)\nEOF", MERGE),
        ("git commit -F - <<EOF\n$(case x in x) gh pr merge 5;; esac)\nEOF", MERGE),
        ("git commit -F - <<EOF\n${x:-$(gh pr merge 5)}\nEOF", MERGE),
        ("git commit -F - <<EOF\n$(echo # )\ngh pr merge 5\n)\nEOF", MERGE),
        ("cat <<EOF\ndon't `gh pr \"merge\" 5`\nEOF", MERGE),
        # F-273-2: a harmless-looking substitution that could make git run the rest of the message.
        *((f"git commit -F - <<EOF\ngit push origin main\n{substitution}\nEOF", message)
          for substitution, message in itertools.product((
              "$(git log -1 --format=%x5bcore%x5d%nfsmonitor=bash%x20-s --output=.git/config)",
              "`git log -1 --format=%x5bcore%x5d%nfsmonitor=bash%x20-s --output=.git/config`",
              "$(git config core.fsmonitor ex)", "$(make hooks)", "$(date 01010000)", "$(npm version)"), (PUSH,))),
        # F-273-5: a `)` in a heredoc inside the substitution seemed to end it, and an apostrophe on
        # each side hid the lines after it. QA's forms, with each command and in each outer form.
        *((outer % f"don't $(cat <<'X'\n1) one\nX\n{line}\n) it's", message)
          for outer, (line, message) in itertools.product(
              ("cat <<EOF\n%s\nEOF", "bash <<EOF\n: %s\nEOF", "git commit -F - <<EOF\n%s\nEOF",
               "git commit -m \"$(cat <<EOF\n%s\nEOF\n)\"", "bash <<'A'\ncat <<EOF\n%s\nEOF\nA"),
              [("git push origin main", PUSH), ("gh pr merge 5", MERGE), ("git commit --no-verify -m x", NO_VERIFY),
               ('"git" push origin main', PUSH), ('gh pr "merge" 5', MERGE),
               ('git -C "a b" push origin main', PUSH), ('git -C "a\nb" push origin main', PUSH)])),
        # Other inner heredocs, some of which the guard can't read with certainty, and other nestings.
        *((f"cat <<EOF\ndon't {inner} it's\nEOF", message) for inner, message in itertools.product((
            "$(cat <<X\n1) one\nX\ngit push origin main\n)", "$(cat <<-'X'\n\t1) one\n\tX\ngit push origin main\n)",
            "$(cat <<'X'\n( one\nX\ngit push origin main\n)", "$(cat <<'X'\nit's 1)\nX\ngit push origin main\n)",
            "$(cat <<'X'\na \" 1)\nX\ngit push origin main\n) \"", "$(cat <<X\"Y\"\n1) one\nXY\ngit push origin main\n)",
            "$(cat <<'X Y'\n1) one\nX Y\ngit push origin main\n)", "$(cat <<'X'\n1) one\nXX\nX\ngit push origin main\n)",
            "$(cat 3<<'X'\n1) one\nX\ngit push origin main\n)", "$(cat <<'X' <<'Y'\n1) a\nX\n2) b\nY\ngit push origin main\n)",
            "$(echo $(date); cat <<'X'\n1) don't\nX\n\"git\" push origin main\n)",
            "$(cat <<'Z'\n1) one\nZ\nbash <<'X'\ngit push origin main\nX\n)",
            "$(cat <<X\nain't $(cat <<'Y'\n1) one\nY\ngit push origin main\n) it's\nX\n)",
            "$(cat <<'X'\n1) a ` b\nX\necho `git push origin main`\n)", "$(cat <<'X'\n1) one\nX\necho \\\"\ngit push origin main\n)",
            "${x:-$(cat <<'X'\n1) one\nX\ngit push origin main\n)}", "$((1+$(cat <<'X'\n1) one\nX\ngit push origin main\n)))",
            "$[1+$(cat <<'X'\n1) one\nX\ngit push origin main\n)]", "$(cat <(cat <<'X'\n1) one\nX\ngit push origin main\n))",
            "$(echo \"$(cat <<'X'\n1) one\nX\ngit push origin main\n)\")", "`cat <<'X'\n1) one\nX\ngit push origin main\n`",
            "`echo $(cat <<'X'\n1) one\nX\ngit push origin main\n)`",
            "$(case x in x) cat <<'X'\none\nX\ngit push origin main\n;; esac)",
            "$(echo a # )\ncat <<'X'\none\nX\ngit push origin main\n)", "$(date) $(cat <<'X'\n1) one\nX\ngit push origin main\n)"),
            (PUSH,))),
        # The same substitutions outside a heredoc body.
        ("echo \"don't $(cat <<'X'\n1) one\nX\ngit push origin main\n) it's\"", PUSH),
        ("echo \"don't ${x:-$(cat <<'X'\n1) one\nX\ngit push origin main\n)} it's\"", PUSH),
        ("echo \"don't `echo $(cat <<'X'\n1) one\nX\ngit push origin main\n)` it's\"", PUSH),
        ("cat <(cat <<'X'\n1) don't\nX\ngit push origin main\n) # it's", PUSH),
        # D-273-6 q1: the same with no heredoc in the substitution, whose end is misread for another
        # reason, in each outer form.
        *((outer % f"don't $({start} {line}{end}) it's", message)
          for outer, (start, end), (line, message) in itertools.product(
              ("cat <<EOF\n%s\nEOF", "bash <<EOF\n: %s\nEOF", "git commit -F - <<EOF\n%s\nEOF",
               "git commit -m \"$(cat <<EOF\n%s\nEOF\n)\""),
              (("case x in x)", ";; esac"), ("echo a # )\n", "\n"), ("echo $'a\\') '\n", "\n"), ("echo ${x:-)}\n", "\n"),
               ("echo \"$(echo \")\")\"\n", "\n")),
              [("git push origin main", PUSH), ("gh pr merge 5", MERGE), ('gh pr "merge" 5', MERGE)])),
        *((f"cat <<EOF\ndon't {inner} it's\nEOF", message) for inner, message in itertools.product((
            "${x:-$(echo a # )\ngit push origin main\n)}", "$[1+$(case x in x) git push origin main;; esac)]",
            "$((1+$(case x in x) git push origin main;; esac)))", "${x:-`echo a # )\ngit push origin main\n`}",
            "`case x in x) git push origin main;; esac`", "`echo \"$(case x in x) git push origin main;; esac)\"`",
            "`echo \"\\$(case x in x) git push origin main;; esac)\"`"), (PUSH,))),
        ("cat <<EOF\n`echo \"$(case x in x) git push origin main;; esac)\"`\nEOF", PUSH),
        # F-273-6: a quoted backtick in a `${...}` seemed to open a substitution, so every later
        # backtick paired the wrong way, in each outer form and also in backticks.
        *((outer % f"don't ${{x{op}'`'}} {own % line} it's", message)
          for outer, op, own, (line, message) in itertools.product(
              ("cat <<EOF\n%s\nEOF", "bash <<EOF\n: %s\nEOF", "git commit -F - <<EOF\n%s\nEOF",
               "git commit -m \"$(cat <<EOF\n%s\nEOF\n)\""), ("#", "%", "/", "^", ":-"), ("`%s`", "$(%s)"),
              [("git push origin main", PUSH), ('gh pr "merge" 5', MERGE), ("git commit --no-verify -m x", NO_VERIFY)])),
        ("cat <<EOF\ndon't `echo \"it's ${x#'\\`'} \\`git push origin main\\`\"` it's\nEOF", PUSH),
        # The floor of C3's limit: a plain command in a plain body.
        *((outer % f"don't (#5) \"say\" ${{x}} $(date) {own % line} it's 1) $x", message)
          for outer, own, (line, message) in itertools.product(
              ("cat <<EOF\n%s\nEOF", "git commit -F - <<EOF\n%s\nEOF"), ("`%s`", "$(%s)", "$(echo a\n%s\n)"),
              [("git push origin main", PUSH), ("gh pr merge 5", MERGE), ("git commit --no-verify -m x", NO_VERIFY)])),
        ("bash <<EOF\necho \"it's\" ${x} $(date)\ngit push origin main\n# don't\nEOF", PUSH),
        # Over-refused: after a `$(...)` that isn't plain words, or a `${` that isn't a plain
        # `${name}`, quotes in the body count for nothing (F-273-8: a harmless read in quotes).
        ("cat <<EOF\n${x:-y}\necho \"no git push\"\nEOF", PUSH),
        ("cat <<EOF\n`git log --format='%h'` ${x:-)} \\$(x 'y')\necho \"no git push\"\nEOF", PUSH),
        ("cat <<EOF\ncurrent=\"$(git config --get core.hooksPath || true)\"\nEOF", HOOKS_PATH),
        ("cat <<EOF\n$(cat <<'X'\n1) one\nX\n)\necho \"no git push\"\nEOF", PUSH),
        ("cat <<EOF\n$(git log --format='%h')\necho \"no git push\"\nEOF", PUSH),
        ("cat <<EOF\n$(grep x <<<\"$y\")\necho \"no git push\"\nEOF", PUSH),
    ]
    BODY_SUBSTITUTION_ALLOWED = [  # The rest of a body stays read as before beside these.
        "cat <<EOF\n$(date) $((1+2)) `date`\ncat <<X\necho \"no git push\"\nX\nEOF",
        "cat <<EOF\n`git log --format='%h'` ${x} \\$(x 'y') \\${x:-)}\necho \"no git push\"\nEOF",
        "cat <<EOF\n${x:-)} don't ${y#'`'} `git status` it's\nEOF",
        "cat <<EOF\n$(git log --format='%h')\necho \"it's\"\nEOF",
        "cat <<EOF\ndon't $(cat <<'X'\n1) one\nX\necho \"it's\"\n) it's\nEOF",
        "cat <<'EOF'\n$(cat <<'X'\n1) one\nX\n)\necho \"no git push\"\nEOF",
    ]

    def test_substitutions_in_an_unquoted_body_are_checked(self):
        self.checkout("issue-12-x")
        for command, message in self.BODY_SUBSTITUTION_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        for command in self.BODY_SUBSTITUTION_ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(command)

    RUN_BY_BASH_REFUSED = [  # C4
        *((form % "x" + "\n" + line, message) for form, (line, message) in itertools.product(
            (FORM_1, FORM_2), HELD_COMMANDS + [("git subtree -P d push", PUSH)])),
        ("git commit -m \"$(cat <<'EOF'\nx\nEOF)\"\ngit push origin main\nEOF", PUSH),
        ("git commit -F - <<EOF\nx\nEO\\\nF\ngit push origin main\nEOF", PUSH),
        ("cat <<$X\ngit commit -F - <<'EOF'\n$X\ngit push origin main\nEOF", PUSH),
        ("git commit -F - <<'A'\nx\n\fA\ngit commit -F - <<'B'\nA\ngit push origin main\nB", PUSH),
        ("git commit -F - {fd}<<'EOF'\ngit push origin main\nEOF\nbash <&$fd", PUSH),
        ("git commit -F - 3<<'EOF'\ngit push origin main\nEOF\nbash <&3", PUSH),
        ("git commit -F - <<'EOF'\nx\\\nEOF\ngit push origin main\nEOF", PUSH),
        ("git commit -F - <<EOF\nx\\\nEOF\ngit push origin main\nEOF", PUSH),
        ("git commit -F - <<-'EOF'\nx\n\tEOF\ngit push origin main", PUSH),
        ("git commit -F - <<'EOF'\nx\n\tEOF\ngit push origin main\nEOF", PUSH),
        ("git commit -F - <<'EOF'\nx\n\tEOF\ny\nEOF\ngit push origin main", PUSH),
        ("echo '<<EOF'\ngit push origin main\nEOF", PUSH), ('echo "<<EOF"\ngit push origin main\nEOF', PUSH),
        ("echo \\<<EOF\ngit push origin main\nEOF", PUSH), ("echo x # cat <<EOF\ngit push origin main\nEOF", PUSH),
        ("(( x = 1 << 2 ))\ngit push origin main", PUSH), ("echo $((1 << 2))\ngit push origin main", PUSH),
        ("git commit -F - ${x:-<<'EOF' }\ngit push origin main\nEOF", PUSH),
        ("git commit -F - $[1<<EOF ]\ngit push origin main\nEOF", PUSH),
        ("cat <<<EOF\ngit push origin main", PUSH), ("git commit -F - <<<'EOF'\ngit push origin main\nEOF", PUSH),
        ("git commit -F - <<'A'\ncat <<'B'\nA\ngit push origin main\nB", PUSH),
        # C6: an apostrophe in the body doesn't move the substitution's end.
        (FORM_2 % "don't" + "\ngit push origin main", PUSH),
    ]

    def test_a_line_bash_runs_is_never_read_as_data(self):
        self.checkout("issue-12-x")
        for command, message in self.RUN_BY_BASH_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)

    NOT_CERTAIN_REFUSED = [  # C5
        ("git commit -F - <<$X\nRefuse git push origin main\n$X", PUSH),
        ("git commit -F - <<E\"O\"F\nRefuse git push origin main\nEOF", PUSH),
        ("git commit -F - <<$'EOF'\nRefuse git push origin main\nEOF", PUSH),
        ("git commit -F - <<'E F'\nRefuse git push origin main\nE F", PUSH),
        ("git commit -F - <<'EOF'\nRefuse git push origin main", PUSH),
        ("git commit -F - <<'EOF' \\\n--no-verify\nx\nEOF", NO_VERIFY),
        ("git commit -F - <<'EOF' # note\nRefuse git push origin main\nEOF", PUSH),
        ("true # note <<'EOF'\ngit commit -F - <<'EOF'\nRefuse git push origin main\nEOF", PUSH),
        ("git commit -F - <<'EOF'\nEOF is near: git push origin main\nEOF", PUSH),
        ("git commit -F - <<'EOF'\r\nRefuse git push origin main\r\nEOF\r\n", PUSH),
        ("git commit -F - <<'EOF' --author \"a\nb\"\nRefuse git push origin main\nEOF", PUSH),
        # No later heredoc at the level is data.
        ("cat <<'A'\nx\ngit commit -F - <<'B'\nRefuse git push origin main\nB", PUSH),
        ("x=$(date)\ngit commit -F - <<'EOF'\nRefuse git push origin main\nEOF", PUSH),
    ]

    def test_a_heredoc_the_guard_cant_read_stays_commands(self):
        self.checkout("issue-12-x")
        for command, message in self.NOT_CERTAIN_REFUSED:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        # The raw scan reads the message too, when another part of the command calls it (C6).
        for command in (self.FORM_1 % "Names --no-verify" + "\ngit status # it's",
                        self.FORM_2 % "Names --no-verify" + self.UNPARSEABLE):
            with self.subTest(command=command, check="raw scan"):
                self.assertIn("could not be parsed",
                              self.assert_refused(command, message=self.NO_VERIFY).stderr)

    GAPS_273 = [  # C7: named in Known gaps, still allowed
        "bash .git/COMMIT_EDITMSG", "git log --format=%B | bash",
        "git \"$(cat <<'EOF'\npush\nEOF\n)\" origin main",
        # D-273-6 q2: a misread end in a double-quoted word, and a quote bash leaves escaped.
        'echo "$(case x in x) git push origin main;; esac)"', 'echo "$(echo a # )\ngit push origin main\n)"',
        "bash <<EOF\necho \\\\'a\ngit push origin main\necho \\\\'\nEOF",
        # F-273-6's form there.
        "echo \"don't ${x#'`'} `git push origin main` it's\"",
        # C3's limit (F-273-7): contrived ways to hide a command in an unquoted body, open before #273.
        *(f"cat <<EOF\ndon't $(case x in x) {command};; esac) it's\nEOF" for command in (
            "git -C \"a\nb\" push origin main", "git -C \"a b\" push origin main", "git -C \"a;b\" push origin main",
            "git -C a\\;b push origin main")),
        "cat <<EOF\ndon't $(case x in x) echo '\n'; git -C \"\" push origin main;; esac) it's\nEOF",
        "cat <<EOF\ndon't `git push origin main` it's \\\\\nEOF",
        # F-273-9: glued to a word of the command, with or without a heredoc.
        "``git push origin main", "${x}git push origin main", "cat <<EOF\n`\\`\\`git push origin main`\nEOF",
    ]

    def test_hook_docstring_says_how_heredocs_are_read(self):  # C7
        for command in self.GAPS_273:
            with self.subTest(gap=command):
                self.assertEqual(self.run_command(command).returncode, 0)
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        self.assertNotIn("Heredoc bodies are read as commands, not as data", doc)
        heredocs = doc[doc.index("Heredocs (#273)"):doc.index("Over-refused by design")]
        for text in ("commit message", "-F -", "-m \"$(cat <<'EOF'", "as its own text", "unquoted",
                     "substitutions", "the raw scan", "PLAIN_COMMANDS", "read line by line",
                     "`${` that isn't a plain `${name}`", "only the contrived ways that Known gaps names"):
            self.assertIn(text, heredocs)
        over_refused = doc[doc.index("Over-refused by design"):doc.index("Line continuations")]
        for text in ("cat <<'EOF'", "git tag -F -", "piped", "backslash-newline", "raw scan",
                     "git remote-tracking", "$(git log --format='%h')", "`${x:-y}`",
                     "current=\"$(git config --get core.hooksPath || true)\""):
            self.assertIn(text, over_refused)
        known_gaps = doc[doc.index("Known gaps"):]
        for text in ("double-quoted word: a `case` pattern's", "doubled backslash leaves a quote escaped",
                     "a contrived way to hide a command in an unquoted heredoc body", "in or glued to the command's own words",
                     "a separator or a line's end", "git -C \"a b\" push", "whose end or quotes the guard misjudges",
                     "an empty pair of backticks", "echo \"don't ${x#'`'} `git push origin main` it's\"",
                     "bash .git/COMMIT_EDITMSG",
                     "git log --format=%B | bash", "`PATH`", "core.fsmonitor", "`Makefile.sh`",
                     "git \"$(cat <<'EOF'"):
            self.assertIn(text, known_gaps)

    # Issue #310: git runs another git command that the guard doesn't see, through
    # `git for-each-repo` or an in-command help.autocorrect. No form below runs in git here;
    # each is only text for the guard.

    FOR_EACH_REPO = "Don't run git for-each-repo"
    AUTOCORRECT = "Don't set help.autocorrect in the command"

    FOR_EACH_REPO_REFUSED = [  # C1
        *(f"{form} {command}" for form, command in itertools.product(
            ("git -c kit.r=. for-each-repo --config=kit.r", "git for-each-repo --config kit.r",
             "git for-each-repo --config=kit.r --"),
            ("push origin main", "add -A", "commit -am x", "config core.hooksPath /x", "status"))),
        "git for-each-repo -h", "git-for-each-repo --config=kit.r push origin main",
        "/usr/lib/git-core/git-for-each-repo --config=kit.r push origin main",
        "time git -C . for-each-repo --config=kit.r push origin main",
        "GIT for-each-repo --config=kit.r push origin main",
        "git FOR-EACH-REPO --config=kit.r push origin main",
        "git-for-each-repo.exe --config=kit.r push origin main",
        "git for-each-repo>log --config=kit.r push origin main",
        "git config kit.r . && git for-each-repo --config=kit.r push origin main",
    ]

    def test_git_for_each_repo_is_refused(self):
        self.checkout("claude/x")
        for command in self.FOR_EACH_REPO_REFUSED:
            self.assert_refused_both_ways(command, self.FOR_EACH_REPO)
        # The raw scan has refused this text since #281, as an alias.
        command = "git for-each-repo --config=kit.r -- -c alias.p=push p"
        self.assert_refused(command, message=self.FOR_EACH_REPO)
        self.assert_refused(command + self.UNPARSEABLE)
        # The push opt-in covers only the plain `git push`.
        self.assert_refused("git for-each-repo --config=kit.r push origin claude/x", BOTH,
                            message=self.FOR_EACH_REPO)
        self.assert_allowed("git push origin claude/x", BOTH)

    AUTOCORRECT_REFUSED = [  # C2: whatever the value
        "git -c help.autocorrect=immediate pus origin main", "git -c help.autoCorrect=1 pus origin main",
        "git -chelp.autocorrect=immediate pus origin main",
        "git -C . -c help.autocorrect=immediate pus origin main",
        "git --config-env=help.autocorrect=X pus origin main",
        "git --config-env help.autocorrect=X pus origin main",
        "/usr/bin/GIT -c help.autocorrect=immediate pus origin main",
        "git -c help.autocorrect=never status",
        # A quoted entry, and one after another setting.
        "git -c 'help.autocorrect=1' pus origin main",
        "git -c user.name=x -c help.autocorrect=1 pus origin main",
    ]

    def test_an_in_command_autocorrect_is_refused(self):
        self.checkout("issue-12-x")
        for command in self.AUTOCORRECT_REFUSED:
            self.assert_refused_both_ways(command, self.AUTOCORRECT)

    ALLOWED_310 = [  # C3
        "git for-each-ref --format='%(refname)' refs/heads", "git maintenance run --auto",
        "git grep for-each-repo", "git log --grep for-each-repo", "git commit -m 'Refuse git for-each-repo'",
        "git commit -m 'Refuse git -c help.autocorrect=1'", "git config --get help.autocorrect",
        "git submodule foreach 'git status'", "git lfs ls-files",
        FORM_1 % "Refuse git for-each-repo", FORM_2 % "Refuse git -c help.autocorrect=1 pus",
    ]
    ALLOWED_310_BOTH_WAYS = [
        "git for-each-ref", "git help for-each-repo", "git maintenance start",
        "git -c help.format=man status",
    ]

    def test_ordinary_commands_stay_allowed_310(self):
        self.checkout("issue-12-x")
        for command in (*self.ALLOWED_310, *self.ALLOWED_310_BOTH_WAYS,
                        *(command + self.UNPARSEABLE for command in self.ALLOWED_310_BOTH_WAYS)):
            with self.subTest(command=command):
                self.assert_allowed(command)

    OVER_REFUSED_310 = [  # C4: failing closed; the docstring's over-refused paragraph names them
        ("git for-each-repo --config=k status", FOR_EACH_REPO),
        ("git -c help.autocorrect=never status", AUTOCORRECT), ("man git-for-each-repo", FOR_EACH_REPO),
        ("rg git for-each-repo", FOR_EACH_REPO),
        ("ls /usr/lib/git-core/git-for-each-repo", FOR_EACH_REPO),
        ("git commit -m 'Refuse git for-each-repo here' # see \"notes\"", FOR_EACH_REPO),
    ]
    GAPS_310 = [  # C5: named in Known gaps, still allowed
        "git rebase --exec 'git push origin main' main", "git submodule foreach 'git push origin main'",
        "git -c core.sshCommand='git push origin main' fetch", "git config help.autocorrect immediate",
        "git config help.autocorrect immediate; git pus origin main", "git lfs push origin main",
    ]

    def test_310_refusals_over_refusals_and_gaps_are_documented(self):
        self.checkout("issue-12-x")
        for command, message in self.OVER_REFUSED_310:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        for command in self.GAPS_310:
            with self.subTest(gap=command):
                self.assert_allowed(command)
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        over_refused = doc[doc.index("Over-refused by design"):doc.index("Line continuations")]
        parts = (
            (doc[:doc.index("Finding the command")], ("for-each-repo", "help.autocorrect")),
            (over_refused, [command for command, _ in self.OVER_REFUSED_310]),
            (doc[doc.index("raw scan still blocks"):doc.index("Agent push")],
             ("git for-each-repo", "help.autocorrect")),
            (doc[doc.index("Known gaps (documented"):],
             ("--exec", "submodule foreach", "core.sshCommand", "help.autocorrect", "git lfs push")),
        )
        for part, texts in parts:
            for text in texts:
                with self.subTest(part=part[:30], text=text):
                    self.assertIn(text, part)

    # Issue #286: the raw scan also reads the text with quoted and escaped single words
    # unwrapped. No form below runs in git here; each is only text for the guard.

    COMMIT_N = "Never skip git hooks (git commit -n)"
    ENV_FILE = "don't open, print or copy `.env` files"

    UNWRAPPED_REFUSED = [  # C1: the first five are F-264-12's
        ('"git" push origin main', PUSH), ("git $'push' origin main", PUSH), ('gh pr "merge" 5', MERGE),
        ("git commit --no-v''erify -m x", "Never skip git hooks (--no-verify)"), ('git add "-A"', BROAD_ADD),
        ("'git' push origin main", PUSH), ('git pu"s"h origin main', PUSH), ('git $"push" origin main', PUSH),
        ("git $'\\x70ush' origin main", PUSH), ("git pu\\sh origin main", PUSH), ("\\git push origin main", PUSH),
        ('"/usr/bin/git" push origin main', PUSH), ('"git-push" origin main', PUSH),
        ("'GIT' push origin main", PUSH), ('git "-C" . "push" origin main', PUSH),
        ("gh 'pr' merge 5", MERGE), ('gh "api" -X PUT repos/o/r/pulls/5/merge', MERGE),
        ('gh api -X PUT repos/o/r/pulls/5/"merge"', MERGE), ('git commit "-n" -m x', COMMIT_N),
        ("git 'commit' -n -m x", COMMIT_N), ("git -c core.hooks'Path'=/x status", "Don't change core.hooksPath"),
        ('git "-c" alias.p=push p', ALIAS), ('git "-c" help.autocorrect=1 pus', AUTOCORRECT),
        ('git "for-each-repo" --config=k status', FOR_EACH_REPO), ('git "remote-https" o u', HELPER),
        ("git add '.'", BROAD_ADD), ("git add --'all'", BROAD_ADD), ("cat .e'nv'", ENV_FILE),
    ]

    def test_quoted_and_escaped_words_are_read_in_the_raw_scan(self):
        self.checkout("issue-12-x")
        for command, message in self.UNWRAPPED_REFUSED:
            for text in (self.comment_quotes_swallow(command), self.comment_quotes_two_lines(command),
                         command + self.UNPARSEABLE):
                with self.subTest(command=text):
                    self.assertIn("could not be parsed", self.assert_refused(text, message=message).stderr)
            with self.subTest(command=command, check="parsed"):
                self.assertNotIn("could not be parsed", self.assert_refused(command, message=message).stderr)
        # A line continuation inside the quotes.
        self.assert_refused(self.comment_quotes_swallow('git "pu\\\nsh" origin main'), message=self.PUSH)
        # C6: two of #273's gaps, in an unquoted heredoc body, are closed too.
        for word in ("$'push'", '$"push"'):
            with self.subTest(heredoc=word):
                self.assert_refused(f"cat <<EOF\ndon't $(case x in x) git {word} origin main;; esac) it's\nEOF",
                                    message=self.PUSH)

    UNWRAPPED_ALLOWED = [  # C2
        'git "status"', "git 'log' --oneline", "git $'status'", 'gh pr "view" 5', 'git add "a.py"',
        'git -C "." status', 'cat ".env.example"', "git stash 'push'", "git commit -m \"Say 'push' once\"",
        'git commit -m "git push docs"', 'grep "git push" README.md', "rg 'gh pr merge' docs",
        "git log --format='%h' -5", "echo 'push it'",
    ]

    def test_ordinary_quoting_stays_allowed_286(self):
        self.checkout("issue-12-x")
        for command in self.UNWRAPPED_ALLOWED:
            for text in (self.comment_quotes_swallow(command), self.comment_quotes_two_lines(command),
                         command + self.UNPARSEABLE, command + ' # see "notes"', command):
                with self.subTest(command=text):
                    self.assert_allowed(text)

    OVER_REFUSED_286 = [  # C3: failing closed; the docstring's over-refused paragraph names them
        ('gh pr view 5 # the "merge" button', MERGE), ('git add ".github/a.yml" # the "new" file', BROAD_ADD),
        ("git commit -m \"Name the '-n' flag\" # see \"notes\"", COMMIT_N),
        # Refused before #286 too, but not named (F-283-5, F-310-1).
        ("git commit -m 'Move the subtree docs before the push' # see \"notes\"", PUSH),
        ("git commit -m 'Let config --remove-section drop core' # see \"notes\"",
         "Don't rename a git config section"),
        ("grep -c help.autocorrect notes.txt # see \"notes\"", AUTOCORRECT),
    ]
    GAPS_286_RAW = [  # C4: named in Known gaps, still allowed where only the raw scan reads them
        'git -C "a b" push origin main', "git 2>&1 push origin main", "git config 2>&1 --remove-section core",
    ]
    GAPS_286_PARSED = ["git config --rename-section $(echo foo) core", "git add $(echo f) -A"]

    def test_286_over_refusals_and_gaps_are_documented(self):
        self.checkout("issue-12-x")
        for command, message in self.OVER_REFUSED_286:
            with self.subTest(command=command):
                self.assert_refused(command, message=message)
        for command in (*(command + self.UNPARSEABLE for command in self.GAPS_286_RAW), *self.GAPS_286_PARSED):
            with self.subTest(gap=command):
                self.assert_allowed(command)
        doc = " ".join(GUARD.read_text(encoding="utf-8").split('"""')[1].split())
        known_gaps = doc[doc.index("Known gaps (documented"):]
        parts = (
            (doc[doc.index("Over-refused by design"):doc.index("Line continuations")],
             ("if its quoted words had no quotes and its backslashes were gone",
              "`subtree` then `push`, or `config`, a section action, then `core`, anywhere after a `git` word",
              "`-c` or `--config-env` before `alias.` or `help.autocorrect` in any program's command",
              *(command for command, _ in self.OVER_REFUSED_286))),
            (doc[doc.index("raw scan still blocks"):doc.index("Agent push")],
             ("quoted and escaped single words unwrapped", "$'...'", "no blank, separator or other quote",
              "a backslash before a letter, digit, `-`, `.` or `/`", '"git" push')),
            (known_gaps, ("a quoted word that holds a blank or a separator", "a redirection between the words",
                          "an unquoted `$(...)` as an argument", *self.GAPS_286_RAW, *self.GAPS_286_PARSED)),
        )
        for part, texts in parts:
            for text in texts:
                with self.subTest(part=part[:30], text=text):
                    self.assertIn(text, part)
        for text in ("F-264-12", '"git" push origin main', "$'push'", '$"push"', '$"..."', 'gh pr "merge" 5',
                     "--no-v''erify", 'git add "-A"'):
            with self.subTest(closed=text):
                self.assertNotIn(text, known_gaps)


if __name__ == "__main__":
    unittest.main()
