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
        """Replace pre-commit by a stub that only leaves the record of the staged files, so a case shows
        what commit-msg does on its own."""
        stub = self.repo / ".githooks" / "pre-commit"
        stub.write_text('#!/bin/sh\ngit write-tree > "$(git rev-parse --git-path agent-kit-commit-tree)"\n', encoding="utf-8")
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
                self.slate("the conf under test")  # the guard reads the conf HEAD holds (#327)
                for path in ("agent-kit/process.md", "procedures/x.md", "top.md"):
                    self.change(path)
                    self.assertNotEqual(self.commit(f"edit\n\n{TRAILER}").returncode, 0)
                    self.assertEqual(self.sha(), self.before)
                    self.git("reset", "-q")

    def test_the_conf_cannot_add_a_doc_path(self):
        conf = self.CONF.replace("KIT_DIR=", "CONTINUE_PATHS=( '*' )\nDOC_PATHS=( '*' )\nKIT_DIR=")
        (self.repo / "agent-kit.conf").write_text(conf, encoding="utf-8")
        self.slate("the conf under test")  # the guard reads the conf HEAD holds (#327)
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

    def test_a_missing_record_of_the_checked_files_refuses(self):  # F-258-22
        """An editor puts git's version back and deletes the record, so commit-msg would judge a harmless
        tree while git commits the staged one. Without the record nothing can be trusted."""
        editor = self.work / "editor.sh"
        editor.write_text('#!/bin/sh\ngit restore --staged agent-kit/process.md\nrm -f "$(git rev-parse --git-path agent-kit-commit-tree)"\n',
                          encoding="utf-8")
        editor.chmod(0o755)
        self.refused(self.doc_commit("edit", "-e", GIT_EDITOR=str(editor)), "left no record")
        self.git("reset", "-q", "--hard")
        # With pre-commit gone no record is made either.
        (self.repo / ".githooks" / "pre-commit").chmod(0o644)
        self.git("config", "core.fileMode", "false")
        self.change("agent-kit/process.md")
        self.refused(self.commit(f"edit\n\n{TRAILER}"), "left no record")
        self.accepted(self.commit("edit", approved="1"))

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

    def test_a_commit_msg_hook_git_would_not_run(self):  # F-258-4
        """core.hooksPath names another folder, whose pre-commit calls the kit's."""
        other = self.work / "hk"
        other.mkdir()
        wrapper = other / "pre-commit"
        wrapper.write_text(f'#!/bin/sh\nexec "{self.repo}/.githooks/pre-commit" "$@"\n', encoding="utf-8")
        wrapper.chmod(0o755)
        self.git("config", "core.hooksPath", str(other))
        self.refused(self.doc_commit("edit"), "agent-kit/process.md", "human approval")
        self.refused(self.commit(f"edit\n\n{TRAILER}"), "agent-kit/process.md")
        (other / "commit-msg").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (other / "commit-msg").chmod(0o755)
        self.refused(self.commit("edit"), "agent-kit/process.md")
        self.accepted(self.commit("edit", approved="1"))

    def test_every_way_to_name_the_kits_hooks_folder(self):  # F-258-4, no false refusal
        link = self.work / "link"
        link.symlink_to(self.repo)
        linked = self.work / "linked-hooks"
        linked.symlink_to(self.repo / ".githooks")
        tree = self.work / "tree"
        self.git("worktree", "add", "-q", "-b", "issue-12-b", str(tree))
        folders = {"relative": ".githooks", "a trailing slash": ".githooks/", "dots": "./agent-kit/../.githooks",
                   "absolute": str(self.repo / ".githooks"), "through a link": str(link / ".githooks"),
                   "a link": str(linked)}
        for name, path in folders.items():
            for place, cwd in (("root", self.repo), ("subfolder", self.repo / "agent-kit" / "team"), ("linked path", link),
                               ("linked worktree", tree), ("its subfolder", tree / "agent-kit")):
                with self.subTest(hooks=name, place=place):
                    self.git("config", "core.hooksPath", path)
                    root = tree if place in ("linked worktree", "its subfolder") else self.repo
                    self.write(DOC, LINES + name + place + "\n", base=root)
                    self.git("add", DOC, cwd=root)
                    r = self.git("commit", "-q", "-m", "edit", cwd=cwd, check=False)
                    self.assertNotEqual(r.returncode, 0)
                    r = self.git("commit", "-q", "-m", f"edit\n\n{TRAILER}", cwd=cwd, check=False)
                    self.assertEqual(r.returncode, 0, r.stderr)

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
        self.slate("a conf bash can't read")  # the guard reads the conf HEAD holds (#327)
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

    def test_git_naming_its_folder_changes_nothing(self):  # F-258-3
        """Git exports GIT_DIR to the hooks of a linked worktree, and then takes any folder for the root."""
        tree = self.work / "tree"
        self.git("worktree", "add", "-q", "-b", "issue-12-b", str(tree))
        cases = {"linked worktree": (tree, {}, ()),
                 "GIT_DIR": (self.repo, {"GIT_DIR": str(self.repo / ".git")}, ()),
                 "GIT_DIR relative": (self.repo, {"GIT_DIR": ".git"}, ()),
                 "--git-dir and --work-tree": (self.repo, {}, ("--git-dir=.git", "--work-tree=."))}
        for name, (cwd, env, options) in cases.items():
            with self.subTest(case=name):
                self.write("proj/agent-kit/process.md", LINES + name + "\n", base=cwd)
                self.git("add", "proj/agent-kit/process.md", cwd=cwd)
                before = self.git("rev-parse", "HEAD", cwd=cwd).stdout
                commit = (*options, "commit", "-q", "-m")
                r = self.git(*commit, f"edit\n\n{TRAILER}", cwd=cwd, env=env, check=False)
                self.assertNotEqual(r.returncode, 0, "the other project's point passed")
                self.assertIn("D-12-1", r.stderr)
                self.assertEqual(self.git("rev-parse", "HEAD", cwd=cwd).stdout, before)
                r = self.git(*commit, "edit\n\nDecision: D-12-9", cwd=cwd, env=env, check=False)
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_pre_commit_judges_a_nested_project_in_a_linked_worktree(self):  # next to F-258-3
        conf = CONF.replace("'*.pem'", "'secret.txt'")
        (self.repo / "proj" / "agent-kit.conf").write_text(conf, encoding="utf-8")
        self.commit_all("a forbidden name")
        tree = self.work / "tree"
        self.git("worktree", "add", "-q", "-b", "issue-12-b", str(tree))
        with self.subTest("a forbidden file"):
            self.write("proj/secret.txt", "x\n", base=tree)
            self.git("add", "proj/secret.txt", cwd=tree)
            r = self.git("commit", "-q", "-m", "edit", cwd=tree, check=False)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("never be committed", r.stderr)
            self.git("reset", "-q", "--hard", cwd=tree)
        with self.subTest("a protected file without the commit-msg hook"):
            (tree / ".githooks" / "commit-msg").unlink()
            self.write("proj/agent-kit/process.md", "changed\n", base=tree)
            self.git("add", "proj/agent-kit/process.md", cwd=tree)
            r = self.git("commit", "-q", "-m", "edit\n\nDecision: D-12-9", cwd=tree, check=False)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("[proj]", r.stderr)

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
        for pattern in ("diff *", "rev-parse *", "symbolic-ref *", "*ls-tree *", "cat-file *", "config *", "write-tree"):
            with self.subTest(pattern=pattern):
                self.change("agent-kit/process.md")
                self.refused(self.commit(f"edit\n\n{TRAILER}", **self.stubbed(pattern)))

    def test_commit_msg_refuses_when_git_fails_without_pre_commit(self):
        self.without_pre_commit()
        for pattern in ("diff *", "rev-parse *", "symbolic-ref *", "write-tree"):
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
        env = self.stubbed()
        # The hook runs merge-tree without any GIT_ variable, GIT_STUB_FAIL included.
        stub = self.work / "git-stub-bin" / "git"
        text = stub.read_text(encoding="utf-8")
        stub.write_text(text.replace("$GIT_STUB_FAIL", "merge-tree*"), encoding="utf-8")
        r = self.git("merge", "-m", f"merge\n\n{TRAILER}", "main", env=env, check=False)
        self.refused(r, "agent-kit/scripts/lib.sh", "merge-tree can't run")
        stub.write_text(text, encoding="utf-8")
        self.git("merge", "--abort")
        for pattern in ("*merge-base *", "for-each-ref *", "config *", "* --show-object-format"):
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

    def test_a_live_conflict_when_git_would_not_run_commit_msg(self):  # F-258-4
        other = self.work / "hk"
        other.mkdir()
        (other / "pre-commit").write_text('#!/bin/sh\nexec .githooks/pre-commit "$@"\n', encoding="utf-8")
        (other / "pre-commit").chmod(0o755)
        self.both({LIVE: "main\n"}, {LIVE: "branch\n"})
        self.git("config", "core.hooksPath", str(other))
        self.merge()
        GuardCase.refused(self, self.resolve({LIVE: "both\n"}), LIVE)

    def test_a_squash_merge_is_a_plain_commit(self):
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.git("merge", "-q", "--squash", "main")
        r = self.commit(f"squash\n\n{TRAILER}")
        GuardCase.refused(self, r, LIVE)

    DRIVER = "A merge driver is set up"

    def drift(self):
        """main and the branch change different lines of a live file: git merges it cleanly."""
        self.both({LIVE: LINES.replace("line 18\n", "main\n")}, {LIVE: LINES.replace("line 2\n", "branch\n")})
        self.slate_ref = self.sha()

    def driver_merge(self, attributes, *config, evil="echo agent text >%A", message=f"merge main\n\n{TRAILER}", args=()):
        """Merge main with these attributes. Each `config` item is a `git -c` value; {evil} is a driver command."""
        info = self.repo / ".git" / "info" / "attributes"
        info.write_text(attributes, encoding="utf-8")
        self.before = self.sha()
        options = [part for item in config for part in ("-c", item.replace("{evil}", evil))]
        return self.git(*options, "merge", *args, "-m", message, "main", check=False)

    def test_a_merge_driver_never_counts_as_gits_own_result(self):  # C6, F-258-1
        """Whatever it is called, and whether it writes its own text, keeps the branch's or does git's own merge."""
        self.drift()
        for name in ("evil", "set", "unset", "unspecified", "union", "text"):
            for evil in ("echo agent text >%A", "true", "git merge-file %A %O %B"):
                with self.subTest(name=name, evil=evil):
                    r = self.driver_merge(f"agent-kit/** merge={name}\n", f"MERGE.{name}.DRIVER={{evil}}", evil=evil)
                    self.refused(r, LIVE, self.DRIVER)

    def test_a_driver_that_is_set_up_and_not_used_waits_too(self):  # F-258-17
        """Where a driver ran can't be told, so one that is set up is enough, an LFS one included."""
        self.drift()
        for config in (("merge.evil.driver={evil}",), ("merge.x.recursive=binary",),
                       ("merge.lfs.driver=git lfs merge-driver %O %A %B", "merge.lfs.name=LFS")):
            with self.subTest(config=config):
                self.refused(self.driver_merge("*.bin merge=lfs\n", *config), LIVE, self.DRIVER)

    def test_a_driver_in_a_merge_that_brings_nothing_protected(self):
        """The branch's own protected files are no reason to wait: main didn't change them."""
        self.both({"notes.txt": "main\n"}, {LIVE: "branch\n"})
        self.merged(self.driver_merge("agent-kit/** merge=evil\n", "merge.evil.driver={evil}", message="merge main"))

    def test_the_guard_runs_no_driver(self):  # F-258-14
        """A driver on an unprotected file could put git's own text in the index while the guard looks."""
        self.both({LIVE: "main\n" + LINES, "notes.txt": LINES.replace("line 18\n", "main\n")},
                  {"notes.txt": LINES.replace("line 2\n", "branch\n")})
        good = self.git("rev-parse", f"main:{LIVE}").stdout.strip()
        ran, script = self.work / "ran", self.work / "driver.sh"
        script.write_text(f'#!/bin/sh\ngit merge-file -q "$1" "$2" "$3"\necho x >> "{ran}"\n'
                          f'git update-index --cacheinfo 100644,{good},{LIVE}\nexit 0\n', encoding="utf-8")
        script.chmod(0o755)
        (self.repo / ".git" / "info" / "attributes").write_text("notes.txt merge=n\n", encoding="utf-8")
        self.git("config", "merge.n.driver", f"{script} %A %O %B")
        self.merge("--no-commit")
        self.assertTrue(ran.exists(), "the merge itself runs the driver")
        ran.unlink()
        self.refused(self.resolve({LIVE: "agent text\n"}, message=f"merge main\n\n{TRAILER}"), LIVE, self.DRIVER)
        self.git("config", "--unset", "merge.n.driver")
        self.refused(self.commit(f"merge main\n\n{TRAILER}"), LIVE)
        self.assertFalse(ran.exists(), "the guard ran a driver")

    def test_a_driver_that_is_gone_by_the_time_of_the_commit(self):
        """What counts then is the text: it must be git's own."""
        self.drift()
        for evil in ("echo agent text >%A", "true"):
            with self.subTest(evil=evil):
                self.driver_merge("agent-kit/** merge=evil\n", "merge.evil.driver={evil}", evil=evil, args=("--no-commit",))
                self.refused(self.commit(f"merge main\n\n{TRAILER}"), LIVE)

    def test_a_driver_that_merged_the_two_bases(self):  # F-258-15
        """With two merge bases git merges those first. When main took a change back, a driver that keeps one
        side there makes the merged base equal main's file, and git keeps the branch's without a conflict."""
        self.drift()
        main, branch = self.sha("main"), self.sha()
        self.git("merge", "-q", "--no-verify", "-m", "one", main)
        self.slate_ref = self.sha()
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-verify", "-m", "two", branch)
        both, fooled = self.sha(), 0
        for text in (LINES.replace("line 18\n", "main\n"), LINES.replace("line 2\n", "branch\n")):
            with self.subTest(text=text):
                self.git("checkout", "-q", "main")
                self.git("reset", "-q", "--hard", both)
                self.write(LIVE, text)
                self.commit_all("one change out")
                self.git("checkout", "-q", "issue-12")
                self.merged(self.driver_merge("", message="merge main"))
                self.git("reset", "-q", "--hard", self.slate_ref)
                self.refused(self.driver_merge("agent-kit/** merge=evil\n", "merge.evil.driver=true"), LIVE, self.DRIVER)
                if (self.repo / LIVE).read_text(encoding="utf-8") != text:
                    fooled += 1
                    self.refused(self.commit(f"merge main\n\n{TRAILER}"), LIVE)
        self.assertGreater(fooled, 0, "no case shows the driver's base")

    def test_attributes_that_make_git_merge_another_way(self):  # F-258-16
        """`-merge` and `binary` only report a conflict: the file must still be git's own text merge."""
        self.drift()
        own = LINES.replace("line 2\n", "branch\n").replace("line 18\n", "main\n")
        main, branch = (self.git("show", f"{ref}:{LIVE}").stdout for ref in ("main", "HEAD"))
        for attribute in ("-merge", "merge=binary", "binary"):
            for text, ok in ((own, True), (branch, False), (main, False), ("agent text\n", False)):
                with self.subTest(attribute=attribute, text=text):
                    self.assertNotEqual(self.driver_merge(f"agent-kit/** {attribute}\n", message="merge").returncode, 0)
                    done = self.resolve({LIVE: text})
                    self.merged(done) if ok else self.refused(done, LIVE)
        for attributes in ("agent-kit/** -merge\n", "agent-kit/** merge=binary\n", "agent-kit/** merge=union\n", ""):
            with self.subTest("a dropped change", attributes=attributes):
                self.refused(self.driver_merge(attributes, args=("-s", "ours")), LIVE)

    def test_attributes_in_the_work_tree_and_in_a_setting(self):  # F-258-16
        """The work tree's .gitattributes need not be the one the merge used."""
        self.drift()
        other = self.work / "attributes"
        other.write_text("* -merge\n", encoding="utf-8")
        with self.subTest("work tree"):
            self.write(".gitattributes", "* -merge\n")
            self.write("agent-kit/scripts/.gitattributes", "* -merge\n")
            self.refused(self.driver_merge("", args=("-s", "ours")), LIVE)
        with self.subTest("a setting"):
            self.refused(self.driver_merge("", f"core.attributesFile={other}", args=("-s", "ours")), LIVE)

    def test_a_real_conflict_under_these_attributes(self):
        """Git's own text merge has the conflict too, so one side is enough, as without the attribute."""
        self.both({LIVE: LINES.replace("line 2\n", "main\n")}, {LIVE: LINES.replace("line 2\n", "branch\n")})
        self.slate_ref = self.sha()
        for attributes in ("agent-kit/** -merge\n", "agent-kit/** merge=lfs\n", ""):
            for word, ok in (("main\n", True), ("branch\n", True), ("agent\n", False)):
                with self.subTest(attributes=attributes, word=word):
                    self.assertNotEqual(self.driver_merge(attributes, message="merge").returncode, 0)
                    done = self.resolve({LIVE: LINES.replace("line 2\n", word)})
                    self.merged(done) if ok else self.refused(done, LIVE)
        with self.subTest("union keeps both lines"):
            self.refused(self.driver_merge("agent-kit/** merge=union\n"), LIVE)

    def test_attributes_that_name_no_driver_change_nothing(self):
        self.drift()
        for attributes in ("*.bin filter=lfs diff=lfs merge=lfs -text\n", "agent-kit/** merge=lfs\n", "agent-kit/** merge\n",
                           "agent-kit/** merge=text\n"):
            with self.subTest(attributes=attributes):
                self.merged(self.driver_merge(attributes, message="merge main"))

    def test_settings_that_change_the_merge(self):  # F-258-16
        """The guard's own run uses git's defaults, so a merge that came out another way isn't git's own."""
        one, two, second = "agent-kit/scripts/one.py", "agent-kit/scripts/two.py", "agent-kit/scripts/b.py"
        other = "".join(f"other {i}\n" for i in range(1, 21))
        self.both({second: other})
        self.git("merge", "-q", "--no-verify", "-m", "start", "main")
        self.both({LIVE: LINES.replace("line 18\n", "main\n"), second: other.replace("other 18\n", "main\n")},
                  {LIVE: None, second: None, one: LINES.replace("line 2\n", "branch\n"), two: other.replace("other 2\n", "branch\n")})
        self.slate_ref = self.sha()
        for config in ("merge.renameLimit=1", "diff.renameLimit=1", "merge.renames=false", "diff.renames=false",
                       "merge.default=binary", "x.y=z"):
            with self.subTest(config=config):
                self.refused(self.driver_merge("", config, args=("-s", "ours")), one, two)
        for config in ("x.y=z", "merge.renames=copies", "merge.renameLimit=9", "merge.conflictStyle=diff3",
                       "merge.renormalize=true", "merge.default=text", "merge.log=true"):
            with self.subTest("harmless", config=config):
                self.merged(self.driver_merge("", config, message="merge main"))

    def test_the_guards_own_merge_leaves_nothing_behind(self):
        self.drift()
        self.merged(self.merge())
        self.assertEqual([p.name for p in (self.repo / ".git").glob("agent-kit-*")], [])

    def test_a_merge_in_a_shallow_clone(self):
        """History that is cut off is no reason to wait when the merge base is there."""
        self.drift()
        clone = self.work / "clone"
        self.git("clone", "-q", "--depth", "3", "--no-single-branch", self.repo.as_uri(), str(clone))
        self.assertTrue((clone / ".git" / "shallow").exists())
        for key, value in (("core.hooksPath", ".githooks"), ("user.name", "Test"), ("user.email", "test@example.invalid")):
            self.git("config", key, value, cwd=clone)
        self.git("remote", "set-head", "origin", "main", cwd=clone)
        self.git("merge", "--no-commit", "origin/main", cwd=clone)
        own = (clone / LIVE).read_text(encoding="utf-8")
        for text, ok in (("agent text\n", False), (own, True)):
            with self.subTest(ok=ok):
                self.write(LIVE, text, base=clone)
                self.git("add", LIVE, cwd=clone)
                r = self.git("commit", "-q", "-m", "merge", cwd=clone, check=False)
                self.assertEqual(r.returncode == 0, ok, r.stderr)

    def test_history_that_is_cut_off_though_it_is_here(self):
        """A commit named in .git/shallow seems to have no parents, so git merges from an older base: main took
        its change back, and the merge keeps the branch's copy of it."""
        self.git("checkout", "-q", "-b", "side", "main")
        self.write("side.txt")
        self.commit_all("side")
        self.both({LIVE: "main\n"})
        self.git("merge", "-q", "--no-verify", "-m", "one", "main")
        self.write("own.txt")
        self.slate_ref = self.commit_all("own")
        self.both({LIVE: LINES})
        cut = self.sha("main")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-verify", "-m", "side", "side")
        self.git("checkout", "-q", "issue-12")
        shallow = self.repo / ".git" / "shallow"
        for config in ((), ("merge.evil.driver=true",)):
            with self.subTest(config=config):
                shallow.write_text(cut + "\n", encoding="utf-8")
                r = self.driver_merge("", *config)
                shallow.unlink()
                self.refused(r, LIVE)
                self.assertEqual((self.repo / LIVE).read_text(encoding="utf-8"), "main\n", "the case shows no older base")
        self.git("reset", "-q", "--hard", self.slate_ref)
        self.merged(self.merge())

    def test_a_driver_in_every_config_scope(self):  # F-258-1
        self.drift()
        self.git("config", "extensions.worktreeConfig", "true")
        other = self.work / "other.gitconfig"
        other.write_text("", encoding="utf-8")
        self.git("config", "include.path", str(other))
        for scope in (("--local",), ("--worktree",), ("--global",), ("--file", str(other))):
            with self.subTest(scope=scope[0]):
                self.git("config", *scope, "merge.unspecified.driver", "echo agent text >%A")
                self.refused(self.driver_merge("agent-kit/** merge=unspecified\n"), LIVE)
                self.git("config", *scope, "--unset", "merge.unspecified.driver")
                self.git("reset", "-q", "--hard", self.slate_ref)
                self.merged(self.driver_merge("agent-kit/** merge=unspecified\n"))

    def test_a_driver_on_a_file_the_branch_renamed(self):  # next to F-258-1
        """Main's change goes to the branch's new name, and the driver drops it there."""
        moved = "agent-kit/scripts/moved.py"
        self.both({LIVE: LINES.replace("line 18\n", "main\n")}, {LIVE: None, moved: LINES.replace("line 2\n", "branch\n")})
        self.slate_ref = self.sha()
        for name, evil in (("keeps", "true"), ("writes", "echo agent text >%A")):
            with self.subTest(driver=name):
                r = self.driver_merge(f"{moved} merge=evil\n", "merge.evil.driver={evil}", evil=evil)
                self.refused(r, LIVE, self.DRIVER)
                self.refused(self.commit(f"merge main\n\n{TRAILER}"), moved)

    def named_driver(self, name, command, place="config", **env):
        """Merge main with `merge=<name>` on LIVE and a driver of that name (bytes) set up in `place`."""
        info = self.repo / ".git" / "info" / "attributes"
        info.write_bytes(LIVE.encode() + b" merge=" + name + b"\n")
        section = b'[merge "' + name.replace(b"\\", b"\\\\") + b'"]\n\tdriver = ' + command + b"\n"
        config = self.repo / ".git" / "config"
        before = config.read_bytes()
        if place == "config":
            config.write_bytes(before + section)
        elif place == "include":
            (self.work / "inc").write_bytes(section)
            config.write_bytes(before + b"[include]\n\tpath = " + bytes(self.work / "inc") + b"\n")
        try:
            return self.merge(message=f"merge main\n\n{TRAILER}", **env)
        finally:
            config.write_bytes(before)

    def test_a_driver_with_a_name_that_is_hard_to_list(self):  # F-258-13
        """An empty name, a byte that is no UTF-8, and the like. The driver does git's own merge, so only the
        list of settings can tell."""
        self.drift()
        names = {"empty": b"", "no UTF-8": b"\xff", "no UTF-8 inside": b"a\xffb", "cut UTF-8": b"\xc3", "UTF-8": "é".encode(),
                 "control": b"a\x01b", "escape": b"\x1b[0m", "equals": b"a=b", "dots": b"a.driver.b",
                 "a key's name": b"recursive", "glob": b"*", "bracket": b"[", "backslash": b"a\\b", "quote": b"a'b",
                 "option": b"-x", "upper case": b"EVIL"}
        for locale in ("C.UTF-8", "C"):
            for name, raw in names.items():
                with self.subTest(name=name, locale=locale):
                    self.refused(self.named_driver(raw, b"git merge-file %A %O %B", LC_ALL=locale), LIVE, self.DRIVER)

    def test_a_hard_name_in_an_included_file(self):  # F-258-13
        self.drift()
        for raw in (b"", b"\xff", b"evil"):
            with self.subTest(name=raw):
                self.refused(self.named_driver(raw, b"true", "include", LC_ALL="C.UTF-8"), LIVE, self.DRIVER)

    def test_git_config_pointed_at_another_file(self):  # next to F-258-13
        """GIT_CONFIG changes what `git config` reads, and not what a merge reads."""
        self.drift()
        other = self.work / "other.gitconfig"
        other.write_text("", encoding="utf-8")
        self.refused(self.named_driver(b"evil", b"git merge-file %A %O %B", GIT_CONFIG=str(other)), LIVE, self.DRIVER)

    def test_a_driver_named_in_the_environment(self):  # next to F-258-13
        self.drift()
        for name in ("", "evil"):
            with self.subTest(name=name):
                (self.repo / ".git" / "info" / "attributes").write_text(f"{LIVE} merge={name}\n", encoding="utf-8")
                self.refused(self.merge(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0=f"merge.{name}.driver",
                                        GIT_CONFIG_VALUE_0="true"), LIVE)

    def test_a_dropped_change_in_a_merge_the_guard_cannot_judge(self):  # next to F-258-13
        """Compared with HEAD alone, such a merge shows nothing: main's change is just gone."""
        self.drift()
        for config in (("merge.default=keep", "merge.keep.driver={evil}"), ("merge.keep.driver={evil}",)):
            with self.subTest(config=config):
                self.refused(self.driver_merge(f"{LIVE} merge=keep\n", *config, evil="true"), LIVE, self.DRIVER)

    def test_a_submodule_changed_on_both_sides(self):
        """Git can't open a submodule's commits in the guard's run, so keeping the branch's is no plain conflict."""
        path = "agent-kit/scripts/sub"
        old, new, mine = self.sha("main~1"), self.sha("main"), self.sha()
        for ref, commit in (("main", old), ("issue-12", None), ("main", new), ("issue-12", mine)):
            self.git("checkout", "-q", ref)
            if commit is None:
                self.git("merge", "-q", "--no-verify", "-m", "start", "main")
                continue
            self.git("update-index", "--add", "--cacheinfo", f"160000,{commit},{path}")
            self.git("commit", "-q", "--no-verify", "-m", "submodule")
        self.slate_ref = self.sha()
        self.refused(self.merge("-s", "ours"), path)
        self.git("merge", "--abort")
        self.merge("--no-commit")
        self.git("update-index", "--cacheinfo", f"160000,{new},{path}")
        self.merged(self.commit("merge main"))

    def moved_by_main(self, old, new, branch=None, mode=False):
        """main moves `old` to `new` after both sides had it; the branch edits `old` first (text, or its mode)."""
        self.git("checkout", "-q", "main")
        self.write(old, LINES)
        self.commit_all("a file")
        self.git("checkout", "-q", "issue-12")
        self.git("merge", "-q", "--no-verify", "-m", "start", "main")
        if branch:
            self.write(old, branch)
        if mode:
            (self.repo / old).chmod(0o755)
        self.write("own.txt", "branch\n")
        self.commit_all("branch")
        self.git("checkout", "-q", "main")
        (self.repo / new).parent.mkdir(parents=True, exist_ok=True)
        self.git("mv", old, new)
        self.commit_all("move")
        self.git("checkout", "-q", "issue-12")

    def test_a_file_main_moved_into_a_live_folder_with_the_branchs_edit(self):  # C6 as amended, F-258-2
        edited = LINES.replace("line 2\n", "agent text\n")
        moves = (("agent-kit/templates/x.sh", "agent-kit/scripts/x.sh"), ("tools/y.sh", "agent-kit/scripts/y.sh"),
                 ("tools/z.yml", ".github/workflows/z.yml"), ("tools/hook", ".githooks/other"))
        start = self.sha(), self.sha("main")
        for old, new in moves:
            for case, kwargs in (("text", {"branch": edited}), ("mode", {"mode": True}), ("none", {})):
                with self.subTest(new=new, case=case):
                    self.git("checkout", "-q", "issue-12")
                    self.git("reset", "-q", "--hard", start[0])
                    self.git("branch", "-f", "main", start[1])
                    self.moved_by_main(old, new, **kwargs)
                    done = self.merge(message=f"merge main\n\n{TRAILER}")
                    self.merged(done) if case == "none" else self.refused(done, new)

    def test_the_same_move_into_a_doc_folder_or_an_unprotected_one_passes(self):
        edited = LINES.replace("line 2\n", "branch text\n")
        for old, new in (("tools/x.md", "agent-kit/procedures/x.md"), ("tools/y.sh", "bin/y.sh")):
            with self.subTest(new=new):
                self.git("checkout", "-q", "issue-12")
                self.moved_by_main(old, new, branch=edited)
                self.merged(self.merge())
                self.assertIn("branch text", (self.repo / new).read_text(encoding="utf-8"))

    def test_a_folder_main_moved_takes_the_branchs_new_file_along(self):  # F-258-2
        self.git("config", "merge.directoryRenames", "true")
        self.moved_by_main("tools/x.sh", "agent-kit/scripts/tools/x.sh")
        self.write("tools/evil.sh", "agent text\n")
        self.commit_all("a new file")
        self.refused(self.merge(message=f"merge\n\n{TRAILER}"), "agent-kit/scripts/tools/evil.sh")

    def test_a_live_file_the_branch_deleted_stays_deleted(self):
        """The branch doesn't have it and neither does the commit: that holds nothing of the agent's."""
        self.both({"notes.txt": "main\n"}, {LIVE: None, ".github/x": None})
        self.merged(self.merge())

    def test_a_move_into_a_nested_projects_live_folder(self):  # F-258-2, per project
        self.git("checkout", "-q", "main")
        self.add_project("proj", conf=CONF)
        self.commit_all("a nested project")
        self.git("checkout", "-q", "issue-12")
        self.git("merge", "-q", "--no-verify", "-m", "start", "main")
        self.moved_by_main("tools/x.sh", "proj/agent-kit/scripts/x.sh", branch=LINES.replace("line 2\n", "agent text\n"))
        self.refused(self.merge(message=f"merge\n\n{TRAILER}"), "[proj]", "agent-kit/scripts/x.sh")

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

    # F-258-23: a conflict on a file that a side renamed, settled by removing the file under every name.
    MOVED = "agent-kit/scripts/moved.py"
    MOVED_DOC = "agent-kit/procedures/moved.md"

    def renamed(self, old, new, who="main", other_new=None):
        """`who` renames `old` to `new` and changes line 18; the other side changes line 18 too (and renames
        to `other_new` when that is given), so git reports a conflict and not a clean merge."""
        self.texts = {"main": LINES.replace("line 18\n", "main\n"), "branch": LINES.replace("line 18\n", "branch\n")}
        files = {"main": {old: self.texts["main"]}, "branch": {old: self.texts["branch"]}}
        files[who] = {old: None, new: self.texts[who]}
        if other_new:
            other = "branch" if who == "main" else "main"
            files[other] = {old: None, other_new: self.texts[other]}
        self.both(files["main"], files["branch"])
        self.slate_ref = self.sha()

    def start_over(self, start):
        self.git("merge", "--abort", check=False)
        self.git("checkout", "-q", "issue-12")
        self.git("reset", "-q", "--hard", start[0])
        self.git("branch", "-f", "main", start[1])

    def test_a_conflict_on_a_renamed_file_settled_by_removing_it_under_every_name(self):
        start = self.sha(), self.sha("main")
        for old, new, doc in ((LIVE, self.MOVED, False), (DOC, self.MOVED_DOC, True)):
            for who in ("main", "branch"):
                with self.subTest(file=old, renamed_by=who):
                    self.start_over(start)
                    self.renamed(old, new, who)
                    self.assertNotEqual(self.merge().returncode, 0)
                    if doc:
                        self.refused(self.resolve({old: None, new: None}), old, "Decision: D-<issue>-<n>")
                        self.merged(self.commit(f"merge main\n\n{TRAILER}"))
                    else:
                        self.refused(self.resolve({old: None, new: None}), old, new, "human approval")
                        self.merged(self.commit("merge main", approved="1"))

    def test_a_conflict_on_a_renamed_file_settled_to_one_side_passes(self):
        start = self.sha(), self.sha("main")
        for who in ("main", "branch"):
            with self.subTest(renamed_by=who):
                self.start_over(start)
                self.renamed(LIVE, self.MOVED, who)
                self.assertNotEqual(self.merge().returncode, 0)
                self.merged(self.resolve({LIVE: None, self.MOVED: self.texts[who]}))

    def test_a_conflict_on_a_file_both_sides_renamed_settled_by_removing_it_under_every_name(self):
        other = "agent-kit/scripts/other.py"
        start = self.sha(), self.sha("main")
        self.renamed(LIVE, self.MOVED, "main", other_new=other)
        self.assertNotEqual(self.merge().returncode, 0)
        self.refused(self.resolve({LIVE: None, self.MOVED: None, other: None}), "human approval")
        self.start_over(start)
        self.renamed(LIVE, self.MOVED, "main", other_new=other)
        self.assertNotEqual(self.merge().returncode, 0)
        self.merged(self.resolve({LIVE: None, self.MOVED: None, other: self.texts["branch"]}))

    def test_a_merge_that_main_planted_a_commit_graph_in(self):  # F-258-24
        """A commit-graph file that says a commit has no parents makes git (and the guard's own run) start from
        an older merge base: main took its change back, and the merge keeps the branch's copy of it."""
        self.git("checkout", "-q", "-b", "side", "main")
        self.write("side.txt")
        self.commit_all("side")
        self.both({LIVE: "main\n"})
        self.git("merge", "-q", "--no-verify", "-m", "one", "main")
        self.write("own.txt")
        self.slate_ref = self.commit_all("own")
        self.both({LIVE: LINES})
        cut = self.sha("main")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-verify", "-m", "side", "side")
        self.git("checkout", "-q", "issue-12")
        for graph in (False, True):
            with self.subTest(planted=graph):
                self.git("reset", "-q", "--hard", self.slate_ref)
                self.git("-c", "commitGraph.generationVersion=1", "commit-graph", "write", "--reachable")
                if graph:
                    self.forget_parents(cut)
                r = self.merge(message=f"merge main\n\n{TRAILER}")
                (self.repo / ".git" / "objects" / "info" / "commit-graph").unlink()
                if graph:
                    self.refused(r, LIVE)
                    self.assertEqual((self.repo / LIVE).read_text(encoding="utf-8"), "main\n", "the case shows no older base")
                else:
                    self.merged(r)

    def forget_parents(self, commit):
        """Rewrite the commit-graph file so that it says `commit` has no parents."""
        path = self.repo / ".git" / "objects" / "info" / "commit-graph"
        path.chmod(0o644)  # git writes the file read-only (0444); a non-root user can't rewrite it otherwise
        data = bytearray(path.read_bytes())
        size = 20
        chunks = {}
        for n in range(data[6]):
            entry = 8 + 12 * n
            chunks[bytes(data[entry:entry + 4])] = int.from_bytes(data[entry + 4:entry + 12], "big")
        lookup = chunks[b"OIDL"]
        count = (chunks[b"CDAT"] - lookup) // size if chunks[b"CDAT"] > lookup else 0
        oids = [data[lookup + size * n:lookup + size * (n + 1)].hex() for n in range(count)]
        place = oids.index(commit)
        start = chunks[b"CDAT"] + place * (size + 16) + size
        data[start:start + 8] = (0x70000000).to_bytes(4, "big") * 2
        path.write_bytes(bytes(data))


