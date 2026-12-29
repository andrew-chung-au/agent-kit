"""Docker-free review tests for proposals/pre-push-v3 (issue #3).

Copies proposals/pre-push-v3 into a temporary folder under .scratch/ and runs
only the copy against throwaway git repos with a fake HOME and a failing stub
docker. Never runs proposals/pre-push-v3 in place and needs no Docker/network.
"""

from __future__ import annotations

import fcntl
import os
import pty
import select
import shutil
import subprocess
import tempfile
import termios
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
V2_SRC = REPO_ROOT / "agent-kit" / "environments" / "local-sandbox" / "pre-push"
PROPOSAL_SRC = REPO_ROOT / "proposals" / "pre-push-v3"
ZERO = "0" * 40


class PrePushV3ReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        scratch_root = REPO_ROOT / ".scratch"
        scratch_root.mkdir(parents=True, exist_ok=True)
        cls._tmpdir_obj = tempfile.TemporaryDirectory(
            prefix="pre-push-v3-review-", dir=scratch_root
        )
        cls.tmpdir = Path(cls._tmpdir_obj.name)

        # Copy untrusted proposal into scratch temp dir; never run in place.
        cls.hook_copy = cls.tmpdir / "pre-push-v3-copy"
        shutil.copy2(PROPOSAL_SRC, cls.hook_copy)
        cls.hook_copy.chmod(0o755)

        cls.fake_home = cls.tmpdir / "home"
        cls.fake_home.mkdir()

        cls.fake_bin = cls.tmpdir / "bin"
        cls.fake_bin.mkdir()
        cls.docker_marker = cls.tmpdir / "docker-called"
        stub_docker = cls.fake_bin / "docker"
        stub_docker.write_text(
            "#!/usr/bin/env bash\n"
            f'touch "{cls.docker_marker}"\n'
            'echo "STUB DOCKER CALLED: $*" >&2\n'
            "exit 99\n",
            encoding="utf-8",
        )
        stub_docker.chmod(0o755)

        cls.base_env = {
            "PATH": f"{cls.fake_bin}:{os.environ.get('PATH', '/usr/bin:/bin')}",
            "HOME": str(cls.fake_home),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
            "GIT_TERMINAL_PROMPT": "0",
            "LC_ALL": "C",
        }
        cls._repo_seq = 0

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmpdir_obj.cleanup()

    def setUp(self) -> None:
        if self.docker_marker.exists():
            self.docker_marker.unlink()

    def _new_repo(self) -> Path:
        type(self)._repo_seq += 1
        repo = self.tmpdir / f"repo-{self._repo_seq}"
        repo.mkdir()
        self._git(repo, "init", "-q")
        self._git(repo, "checkout", "-q", "-B", "main")
        return repo

    def _git(self, repo: Path, *args: str) -> str:
        res = subprocess.run(
            ["git", *args],
            cwd=repo,
            env=self.base_env,
            text=True,
            capture_output=True,
            check=True,
        )
        return res.stdout.strip()

    def _write_and_commit(
        self, repo: Path, files: dict[str, str], msg: str
    ) -> str:
        for rel, content in files.items():
            p = repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        self._git(repo, "add", "--", *files.keys())
        self._git(repo, "commit", "-q", "-m", msg)
        return self._git(repo, "rev-parse", "HEAD")

    def _set_origin_main(self, repo: Path, sha: str) -> None:
        self._git(repo, "update-ref", "refs/remotes/origin/main", sha)

    def _env(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        env = dict(self.base_env)
        if extra:
            env.update(extra)
        return env

    def _run_no_tty(
        self,
        repo: Path,
        local_sha: str,
        remote_sha: str = ZERO,
        local_ref: str = "refs/heads/issue-3",
        remote_ref: str = "refs/heads/issue-3",
        extra_env: dict[str, str] | None = None,
        use_devnull_stdin: bool = False,
        hook: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        ref_line = f"{local_ref} {local_sha} {remote_ref} {remote_sha}\n"
        hook = hook or self.hook_copy
        if use_devnull_stdin:
            return subprocess.run(
                ["bash", str(hook), "origin"],
                cwd=repo,
                env=self._env(extra_env),
                stdin=subprocess.DEVNULL,
                text=True,
                capture_output=True,
                start_new_session=True,
                timeout=15,
            )
        return subprocess.run(
            ["bash", str(hook), "origin"],
            cwd=repo,
            env=self._env(extra_env),
            input=ref_line,
            text=True,
            capture_output=True,
            start_new_session=True,
            timeout=15,
        )

    def _run_no_tty_devnull_with_ref_check(
        self,
        repo: Path,
        local_sha: str,
        remote_sha: str = ZERO,
        extra_env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        ref_line = f"refs/heads/issue-3 {local_sha} refs/heads/issue-3 {remote_sha}\n"
        return subprocess.run(
            ["bash", str(self.hook_copy), "origin"],
            cwd=repo,
            env=self._env(extra_env),
            input=ref_line,
            text=True,
            capture_output=True,
            start_new_session=True,
            timeout=15,
        )

    def _run_with_tty(
        self,
        repo: Path,
        local_sha: str,
        answer: bytes | None,
        remote_sha: str = ZERO,
        local_ref: str = "refs/heads/issue-3",
        remote_ref: str = "refs/heads/issue-3",
        extra_env: dict[str, str] | None = None,
    ) -> tuple[int, str, str]:
        ref_line = f"{local_ref} {local_sha} {remote_ref} {remote_sha}\n"
        master_fd, slave_fd = pty.openpty()

        def _attach_ctty() -> None:
            os.setsid()
            fcntl.ioctl(slave_fd, termios.TIOCSCTTY, 0)

        proc = subprocess.Popen(
            ["bash", str(self.hook_copy), "origin"],
            cwd=repo,
            env=self._env(extra_env),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            preexec_fn=_attach_ctty,
        )
        os.close(slave_fd)
        out_chunks: list[bytes] = []
        err_chunks: list[bytes] = []
        sent = False
        master_closed = False
        try:
            assert proc.stdin is not None
            proc.stdin.write(ref_line.encode("utf-8"))
            proc.stdin.close()
            assert proc.stdout is not None and proc.stderr is not None
            fds = {proc.stdout.fileno(): out_chunks, proc.stderr.fileno(): err_chunks}
            deadline = time.monotonic() + 15.0
            while fds and time.monotonic() < deadline:
                rlist, _, _ = select.select(list(fds.keys()), [], [], 0.05)
                for fd in rlist:
                    data = os.read(fd, 4096)
                    if not data:
                        fds.pop(fd)
                    else:
                        fds[fd].append(data)
                if not sent and b"[y/N]" in b"".join(err_chunks):
                    if answer is None:
                        os.close(master_fd)
                        master_closed = True
                    else:
                        os.write(master_fd, answer)
                    sent = True
            proc.wait(timeout=max(0.1, deadline - time.monotonic()))
        finally:
            if not master_closed:
                os.close(master_fd)
            if proc.stdout is not None:
                proc.stdout.close()
            if proc.stderr is not None:
                proc.stderr.close()
        return (
            proc.returncode,
            b"".join(out_chunks).decode("utf-8", errors="replace"),
            b"".join(err_chunks).decode("utf-8", errors="replace"),
        )

    def _standard_conf(
        self,
        protected: str = "'AGENTS.md' 'Makefile' 'agent-kit.conf'",
        forbidden: str = "'.env' '*/.env' '.env.*' '*/.env.*' '*.key'",
        allowed: str = "'.env.example' '*/.env.example'",
    ) -> str:
        return (
            f"PROTECTED=( {protected} )\n"
            f"FORBIDDEN=( {forbidden} )\n"
            f"ALLOWED=( {allowed} )\n"
        )

    def _base_repo(self) -> tuple[Path, str]:
        repo = self._new_repo()
        c0 = self._write_and_commit(
            repo,
            {
                "agent-kit.conf": self._standard_conf(),
                "Makefile": "verify:\n\t@true\n",
                "AGENTS.md": "# agents\n",
                "app.py": "print('hi')\n",
            },
            "init",
        )
        self._set_origin_main(repo, c0)
        return repo, c0

    # --- C3: Protected-files report and terminal confirmation ---

    def test_c3_multiple_commits_and_paths_reported(self) -> None:
        repo, c0 = self._base_repo()
        c1 = self._write_and_commit(repo, {"AGENTS.md": "# v1\n"}, "first edit")
        c2 = self._write_and_commit(repo, {"AGENTS.md": "# v2\n", "app.py": "x=1\n"}, "second edit")
        res = self._run_no_tty_devnull_with_ref_check(
            repo, c2, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("no terminal", res.stdout)
        self.assertIn("AGENTS.md", res.stdout)
        self.assertIn(c1[:7], res.stdout)
        self.assertIn("first edit", res.stdout)
        self.assertIn(c2[:7], res.stdout)
        self.assertIn("second edit", res.stdout)
        self.assertNotIn("app.py", res.stdout)
        self.assertFalse(self.docker_marker.exists())

    def test_c3_root_protected_patterns(self) -> None:
        paths = [
            ".githooks/pre-commit",
            ".github/workflows/ci.yml",
            ".devcontainer/devcontainer.json",
            ".devcontainer.json",
            ".vscode/settings.json",
            ".envrc",
            ".gitmodules",
            "agent-kit.conf",
            "sub/agent-kit.conf",
        ]
        for rel in paths:
            with self.subTest(path=rel):
                repo, c0 = self._base_repo()
                if rel == "agent-kit.conf":
                    content = self._standard_conf() + "# comment\n"
                elif rel == "sub/agent-kit.conf":
                    content = self._standard_conf()
                else:
                    content = "x\n"
                c1 = self._write_and_commit(repo, {rel: content}, f"touch {rel}")
                res = self._run_no_tty_devnull_with_ref_check(
                    repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
                )
                self.assertNotEqual(res.returncode, 0)
                self.assertIn(rel, res.stdout)
                self.assertIn("no terminal", res.stdout)
                self.assertFalse(self.docker_marker.exists())

    def test_c3_accepted_answers(self) -> None:
        for ans in (b"y\n", b"Y\n", b"yes\n", b"YES\n", b"Yes\n"):
            with self.subTest(answer=ans):
                repo, c0 = self._base_repo()
                c1 = self._write_and_commit(repo, {"AGENTS.md": "# v1\n"}, "edit")
                rc, out, err = self._run_with_tty(
                    repo, c1, ans, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
                )
                self.assertEqual(rc, 0, msg=f"out={out!r} err={err!r}")
                self.assertIn("[y/N]", err)
                self.assertIn("push check plan", out)
                self.assertFalse(self.docker_marker.exists())

    def test_c3_unaccepted_answers_and_eof(self) -> None:
        for ans in (b"n\n", b"N\n", b"no\n", b"yEs\n", b"ye\n", b"yeah\n", b"\n", b"\x04"):
            with self.subTest(answer=ans):
                repo, c0 = self._base_repo()
                c1 = self._write_and_commit(repo, {"AGENTS.md": "# v1\n"}, "edit")
                rc, out, err = self._run_with_tty(
                    repo, c1, ans, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
                )
                self.assertNotEqual(rc, 0)
                self.assertIn("not confirmed", out)
                self.assertIn("[y/N]", err)
                self.assertNotIn("push check plan", out)
                self.assertFalse(self.docker_marker.exists())

        # Closing pty master sends SIGHUP on Linux; push must still refuse non-zero.
        repo, c0 = self._base_repo()
        c1 = self._write_and_commit(repo, {"AGENTS.md": "# v1\n"}, "edit")
        rc_hangup, out_hangup, _ = self._run_with_tty(
            repo, c1, None, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(rc_hangup, 0)
        self.assertNotIn("push check plan", out_hangup)
        self.assertFalse(self.docker_marker.exists())

    def test_c3_padded_y_quirk(self) -> None:
        repo, c0 = self._base_repo()
        c1 = self._write_and_commit(repo, {"AGENTS.md": "# v1\n"}, "edit")
        rc, out, _ = self._run_with_tty(
            repo, c1, b" y \n", c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(rc, 0, msg=f"expected trimming quirk, got out={out!r}")

    def _hook_copy_with_devnull_fix(self) -> Path:
        """Copy of the proposal with recommended diff 5 applied (issue #3)."""
        src = self.hook_copy.read_text(encoding="utf-8")
        old_loop = (
            "while read -r local_ref local_sha remote_ref remote_sha; do\n"
            '  [ "$local_sha" = "$zero" ] && continue # deleting a ref: nothing to test\n'
        )
        new_loop = (
            "saw_ref=0\n"
            "while read -r local_ref local_sha remote_ref remote_sha; do\n"
            "  saw_ref=1\n"
            '  [ "$local_sha" = "$zero" ] && continue # deleting a ref: nothing to test\n'
        )
        old_exit = 'done\n\nexit "$status"\n'
        new_exit = (
            "done\n\n"
            "# No ref lines on stdin (for example /dev/null from an editor's Git UI) and no\n"
            "# terminal to confirm: refuse instead of exiting 0 silently.\n"
            'if [ "$saw_ref" -eq 0 ] && ! true 2>/dev/null </dev/tty; then\n'
            '  echo "push check: no terminal to confirm these protected changes on; push blocked. Push from a terminal."\n'
            "  status=1\n"
            "fi\n\n"
            'exit "$status"\n'
        )
        self.assertIn(old_loop, src)
        self.assertIn(old_exit, src)
        fixed = src.replace(old_loop, new_loop, 1).replace(old_exit, new_exit, 1)
        dest = self.tmpdir / "pre-push-v3-copy-devnull-fix"
        dest.write_text(fixed, encoding="utf-8")
        dest.chmod(0o755)
        return dest

    def test_c3_no_terminal_devnull_stdin_refuses_with_recommended_fix(self) -> None:
        # Recommended diff 5 (comment-only) makes the empty-stdin, no-terminal
        # case refuse with the no-terminal message instead of exiting 0.
        repo, c0 = self._base_repo()
        c1 = self._write_and_commit(repo, {"AGENTS.md": "# v1\n"}, "edit")
        hook = self._hook_copy_with_devnull_fix()
        res = self._run_no_tty(
            repo, c1, c0, use_devnull_stdin=True, hook=hook
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("no terminal", res.stdout)
        self.assertFalse(self.docker_marker.exists())

    def test_c3_no_protected_changes_passes_without_terminal(self) -> None:
        repo, c0 = self._base_repo()
        c1 = self._write_and_commit(repo, {"app.py": "print('updated')\n"}, "normal")
        res = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(res.returncode, 0)
        self.assertIn("no protected files changed", res.stdout)
        self.assertIn("push check plan", res.stdout)
        self.assertFalse(self.docker_marker.exists())

    # --- C4: Awkward agent-kit.conf ---

    def test_c4_multiline_and_comments_readable(self) -> None:
        conf = (
            "# leading comment mentioning PROTECTED\n"
            "PROTECTED=(\n"
            "  # comment inside\n"
            "  'AGENTS.md' # trailing comment\n"
            "  'Makefile'\n"
            ") # after closing paren\n"
            "FORBIDDEN=('.env')#tight comment\n"
            "ALLOWED=('.env.example')\n"
        )
        repo = self._new_repo()
        c0 = self._write_and_commit(
            repo,
            {"agent-kit.conf": conf, "Makefile": "verify:\n\t@true\n", "app.py": "1\n"},
            "init",
        )
        self._set_origin_main(repo, c0)
        c1 = self._write_and_commit(repo, {"app.py": "2\n"}, "unprotected")
        res = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertIn("no protected files changed", res.stdout)

    def test_c4_unreadable_conf_variants(self) -> None:
        cases = {
            "unquoted": "PROTECTED=( AGENTS.md )\n",
            "double_quoted": 'PROTECTED=( "AGENTS.md" )\n',
            "ansi_c_quoted": "PROTECTED=( $'AGENTS.md' )\n",
            "mixed_quotes": "PROTECTED=( 'AGENTS.md' \"Makefile\" )\n",
            "missing_protected": "FORBIDDEN=( '.env' )\n",
            "dup_protected": "PROTECTED=( 'a' )\nPROTECTED=( 'b' )\n",
            "dup_forbidden": "PROTECTED=( 'a' )\nFORBIDDEN=( '.env' )\nFORBIDDEN=( '*.key' )\n",
            "dup_allowed": "PROTECTED=( 'a' )\nALLOWED=( '.env.example' )\nALLOWED=( 'x' )\n",
            "unclosed_paren": "PROTECTED=( 'AGENTS.md'\n",
            "extra_paren": "PROTECTED=( 'AGENTS.md' ) )\n",
            "missing_space_tokens": "PROTECTED=( 'a''b' )\n",
            "unclosed_quote": "PROTECTED=( 'a )\n",
            "trailing_cmd": "PROTECTED=( 'a' ); true\n",
            "append_op": "PROTECTED+=( 'a' )\n",
            "tight_hash_after_quote": "PROTECTED=( 'a'#comment )\n",
            "trailing_comment_mentions_protected": "PROTECTED=( 'a' )\nTEST_CMD='x' # PROTECTED\n",
        }
        for name, conf in cases.items():
            with self.subTest(case=name):
                repo = self._new_repo()
                c0 = self._write_and_commit(
                    repo,
                    {"agent-kit.conf": conf, "Makefile": "verify:\n\t@true\n", "app.py": "1\n"},
                    "init",
                )
                self._set_origin_main(repo, c0)
                c1 = self._write_and_commit(repo, {"app.py": "2\n"}, "touch app")
                res = self._run_no_tty_devnull_with_ref_check(
                    repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
                )
                self.assertNotEqual(res.returncode, 0)
                self.assertIn("app.py", res.stdout)
                self.assertIn("isn't in the plain", res.stdout)
                self.assertIn("no terminal", res.stdout)

    def test_c4_empty_arrays_are_readable(self) -> None:
        conf = "PROTECTED=()\nFORBIDDEN=()\nALLOWED=()\n"
        repo = self._new_repo()
        c0 = self._write_and_commit(
            repo,
            {"agent-kit.conf": conf, "Makefile": "verify:\n\t@true\n", "app.py": "1\n"},
            "init",
        )
        self._set_origin_main(repo, c0)
        c1 = self._write_and_commit(repo, {"app.py": "2\n"}, "touch app")
        res = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertIn("no protected files changed", res.stdout)

    def test_c4_monorepo_nearest_conf_and_unreadable_isolation(self) -> None:
        repo = self._new_repo()
        c0 = self._write_and_commit(
            repo,
            {
                "agent-kit.conf": self._standard_conf(protected="'ROOT_ONLY.md'"),
                "Makefile": "verify:\n\t@true\n",
                "good/agent-kit.conf": self._standard_conf(protected="'SECRET.md'"),
                "good/Makefile": "verify:\n\t@true\n",
                "good/app.py": "1\n",
                "bad/agent-kit.conf": 'PROTECTED=( "unquoted_double" )\n',
                "bad/Makefile": "verify:\n\t@true\n",
                "bad/app.py": "1\n",
            },
            "init",
        )
        self._set_origin_main(repo, c0)
        c1 = self._write_and_commit(repo, {"good/app.py": "2\n"}, "good edit")
        res1 = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(res1.returncode, 0, msg=res1.stdout)
        self.assertIn("no protected files changed", res1.stdout)

        c2 = self._write_and_commit(repo, {"bad/app.py": "2\n"}, "bad edit")
        res2 = self._run_no_tty_devnull_with_ref_check(
            repo, c2, c1, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(res2.returncode, 0)
        self.assertIn("bad/app.py", res2.stdout)
        self.assertIn("bad/agent-kit.conf isn't in the plain", res2.stdout)

    def test_c4_unreadable_conf_alone_short_circuits_note(self) -> None:
        repo, c0 = self._base_repo()
        c1 = self._write_and_commit(
            repo, {"sub/agent-kit.conf": 'PROTECTED=( "bad" )\n'}, "add broken conf"
        )
        res = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("sub/agent-kit.conf", res.stdout)
        self.assertNotIn("isn't in the plain", res.stdout)

    # --- C5: Merge commits and renames ---

    def test_c5_merge_commit_evil_merge_protected(self) -> None:
        repo, c0 = self._base_repo()
        self._git(repo, "checkout", "-q", "-b", "side")
        self._write_and_commit(repo, {"side.txt": "side\n"}, "side work")
        self._git(repo, "checkout", "-q", "main")
        self._write_and_commit(repo, {"main.txt": "main\n"}, "main work")
        self._git(repo, "merge", "-q", "--no-ff", "--no-commit", "side")
        (repo / "AGENTS.md").write_text("# evil merge\n", encoding="utf-8")
        self._git(repo, "add", "AGENTS.md")
        self._git(repo, "commit", "-q", "-m", "merge side")
        m_sha = self._git(repo, "rev-parse", "HEAD")
        res = self._run_no_tty_devnull_with_ref_check(
            repo, m_sha, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("AGENTS.md", res.stdout)
        self.assertIn(m_sha[:7], res.stdout)
        self.assertIn("no terminal", res.stdout)

    def test_c5_merge_commit_evil_merge_forbidden(self) -> None:
        repo, c0 = self._base_repo()
        self._git(repo, "checkout", "-q", "-b", "side")
        self._write_and_commit(repo, {"side.txt": "side\n"}, "side work")
        self._git(repo, "checkout", "-q", "main")
        self._write_and_commit(repo, {"main.txt": "main\n"}, "main work")
        self._git(repo, "merge", "-q", "--no-ff", "--no-commit", "side")
        (repo / ".env").write_text("SECRET=1\n", encoding="utf-8")
        self._git(repo, "add", ".env")
        self._git(repo, "commit", "-q", "-m", "merge with env")
        m_sha = self._git(repo, "rev-parse", "HEAD")
        rc, out, _ = self._run_with_tty(
            repo, m_sha, b"y\n", c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(rc, 0)
        self.assertIn("FORBIDDEN", out)
        self.assertIn(".env", out)

    def test_c5_merge_from_origin_main_reports_main_protected(self) -> None:
        repo, c0 = self._base_repo()
        c_main = self._write_and_commit(repo, {"AGENTS.md": "# on main\n"}, "main edit")
        self._set_origin_main(repo, c_main)
        self._git(repo, "checkout", "-q", "-b", "side", c0)
        self._write_and_commit(repo, {"app.py": "side\n"}, "side edit")
        self._git(repo, "merge", "-q", "--no-ff", "-m", "merge main into side", "main")
        m_sha = self._git(repo, "rev-parse", "HEAD")
        res = self._run_no_tty_devnull_with_ref_check(
            repo, m_sha, ZERO, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("AGENTS.md", res.stdout)
        self.assertIn(m_sha[:7], res.stdout)

    def test_c5_rename_out_of_and_into_protected(self) -> None:
        repo, c0 = self._base_repo()
        self._git(repo, "mv", "AGENTS.md", "notes.md")
        self._git(repo, "commit", "-q", "-m", "rename out")
        c1 = self._git(repo, "rev-parse", "HEAD")
        res1 = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(res1.returncode, 0)
        self.assertIn("AGENTS.md", res1.stdout)
        self.assertIn(" D ", res1.stdout)

        self._git(repo, "mv", "notes.md", "AGENTS.md")
        self._git(repo, "commit", "-q", "-m", "rename in")
        c2 = self._git(repo, "rev-parse", "HEAD")
        res2 = self._run_no_tty_devnull_with_ref_check(
            repo, c2, c1, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(res2.returncode, 0)
        self.assertIn("AGENTS.md", res2.stdout)
        self.assertIn(" A ", res2.stdout)

    def test_c5_rename_out_of_and_into_forbidden(self) -> None:
        repo, _ = self._base_repo()
        c0 = self._write_and_commit(repo, {".env": "A=1\n", "plain.txt": "p\n"}, "seed")
        self._set_origin_main(repo, c0)

        self._git(repo, "mv", ".env", "moved.txt")
        self._git(repo, "commit", "-q", "-m", "rename out of forbidden")
        c1 = self._git(repo, "rev-parse", "HEAD")
        res1 = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(res1.returncode, 0, msg=res1.stdout)
        self.assertNotIn("FORBIDDEN", res1.stdout)

        self._git(repo, "mv", "plain.txt", ".env")
        self._git(repo, "commit", "-q", "-m", "rename into forbidden")
        c2 = self._git(repo, "rev-parse", "HEAD")
        rc, out, _ = self._run_with_tty(
            repo, c2, b"y\n", c1, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(rc, 0)
        self.assertIn("FORBIDDEN", out)
        self.assertIn(".env", out)

    # --- C6: FORBIDDEN, ALLOWED and conf-change behaviour ---

    def test_c6_forbidden_add_and_change_block_even_with_tty(self) -> None:
        repo, c0 = self._base_repo()
        c1 = self._write_and_commit(repo, {".env": "A=1\n"}, "add env")
        rc1, out1, err1 = self._run_with_tty(
            repo, c1, b"y\n", c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(rc1, 0)
        self.assertIn("FORBIDDEN", out1)
        self.assertNotIn("[y/N]", err1)

        self._set_origin_main(repo, c1)
        c2 = self._write_and_commit(repo, {".env": "A=2\n"}, "mod env")
        rc2, out2, err2 = self._run_with_tty(
            repo, c2, b"y\n", c1, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(rc2, 0)
        self.assertIn("FORBIDDEN", out2)
        self.assertNotIn("[y/N]", err2)

        self._set_origin_main(repo, c2)
        self._git(repo, "rm", "-q", ".env")
        self._git(repo, "commit", "-q", "-m", "del env")
        c3 = self._git(repo, "rev-parse", "HEAD")
        res3 = self._run_no_tty_devnull_with_ref_check(
            repo, c3, c2, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(res3.returncode, 0, msg=res3.stdout)
        self.assertNotIn("FORBIDDEN", res3.stdout)

    def test_c6_forbidden_added_then_deleted_in_same_push_still_blocks(self) -> None:
        repo, c0 = self._base_repo()
        self._write_and_commit(repo, {".env": "A=1\n"}, "add env")
        self._git(repo, "rm", "-q", ".env")
        self._git(repo, "commit", "-q", "-m", "remove env")
        c2 = self._git(repo, "rev-parse", "HEAD")
        rc, out, _ = self._run_with_tty(
            repo, c2, b"y\n", c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(rc, 0)
        self.assertIn("FORBIDDEN", out)

    def test_c6_allowed_overrides_forbidden(self) -> None:
        repo, c0 = self._base_repo()
        c1 = self._write_and_commit(repo, {".env.example": "A=\n"}, "add example")
        res = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(res.returncode, 0, msg=res.stdout)
        self.assertNotIn("FORBIDDEN", res.stdout)

    def test_c6_conf_change_protected_uses_union_of_old_and_new(self) -> None:
        repo, c0 = self._base_repo()
        c1 = self._write_and_commit(
            repo,
            {
                "agent-kit.conf": self._standard_conf(protected="'NEW_ONLY.md'"),
                "AGENTS.md": "# still caught by old conf\n",
                "NEW_ONLY.md": "# caught by new conf\n",
            },
            "relax conf",
        )
        res = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("agent-kit.conf", res.stdout)
        self.assertIn("AGENTS.md", res.stdout)
        self.assertIn("NEW_ONLY.md", res.stdout)

    def test_c6_conf_change_forbidden_uses_new_conf_only(self) -> None:
        repo, c0 = self._base_repo()
        c1 = self._write_and_commit(
            repo,
            {
                "agent-kit.conf": self._standard_conf(forbidden=""),
                ".env": "SECRET=1\n",
            },
            "drop forbidden and add env",
        )
        rc, out, err = self._run_with_tty(
            repo, c1, b"y\n", c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(rc, 0, msg=f"out={out!r} err={err!r}")
        self.assertNotIn("FORBIDDEN", out)

        repo2, c0_2 = self._base_repo()
        c1_2 = self._write_and_commit(
            repo2,
            {
                "agent-kit.conf": 'PROTECTED=( "broken" )\n',
                ".env": "SECRET=1\n",
            },
            "break conf and add env",
        )
        rc2, out2, err2 = self._run_with_tty(
            repo2, c1_2, b"y\n", c0_2, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(rc2, 0, msg=f"out={out2!r} err={err2!r}")
        self.assertNotIn("FORBIDDEN", out2)
        self.assertIn("isn't in the plain", out2)

    def test_c6_conf_change_add_allowed_bypasses_forbidden(self) -> None:
        # Bypass variant (b): a push that adds '.env' to ALLOWED in the new conf
        # and adds .env is not blocked by FORBIDDEN; it falls back to [y/N].
        repo, c0 = self._base_repo()
        conf = self._standard_conf(allowed="'.env.example' '*/.env.example' '.env'")
        c1 = self._write_and_commit(
            repo, {"agent-kit.conf": conf, ".env": "A=1\n"}, "allow env"
        )
        rc, out, err = self._run_with_tty(
            repo, c1, b"y\n", c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(rc, 0, msg=f"out={out!r} err={err!r}")
        self.assertNotIn("FORBIDDEN", out)
        self.assertIn("push check plan", out)

    def test_c6_conf_change_shadow_sub_conf_bypasses_forbidden(self) -> None:
        # Bypass variant (d): a shadowing sub/agent-kit.conf with empty FORBIDDEN
        # lets a sub/.env added in the same push through to [y/N].
        repo = self._new_repo()
        c0 = self._write_and_commit(
            repo,
            {
                "agent-kit.conf": self._standard_conf(),
                "Makefile": "verify:\n\t@true\n",
                "sub/keep.txt": "1\n",
            },
            "init",
        )
        self._set_origin_main(repo, c0)
        c1 = self._write_and_commit(
            repo,
            {
                "sub/agent-kit.conf": self._standard_conf(forbidden=""),
                "sub/.env": "A=1\n",
            },
            "shadow conf",
        )
        rc, out, err = self._run_with_tty(
            repo, c1, b"y\n", c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(rc, 0, msg=f"out={out!r} err={err!r}")
        self.assertNotIn("FORBIDDEN", out)
        self.assertIn("push check plan", out)

    def test_c6_conf_removed_forbidden_file_bypasses_forbidden(self) -> None:
        # Bypass variant (e): removing agent-kit.conf and adding .env in the same
        # push, with AGENT_PUSH_CHECK_ALLOW_REMOVED=1, skips the FORBIDDEN block
        # and only asks for confirmation.
        repo, c0 = self._base_repo()
        self._git(repo, "rm", "-q", "agent-kit.conf")
        c1 = self._write_and_commit(repo, {".env": "A=1\n"}, "remove conf add env")
        rc, out, err = self._run_with_tty(
            repo,
            c1,
            b"y\n",
            c0,
            extra_env={
                "AGENT_PUSH_CHECK_PLAN": "1",
                "AGENT_PUSH_CHECK_ALLOW_REMOVED": "1",
            },
        )
        self.assertEqual(rc, 0, msg=f"out={out!r} err={err!r}")
        self.assertNotIn("FORBIDDEN", out)
        self.assertIn("push check plan", out)

    def test_c6_conf_added_protects_and_forbids(self) -> None:
        # Adding a readable sub/agent-kit.conf in the same push: the added conf's
        # PROTECTED list protects a changed path in that project.
        repo = self._new_repo()
        c0 = self._write_and_commit(
            repo,
            {
                "agent-kit.conf": self._standard_conf(),
                "Makefile": "verify:\n\t@true\n",
                "sub/keep.txt": "1\n",
            },
            "init",
        )
        self._set_origin_main(repo, c0)
        c1 = self._write_and_commit(
            repo,
            {
                "sub/agent-kit.conf": self._standard_conf(protected="'keep.txt'"),
                "sub/keep.txt": "2\n",
            },
            "add sub conf and change keep",
        )
        rc, out, err = self._run_with_tty(
            repo, c1, b"y\n", c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(rc, 0, msg=f"out={out!r} err={err!r}")
        self.assertIn("sub/keep.txt", out)
        self.assertIn("sub/agent-kit.conf", out)
        self.assertNotIn("no protected files changed", out)
        self.assertIn("push check plan", out)

        # Adding a readable sub/agent-kit.conf that forbids .env blocks a
        # sub/.env added in the same push (the added conf decides FORBIDDEN).
        repo2 = self._new_repo()
        c0_2 = self._write_and_commit(
            repo2,
            {
                "agent-kit.conf": self._standard_conf(forbidden=""),
                "Makefile": "verify:\n\t@true\n",
                "sub/keep.txt": "1\n",
            },
            "init",
        )
        self._set_origin_main(repo2, c0_2)
        c1_2 = self._write_and_commit(
            repo2,
            {
                "sub/agent-kit.conf": self._standard_conf(),
                "sub/.env": "A=1\n",
            },
            "add sub conf and env",
        )
        rc2, out2, err2 = self._run_with_tty(
            repo2, c1_2, b"y\n", c0_2, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(rc2, 0)
        self.assertIn("FORBIDDEN", out2)
        self.assertIn("sub/.env", out2)
        self.assertNotIn("[y/N]", err2)

    def test_c6_conf_removed_lists_old_protected_and_respects_allow_removed(self) -> None:
        repo, c0 = self._base_repo()
        self._git(repo, "rm", "-q", "agent-kit.conf")
        (repo / "AGENTS.md").write_text("# changed\n", encoding="utf-8")
        self._git(repo, "add", "AGENTS.md")
        self._git(repo, "commit", "-q", "-m", "remove conf")
        c1 = self._git(repo, "rev-parse", "HEAD")

        rc1, out1, _ = self._run_with_tty(
            repo, c1, b"y\n", c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(rc1, 0)
        self.assertIn("agent-kit.conf", out1)
        self.assertIn("AGENTS.md", out1)
        self.assertIn("was removed", out1)

        rc2, out2, _ = self._run_with_tty(
            repo,
            c1,
            b"y\n",
            c0,
            extra_env={"AGENT_PUSH_CHECK_PLAN": "1", "AGENT_PUSH_CHECK_ALLOW_REMOVED": "1"},
        )
        self.assertEqual(rc2, 0, msg=out2)
        self.assertIn("push check plan", out2)

    # --- C7: Safety limits / never executes agent-kit.conf ---

    def test_c7_command_substitutions_never_execute(self) -> None:
        for var in ("PROTECTED", "FORBIDDEN", "ALLOWED"):
            for style, expr_tpl in (
                ("unquoted", "$(touch {m})"),
                ("double", '"$(touch {m})"'),
                ("backtick", "`touch {m}`"),
            ):
                with self.subTest(var=var, style=style):
                    marker = self.tmpdir / f"m-{var}-{style}"
                    if marker.exists():
                        marker.unlink()
                    expr = expr_tpl.format(m=marker)
                    base = {
                        "PROTECTED": "'a'",
                        "FORBIDDEN": "'.env'",
                        "ALLOWED": "'.env.example'",
                    }
                    base[var] = expr
                    conf = (
                        f"PROTECTED=( {base['PROTECTED']} )\n"
                        f"FORBIDDEN=( {base['FORBIDDEN']} )\n"
                        f"ALLOWED=( {base['ALLOWED']} )\n"
                    )
                    repo = self._new_repo()
                    c0 = self._write_and_commit(
                        repo,
                        {"agent-kit.conf": conf, "Makefile": "verify:\n\t@true\n", "app.py": "1\n"},
                        "init",
                    )
                    self._set_origin_main(repo, c0)
                    c1 = self._write_and_commit(repo, {"app.py": "2\n"}, "touch")
                    res = self._run_no_tty_devnull_with_ref_check(
                        repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
                    )
                    self.assertFalse(marker.exists(), "conf command executed!")
                    self.assertNotEqual(res.returncode, 0)
                    self.assertIn("app.py", res.stdout)
                    self.assertIn("isn't in the plain", res.stdout)

    def test_c7_single_quoted_subst_never_executes_but_is_readable(self) -> None:
        marker = self.tmpdir / "m-single-quoted"
        if marker.exists():
            marker.unlink()
        conf = f"PROTECTED=( '$(touch {marker})' )\n"
        repo = self._new_repo()
        c0 = self._write_and_commit(
            repo,
            {"agent-kit.conf": conf, "Makefile": "verify:\n\t@true\n", "app.py": "1\n"},
            "init",
        )
        self._set_origin_main(repo, c0)
        c1 = self._write_and_commit(repo, {"app.py": "2\n"}, "touch")
        res = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertFalse(marker.exists())
        self.assertEqual(res.returncode, 0, msg=res.stdout)
        self.assertIn("no protected files changed", res.stdout)

    def test_c7_other_setting_side_effect_never_executes(self) -> None:
        marker = self.tmpdir / "m-other-setting"
        if marker.exists():
            marker.unlink()
        conf = (
            f'TEST_CMD="$(touch {marker})"\n'
            f"OTHER=$(touch {marker})\n"
            "PROTECTED=( 'AGENTS.md' )\n"
        )
        repo = self._new_repo()
        c0 = self._write_and_commit(
            repo,
            {"agent-kit.conf": conf, "Makefile": "verify:\n\t@true\n", "app.py": "1\n"},
            "init",
        )
        self._set_origin_main(repo, c0)
        c1 = self._write_and_commit(repo, {"app.py": "2\n"}, "touch")
        res = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertFalse(marker.exists())
        self.assertEqual(res.returncode, 0, msg=res.stdout)

    # --- C8: Header, marker, env vars, plan mode ---

    def test_c8_header_marker_and_undocumented_env_var(self) -> None:
        text = PROPOSAL_SRC.read_text(encoding="utf-8")
        lines = text.splitlines()
        self.assertRegex(lines[1], r"^# agent-kit-push-check v\d+$")
        header = "\n".join(lines[:33])
        self.assertIn("AGENT_PUSH_CHECK_IMAGE", header)
        self.assertIn("AGENT_PUSH_CHECK_NETWORK", header)
        self.assertIn("AGENT_PUSH_CHECK_PLAN", header)
        self.assertIn("AGENT_PUSH_CHECK_ALLOW_REMOVED", text)
        self.assertNotIn("AGENT_PUSH_CHECK_ALLOW_REMOVED", header)

    def test_c8_plan_mode_ordering_relative_to_guards(self) -> None:
        repo, c0 = self._base_repo()
        c1 = self._write_and_commit(repo, {"AGENTS.md": "# v1\n"}, "prot")
        res = self._run_no_tty_devnull_with_ref_check(
            repo, c1, c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("no terminal", res.stdout)
        self.assertNotIn("push check plan", res.stdout)
        self.assertFalse(self.docker_marker.exists())

        repo2, c0_2 = self._base_repo()
        c1_2 = self._write_and_commit(repo2, {".env": "A=1\n"}, "forb")
        rc, out, err = self._run_with_tty(
            repo2, c1_2, b"y\n", c0_2, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(rc, 0)
        self.assertIn("FORBIDDEN", out)
        self.assertNotIn("push check plan", out)
        self.assertNotIn("[y/N]", err)
        self.assertFalse(self.docker_marker.exists())

        rc_n, out_n, _ = self._run_with_tty(
            repo, c1, b"n\n", c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertNotEqual(rc_n, 0)
        self.assertNotIn("push check plan", out_n)
        self.assertFalse(self.docker_marker.exists())

        rc_y, out_y, _ = self._run_with_tty(
            repo, c1, b"y\n", c0, extra_env={"AGENT_PUSH_CHECK_PLAN": "1"}
        )
        self.assertEqual(rc_y, 0)
        self.assertIn("push check plan", out_y)
        self.assertFalse(self.docker_marker.exists())


if __name__ == "__main__":
    unittest.main()
