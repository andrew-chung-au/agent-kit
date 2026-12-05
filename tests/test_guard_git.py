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

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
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
                     # #257 fix round 3: redirections refused, keywords and wrappers a known gap.
                     "gh pr 2>/dev/null merge", "Shell keywords and wrappers `strip_prefix` doesn't know",
                     # #257 fix round 4 (F-257-18): the gap names #264 and its other forms.
                     "#264 covers these", "`git push>log origin main`", "a path before the command"):
            self.assertIn(text, doc)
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
                        "gh pr view 5|>x grep merge", "make test&>x;gh pr view 5",
                        # bash reads `&>` as a redirection of `true`, so gh never runs.
                        "true&>x gh pr merge 5"):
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
        # F-266-1: an apostrophe in a heredoc body leaves a single quote open, so the join
        # stops; the raw scan also reads the text with every backslash-newline removed.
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
                self.assertIn("could not be parsed", result.stderr)
        # The raw scan has no pattern for `git commit -n`, so after such a heredoc the
        # continued form gets exactly the one-line form's result.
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


if __name__ == "__main__":
    unittest.main()