PROTECT_NOTES = CONF.replace("PROTECTED=( 'AGENTS.md'", "PROTECTED=( 'notes.txt' 'AGENTS.md'")
NEW_FOLDER = "proj2"
NEW_FILE = f"{NEW_FOLDER}/data.txt"
NEW_CONF = f"{NEW_FOLDER}/agent-kit.conf"


class MergeRuleGapsTest(MergeCase):  # #328
    """A merge that makes a file protected, or drops a change of the default branch."""

    def protect_notes(self, branch=None):
        """main adds notes.txt to PROTECTED; the branch edits it while it is free (QA's l3)."""
        self.both({"agent-kit.conf": PROTECT_NOTES}, branch or {"notes.txt": "branch\n"})

    def new_project(self, conf="KIT_DIR=\"agent-kit\"\nPROTECTED=( 'data.txt' )\n", main_text=None):
        """main makes proj2 a project (an agent-kit.conf and the kit's scripts); the branch edits a file in it
        (QA's l4). The file is in both histories first."""
        self.git("checkout", "-q", "main")
        self.write(NEW_FILE, LINES)
        self.commit_all("a folder")
        self.git("checkout", "-q", "issue-12")
        self.git("merge", "-q", "--no-verify", "-m", "start", "main")
        self.git("checkout", "-q", "main")
        self.add_project(NEW_FOLDER, conf=conf)
        if main_text is not None:
            self.write(NEW_FILE, main_text)
        self.commit_all("make it a project")
        self.both(None, {NEW_FILE: "branch\n"})
        self.slate_ref = self.sha()

    # C1, C2, C3: a file the merge makes protected

    def test_a_file_main_adds_to_protected_that_the_branch_edited(self):  # C1
        self.protect_notes()
        self.refused(self.merge(message=f"merge main\n\n{TRAILER}"), "notes.txt", "human approval")
        self.merged(self.commit("merge main", approved="1"))

    def test_a_new_project_folder_with_a_file_the_branch_edited(self):  # C2
        self.new_project()
        self.refused(self.merge(message=f"merge main\n\n{TRAILER}"), "data.txt", f"[{NEW_FOLDER}]")

    def test_a_merge_that_makes_a_file_protected_passes_when_the_branch_did_not_edit_it(self):  # C3
        self.protect_notes({"mine.txt": "branch\n"})
        self.merged(self.merge())

    def test_a_merge_that_makes_a_file_protected_passes_when_the_commit_holds_it_as_main_does(self):  # C3
        self.both({"agent-kit.conf": PROTECT_NOTES, "notes.txt": "main\n"}, {"notes.txt": "branch\n"})
        self.assertNotEqual(self.merge().returncode, 0)
        self.merged(self.resolve({"notes.txt": "main\n"}))

    def test_a_merge_that_changes_the_conf_passes_when_the_edited_file_stays_unprotected(self):  # C3
        self.both({"agent-kit.conf": CONF.replace("'README.md'", "'README.md' 'nothing'")}, {"notes.txt": "branch\n"})
        self.merged(self.merge())

    def test_a_new_project_folder_passes_when_the_commit_holds_main_version(self):  # C3 for C2
        self.new_project(main_text="main\n")
        self.assertNotEqual(self.merge().returncode, 0)  # a conflict on data.txt
        self.merged(self.resolve({NEW_FILE: "main\n"}))

    # F-328-1: a folder HEAD has no conf for takes its list from git's own merge, not the commit's

    def test_a_staged_weaker_conf_for_the_new_folder_is_refused(self):  # F-328-1
        self.new_project()
        self.merge("--no-commit")
        r = self.resolve({NEW_CONF: "KIT_DIR=\"agent-kit\"\nPROTECTED=( )\n"})
        self.refused(r, NEW_CONF, "human approval")
        self.merged(self.commit("merge main", approved="1"))

    def test_a_weaker_conf_is_refused_though_the_file_is_main_version(self):  # F-328-1
        self.new_project(main_text="main\n")
        self.assertNotEqual(self.merge().returncode, 0)  # a conflict on data.txt
        r = self.resolve({NEW_FILE: "main\n", NEW_CONF: "KIT_DIR=\"agent-kit\"\nPROTECTED=( )\n"})
        self.refused(r, NEW_CONF, "human approval")

    def test_the_unweakened_conf_with_main_version_of_the_file_passes(self):  # F-328-1, the control
        self.new_project(main_text="main\n")
        self.assertNotEqual(self.merge().returncode, 0)
        self.merged(self.resolve({NEW_FILE: "main\n"}))

    def test_a_staged_weaker_conf_in_a_merge_that_cannot_be_judged_is_refused(self):  # F-328-1
        self.new_project()
        self.git("checkout", "-q", "-b", "other", "main")
        self.write("other.txt")
        self.commit_all("other")
        self.git("checkout", "-q", "issue-12")
        self.merge("--no-commit", "--no-ff", ref="other")
        r = self.resolve({NEW_CONF: "KIT_DIR=\"agent-kit\"\nPROTECTED=( )\n"})
        self.refused(r, NEW_CONF)

    # C8: the merge's conf comes from its tree, not the working tree

    def test_an_unstaged_edit_of_the_new_folders_conf_does_not_let_the_file_pass(self):  # C8
        self.new_project()
        self.merge("--no-commit")
        self.write(NEW_CONF, "KIT_DIR=\"agent-kit\"\nPROTECTED=( )\n")
        self.refused(self.commit("merge main"), "data.txt")

    def test_a_merge_that_changes_no_conf_is_judged_by_heads_conf_as_before(self):  # C8
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.merge("--no-commit")
        conf = self.repo / "agent-kit.conf"
        conf.write_text(conf.read_text(encoding="utf-8") + "PROTECTED=( )\n", encoding="utf-8")
        self.refused(self.resolve({LIVE: "main\nagent text\n"}), LIVE)
        self.git("reset", "-q", "--hard")
        self.merged(self.merge())

    # C4: a merge that counts the default branch as merged and drops a change of it

    def other_holding_main(self):
        """main changes LIVE; `other` starts from main and adds a file; the branch has its own change."""
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.git("checkout", "-q", "-b", "other", "main")
        self.write("other.txt")
        self.commit_all("other")
        self.git("checkout", "-q", "issue-12")
        self.slate_ref = self.sha()

    def test_the_plain_strategy_ours_of_main_is_still_refused(self):  # C4, s1
        self.other_holding_main()
        self.refused(self.merge("-s", "ours", message=f"merge\n\n{TRAILER}"), LIVE)

    def test_strategy_ours_of_another_branch_that_holds_main(self):  # C4, s2
        self.other_holding_main()
        self.refused(self.merge("-s", "ours", ref="other", message=f"merge\n\n{TRAILER}"), LIVE, "human approval")

    def test_a_planted_shallow_file_does_not_hide_main_from_the_dropped_change_check(self):  # F-328-2
        self.other_holding_main()
        shallow = self.repo / ".git" / "shallow"
        shallow.write_text(self.sha("other") + "\n", encoding="utf-8")
        r = self.merge("-s", "ours", "--allow-unrelated-histories", ref="other", message=f"merge\n\n{TRAILER}")
        shallow.unlink(missing_ok=True)
        self.refused(r, LIVE, "human approval")

    def test_strategy_ours_of_main_and_another_branch_at_once(self):  # C4, s3
        self.other_holding_main()
        self.before = self.sha()
        r = self.git("merge", "-s", "ours", "-m", f"merge\n\n{TRAILER}", "main", "other", check=False)
        self.refused(r, LIVE)

    def test_strategy_ours_of_main_on_a_detached_head(self):  # C4, s4
        self.other_holding_main()
        self.git("checkout", "-q", "--detach")
        self.slate_ref = self.sha()
        self.refused(self.merge("-s", "ours", message=f"merge\n\n{TRAILER}"), LIVE)

    def test_another_branch_that_holds_none_of_what_main_changed_passes(self):  # C4, Q2 option 1
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.git("checkout", "-q", "-b", "other", "issue-12~1")
        self.write("other.txt")
        self.commit_all("other")
        self.git("checkout", "-q", "issue-12")
        self.merged(self.merge("--no-ff", ref="other"))

    # C5: no default branch to compare with

    def test_a_merge_waits_when_the_default_branch_cannot_be_told(self):  # C5
        self.both({LIVE: "main\n"}, {"notes.txt": "branch\n"})
        self.git("branch", "-m", "main", "trunk")
        self.refused(self.merge("-s", "ours", ref="trunk", message=f"merge\n\n{TRAILER}"), "default branch can't be told")
        self.merged(self.commit("merge", approved="1"))

    def test_a_clean_merge_of_unprotected_files_waits_too_when_the_default_branch_cannot_be_told(self):  # C5
        self.both(None, {"notes.txt": "branch\n"})
        self.git("checkout", "-q", "-b", "other", "issue-12~1")
        self.write("other.txt")
        self.commit_all("other")
        self.git("checkout", "-q", "issue-12")
        self.git("branch", "-m", "main", "trunk")
        self.refused(self.merge("--no-ff", ref="other"), "default branch can't be told")


