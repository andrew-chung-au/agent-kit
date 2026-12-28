"""Behaviour tests for the protected-commit guard: agent-kit/githooks/commit-msg and
scripts/check-commit-msg.sh, with pre-commit and pre-merge-commit (issue #258).

The hooks are installed with scripts/install-hooks.sh in a throwaway repository and run the way
`git commit` and `git merge` run them. Every refused case checks that no commit was made. Setup
commits skip the hooks (--no-verify), so each case tests only its own commit or merge.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

import git_stub
from kit_repo import KIT, KitTestCase

DOC_PATHS = ("agent-kit/process.md", "agent-kit/team/pm.md", "agent-kit/procedures/formats.md",
             "agent-kit/templates/Makefile.mk")
LIVE_IN_KIT = ("agent-kit/installed-files.txt", "agent-kit/scripts/lib.sh", "agent-kit/githooks/pre-commit",
               "agent-kit/claude-code/START.md", "agent-kit/claude-code/agents/software-engineer.md",
               "agent-kit/kiro/PERMISSIONS.md", "agent-kit/environments/local-sandbox/README.md",
               "agent-kit/newtool/START.md")
LIVE_OUTSIDE = ("agent-kit.conf", "AGENTS.md", "CLAUDE.md", "Makefile", "README.md", ".claude/settings.json",
                "_docs/specs.md", ".github/x")
CONF = """KIT_DIR="agent-kit"
FORBIDDEN=( '*.pem' )
ALLOWED=( )
PROTECTED=( 'AGENTS.md' 'CLAUDE.md' 'agent-kit.conf' '_docs/specs.md' 'agent-kit/*'
            'Makefile' '.claude/*' 'README.md' )
