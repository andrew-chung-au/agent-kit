"""Sandboxed tests for the proposed host helpers (issue #6).

The helper source is embedded as a test fixture below and written into a
throwaway folder under .scratch/; the tests source only that copy, never a
proposal file. Each test has its own HOME, git config files, TMPDIR, throwaway
repos and fake ~/.agent-hooks. Stub `docker` and `make` fail and record a marker
if called, so no test reaches Docker, make, the network, the real HOME, real
~/projects or real ~/.agent-hooks.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import unittest
from pathlib import Path

from kit_repo import build_env, new_workdir

HELPERS_SOURCE = r'''# --- Agent sandbox host helpers (local sandbox profile) ---
# Source this file from your shell only after copying it from a clean clone's
# kit to ~/.agent-hooks/helpers.sh (never from a sandbox). It runs on your host
# with your login, uses only bash, git, docker and coreutils, and never runs
# make or sources/executes repo content.
#
#   clean-hook <clean-clone>
#       update a clean clone's .git/hooks/pre-push from ~/.agent-hooks/pre-push
#   sandbox-check <clean-clone> <sandbox-clone>
#       compare .devcontainer/ safely before opening the sandbox
#   agent-review <branch>
#       fetch sandbox and review origin/main..sandbox/<branch>; never main
#   clean-status <clean-clone>...
#       read-only check of core.hooksPath and the push-check version per clone
#       (missing, older, same, newer; symlink, not-regular, missing-header and
#       unparseable reported explicitly; exits non-zero on any failure or bad
#       input)
#
# Clone setup is agent-kit/scripts/bootstrap-project.sh (#150); dc-init is
# retired and agent-clone is dropped.

# _helpers_prepush_info PATH
# Sets _H_INFO_STATE to ok, missing, symlink, not-regular, missing-header or
# unparseable, and _H_INFO_VERSION to the number from the header
# "# agent-kit-push-check v<n>" when ok. The number must be 1 to 18 digits
# (a 64-bit integer); longer digit strings are unparseable. Never follows
# symlinks; reads the regular file as data only.
_helpers_prepush_info() {
  local p="$1" line first=1 rest saw=0
  _H_INFO_STATE="missing-header"
  _H_INFO_VERSION=""
  if [ -h "$p" ]; then _H_INFO_STATE="symlink"; return 1; fi
  if [ ! -e "$p" ]; then _H_INFO_STATE="missing"; return 1; fi
  if [ ! -f "$p" ]; then _H_INFO_STATE="not-regular"; return 1; fi
  while IFS= read -r line || [ -n "$line" ]; do
    if [ "$first" -eq 1 ]; then
      first=0
      case "$line" in '#!'*) continue ;; esac
    fi
    case "$line" in
      '#'*)
        case "$line" in
          "# agent-kit-push-check v"*)
            saw=1
            rest="${line#"# agent-kit-push-check v"}"
            rest="${rest%$'\r'}"
            case "$rest" in
              ''|*[!0-9]*) ;;
              *)
                if [ "${#rest}" -le 18 ]; then
                  _H_INFO_STATE="ok"; _H_INFO_VERSION="$rest"; return 0
                fi
                ;;
            esac
            ;;
        esac
        ;;
      ''|[[:space:]]*) ;;
      *) break ;;
    esac
  done < "$p"
  if [ "$saw" -eq 1 ]; then
    _H_INFO_STATE="unparseable"
  else
    _H_INFO_STATE="missing-header"
  fi
  return 1
}

# Install the push check in a clean clone. Refuses symlink hook paths and a
# core.hooksPath set outside the clone, which would disable the push check.
clean-hook() {
  local clean="${1:-}" src hooks_dir dst
  if [ "$#" -ne 1 ] || [ -z "$clean" ]; then
    echo "usage: clean-hook <clean-clone>" >&2
    return 2
  fi
  if [ -z "${HOME:-}" ]; then
    echo "clean-hook: HOME is not set" >&2
    return 1
  fi
  if [ -h "$clean/.git" ]; then
    echo "clean-hook: refusing symlink $clean/.git" >&2
    return 1
  fi
  if [ ! -d "$clean/.git" ] || ! git -C "$clean" rev-parse --git-dir >/dev/null 2>&1; then
    echo "clean-hook: not a git clone: $clean" >&2
    return 1
  fi
  src="$HOME/.agent-hooks/pre-push"
  if [ -h "$src" ]; then
    echo "clean-hook: refusing symlink $src" >&2
    return 1
  fi
  if [ ! -e "$src" ]; then
    echo "clean-hook: missing $src" >&2
    return 1
  fi
  if [ ! -f "$src" ]; then
    echo "clean-hook: not a regular file: $src" >&2
    return 1
  fi
  if [ -h "$clean/.git/hooks" ]; then
    echo "clean-hook: refusing symlink $clean/.git/hooks" >&2
    return 1
  fi
  hooks_dir="$clean/.git/hooks"
  if [ ! -d "$hooks_dir" ]; then
    echo "clean-hook: missing hooks folder $hooks_dir" >&2
    return 1
  fi
  dst="$hooks_dir/pre-push"
  if [ -h "$dst" ]; then
    echo "clean-hook: refusing symlink $dst" >&2
    return 1
  fi
  if [ -e "$dst" ] && [ ! -f "$dst" ]; then
    echo "clean-hook: not a regular file: $dst" >&2
    return 1
  fi
  # Unset only the clone's local setting; a global or system core.hooksPath
  # would still disable .git/hooks/pre-push and is the human's to change.
  if git -C "$clean" config --local --get core.hooksPath >/dev/null 2>&1; then
    echo "WARNING: core.hooksPath was set in $clean; unsetting it so the push check runs"
    git -C "$clean" config --local --unset core.hooksPath || return 1
  fi
  if git -C "$clean" config --get core.hooksPath >/dev/null 2>&1; then
    echo "WARNING: core.hooksPath is set outside $clean (global or system), so .git/hooks/pre-push would not run; unset it yourself. Not installing." >&2
    return 1
  fi
  cp "$src" "$dst" || return 1
  chmod +x "$dst" || return 1
  echo "Push check installed in $clean"
}

# Safe recursive compare of two directories. Uses bash and cmp only; refuses
# symlinks and non-regular files before reading them.
_helpers_compare_tree() {
  local a="$1" b="$2" rel="$3" pa pb name relname fail=0
  local old_nullglob old_dotglob
  old_nullglob="$(shopt -p nullglob)"
  old_dotglob="$(shopt -p dotglob)"
  shopt -s nullglob dotglob
  for pa in "$a"/*; do
    name="${pa##*/}"
    pb="$b/$name"
    relname="${rel:+$rel/}$name"
    if [ ! -e "$pb" ] && [ ! -L "$pb" ]; then
      echo "missing in sandbox: $relname"
      fail=1
      continue
    fi
    if [ -L "$pa" ]; then
      echo "symlink in clean clone (refusing): $relname"
      fail=1
      continue
    fi
    if [ -L "$pb" ]; then
      echo "symlink in sandbox (refusing): $relname"
      fail=1
      continue
    fi
    if [ -d "$pa" ]; then
      if [ ! -d "$pb" ]; then
        echo "not a folder in sandbox: $relname"
        fail=1
        continue
      fi
      _helpers_compare_tree "$pa" "$pb" "$relname" || fail=1
    elif [ -f "$pa" ]; then
      if [ ! -f "$pb" ]; then
        echo "not a regular file in sandbox: $relname"
        fail=1
        continue
      fi
      if ! cmp -s -- "$pa" "$pb"; then
        echo "differs: $relname"
        fail=1
      fi
    else
      echo "not a regular file or folder in clean clone (refusing): $relname"
      fail=1
    fi
  done
  for pb in "$b"/*; do
    name="${pb##*/}"
    pa="$a/$name"
    if [ ! -e "$pa" ] && [ ! -L "$pa" ]; then
      relname="${rel:+$rel/}$name"
      if [ -L "$pb" ]; then
        echo "symlink in sandbox (refusing): $relname"
      else
        echo "unexpected in sandbox: $relname"
      fi
      fail=1
    fi
  done
  eval "$old_nullglob"
  eval "$old_dotglob"
  return "$fail"
}

# Before opening a sandbox: compare its recipe with the clean clone's. The
# sandbox may hold uncommitted edits to .devcontainer/, which git fetch cannot
# see, so this reads only regular files in both folders, never follows
# symlinks, and never runs git in the sandbox folder.
sandbox-check() {
  local clean="${1:-}" sb="${2:-}" fail=0
  if [ "$#" -ne 2 ] || [ -z "$clean" ] || [ -z "$sb" ]; then
    echo "usage: sandbox-check <clean-clone> <sandbox-clone>" >&2
    return 2
  fi
  if [ ! -d "$clean" ] || [ ! -d "$sb" ]; then
    echo "sandbox-check: clone folder missing" >&2
    return 1
  fi
  if [ -h "$sb/.devcontainer.json" ] || [ -e "$sb/.devcontainer.json" ]; then
    echo "WARNING: unexpected $sb/.devcontainer.json"
    fail=1
  fi
  if [ -h "$clean/.devcontainer" ]; then
    echo "STOP: symlink $clean/.devcontainer"
    return 1
  fi
  if [ -h "$sb/.devcontainer" ]; then
    echo "STOP: symlink $sb/.devcontainer"
    return 1
  fi
  if [ ! -d "$clean/.devcontainer" ]; then
    echo "STOP: missing $clean/.devcontainer"
    return 1
  fi
  if [ ! -d "$sb/.devcontainer" ]; then
    echo "STOP: missing $sb/.devcontainer"
    return 1
  fi
  _helpers_compare_tree "$clean/.devcontainer" "$sb/.devcontainer" ".devcontainer" || fail=1
  if [ "$fail" -ne 0 ]; then
    echo "STOP: the sandbox recipe differs (see above). Don't open it yet."
    return 1
  fi
  echo "Recipe matches the clean clone: OK to open"
}

# Inside the clean clone: fetch the agent's work on <branch> and show what
# changed. <branch> is required and never main or the default branch.
agent-review() {
  local b="${1:-}" default_branch
  if [ "$#" -ne 1 ] || [ -z "$b" ]; then
    echo "usage: agent-review <branch> (never main or the default branch)" >&2
    return 2
  fi
  case "$b" in
    -*)
      echo "agent-review: invalid branch: $b" >&2
      return 2
      ;;
  esac
  default_branch="$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || true)"
  default_branch="${default_branch#origin/}"
  [ -n "$default_branch" ] || default_branch="main"
  case "$b" in
    main|master|"$default_branch")
      echo "agent-review: refusing '$b': review an issue branch, never main or the default branch" >&2
      return 1
      ;;
  esac
  git fetch origin && git fetch sandbox || return
  echo "== Commits =="
  git --no-pager log --oneline "origin/main..sandbox/$b"
  echo "== Sensitive files touched (check these closely) =="
  git --no-pager diff --stat "origin/main...sandbox/$b" -- \
    .github .devcontainer .devcontainer.json .vscode .claude .opencode opencode.json \
    .kiro .githooks .envrc .gitmodules Makefile AGENTS.md CLAUDE.md agent-kit.conf \
    _docs/agent-kit agent-kit
  echo "== Full diff (q to quit) =="
  git diff "origin/main...sandbox/$b"
}

# Read-only status for the named clean clones: core.hooksPath unset, and the
# push-check header version compared with ~/.agent-hooks/pre-push. One line per
# clone and check; exits non-zero on any failure or invalid input. Never scans
# folders, never sources or executes repo content, never runs make.
clean-status() {
  local dir ref_hook clone_hook fail=0 rc source
  local clone_state ref_state clone_ver ref_ver value
  if [ "$#" -lt 1 ]; then
    echo "usage: clean-status <clean-clone> [<clean-clone>...]" >&2
    return 2
  fi
  if [ -z "${HOME:-}" ]; then
    echo "clean-status: HOME is not set" >&2
    return 1
  fi
  ref_hook="$HOME/.agent-hooks/pre-push"
  _helpers_prepush_info "$ref_hook" || true
  ref_state="$_H_INFO_STATE"
  ref_ver="$_H_INFO_VERSION"
  for dir in "$@"; do
    if [ ! -e "$dir" ] || [ ! -d "$dir" ]; then
      echo "$dir: error: nonexistent path" >&2
      fail=1
      continue
    fi
    if [ -h "$dir/.git" ]; then
      : # reported as a symlink on the pre-push line below
    elif [ ! -d "$dir/.git" ]; then
      echo "$dir: error: not a git folder" >&2
      fail=1
      continue
    fi
    if ! git -C "$dir" rev-parse --git-dir >/dev/null 2>&1; then
      echo "$dir: error: not a git folder" >&2
      fail=1
      continue
    fi
    rc=0
    value="$(git -C "$dir" config --get core.hooksPath 2>/dev/null)" || rc=$?
    if [ "$rc" -eq 0 ]; then
      if git -C "$dir" config --local --get core.hooksPath >/dev/null 2>&1; then
        source="local"
      elif git -C "$dir" config --global --get core.hooksPath >/dev/null 2>&1; then
        source="global"
      else
        source="other"
      fi
      echo "$dir: core.hooksPath: set to '$value' ($source)"
      fail=1
    elif [ "$rc" -eq 1 ]; then
      echo "$dir: core.hooksPath: unset"
    else
      echo "$dir: core.hooksPath: error: unreadable"
      fail=1
    fi
    clone_hook="$dir/.git/hooks/pre-push"
    if [ -h "$dir/.git" ] || [ -h "$dir/.git/hooks" ]; then
      clone_state="symlink"
      clone_ver=""
    else
      _helpers_prepush_info "$clone_hook" || true
      clone_state="$_H_INFO_STATE"
      clone_ver="$_H_INFO_VERSION"
    fi
    if [ "$clone_state" != "ok" ] && [ "$ref_state" != "ok" ]; then
      echo "$dir: pre-push: clone $clone_state ($clone_hook); reference $ref_state ($ref_hook)"
      fail=1
    elif [ "$clone_state" != "ok" ]; then
      echo "$dir: pre-push: $clone_state ($clone_hook)"
      fail=1
    elif [ "$ref_state" != "ok" ]; then
      echo "$dir: pre-push: reference $ref_state ($ref_hook) (clone v$clone_ver)"
      fail=1
    elif [ "$clone_ver" -lt "$ref_ver" ]; then
      echo "$dir: pre-push: older (clone v$clone_ver < reference v$ref_ver)"
      fail=1
    elif [ "$clone_ver" -gt "$ref_ver" ]; then
      echo "$dir: pre-push: newer (clone v$clone_ver > reference v$ref_ver)"
    else
      echo "$dir: pre-push: same (v$clone_ver)"
    fi
  done
  return "$fail"
}
'''

V2_HOOK = "#!/usr/bin/env bash\n# agent-kit-push-check v2\nexit 0\n"
V3_HOOK = "#!/usr/bin/env bash\n# agent-kit-push-check v3\nexit 0\n"
NO_HEADER_HOOK = "#!/usr/bin/env bash\necho hello\n"
BAD_HEADER_HOOK = "#!/usr/bin/env bash\n# agent-kit-push-check vx\necho hello\n"


class HostHelpersTestCase(unittest.TestCase):
    """Throwaway fixtures under .scratch/ with isolated HOME and git config."""

    CMD_TIMEOUT = 60

    def setUp(self):
        self.work = new_workdir(prefix="host-helpers-")
        self.addCleanup(shutil.rmtree, self.work, ignore_errors=True)
        self.env = build_env(self.work)
        for name in ("BASH_ENV", "ENV", "SHELLOPTS", "BASHOPTS", "CDPATH", "POSIXLY_CORRECT"):
            self.env.pop(name, None)
        self.env["GIT_CEILING_DIRECTORIES"] = str(self.work)
        self.home = self.work / "home"
        self.agent_hooks = self.home / ".agent-hooks"
        self.agent_hooks.mkdir(parents=True)
        self.stubs = self.work / "stubs"
        make_stub = self.stubs / "make"
        if not make_stub.exists():
            make_stub.write_text(
                '#!/bin/sh\necho "make stub called" >> "%s"\n'
                'echo MAKE-STUB-CALLED >&2\nexit 99\n' % (self.work / "make-called"),
                encoding="utf-8",
            )
            make_stub.chmod(0o755)
        self.helpers = self.work / "host-helpers-fixture.sh"
        self.helpers.write_text(HELPERS_SOURCE, encoding="utf-8")
        self.helpers.chmod(0o644)

    def tearDown(self):
        self.assertFalse((self.work / "docker-called").exists(), "a helper called docker")
        self.assertFalse((self.work / "make-called").exists(), "a helper called make")

    # Running things

    def run_cmd(self, argv, cwd=None, env=None):
        e = dict(self.env)
        e.update(env or {})
        try:
            return subprocess.run(
                [str(a) for a in argv],
                cwd=str(cwd or self.work),
                env=e,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.CMD_TIMEOUT,
            )
        except subprocess.TimeoutExpired as expired:
            self.fail("command timed out after %s s: %s" % (expired.timeout, " ".join(argv)))

    def run_helpers(self, *args, cwd=None):
        return self.run_cmd(
            ["bash", "-c", '. "$1" || exit $?; shift; "$@"', "bash",
             str(self.helpers), *[str(a) for a in args]],
            cwd=cwd,
        )

    def git(self, *args, cwd, check=True):
        r = self.run_cmd(["git", *args], cwd=cwd)
        if check and r.returncode != 0:
            self.fail("git %s failed (%d): %s" % (" ".join(map(str, args)), r.returncode, r.stderr))
        return r

    # Fixtures

    def init_repo(self, path, branch="main"):
        path.mkdir(parents=True, exist_ok=True)
        self.git("init", "-q", "-b", branch, cwd=path)
        self.git("config", "user.name", "Helpers Test", cwd=path)
        self.git("config", "user.email", "helpers@example.invalid", cwd=path)
        self.git("config", "commit.gpgsign", "false", cwd=path)

    def write_file(self, base, rel, content, mode=None):
        p = Path(base, rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        if mode is not None:
            p.chmod(mode)
        return p

    def commit_all(self, repo, message="setup"):
        self.git("add", "--all", cwd=repo)
        self.git("commit", "-q", "-m", message, cwd=repo)

    def make_repo(self, name="repo", rel="README.md", content="base\n"):
        repo = self.work / name
        self.init_repo(repo)
        self.write_file(repo, rel, content)
        self.commit_all(repo)
        return repo

    def write_ref_hook(self, content=None, symlink=None):
        ref = self.agent_hooks / "pre-push"
        if ref.is_symlink() or ref.exists():
            if ref.is_dir() and not ref.is_symlink():
                shutil.rmtree(ref)
            else:
                ref.unlink()
        if symlink is not None:
            os.symlink(symlink, ref)
        elif content is not None:
            ref.write_text(content, encoding="utf-8")
            ref.chmod(0o755)
        return ref

    def make_status_clone(self, name, hook=None, symlink=None, hook_dir=False):
        clone = self.make_repo(name)
        hooks = clone / ".git" / "hooks"
        hooks.mkdir(parents=True, exist_ok=True)
        dst = hooks / "pre-push"
        if hook_dir:
            dst.mkdir()
        elif symlink is not None:
            os.symlink(symlink, dst)
        elif hook is not None:
            dst.write_text(hook, encoding="utf-8")
            dst.chmod(0o755)
        return clone

    def make_devcontainer_pair(self, name):
        base = self.work / name
        clean, sb = base / "clean", base / "sandbox"
        files = {
            "devcontainer.json": '{"name": "test"}\n',
            "setup.sh": "#!/bin/sh\necho setup\n",
            "sub/settings.json": "{}\n",
        }
        for folder in (clean, sb):
            for rel, content in files.items():
                self.write_file(folder, ".devcontainer/" + rel, content, mode=0o644)
        return clean, sb

    def make_review_clones(self):
        seed = self.make_repo("seed-review")
        origin = self.work / "origin-review.git"
        r = self.run_cmd(["git", "clone", "-q", "--bare", seed, origin], cwd=self.work)
        self.assertEqual(r.returncode, 0, r.stderr)
        clean = self.work / "clean-review"
        sandbox = self.work / "sandbox-review"
        for dest in (clean, sandbox):
            r = self.run_cmd(["git", "clone", "-q", origin, dest], cwd=self.work)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.git("config", "user.name", "Helpers Test", cwd=dest)
            self.git("config", "user.email", "helpers@example.invalid", cwd=dest)
            self.git("config", "commit.gpgsign", "false", cwd=dest)
        self.git("remote", "add", "sandbox", "file://" + str(sandbox), cwd=clean)
        return clean, sandbox

    # Helpers themselves

    def test_fixture_script_has_valid_bash_syntax(self):
        r = self.run_cmd(["bash", "-n", self.helpers])
        self.assertEqual(r.returncode, 0, r.stderr)

    # clean-hook

    def test_clean_hook_installs_and_unsets_local_hookspath(self):
        self.write_ref_hook(V2_HOOK)
        clean = self.make_repo("clean-hook")
        (clean / ".git" / "hooks").mkdir(parents=True, exist_ok=True)
        self.git("config", "--local", "core.hooksPath", ".githooks", cwd=clean)

        r = self.run_helpers("clean-hook", clean)

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("WARNING: core.hooksPath was set", r.stdout)
        dst = clean / ".git" / "hooks" / "pre-push"
        self.assertTrue(dst.is_file())
        self.assertFalse(dst.is_symlink())
        self.assertEqual(dst.read_text(encoding="utf-8"), V2_HOOK)
        self.assertTrue(os.access(dst, os.X_OK))
        get = self.git("config", "--local", "--get", "core.hooksPath", cwd=clean, check=False)
        self.assertNotEqual(get.returncode, 0)

    def test_clean_hook_refuses_global_hookspath(self):
        self.write_ref_hook(V2_HOOK)
        clean = self.make_repo("clean-global")
        (clean / ".git" / "hooks").mkdir(parents=True, exist_ok=True)
        self.git("config", "--global", "core.hooksPath", ".githooks", cwd=self.work)

        r = self.run_helpers("clean-hook", clean)

        self.assertNotEqual(r.returncode, 0)
        self.assertIn("global or system", r.stderr)
        self.assertIn("Not installing", r.stderr)
        self.assertFalse((clean / ".git" / "hooks" / "pre-push").exists())

    def test_clean_hook_refuses_symlinks(self):
        with self.subTest(case="reference symlink"):
            target = self.write_file(self.work, "ref-target", V2_HOOK)
            self.write_ref_hook(symlink=target)
            clean = self.make_repo("clean-ref-symlink")
            r = self.run_helpers("clean-hook", clean)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("refusing symlink", r.stderr)
            self.assertFalse((clean / ".git" / "hooks" / "pre-push").exists())

        with self.subTest(case="destination symlink"):
            self.write_ref_hook(V2_HOOK)
            clean = self.make_repo("clean-dst-symlink")
            hooks = clean / ".git" / "hooks"
            hooks.mkdir(parents=True, exist_ok=True)
            target = self.write_file(self.work, "dst-target", "untouched\n")
            os.symlink(target, hooks / "pre-push")
            r = self.run_helpers("clean-hook", clean)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("refusing symlink", r.stderr)
            self.assertEqual(target.read_text(encoding="utf-8"), "untouched\n")

        with self.subTest(case="hooks folder symlink"):
            self.write_ref_hook(V2_HOOK)
            clean = self.make_repo("clean-hooks-symlink")
            hooks = clean / ".git" / "hooks"
            if hooks.exists():
                shutil.rmtree(hooks)
            external = self.work / "external-hooks"
            external.mkdir()
            os.symlink(external, hooks)
            r = self.run_helpers("clean-hook", clean)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("refusing symlink", r.stderr)
            self.assertFalse((external / "pre-push").exists())

    # sandbox-check

    def test_sandbox_check_matches(self):
        clean, sb = self.make_devcontainer_pair("match")
        r = self.run_helpers("sandbox-check", clean, sb)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Recipe matches the clean clone: OK to open", r.stdout)
        self.assertNotIn("STOP", r.stdout)

    def test_sandbox_check_reports_drift_and_extra_file(self):
        clean, sb = self.make_devcontainer_pair("drift")
        self.write_file(sb, ".devcontainer/setup.sh", "#!/bin/sh\necho changed\n")
        r = self.run_helpers("sandbox-check", clean, sb)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("differs: .devcontainer/setup.sh", r.stdout)
        self.assertIn("STOP: the sandbox recipe differs", r.stdout)
        self.assertNotIn("OK to open", r.stdout)

        clean, sb = self.make_devcontainer_pair("unexpected")
        self.write_file(sb, ".devcontainer/extra.sh", "echo extra\n")
        r = self.run_helpers("sandbox-check", clean, sb)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("unexpected in sandbox: .devcontainer/extra.sh", r.stdout)

        clean, sb = self.make_devcontainer_pair("missing")
        (sb / ".devcontainer" / "setup.sh").unlink()
        r = self.run_helpers("sandbox-check", clean, sb)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("missing in sandbox: .devcontainer/setup.sh", r.stdout)

    def test_sandbox_check_flags_unexpected_devcontainer_json(self):
        clean, sb = self.make_devcontainer_pair("extra-json")
        self.write_file(sb, ".devcontainer.json", "{}\n")
        r = self.run_helpers("sandbox-check", clean, sb)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("WARNING: unexpected", r.stdout)
        self.assertIn(".devcontainer.json", r.stdout)
        self.assertIn("STOP", r.stdout)
        self.assertNotIn("OK to open", r.stdout)

    def test_sandbox_check_refuses_symlinks(self):
        with self.subTest(case="inside folder"):
            clean, sb = self.make_devcontainer_pair("symlink-file")
            target = self.write_file(self.work, "outside-target", "#!/bin/sh\necho setup\n")
            (sb / ".devcontainer" / "setup.sh").unlink()
            os.symlink(target, sb / ".devcontainer" / "setup.sh")
            r = self.run_helpers("sandbox-check", clean, sb)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("symlink in sandbox (refusing): .devcontainer/setup.sh", r.stdout)
            self.assertIn("STOP", r.stdout)

        with self.subTest(case="recipe folder symlink"):
            clean, sb = self.make_devcontainer_pair("symlink-folder")
            other = self.work / "other-recipe"
            shutil.move(str(sb / ".devcontainer"), str(other))
            os.symlink(other, sb / ".devcontainer")
            r = self.run_helpers("sandbox-check", clean, sb)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("STOP: symlink", r.stdout)

    # agent-review

    def test_agent_review_requires_branch_and_refuses_main_and_default(self):
        clean, sandbox = self.make_review_clones()
        r = self.run_helpers("agent-review", cwd=clean)
        self.assertEqual(r.returncode, 2)
        self.assertIn("usage: agent-review <branch>", r.stderr)

        r = self.run_helpers("agent-review", "main", cwd=clean)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("refusing 'main'", r.stderr)

        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk", cwd=clean)
        r = self.run_helpers("agent-review", "trunk", cwd=clean)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("refusing 'trunk'", r.stderr)
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main", cwd=clean)

    def test_agent_review_issue_branch_and_sensitive_paths(self):
        clean, sandbox = self.make_review_clones()
        self.git("checkout", "-q", "-b", "issue-77", cwd=sandbox)
        touched = {
            ".envrc": "export X=1\n",
            ".gitmodules": '[submodule "x"]\n\tpath = x\n',
            ".devcontainer.json": "{}\n",
            ".opencode/note": "note\n",
            "opencode.json": "{}\n",
            ".kiro/note": "note\n",
            "agent-kit.conf": 'KIT_DIR="agent-kit"\n',
            "agent-kit/note": "note\n",
        }
        for rel, content in touched.items():
            self.write_file(sandbox, rel, content)
        self.commit_all(sandbox, "issue branch work")

        r = self.run_helpers("agent-review", "issue-77", cwd=clean)

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("== Commits ==", r.stdout)
        self.assertIn("issue branch work", r.stdout)
        self.assertIn("== Sensitive files touched (check these closely) ==", r.stdout)
        self.assertIn("== Full diff (q to quit) ==", r.stdout)
        sensitive = r.stdout.split(
            "== Sensitive files touched (check these closely) ==", 1
        )[1].split("== Full diff (q to quit) ==", 1)[0]
        for path in touched:
            self.assertIn(path, sensitive)

    # clean-status

    def test_clean_status_unset_and_same_one_line_per_check(self):
        self.write_ref_hook(V2_HOOK)
        first = self.make_status_clone("status-one", hook=V2_HOOK)
        second = self.make_status_clone("status-two", hook=V2_HOOK)

        r = self.run_helpers("clean-status", first, second)

        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        lines = r.stdout.splitlines()
        self.assertEqual(lines, [
            "%s: core.hooksPath: unset" % first,
            "%s: pre-push: same (v2)" % first,
            "%s: core.hooksPath: unset" % second,
            "%s: pre-push: same (v2)" % second,
        ])

    def test_clean_status_local_hookspath_fails(self):
        self.write_ref_hook(V2_HOOK)
        clone = self.make_status_clone("status-local", hook=V2_HOOK)
        self.git("config", "--local", "core.hooksPath", ".githooks", cwd=clone)

        r = self.run_helpers("clean-status", clone)

        self.assertNotEqual(r.returncode, 0)
        lines = r.stdout.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], "%s: core.hooksPath: set to '.githooks' (local)" % clone)
        self.assertEqual(lines[1], "%s: pre-push: same (v2)" % clone)

    def test_clean_status_global_hookspath_fails(self):
        self.write_ref_hook(V2_HOOK)
        clone = self.make_status_clone("status-global", hook=V2_HOOK)
        self.git("config", "--global", "core.hooksPath", ".githooks", cwd=self.work)

        r = self.run_helpers("clean-status", clone)

        self.assertNotEqual(r.returncode, 0)
        lines = r.stdout.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], "%s: core.hooksPath: set to '.githooks' (global)" % clone)

    def test_clean_status_versions_across_v2_and_v3(self):
        cases = [
            ("older-v2-v3", V3_HOOK, V2_HOOK, 1, "older (clone v2 < reference v3)"),
            ("same-v2", V2_HOOK, V2_HOOK, 0, "same (v2)"),
            ("same-v3", V3_HOOK, V3_HOOK, 0, "same (v3)"),
            # A newer clone hook reports but passes: the failure cases name
            # missing/older/symlink/unparseable and core.hooksPath set.
            ("newer-v3-v2", V2_HOOK, V3_HOOK, 0, "newer (clone v3 > reference v2)"),
        ]
        for name, ref_hook, clone_hook, expected_rc, expected_text in cases:
            with self.subTest(case=name):
                self.write_ref_hook(ref_hook)
                clone = self.make_status_clone("status-" + name, hook=clone_hook)
                r = self.run_helpers("clean-status", clone)
                self.assertEqual(r.returncode, expected_rc, r.stdout + r.stderr)
                lines = r.stdout.splitlines()
                self.assertEqual(len(lines), 2)
                self.assertEqual(lines[0], "%s: core.hooksPath: unset" % clone)
                self.assertEqual(lines[1], "%s: pre-push: %s" % (clone, expected_text))

    def test_clean_status_hook_error_states(self):
        with self.subTest(case="clone hook missing"):
            self.write_ref_hook(V2_HOOK)
            clone = self.make_status_clone("status-missing")
            r = self.run_helpers("clean-status", clone)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(": pre-push: missing (", r.stdout)

        with self.subTest(case="clone hook symlink"):
            self.write_ref_hook(V2_HOOK)
            clone = self.make_status_clone("status-symlink")
            target = self.write_file(self.work, "hook-symlink-target", V2_HOOK)
            os.symlink(target, clone / ".git" / "hooks" / "pre-push")
            r = self.run_helpers("clean-status", clone)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(": pre-push: symlink (", r.stdout)

        with self.subTest(case="clone hook not regular"):
            self.write_ref_hook(V2_HOOK)
            clone = self.make_status_clone("status-dir-hook", hook_dir=True)
            r = self.run_helpers("clean-status", clone)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(": pre-push: not-regular (", r.stdout)

        with self.subTest(case="clone hook missing header"):
            self.write_ref_hook(V2_HOOK)
            clone = self.make_status_clone("status-no-header", hook=NO_HEADER_HOOK)
            r = self.run_helpers("clean-status", clone)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(": pre-push: missing-header (", r.stdout)

        with self.subTest(case="clone hook unparseable header"):
            self.write_ref_hook(V2_HOOK)
            clone = self.make_status_clone("status-bad-header", hook=BAD_HEADER_HOOK)
            r = self.run_helpers("clean-status", clone)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(": pre-push: unparseable (", r.stdout)

        with self.subTest(case="reference missing"):
            self.write_ref_hook()
            clone = self.make_status_clone("status-no-ref", hook=V2_HOOK)
            r = self.run_helpers("clean-status", clone)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(": pre-push: reference missing", r.stdout)

        with self.subTest(case="reference symlink"):
            target = self.write_file(self.work, "ref-symlink-target", V2_HOOK)
            self.write_ref_hook(symlink=target)
            clone = self.make_status_clone("status-ref-symlink", hook=V2_HOOK)
            r = self.run_helpers("clean-status", clone)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(": pre-push: reference symlink", r.stdout)

    def test_clean_status_rejects_oversized_version(self):
        oversized = "9" * 40
        oversized_hook = (
            "#!/usr/bin/env bash\n"
            "# agent-kit-push-check v%s\n"
            "exit 0\n" % oversized
        )
        self.write_ref_hook(V2_HOOK)
        clone = self.make_status_clone("status-oversized", hook=oversized_hook)

        r = self.run_helpers("clean-status", clone)

        self.assertNotEqual(r.returncode, 0)
        lines = r.stdout.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], "%s: core.hooksPath: unset" % clone)
        self.assertIn(": pre-push: unparseable (", lines[1])
        self.assertNotIn("same (v", r.stdout)
        self.assertNotIn("integer expression expected", r.stderr)

        # An 18-digit version still fits bash's signed 64-bit integer range.
        boundary = "9" * 18
        boundary_hook = (
            "#!/usr/bin/env bash\n"
            "# agent-kit-push-check v%s\n"
            "exit 0\n" % boundary
        )
        self.write_ref_hook(V2_HOOK)
        clone = self.make_status_clone("status-boundary", hook=boundary_hook)

        r = self.run_helpers("clean-status", clone)

        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(
            "%s: pre-push: newer (clone v%s > reference v2)" % (clone, boundary),
            r.stdout,
        )

    def test_clean_status_refuses_bad_input(self):
        r = self.run_helpers("clean-status")
        self.assertEqual(r.returncode, 2)
        self.assertIn("usage: clean-status", r.stderr)

        r = self.run_helpers("clean-status", self.work / "no-such-clone")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("nonexistent path", r.stderr)

        plain = self.work / "not-a-git-folder"
        plain.mkdir()
        r = self.run_helpers("clean-status", plain)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not a git folder", r.stderr)

    def test_clean_status_never_executes_repo_content(self):
        marker = self.work / "pwned-marker"
        malicious_hook = (
            "#!/usr/bin/env bash\n"
            "# agent-kit-push-check v2\n"
            'touch "%s"\n' % marker
        )
        self.write_ref_hook(malicious_hook)
        clone = self.make_status_clone("status-malicious", hook=malicious_hook)
        self.write_file(
            clone,
            "agent-kit.conf",
            'KIT_DIR="agent-kit"\ntouch "%s"\n$(touch "%s")\n' % (marker, marker),
            mode=0o755,
        )

        r = self.run_helpers("clean-status", clone)

        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("pre-push: same (v2)", r.stdout)
        self.assertFalse(marker.exists(), "status executed hook or agent-kit.conf")


if __name__ == "__main__":
    unittest.main()