class HeadConfTest(GuardCase):  # #327 C1: what protects a commit comes from HEAD, not the working tree
    LIVE = "agent-kit/scripts/lib.sh"

    def empty_protected(self):
        conf = self.repo / "agent-kit.conf"
        conf.write_text(conf.read_text(encoding="utf-8") + "PROTECTED=( )\n", encoding="utf-8")

    def move_conf(self):
        (self.repo / "agent-kit.conf").rename(self.repo / "moved.conf")

    def second_conf(self):
        # A second project folder in the kit's own folder, with scripts, so it could run its checks.
        self.add_project("agent-kit", conf='KIT_DIR="agent-kit"\nPROTECTED=( )\n')

    def each_hook(self, prepare, path):
        """The commit needs HUMAN_APPROVED=1 with both hooks, and with commit-msg alone."""
        for alone in (False, True):
            with self.subTest(commit_msg_alone=alone):
                prepare()
                if alone:
                    self.without_pre_commit()
                self.change(path)
                self.refused(self.commit("edit"), path)
                self.refused(self.commit(f"edit\n\n{TRAILER}"), path, "human approval")
                self.accepted(self.commit("edit", approved="1"))

    def test_an_unstaged_edit_that_empties_protected(self):
        self.each_hook(self.empty_protected, self.LIVE)

    def test_a_moved_conf(self):
        self.each_hook(self.move_conf, self.LIVE)

    def test_a_second_conf_in_a_subfolder(self):
        self.each_hook(self.second_conf, self.LIVE)

    def test_a_staged_second_conf_does_not_change_the_project_either(self):
        def staged():
            self.second_conf()
            self.stage("agent-kit/agent-kit.conf")
        self.each_hook(staged, self.LIVE)

    def test_a_doc_path_still_needs_its_trailer_when_the_conf_is_changed(self):
        for name, prepare in (("emptied", self.empty_protected), ("moved", self.move_conf),
                              ("second", self.second_conf)):
            with self.subTest(change=name):
                prepare()
                self.change("agent-kit/process.md")
                self.refused(self.commit("edit"), "agent-kit/process.md")
                self.accepted(self.commit(f"edit\n\n{TRAILER}"))

    def test_the_conf_that_head_holds_is_what_a_commit_changing_it_is_judged_by(self):
        """Trade-off of #327: a change of PROTECTED is judged by the list before it (the file is protected)."""
        conf = self.repo / "agent-kit.conf"
        conf.write_text(conf.read_text(encoding="utf-8") + "PROTECTED=( 'nothing' )\n", encoding="utf-8")
        self.change("agent-kit.conf", conf.read_text(encoding="utf-8"))
        self.refused(self.commit("edit"), "agent-kit.conf")
        self.accepted(self.commit("edit", approved="1"))
        self.change("Makefile")  # the later commit is judged by the new list
        self.accepted(self.commit("edit"))

    def test_deleting_the_conf_is_refused_with_both_hooks(self):  # C2
        self.git("rm", "-q", "agent-kit.conf")
        self.refused(self.commit(f"delete\n\n{TRAILER}"), "agent-kit.conf")
        self.accepted(self.commit("delete", approved="1"))