"""
ISSUE = 12
LEDGER = f"_docs/records/decisions/{ISSUE}.jsonl"
TRAILER = "Decision: D-12-1"
LINES = "".join(f"line {n}\n" for n in range(1, 21))
CUT = "# ------------------------ >8 ------------------------"
AT = "2026-12-01T10:00Z"


def opened(k, kind="docs", mode="continue", issue=ISSUE, **extra):
    entry = {"event": "open", "id": f"D-{issue}-{k}", "at": AT, "kind": kind, "mode": mode, "impact": "L",
             "effort": "S", "questions": [{"q": "q1", "text": "Which?", "options": {"A": "a", "B": "b"},
                                           "recommended": "A"}], "dependents": ["agent-kit/process.md"]}
    if mode == "continue":
        entry["rollback"] = "revert the commit"
    return {**entry, **extra}


def answered(k, text="approve"):
    return {"event": "answer", "id": f"D-{ISSUE}-{k}", "at": AT, "answer": text}


def reworked(k):
    return {"event": "reworked", "id": f"D-{ISSUE}-{k}", "at": AT, "commit": "1a2b3c4"}


# 1 open docs, 2 open files, 3 open choice, 4 open body, 5 a stop point, 6 closed, 7 open rework, 8 rework done.
ENTRIES = (opened(1), opened(2, "files"), opened(3, "choice"), opened(4, "body"), opened(5, "scope", "stop"),
           opened(6), answered(6), opened(7), answered(7, "reject"), opened(8), answered(8, "q1=B"), reworked(8))


def ledger_text(*entries):
    return "".join(json.dumps(entry) + "\n" for entry in entries)


class GuardCase(KitTestCase):
    KIT_FOLDER = "agent-kit"
    CONF = CONF

    def setUp(self):
        super().setUp()
        self.add_project(conf=self.CONF)
        for path in (*DOC_PATHS, *LIVE_IN_KIT, *LIVE_OUTSIDE):
            if not (self.repo / path).exists():
                self.write(path, LINES)
        self.write("notes.txt", LINES)
        self.commit_all("setup")
        done = self.run_cmd(["bash", "agent-kit/scripts/install-hooks.sh"])
        self.assertEqual(done.returncode, 0, done.stderr)
        self.commit_all("install the hooks")
        self.git("checkout", "-q", "-b", "issue-12")
        self.write(LEDGER, ledger_text(*ENTRIES))
        self.slate()

    def slate(self, message="setup"):
        """Commit everything as the state each sub-case starts from."""
        self.slate_ref = self.commit_all(message)
        return self.slate_ref

    def sha(self, ref="HEAD"):
        return self.git("rev-parse", ref).stdout.strip()

    def change(self, path, text=None):
        old = (self.repo / path).read_text(encoding="utf-8") if (self.repo / path).is_file() else ""
        self.write(path, old + "# a change\n" if text is None else text)
        self.stage(path)

    def commit(self, message="change", *args, approved=None, **env):
        if approved is not None:
            env["HUMAN_APPROVED"] = approved
        self.before = self.sha()
        return self.git("commit", "-q", "-m", message, *args, env=env, check=False)

    def accepted(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotEqual(self.sha(), self.before, "no commit was made")

    def refused(self, r, *needles):
        self.assertNotEqual(r.returncode, 0, "committed: " + r.stderr)
        self.assertEqual(self.sha(), self.before, "a refused commit moved HEAD")
        self.assertIn("agent-kit", r.stderr)
        for needle in needles:
            self.assertIn(needle, r.stderr)

    def without_pre_commit(self):
        """Switch pre-commit off, so a case shows what commit-msg does on its own."""
        (self.repo / ".githooks" / "pre-commit").chmod(0o644)
        self.git("config", "core.fileMode", "false")


class DocRuleTest(GuardCase):  # C1
    def test_each_doc_path_passes_with_a_trailer(self):
        for path in DOC_PATHS:
            with self.subTest(path=path):
                self.change(path)
                self.accepted(self.commit(f"edit\n\n{TRAILER}"))

    def test_each_live_path_is_refused_with_a_valid_trailer(self):
        for path in (*LIVE_IN_KIT, *LIVE_OUTSIDE):
            with self.subTest(path=path):
                self.change(path)
                self.refused(self.commit(f"edit\n\n{TRAILER}"), path, "human approval")

    def test_commit_msg_refuses_each_live_path_on_its_own(self):
        self.without_pre_commit()
        for path in (*LIVE_IN_KIT, *LIVE_OUTSIDE):
            with self.subTest(path=path):
                self.change(path)
                self.refused(self.commit(f"edit\n\n{TRAILER}"), path, "human approval")

    def test_names_near_a_doc_path_are_live(self):
        for path in ("agent-kit/teams/pm.md", "agent-kit/team.sh", "agent-kit/x/team/pm.md", "agent-kit/procedures.txt",
                     "agent-kit/templates.py", "agent-kit/new.txt", "agent-kit/.md"):
            with self.subTest(path=path):
                self.change(path)
                self.refused(self.commit(f"edit\n\n{TRAILER}"), path)

    def test_a_kit_dir_that_names_no_inner_folder_gives_no_doc_paths(self):
        # Each value still finds the kit's scripts, so the refusal is the doc rule's and not a missing script.
        shutil.copytree(self.repo / "agent-kit", self.repo / "_docs" / "agent-kit")
        shutil.copytree(self.repo / "agent-kit" / "scripts", self.repo / "scripts")
        self.slate("a kit in the default folder and one at the root")
        for value in ("", ".", "./", "..", "_docs/../agent-kit", "agent-kit/..", str(self.repo / "agent-kit"), "/"):
            with self.subTest(kit_dir=value):
                conf = self.repo / "agent-kit.conf"
                conf.write_text(self.CONF.replace('"agent-kit"', f'"{value}"', 1).replace(
                    "'README.md'", "'README.md' 'procedures/*' '*.md'"), encoding="utf-8")
                for path in ("agent-kit/process.md", "procedures/x.md", "top.md"):
                    self.change(path)
                    self.assertNotEqual(self.commit(f"edit\n\n{TRAILER}").returncode, 0)
                    self.assertEqual(self.sha(), self.before)
                    self.git("reset", "-q")

    def test_the_conf_cannot_add_a_doc_path(self):
        conf = self.CONF.replace("KIT_DIR=", "CONTINUE_PATHS=( '*' )\nDOC_PATHS=( '*' )\nKIT_DIR=")
        (self.repo / "agent-kit.conf").write_text(conf, encoding="utf-8")
        for path in ("AGENTS.md", "agent-kit/scripts/lib.sh"):
            self.change(path)
            self.refused(self.commit(f"edit\n\n{TRAILER}"), path)
            self.git("reset", "-q")

    def test_the_two_readers_of_the_rule_agree(self):
        """lib.sh (the guard) and decisions.py (the early warning, C4) hold the rule once each."""
        paths = (*DOC_PATHS, *LIVE_IN_KIT, *LIVE_OUTSIDE, "agent-kit/.md", "agent-kit/a b.md", "agent-kit/team",
                 "agent-kit/team/", "agent-kit/x/team/pm.md", "agent-kit", "other/process.md", "process.md",
                 "agent-kit/procedures/a/b.txt", "agent-kit/é.md", "agent-kitx/a.md")
        kits = ("agent-kit", "", ".", "/agent-kit", "../agent-kit", "agent-kit/..", "*", "agent-kit/", "./agent-kit")
        shell = '. "$1"; while IFS="|" read -r KIT_DIR p; do is_doc_path "$p" && echo yes || echo no; done'
        pairs = [(kit, path) for kit in kits for path in paths]
        done = self.run_cmd(["bash", "-c", shell, "sh", KIT / "scripts" / "lib.sh"],
                            stdin="".join(f"{kit}|{path}\n" for kit, path in pairs))
        python = ("import importlib.util, json, sys\n"
                  "spec = importlib.util.spec_from_file_location('d', sys.argv[1])\n"
                  "d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)\n"
                  "for kit, path in json.load(sys.stdin): print('yes' if d.is_doc_path(kit, path) else 'no')\n")
        other = self.run_cmd([sys.executable, "-B", "-c", python, KIT / "scripts" / "decisions.py"], stdin=json.dumps(pairs))
        self.assertEqual((done.returncode, other.returncode), (0, 0), done.stderr + other.stderr)
        answers = done.stdout.split()
        self.assertEqual(len(answers), len(pairs))
        self.assertEqual(answers, other.stdout.split())
        self.assertEqual({path for (kit, path), found in zip(pairs, answers) if found == "yes" and kit == "agent-kit"},
                         {*DOC_PATHS, "agent-kit/a b.md", "agent-kit/procedures/a/b.txt", "agent-kit/é.md"})
        self.assertEqual({kit for (kit, _), found in zip(pairs, answers) if found == "yes"}, {"agent-kit"})


class PassingCommitTest(GuardCase):  # C2
    def test_a_doc_commit_passes_for_a_docs_and_a_files_point(self):
        for k in (1, 2):
            with self.subTest(point=k):
                self.change("agent-kit/process.md")
                self.accepted(self.commit(f"edit\n\nDecision: D-12-{k}"))

    def test_one_valid_trailer_among_others_is_enough(self):
        self.change("agent-kit/process.md")
        self.accepted(self.commit("edit\n\nDecision: D-99-1\nDecision: D-12-6\nDecision: D-12-1\nAI assisted"))

    def test_any_protected_commit_passes_with_approval(self):
        for path in ("agent-kit/process.md", "agent-kit/scripts/lib.sh", "AGENTS.md", ".github/x"):
            with self.subTest(path=path):
                self.change(path)
                self.refused(self.commit("edit", approved="yes"), path)
                self.accepted(self.commit("edit", approved="1"))

    def test_an_unprotected_commit_needs_nothing(self):
        for branch in ("issue-12", "main"):
            with self.subTest(branch=branch):
                self.git("checkout", "-q", branch)
                self.change("notes.txt")
                self.accepted(self.commit("edit"))
        self.git("checkout", "-q", "issue-12")

    def test_forbidden_files_and_whitespace_are_still_refused(self):
        for path, text in (("agent-kit/team/a.pem", "x\n"), ("agent-kit/process.md", "trailing \n")):
            with self.subTest(path=path):
                self.change(path, text)
                self.refused(self.commit(f"edit\n\n{TRAILER}"), path)
                self.refused(self.commit(f"edit\n\n{TRAILER}", approved="1"), path)

    def test_a_doc_deletion_and_a_rename_between_doc_folders_pass(self):
        self.git("rm", "-q", "agent-kit/process.md")
        self.refused(self.commit("delete"), "agent-kit/process.md")
        self.accepted(self.commit(f"delete\n\n{TRAILER}"))
        self.git("mv", "agent-kit/team/pm.md", "agent-kit/procedures/pm.md")
        self.accepted(self.commit(f"move\n\n{TRAILER}"))

    def test_odd_names_follow_the_same_rule(self):
        names = ("a b.md", "café.md", 'a"b.md', "a\\b.md", "-rf.md", "new\nline.md", "*.md", "\t.md")
        for name in names:
            for folder, doc in (("agent-kit/team/", True), ("agent-kit/", True), ("agent-kit/scripts/", False)):
                with self.subTest(name=name, folder=folder):
                    self.change(folder + name)
                    self.refused(self.commit("edit"))
                    done = self.commit(f"edit\n\n{TRAILER}")
                    self.accepted(done) if doc else self.refused(done, "human approval")

    def test_a_partial_commit_and_a_commit_from_a_subfolder(self):
        """`git commit -- <path>` uses an index of its own, which the hooks must read."""
        self.change("agent-kit/process.md")
        self.change("agent-kit/scripts/lib.sh")
        self.accepted(self.commit(f"edit\n\n{TRAILER}", "--", "agent-kit/process.md"))
        self.refused(self.commit(f"edit\n\n{TRAILER}", "--", "agent-kit/scripts/lib.sh"), "agent-kit/scripts/lib.sh")
        self.git("reset", "-q", "--hard")
        self.change("agent-kit/process.md")
        self.before = self.sha()
        self.accepted(self.git("commit", "-q", "-m", f"edit\n\n{TRAILER}", cwd=self.repo / "agent-kit" / "team",
                               check=False))

    def test_a_linked_worktree_follows_the_same_rule(self):
        tree = self.work / "tree"
        self.git("worktree", "add", "-q", "-b", "issue-12-b", str(tree))
        self.write("agent-kit/process.md", "changed\n", base=tree)
        self.git("add", "agent-kit/process.md", cwd=tree)
        self.assertNotEqual(self.git("commit", "-q", "-m", "edit", cwd=tree, check=False).returncode, 0)
        done = self.git("commit", "-q", "-m", f"edit\n\n{TRAILER}", cwd=tree, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)


class RefusedCommitTest(GuardCase):  # C3
    def doc_commit(self, message=f"edit\n\n{TRAILER}", *args, **env):
        self.change("agent-kit/process.md")
        return self.commit(message, *args, **env)

    def test_the_default_branch_and_a_detached_head(self):
        self.git("branch", "trunk")
        self.git("branch", "master")
        self.git("branch", "-f", "main", "HEAD")
        self.git("update-ref", "refs/remotes/origin/trunk", "HEAD")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        for branch in ("main", "master", "trunk"):
            with self.subTest(branch=branch):
                self.git("checkout", "-q", branch)
                self.refused(self.doc_commit(), "agent-kit/process.md", f"'{branch}' is the default branch")
        with self.subTest(branch="detached"):
            self.git("checkout", "-q", "--detach")
            self.refused(self.doc_commit(), "agent-kit/process.md", "detached")
        with self.subTest(branch="issue-12"):
            self.git("checkout", "-q", "issue-12")
            self.accepted(self.doc_commit())

    def test_no_trailer_or_one_that_does_not_count(self):
        for message in ("edit", "edit\n\n  " + TRAILER, "edit\n\n\t" + TRAILER, "edit\n\nSee " + TRAILER,
                        "edit\n\ndecision: D-12-1", "edit\n\nDecision:D-12-1", "edit\n\nDecision: D-12",
                        "edit\n\nDecision: D-012-1", "edit\n\nDecision: D-12-01", "edit\n\nDecision: D-12-1 and more",
                        "edit\n\nDecision: D-12-1, D-12-2", "edit\n\n# " + TRAILER,
                        "edit\n\n> " + TRAILER, "edit\n\nDecision: D-../12-1", "edit\n\nDecision: D-12-1x"):
            with self.subTest(message=message):
                self.refused(self.doc_commit(message), "agent-kit/process.md", "Decision: D-<issue>-<n>")
        for end in ("\r", " ", "\t"):  # git keeps these only when told to; otherwise it strips them first
            with self.subTest(end=end):
                self.refused(self.doc_commit(f"edit\n\n{TRAILER}{end}", "--cleanup=verbatim"), "agent-kit/process.md")

    def test_a_trailer_below_the_line_where_git_cuts_the_message(self):
        for args in ((), ("--cleanup=scissors",), ("--cleanup=scissors", "-e"), ("-v", "-e")):
            with self.subTest(args=args):
                r = self.doc_commit(f"edit\n\n{CUT}\n{TRAILER}", *args, GIT_EDITOR="true")
                self.refused(r, "agent-kit/process.md")
        with self.subTest("above the line"):
            self.accepted(self.doc_commit(f"edit\n\n{TRAILER}\n{CUT}\nmore", "--cleanup=scissors", "-e",
                                          GIT_EDITOR="true"))
            self.assertIn(TRAILER, self.git("log", "-1", "--format=%B").stdout.splitlines())

    def test_a_trailer_git_strips_as_a_comment(self):
        self.change("agent-kit/process.md")
        self.before = self.sha()
        r = self.git("-c", "core.commentChar=D", "commit", "-q", "-e", "-m", f"edit\n\n{TRAILER}",
                     env={"GIT_EDITOR": "true"}, check=False)
        self.refused(r, "core.commentChar")

    def test_a_trailer_that_names_no_open_docs_or_files_point(self):
        for point, reason in (("D-12-99", "no such point"), ("D-13-1", "13.jsonl"), ("D-12-6", "closed"),
                              ("D-12-5", "kind scope"), ("D-12-3", "kind choice"), ("D-12-4", "kind body")):
            with self.subTest(point=point):
                self.refused(self.doc_commit(f"edit\n\nDecision: {point}"), "agent-kit/process.md", point, reason)

    def test_the_ledger_is_read_as_the_commit_holds_it(self):
        path = self.repo / LEDGER
        with self.subTest("in the working tree only"):
            path.write_text(ledger_text(*ENTRIES, opened(9)), encoding="utf-8")
            self.refused(self.doc_commit("edit\n\nDecision: D-12-9"), "D-12-9")
        with self.subTest("staged, then changed back in the working tree"):
            path.write_text(ledger_text(*ENTRIES, opened(9)), encoding="utf-8")
            self.stage(LEDGER)
            path.write_text("not json\n", encoding="utf-8")
            self.accepted(self.doc_commit("edit\n\nDecision: D-12-9"))
        with self.subTest("staged but left out of a partial commit"):
            path.write_text(ledger_text(*ENTRIES, opened(9)), encoding="utf-8")
            self.stage(LEDGER)
            self.refused(self.doc_commit("edit\n\nDecision: D-12-9", "--", "agent-kit/process.md"), "D-12-9")
        with self.subTest("closed in the same commit"):
            path.write_text(ledger_text(*ENTRIES, answered(1)), encoding="utf-8")
            self.stage(LEDGER)
            self.refused(self.doc_commit(), "D-12-1", "closed")
        with self.subTest("deleted in the same commit"):
            self.git("rm", "-q", LEDGER)
            self.refused(self.doc_commit(), "12.jsonl")
        with self.subTest("intent to add only"):
            self.write("_docs/records/decisions/14.jsonl", ledger_text(opened(1, issue=14)))
            self.git("add", "-N", "_docs/records/decisions/14.jsonl")
            self.refused(self.doc_commit("edit\n\nDecision: D-14-1"), "D-14-1")

    def test_a_malformed_ledger(self):
        for name, text in (("not json", ledger_text(*ENTRIES) + "not json\n"), ("empty", ""),
                           ("unknown key", ledger_text(opened(1, weight=1))), ("used twice", ledger_text(opened(1), opened(1))),
                           ("a byte that is not UTF-8", None)):
            with self.subTest(case=name):
                (self.repo / LEDGER).write_bytes(ledger_text(*ENTRIES).encode() + b"\xff\n" if text is None else text.encode())
                self.stage(LEDGER)
                self.refused(self.doc_commit(), "agent-kit/process.md", "D-12-1")

    def test_a_ledger_that_is_a_symlink(self):
        path = self.repo / LEDGER
        real = self.write("_docs/records/real.jsonl", ledger_text(*ENTRIES))
        path.unlink()
        path.symlink_to(os.path.relpath(real, path.parent))
        self.stage(LEDGER, "_docs/records/real.jsonl")
        self.refused(self.doc_commit(), "12.jsonl")

    def test_a_doc_path_mixed_with_a_live_one(self):
        for live in ("agent-kit/scripts/lib.sh", "AGENTS.md", ".github/x"):
            with self.subTest(live=live):
                self.change(live)
                r = self.doc_commit()
                self.refused(r, live)

    def test_a_live_file_moved_into_a_doc_folder(self):
        for live, doc in (("agent-kit/scripts/lib.sh", "agent-kit/templates/lib.sh"),
                          ("AGENTS.md", "agent-kit/team/AGENTS.md"), (".github/x", "agent-kit/team/x")):
            with self.subTest(live=live):
                self.git("mv", live, doc)
                self.refused(self.commit(f"move\n\n{TRAILER}"), live)

    def test_deleting_a_live_file_the_conf_included(self):
        self.without_pre_commit()
        for live in ("agent-kit/scripts/sweep-due.py", "Makefile", "agent-kit.conf", ".github/x"):
            with self.subTest(live=live):
                self.git("rm", "-q", live)
                self.refused(self.commit(f"delete\n\n{TRAILER}"), live)

    def test_a_link_or_a_submodule_at_a_doc_path_is_live(self):
        with self.subTest("symlink"):
            (self.repo / "agent-kit" / "process.md").unlink()
            (self.repo / "agent-kit" / "process.md").symlink_to("../notes.txt")
            self.stage("agent-kit/process.md")
            self.refused(self.commit(f"link\n\n{TRAILER}"), "agent-kit/process.md", "link or a submodule")
        with self.subTest("submodule"):
            self.git("update-index", "--add", "--cacheinfo", f"160000,{self.sha()},agent-kit/team/sub")
            self.git("config", "diff.ignoreSubmodules", "all")
            self.refused(self.commit(f"submodule\n\n{TRAILER}"), "agent-kit/team/sub")

    def test_a_hidden_submodule_at_a_live_path(self):
        self.git("config", "diff.ignoreSubmodules", "all")
        self.git("update-index", "--add", "--cacheinfo", f"160000,{self.sha()},agent-kit/scripts/sub")
        self.refused(self.commit(f"submodule\n\n{TRAILER}"), "agent-kit/scripts/sub")

    def test_a_mode_change_of_a_live_file(self):
        self.git("update-index", "--chmod=+x", "agent-kit/scripts/sweep-due.py")
        self.refused(self.commit(f"mode\n\n{TRAILER}"), "agent-kit/scripts/sweep-due.py")

    def test_amending_adds_nothing_unseen(self):
        self.accepted(self.doc_commit())
        self.change("agent-kit/scripts/lib.sh")
        self.refused(self.commit(f"edit\n\n{TRAILER}", "--amend"), "agent-kit/scripts/lib.sh")
        self.git("reset", "-q", "--hard")
        self.change("agent-kit/process.md")
        self.refused(self.commit("edit", "--amend"), "agent-kit/process.md")

    def test_an_editor_that_changes_the_index_before_commit_msg_runs(self):
        """Git commits the files staged before the editor opened, so commit-msg must judge those."""
        editor = self.work / "editor.sh"
        editor.write_text("#!/bin/sh\ngit restore --staged agent-kit/process.md\n", encoding="utf-8")
        editor.chmod(0o755)
        self.refused(self.doc_commit("edit", "-e", GIT_EDITOR=str(editor)), "changed after pre-commit")
        self.git("reset", "-q", "--hard")
        self.accepted(self.doc_commit())  # nothing is left behind that would refuse the next commit
        self.assertFalse((self.repo / ".git" / "agent-kit-commit-tree").exists())

    def test_the_commit_msg_hook_missing_not_executable_or_not_the_kits(self):
        hook = self.repo / ".githooks" / "commit-msg"
        good = hook.read_text(encoding="utf-8")

        def missing():
            hook.unlink()

        def not_executable():
            hook.chmod(0o644)

        def foreign():
            hook.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")

        def another_kit_hook():
            hook.write_text("#!/bin/sh\n# agent-kit-hooks-version: 9\nexit 0\n", encoding="utf-8")

        for spoil in (missing, not_executable, foreign, another_kit_hook):
            with self.subTest(case=spoil.__name__):
                hook.write_text(good, encoding="utf-8")
                hook.chmod(0o755)
                spoil()
                self.refused(self.doc_commit(), "agent-kit/process.md", "human approval")
                self.accepted(self.commit("edit", approved="1"))

    def test_an_installed_version_4_pre_commit_still_refuses_every_protected_path(self):
        """The state of a clone before `make hooks`: new scripts, and a hook that calls
        check-staged.sh with no argument, as version 4 does (C2, Live scripts)."""
        hook = self.repo / ".githooks" / "pre-commit"
        text = hook.read_text(encoding="utf-8")
        call = 'bash "$kit_dir/scripts/check-staged.sh" "$defer"'
        self.assertEqual(text.count(call), 1)
        for path in ("agent-kit/process.md", "agent-kit/scripts/lib.sh"):
            with self.subTest(path=path):
                hook.write_text(text.replace(call, call.replace(' "$defer"', "")), encoding="utf-8")
                self.change(path)
                self.refused(self.commit(f"edit\n\n{TRAILER}"), path, "human approval")

    def test_a_project_whose_kit_has_no_message_check(self):
        """One repository, two projects: an older kit keeps today's behaviour."""
        (self.repo / "agent-kit" / "scripts" / "check-commit-msg.sh").unlink()
        self.refused(self.doc_commit(), "agent-kit/process.md", "human approval")
        self.git("reset", "-q", "--hard")
        (self.repo / "agent-kit" / "scripts" / "check-commit-msg.sh").unlink()
        self.change("notes.txt")
        self.accepted(self.commit("edit"))

    def test_a_conf_bash_cannot_read(self):
        self.without_pre_commit()
        (self.repo / "agent-kit.conf").write_text(self.CONF + "PROTECTED=( 'x'\n", encoding="utf-8")
        self.refused(self.doc_commit(), "agent-kit.conf")


class NestedProjectTest(GuardCase):  # C2: per project folder
    def setUp(self):
        super().setUp()
        self.add_project("proj", conf=CONF)
        self.write("proj/agent-kit/process.md", LINES)
        self.write("proj/" + LEDGER, ledger_text(opened(9)))
        self.slate("a nested project")

    def test_each_project_reads_its_own_ledger_and_doc_paths(self):
        self.change("proj/agent-kit/process.md")
        self.refused(self.commit(f"edit\n\n{TRAILER}"), "D-12-1", "[proj]")
        self.accepted(self.commit("edit\n\nDecision: D-12-9"))
        self.change("proj/agent-kit/scripts/lib.sh")
        self.refused(self.commit("edit\n\nDecision: D-12-9"), "agent-kit/scripts/lib.sh")

    def test_a_commit_over_both_needs_a_trailer_for_each(self):
        self.change("proj/agent-kit/process.md")
        self.change("agent-kit/process.md")
        self.refused(self.commit("edit\n\nDecision: D-12-9"), "D-12-9")
        self.accepted(self.commit("edit\n\nDecision: D-12-9\nDecision: D-12-1"))


class CheckFailsTest(GuardCase):  # C3: a failure inside the check refuses
    def stubbed(self, *patterns):
        """An exec path whose `git` fails for `patterns`: git puts its exec path first on a hook's PATH."""
        folder, self.log = git_stub.install(self.work)
        real = Path(self.git("--exec-path").stdout.strip())
        exec_path = self.work / "exec"
        if not exec_path.exists():
            exec_path.mkdir()
            for item in real.iterdir():
                if item.name != "git":
                    (exec_path / item.name).symlink_to(item)
            (exec_path / "git").symlink_to(Path(folder, "git"))
        return {"GIT_EXEC_PATH": str(exec_path), "GIT_STUB_FAIL": "\n".join(patterns)}

    def test_control_the_stub_alone_changes_nothing(self):
        self.change("agent-kit/process.md")
        self.accepted(self.commit(f"edit\n\n{TRAILER}", **self.stubbed()))
        self.assertTrue(any(call.startswith("diff --cached") for call in git_stub.calls(self.log)))

    def test_each_git_command_that_fails_refuses_a_protected_commit(self):
        for pattern in ("diff *", "rev-parse *", "symbolic-ref *", "*ls-files *", "cat-file *", "config *", "write-tree"):
            with self.subTest(pattern=pattern):
                self.change("agent-kit/process.md")
                self.refused(self.commit(f"edit\n\n{TRAILER}", **self.stubbed(pattern)))

    def test_commit_msg_refuses_when_git_fails_without_pre_commit(self):
        self.without_pre_commit()
        for pattern in ("diff *", "rev-parse *", "symbolic-ref *"):
            with self.subTest(pattern=pattern):
                self.change("agent-kit/scripts/lib.sh")
                self.refused(self.commit(f"edit\n\n{TRAILER}", **self.stubbed(pattern)))

    def test_python_that_fails_or_is_missing(self):
        python = self.work / "stubs" / "python3"
        for text in ("#!/bin/sh\nexit 1\n", "#!/bin/sh\nexit 127\n", "#!/no/such/interpreter\n"):
            with self.subTest(python=text):
                python.write_text(text, encoding="utf-8")
                python.chmod(0o755)
                self.change("agent-kit/process.md")
                self.refused(self.commit(f"edit\n\n{TRAILER}"), "agent-kit/process.md")
        python.unlink()

    def test_a_merge_when_merge_tree_fails(self):
        self.git("checkout", "-q", "main")
        self.change("agent-kit/scripts/lib.sh")
        self.commit_all("main")
        self.git("checkout", "-q", "issue-12")
        self.before = self.sha()
        r = self.git("merge", "-m", f"merge\n\n{TRAILER}", "main", env=self.stubbed("merge-tree *"), check=False)
        self.refused(r, "agent-kit/scripts/lib.sh", "merge-tree")
        self.git("merge", "--abort")
        for pattern in ("merge-base *", "for-each-ref *", "check-attr *", "config *"):
            with self.subTest(pattern=pattern):
                self.git("reset", "-q", "--hard", self.before)
                r = self.git("merge", "-m", "merge", "main", env=self.stubbed(pattern), check=False)
                self.refused(r, "agent-kit/scripts/lib.sh")