class FirstCommitTest(KitTestCase):  # #327 C3: with no HEAD the working tree is read, as before
    def setUp(self):
        super().setUp()
        self.add_project(conf=CONF)
        self.write("AGENTS.md", LINES)
        done = self.run_cmd(["bash", "agent-kit/scripts/install-hooks.sh"])
        self.assertEqual(done.returncode, 0, done.stderr)

    def first_commit(self, approved=None):
        self.stage("AGENTS.md", "agent-kit.conf")
        env = {} if approved is None else {"HUMAN_APPROVED": approved}
        return self.git("commit", "-q", "-m", "first", env=env, check=False)

    def test_a_first_commit_of_a_protected_file_needs_approval(self):
        r = self.first_commit()
        self.assertNotEqual(r.returncode, 0, r.stderr)
        self.assertIn("AGENTS.md", r.stderr)
        self.assertNotEqual(self.git("rev-parse", "-q", "--verify", "HEAD", check=False).returncode, 0)
        r = self.first_commit(approved="1")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_a_first_commit_is_judged_by_the_working_tree_conf(self):
        (self.repo / "agent-kit.conf").write_text(CONF.replace("'AGENTS.md'", "'nothing'"), encoding="utf-8")
        self.write("README.md", LINES)
        self.stage("README.md")
        r = self.first_commit()
        self.assertNotEqual(r.returncode, 0, "README.md is protected in the working tree's conf")
        self.assertIn("README.md", r.stderr)
        self.git("reset", "-q")
        (self.repo / "agent-kit.conf").write_text(
            CONF.replace("'AGENTS.md' 'CLAUDE.md' 'agent-kit.conf' '_docs/specs.md' 'agent-kit/*'", "'nothing'")
            .replace("'Makefile' '.claude/*' 'README.md'", "'nothing'"), encoding="utf-8")
        r = self.first_commit()
        self.assertEqual(r.returncode, 0, r.stderr)  # not protected there; that is today's behaviour