class ReworkTest(GuardCase):  # C5
    def test_a_revert_passes_while_the_item_is_open_and_not_after(self):
        self.change("agent-kit/process.md")
        self.accepted(self.commit("edit\n\nDecision: D-12-1"))
        edit = self.sha()
        (self.repo / LEDGER).write_text(ledger_text(opened(1), answered(1, "reject")), encoding="utf-8")
        self.stage(LEDGER)
        self.accepted(self.commit("record the answer"))
        start = self.slate_ref = self.sha()
        self.git("revert", "--no-commit", edit)
        self.refused(self.commit("revert"), "agent-kit/process.md")
        self.accepted(self.commit(f"revert\n\n{TRAILER}"))
        self.assertEqual((self.repo / "agent-kit" / "process.md").read_text(encoding="utf-8"), LINES)

        self.git("reset", "-q", "--hard", start)
        (self.repo / LEDGER).write_text(ledger_text(opened(1), answered(1, "reject"), reworked(1)), encoding="utf-8")
        self.commit_all("record the rework")
        self.git("revert", "--no-commit", edit)
        self.refused(self.commit(f"revert\n\n{TRAILER}"), "agent-kit/process.md", "D-12-1", "closed")

    def test_the_rework_items_of_the_shared_ledger(self):
        for point, ok in (("D-12-7", True), ("D-12-8", False)):
            with self.subTest(point=point):
                self.change("agent-kit/process.md")
                done = self.commit(f"rework\n\nDecision: {point}")
                self.accepted(done) if ok else self.refused(done, point, "closed")