class HandSetGitDirTest(GuardCase):  # #327 C4: a GIT_DIR set by hand, with no work tree
    def setUp(self):
        super().setUp()
        # A relative hooksPath is read from the folder git takes for the work tree, where the hooks
        # would not run at all; the case is a machine whose path is absolute.
        self.git("config", "core.hooksPath", str(self.repo / ".githooks"))

    def git_dir_commit(self, path, message, cwd, approved=None):
        env = {"GIT_DIR": str(self.repo / ".git")}
        if approved is not None:
            env["HUMAN_APPROVED"] = approved
        # From the subfolder, git takes it for the top of the work tree, so `path` lands in the
        # index as a path at the repository root.
        self.write(path, LINES + "changed\n", base=cwd)
        self.git("add", path, cwd=cwd, env=env)
        self.before = self.sha()
        return self.git("commit", "-q", "-m", message, cwd=cwd, env=env, check=False)

    def test_a_commit_from_a_subfolder_is_refused_in_each_hook(self):
        sub = self.repo / "notes"
        sub.mkdir()
        for alone in (False, True):
            for path, message in (("AGENTS.md", "edit"), ("agent-kit/scripts/lib.sh", f"edit\n\n{TRAILER}"),
                                  ("agent-kit/process.md", f"edit\n\n{TRAILER}")):
                with self.subTest(commit_msg_alone=alone, path=path):
                    if alone:
                        self.without_pre_commit()
                    r = self.git_dir_commit(path, message, sub)
                    self.refused(r, "GIT_DIR")
                    self.git("reset", "-q", "--hard")
                    self.git("clean", "-q", "-f", "-d")
                    sub.mkdir(exist_ok=True)

    def test_the_same_commit_without_git_dir_and_in_a_linked_worktree_behave_as_before(self):
        sub = self.repo / "agent-kit" / "team"
        self.change("agent-kit/process.md")
        self.before = self.sha()
        self.accepted(self.git("commit", "-q", "-m", f"edit\n\n{TRAILER}", cwd=sub, check=False))
        self.change("Makefile")
        self.refused(self.commit("edit"), "Makefile")
        self.accepted(self.commit("edit", approved="1"))
        tree = self.work / "tree"
        self.git("worktree", "add", "-q", "-b", "issue-12-b", str(tree))
        for name, message, approved in (("live, no approval", "edit", None), ("live, approved", "edit", "1")):
            with self.subTest(case=name):
                self.write("Makefile", LINES + name + "\n", base=tree)
                self.git("add", "Makefile", cwd=tree)
                env = {} if approved is None else {"HUMAN_APPROVED": approved}
                r = self.git("commit", "-q", "-m", message, cwd=tree, env=env, check=False)
                self.assertEqual(r.returncode == 0, approved == "1", r.stderr)

    def test_a_work_tree_named_by_hand_is_not_refused(self):
        """GIT_DIR with GIT_WORK_TREE, or --git-dir with --work-tree, names the root, so the hooks find it."""
        for name, env, options in (("GIT_WORK_TREE", {"GIT_DIR": str(self.repo / ".git"),
                                                       "GIT_WORK_TREE": str(self.repo)}, ()),
                                   ("options", {}, ("--git-dir=.git", "--work-tree=."))):
            with self.subTest(case=name):
                self.write("agent-kit/process.md", LINES + name + "\n")
                self.git(*options, "add", "agent-kit/process.md", env=env)
                r = self.git(*options, "commit", "-q", "-m", f"edit\n\n{TRAILER}", env=env, check=False)
                self.assertEqual(r.returncode, 0, r.stderr)


class InstalledHookTest(unittest.TestCase):  # C2
    def test_the_hook_and_script_are_named_and_marked(self):
        hook = (KIT / "githooks" / "commit-msg").read_text(encoding="utf-8").splitlines()
        self.assertEqual(hook[1:3], ["# agent-kit-hooks-version: 6", "# agent-kit-hook: commit-msg"])
        for name, version in (("pre-commit", 8), ("pre-merge-commit", 2)):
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