LIVE = "agent-kit/scripts/sweep-due.py"
DOC = "agent-kit/process.md"


class MergeCase(GuardCase):  # C6
    def setUp(self):
        super().setUp()
        self.git("checkout", "-q", "main")
        self.write(LIVE, LINES)
        self.write(DOC, LINES)
        self.commit_all("start")
        self.git("checkout", "-q", "issue-12")
        self.git("merge", "-q", "--no-verify", "-m", "start", "main")

    def both(self, main=None, branch=None):
        """Commit each side's files ({path: text}, None to delete) and stay on the issue branch."""
        for name, files in (("issue-12", branch), ("main", main)):
            self.git("checkout", "-q", name)
            for path, text in (files or {}).items():
                if text is None:
                    self.git("rm", "-q", path)
                else:
                    self.write(path, text)
            if files:
                self.commit_all("change on " + name)
        self.git("checkout", "-q", "issue-12")
        self.before = self.sha()

    def merge(self, *args, message="merge main", ref="main", approved=None, **env):
        if approved is not None:
            env["HUMAN_APPROVED"] = approved
        self.before = self.sha()
        return self.git("merge", "-m", message, *args, ref, env=env, check=False)

    def resolve(self, files, message="merge main", **env):
        """Finish a merge in progress with these texts (None deletes)."""
        for path, text in files.items():
            if text is None:
                self.git("rm", "-q", "-f", "--ignore-unmatch", path)
            else:
                self.write(path, text)
                self.stage(path)
        return self.commit(message, **env)

    def merged(self, r):
        self.accepted(r)
        self.assertEqual(self.git("rev-parse", "-q", "--verify", "HEAD^2", check=False).returncode, 0, "no merge commit")

    def refused(self, r, *needles):
        super().refused(r, *needles)
        self.assertIn("still in progress", r.stderr)


class AcceptedMergeTest(MergeCase):
    def test_a_clean_merge_that_brings_live_changes(self):
        self.both({LIVE: "main\n", ".github/x": "main\n", "AGENTS.md": None, "agent-kit/scripts/new.sh": "new\n"},
                  {"notes.txt": "branch\n"})
        self.merged(self.merge())

    def test_a_clean_merge_of_a_live_file_changed_on_both_sides(self):
        self.both({LIVE: LINES.replace("line 18\n", "main\n")}, {LIVE: LINES.replace("line 2\n", "branch\n")})
        self.merged(self.merge())
        self.assertIn("main\n", (self.repo / LIVE).read_text(encoding="utf-8"))

    def test_the_same_merge_held_and_then_committed_unchanged(self):
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.merge("--no-commit")
        self.merged(self.commit("merge main"))

    def test_a_merge_with_no_ff_of_a_branch_behind_main(self):
        self.both({LIVE: "main\n"})
        self.merged(self.merge("--no-ff"))

    def test_a_live_conflict_resolved_to_either_side(self):
        self.both({LIVE: "main\n"}, {LIVE: "branch\n"})
        self.slate_ref = self.sha()
        for text in ("main\n", "branch\n"):
            with self.subTest(side=text):
                self.assertNotEqual(self.merge().returncode, 0)
                self.merged(self.resolve({LIVE: text}))

    def test_a_deleted_side_counts_as_that_side(self):
        self.both({LIVE: None}, {LIVE: "branch\n"})
        self.slate_ref = self.sha()
        for text in (None, "branch\n"):
            with self.subTest(side=text):
                self.assertNotEqual(self.merge().returncode, 0)
                self.merged(self.resolve({LIVE: text}))

    def test_a_doc_conflict_resolved_by_hand_with_a_trailer(self):
        self.both({DOC: "main\n"}, {DOC: "branch\n"})
        self.assertNotEqual(self.merge().returncode, 0)
        self.merged(self.resolve({DOC: "both\n"}, message=f"merge main\n\n{TRAILER}"))

    def test_origins_default_branch_is_the_one_that_counts(self):
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.git("update-ref", "refs/remotes/origin/trunk", "main")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        self.merged(self.merge(ref="origin/trunk"))

    def test_an_older_commit_of_the_default_branch(self):
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        older = self.sha("main")
        self.git("checkout", "-q", "main")
        self.write(LIVE, "main again\n")
        self.commit_all("later")
        self.git("checkout", "-q", "issue-12")
        self.merged(self.merge(ref=older))

    def test_any_merge_with_approval(self):
        self.both({LIVE: "main\n"}, {LIVE: "branch\n"})
        self.assertNotEqual(self.merge().returncode, 0)
        self.refused(self.resolve({LIVE: "mine\n"}), LIVE)
        self.merged(self.commit("merge main", approved="1"))


class RefusedMergeTest(MergeCase):
    def test_a_doc_conflict_without_a_trailer(self):
        self.both({DOC: "main\n"}, {DOC: "branch\n"})
        self.merge()
        self.refused(self.resolve({DOC: "both\n"}), DOC, "Decision: D-<issue>-<n>")
        self.refused(self.commit("merge main\n\nDecision: D-12-3"), DOC, "D-12-3")

    def test_a_live_conflict_resolved_by_hand_with_a_trailer(self):
        self.both({LIVE: "main\n", DOC: "main\n"}, {LIVE: "branch\n", DOC: "branch\n"})
        self.merge()
        self.refused(self.resolve({LIVE: "both\n", DOC: "both\n"}, message=f"merge main\n\n{TRAILER}"), LIVE,
                     "human approval")

    def test_a_held_merge_with_an_edited_file_that_had_no_conflict(self):
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.slate_ref = self.sha()
        for path in (LIVE, ".github/x", "agent-kit/scripts/extra.sh"):
            with self.subTest(path=path):
                self.merge("--no-commit")
                self.refused(self.resolve({path: "main\nagent text\n"}, message=f"merge main\n\n{TRAILER}"), path)

    def test_a_held_merge_with_an_edited_doc_needs_a_trailer(self):
        self.both({DOC: "main\n"}, {"notes.txt": "branch\n"})
        self.merge("--no-commit")
        self.refused(self.resolve({DOC: "main\nagent text\n"}), DOC)
        self.merged(self.commit(f"merge main\n\n{TRAILER}"))

    def test_strategy_ours_that_drops_a_live_change(self):
        self.both({LIVE: "main\n", ".github/x": "main\n"}, {"notes.txt": "branch\n"})
        self.refused(self.merge("-s", "ours", message=f"merge main\n\n{TRAILER}"), LIVE, ".github/x")

    def test_a_mode_slipped_into_a_merge(self):
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.merge("--no-commit")
        self.git("update-index", "--chmod=+x", LIVE)
        self.refused(self.commit(f"merge main\n\n{TRAILER}"), LIVE)

    def test_another_branch(self):
        self.both({"notes.txt": "main\n"})
        self.git("checkout", "-q", "-b", "other")
        self.write(LIVE, "other\n")
        self.commit_all("other")
        self.git("checkout", "-q", "issue-12")
        self.refused(self.merge("--no-ff", ref="other", message=f"merge\n\n{TRAILER}"), LIVE, "default branch")

    def test_a_local_main_with_a_commit_origin_does_not_have(self):
        self.git("update-ref", "refs/remotes/origin/main", "main")
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.refused(self.merge(message=f"merge\n\n{TRAILER}"), LIVE, "origin/main")

    def test_a_local_main_when_origin_names_no_default_branch(self):
        """The stricter reading of C6: origin is known, but which branch is its default isn't."""
        self.git("update-ref", "refs/remotes/origin/issue-7", "issue-12")
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.refused(self.merge(), LIVE)

    def test_several_branches_at_once(self):
        self.both({"notes.txt": "main\n"})
        self.git("checkout", "-q", "-b", "other")
        self.write(LIVE, "other\n")
        self.commit_all("other")
        self.git("checkout", "-q", "-b", "third", "main")
        self.write("third.txt")
        self.commit_all("third")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-verify", "--no-ff", "-m", "land", "other")
        self.git("checkout", "-q", "issue-12")
        self.write("mine.txt")
        self.commit_all("mine")
        self.before = self.sha()
        r = self.git("merge", "-m", f"merge\n\n{TRAILER}", "other", "third", check=False)
        self.refused(r, LIVE, "several")

    def test_into_the_default_branch(self):
        self.both({"notes.txt": "main\n"}, {LIVE: "branch\n", DOC: "branch\n"})
        self.git("checkout", "-q", "main")
        self.refused(self.merge(ref="issue-12", message=f"merge\n\n{TRAILER}"), LIVE, "default branch")

    def test_unrelated_histories(self):
        self.git("checkout", "-q", "--orphan", "fresh")
        self.commit_all("orphan")
        self.write(LIVE, "orphan\n")
        self.commit_all("orphan change")
        self.git("branch", "-f", "main", "fresh")
        self.git("checkout", "-q", "issue-12")
        self.before = self.sha()
        r = self.git("merge", "--allow-unrelated-histories", "-X", "theirs", "-m", f"merge\n\n{TRAILER}", "main", check=False)
        self.refused(r, LIVE)

    def test_a_squash_merge_is_a_plain_commit(self):
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.git("merge", "-q", "--squash", "main")
        r = self.commit(f"squash\n\n{TRAILER}")
        GuardCase.refused(self, r, LIVE)

    def test_a_merge_driver_never_counts_as_gits_own_result(self):
        """A driver the agent names in .gitattributes or a setting writes what it likes."""
        evil = self.write("evil.sh", "#!/bin/sh\necho agent text > \"$1\"\n")
        evil.chmod(0o755)
        sides = ({LIVE: LINES.replace("line 18\n", "main\n")}, {LIVE: LINES.replace("line 2\n", "branch\n")})
        self.both(*sides)
        self.slate_ref = self.sha()
        driver = f"merge.evil.driver={evil} %A"
        cases = {"attribute": ("agent-kit/** merge=evil\n", ("-c", driver)),
                 "default": ("", ("-c", driver, "-c", "merge.default=evil")),
                 "union": ("agent-kit/** merge=union\n", ())}
        for name, (attributes, config) in cases.items():
            with self.subTest(case=name):
                evil = self.write("evil.sh", "#!/bin/sh\necho agent text > \"$1\"\n")
                evil.chmod(0o755)
                (self.repo / ".git" / "info" / "attributes").write_text(attributes, encoding="utf-8")
                self.before = self.sha()
                r = self.git(*config, "merge", "-m", f"merge main\n\n{TRAILER}", "main", check=False)
                self.refused(r, LIVE)

    def test_a_replaced_object_does_not_change_what_main_holds(self):
        """`git replace` makes git read other content for main's file."""
        self.both({LIVE: LINES.replace("line 18\n", "main\n")}, {LIVE: LINES.replace("line 2\n", "branch\n")})
        self.write("evil", LINES.replace("line 18\n", "agent text\n"))
        evil = self.git("hash-object", "-w", "evil").stdout.strip()
        self.git("replace", self.sha(f"main:{LIVE}"), evil)
        r = self.merge(message=f"merge main\n\n{TRAILER}")
        self.assertIn("agent text", (self.repo / LIVE).read_text(encoding="utf-8"))
        self.refused(r, LIVE)

    def test_a_grafted_commit_is_not_on_main(self):
        self.both({"notes.txt": "main\n"})
        self.git("checkout", "-q", "-b", "other")
        self.write(LIVE, "other\n")
        other = self.commit_all("other")
        self.git("checkout", "-q", "issue-12")
        grafts = self.repo / ".git" / "info" / "grafts"
        grafts.write_text(f"{self.sha('main')} {self.sha('main^')} {other}\n", encoding="utf-8")
        self.refused(self.merge("--no-ff", ref="other"), LIVE)

    def test_a_nested_projects_files_in_a_merge(self):
        self.git("checkout", "-q", "main")
        self.add_project("proj", conf=CONF)
        self.commit_all("a nested project")
        self.git("checkout", "-q", "issue-12")
        self.git("merge", "-q", "--no-verify", "-m", "start", "main")
        path = "proj/" + LIVE
        self.both({path: "main\n"}, {"notes.txt": "branch\n"})
        self.merge("--no-commit")
        self.refused(self.resolve({path: "agent text\n"}), "[proj]", LIVE)
        self.git("reset", "-q", "--hard")
        self.merged(self.merge())


class InstalledHookTest(unittest.TestCase):  # C2
    def test_the_hook_and_script_are_named_and_marked(self):
        hook = (KIT / "githooks" / "commit-msg").read_text(encoding="utf-8").splitlines()
        self.assertEqual(hook[1:3], ["# agent-kit-hooks-version: 1", "# agent-kit-hook: commit-msg"])
        for name, version in (("pre-commit", 5), ("pre-merge-commit", 2)):
            text = (KIT / "githooks" / name).read_text(encoding="utf-8").splitlines()
            self.assertEqual(text[1], f"# agent-kit-hooks-version: {version}")

    def test_both_hooks_list_the_same_repo_root_paths(self):
        found = []
        for name in ("pre-commit", "commit-msg"):
            text = (KIT / "githooks" / name).read_text(encoding="utf-8")
            found.append([line.strip() for line in text.splitlines() if line.strip().startswith(".githooks/*|")])
        self.assertEqual(len(found[0]), 1)
        self.assertEqual(found[0], found[1])

    def test_bash_reads_the_new_files(self):
        for path in (KIT / "githooks" / "commit-msg", KIT / "scripts" / "check-commit-msg.sh"):
            done = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
