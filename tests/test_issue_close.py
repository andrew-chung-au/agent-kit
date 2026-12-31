"""Tests for issue-close.sh and the `make issue-close` target (issue #119).

No network and no real GitHub: a fake `gh` is first on PATH. It logs every call as one JSON
line and answers from a config file. No test closes a real issue. Every refusal asserts the
exit code, the message, and that no close call was made.

The script runs in a throwaway git repository under .scratch/ (#257 C6): a bare `origin`, an
`issue-7` branch merged into `main` with a merge commit and pushed, and `issue-7` checked out.
The Close comments' `Merge commit:` line names that merge commit. Each refusal of the close
check (a modified file, an untracked file, an unknown merge commit, one off the default
branch, a branch commit after the merge) gets its own copy of the repository.

Exit codes: 0 closed; 1 gh failed on the close; 2 bad N or REASON (no gh run); 4 refused or
could not check.
"""
from __future__ import annotations

import json
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from fake_gh_rest import FAKE_GH, rest_config
from kit_repo import build_env, new_workdir

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "agent-kit"
sys.path.insert(0, str(KIT / "scripts"))
import github_api  # noqa: E402

_hash_spec = importlib.util.spec_from_file_location("kit_issue_hash", KIT / "scripts" / "issue-hash.py")
issue_hash = importlib.util.module_from_spec(_hash_spec)
_hash_spec.loader.exec_module(issue_hash)

GH_REPO = github_api.conf_repo(str(REPO / "agent-kit.conf"))  # the repository the scripts name
SCRIPT = KIT / "scripts" / "issue-close.sh"

OWNER = "the-owner"
OTHER = "someone-else"

HEX_QA = "abc1234"
HEX_MERGE = "def5678"

# The body every fixture carries unless a test gives its own. An approved issue with no
# tier label needs an owner `PM:` comment naming this body's hash (issue #219, C1).
BODY = "Groomed issue body for the close gate tests.\n"

# Timestamps increase with the number, so tests can order comments.
def close_call(number: int, reason: str) -> list:
    return ["api", f"repos/{GH_REPO}/issues/{number}", "--method", "PATCH", "-f", "state=closed",
            "-f", f"state_reason={reason}"]


def at(n: int) -> str:
    return f"2026-11-03T10:{n:02d}:00Z"


def comment(body: str, n: int, login: str = OWNER) -> dict:
    return {"author": {"login": login}, "body": body, "createdAt": at(n)}


def engineer(n: int = 1, login: str = OWNER) -> dict:
    return comment(f"Engineer: built it, commit 1a2b3c4 on branch x\nVerify: PASS", n, login)


def pm_record(tier="standard", body: str = BODY, n: int = 0, login: str = OWNER, digest=None) -> dict:
    """An owner `PM:` comment with the body's hash and, unless tier is None, a proposal.

    digest=False leaves the `Body sha256:` line out; a string overrides the computed hash,
    so a test can record a body that no longer matches.
    """
    lines = ["PM: groomed the issue"]
    if tier is not None:
        lines.append(f"Proposed tier: {tier}")
    if digest is not False:
        value = issue_hash.body_digest(body) if digest is None else digest
        lines.append(f"Body sha256: {value}")
    return comment("\n".join(lines), n, login)


def qa_pass(n: int, login: str = OWNER, commit: str = HEX_QA) -> dict:
    return comment(f"QA: PASS\n\nChecked commit {commit}. Every criterion met.", n, login)


def qa_fail(n: int, login: str = OWNER) -> dict:
    return comment("QA: FAIL\n\nCriterion 3 fails.", n, login)


def close_comment(n: int, login: str = OWNER, qa: str = HEX_QA, extra: str = "", skip: str = "",
                  waived=()) -> dict:
    lines = [f"QA PASS commit: {qa}", f"Merge commit: {HEX_MERGE}", "Verify: PASS",
             "Summary: _session-summaries/x.md"]
    lines += [f"Waived: {gate}" for gate in waived]
    if extra:
        lines.append(extra)
    lines = [ln for ln in lines if not (skip and ln.startswith(skip))]
    return comment("Orchestrator: closing.\n" + "\n".join(lines), n, login)


def ruling(n: int, waivers=(), login: str = OWNER, human: bool = True, extra: str = "") -> dict:
    """An owner `Orchestrator: Ruling` comment (#197): the `Human ruled:` line and `Waiver:` lines.

    `human=False` leaves the `Human ruled:` line out, so read_rulings refuses the comment.
    """
    lines = ["Orchestrator: Ruling"]
    if human:
        lines.append("Human ruled: 2026-12-07")
    lines += [f"Waiver: {gate} - the human judged QA done" for gate in waivers]
    if extra:
        lines.append(extra)
    return comment("\n".join(lines), n, login)


def issue(comments, labels=("approved",), state="OPEN", author=OWNER, body=BODY, record=True) -> str:
    comments = list(comments)
    # Every groomed issue has an owner PM: hash record (#219, C1). Add the Standard one the
    # default approved fixtures need, unless the fixture already has a PM: comment or a
    # tier label settles the tier (C1: any tier label reads no proposal).
    if (record and "approved" in labels and not any(name.startswith("tier:") for name in labels)
            and not any(isinstance(c.get("body"), str) and c["body"].startswith("PM:") for c in comments)):
        comments.insert(0, pm_record("standard", body))
    # settings.read_rulings (the waiver parser #218 reuses) needs the issue number.
    return json.dumps({"number": 7, "state": state, "labels": [{"name": n} for n in labels],
                       "author": {"login": author}, "body": body, "comments": comments})


STANDARD = [engineer(1), qa_pass(2), close_comment(3)]
HEAVY = [engineer(1), qa_pass(2), qa_pass(3), close_comment(4)]
LIGHT = [comment("Engineer: done.\nchanged: x\ntier-check: PASS for light (3 changed lines since abc).", 1),
         comment("Orchestrator: closing.\nMerge commit: def5678\nVerify: PASS\nSummary: s.md\n"
                 "Human approved diff: yes", 2)]
NOT_PLANNED = [comment("Orchestrator: Close as not planned\nHuman approved closure: 2026-11-03\n"
                       "Backlog review: _session-summaries/review.md", 1)]


GIT_ID = ["-c", "user.name=Close Test", "-c", "user.email=close-test@example.invalid",
          "-c", "commit.gpgsign=false", "-c", "core.hooksPath=.git/no-hooks"]


def git(cwd: Path, env: dict, *args) -> str:
    return subprocess.run(["git", *GIT_ID, *args], cwd=str(cwd), env=env, check=True,
                          capture_output=True, text=True).stdout.strip()


def git_fixture(root: Path, env: dict, conf_lines=()) -> tuple[Path, str]:
    """A project with `issue-7` merged into `main` by a merge commit, pushed to a bare
    origin, and `issue-7` checked out. Returns the project folder and the merge commit.
    `conf_lines` go into agent-kit.conf before the first commit, so the tree stays clean."""
    root.mkdir(parents=True, exist_ok=True)
    origin, proj = root / "origin.git", root / "proj"
    git(root, env, "init", "-q", "--bare", "-b", "main", str(origin))
    git(root, env, "init", "-q", "-b", "main", str(proj))
    text = f'GITHUB_REPO="{GH_REPO}"\n' + "".join(f"{line}\n" for line in conf_lines)
    (proj / "agent-kit.conf").write_text(text, encoding="utf-8")
    (proj / ".gitignore").write_text(".scratch/\n", encoding="utf-8")
    # The make tests reach the kit through an `agent-kit` link that git must not see.
    (proj / ".git" / "info" / "exclude").write_text("agent-kit\n", encoding="utf-8")
    (proj / "agent-kit").symlink_to(KIT)
    git(proj, env, "add", "agent-kit.conf", ".gitignore")
    git(proj, env, "commit", "-q", "-m", "start")
    git(proj, env, "remote", "add", "origin", str(origin))
    git(proj, env, "push", "-q", "origin", "main")
    git(proj, env, "checkout", "-q", "-b", "issue-7")
    (proj / "work.txt").write_text("the issue's work\n", encoding="utf-8")
    git(proj, env, "add", "work.txt")
    git(proj, env, "commit", "-q", "-m", "work")
    git(proj, env, "checkout", "-q", "main")
    git(proj, env, "merge", "-q", "--no-ff", "-m", "Merge issue-7", "issue-7")
    merge = git(proj, env, "rev-parse", "HEAD")
    git(proj, env, "push", "-q", "origin", "main")
    git(proj, env, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    git(proj, env, "checkout", "-q", "issue-7")
    return proj, merge


class CloseBase(unittest.TestCase):
    def setUp(self):
        self.work = new_workdir(prefix="close-")
        self.addCleanup(shutil.rmtree, self.work, ignore_errors=True)
        self.ghdir = self.work / "gh-bin"
        self.ghdir.mkdir()
        gh = self.ghdir / "gh"
        gh.write_text(FAKE_GH, encoding="utf-8")
        gh.chmod(0o755)
        self.env = build_env(self.work)
        self.env["PATH"] = f"{self.ghdir}{os.pathsep}{self.env['PATH']}"
        self.proj, self.merge = git_fixture(self.work, self.env)
        self.project_merges = {}
        self.config()

    def config(self, view=None, merge=None, **overrides):
        view = view if view is not None else issue(STANDARD)
        config = rest_config(view.replace(HEX_MERGE, merge or self.merge))
        config.update({"repo_view": {"stdout": json.dumps({"owner": {"login": OWNER}})},
                       "close": {"stdout": "{}"}})
        config.update(overrides)
        (self.ghdir / "config.json").write_text(json.dumps(config), encoding="utf-8")
        (self.ghdir / "calls.log").unlink(missing_ok=True)

    def calls(self):
        log = self.ghdir / "calls.log"
        return [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []

    def closes(self):
        return [c for c in self.calls() if "--method" in c and c[c.index("--method") + 1] == "PATCH"]

    def run_script(self, *args, env=None, cwd=None, script=None):
        return subprocess.run(["bash", str(script or SCRIPT), *args], cwd=str(cwd or self.proj),
                              env=env or self.env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    def project(self, *lines):
        """A throwaway project under .scratch/ with these extra agent-kit.conf lines (#219 C3).

        It gets its own git fixture, with the lines in the first commit, so the close check
        (#257 C6) sees a clean tree on `issue-7` whose merge commit is the one its comment names.
        """
        folder, merge = git_fixture(self.work / f"project-{len(self.project_merges) + 1}",
                                    self.env, conf_lines=lines)
        self.project_merges[folder] = merge
        return folder

    def assert_refused(self, done, fragment, code=4):
        self.assertEqual(done.returncode, code, done.stderr)
        self.assertEqual(done.stdout, "")
        self.assertIn(fragment, done.stderr)
        self.assertIn("nothing was closed", done.stderr)
        self.assertEqual(self.closes(), [], "a close call was made")

    def refuse_view(self, comments, fragment, labels=("approved",), state="OPEN", reason=None,
                    body=BODY, record=True, cwd=None):
        self.config(view=issue(comments, labels=labels, state=state, body=body, record=record),
                    merge=self.project_merges.get(cwd))
        args = ["7"] + ([reason] if reason else [])
        self.assert_refused(self.run_script(*args, cwd=cwd), fragment)

    def close_ok(self, comments, labels=("approved",), reason=None, body=BODY, record=True, cwd=None):
        self.config(view=issue(comments, labels=labels, body=body, record=record),
                    merge=self.project_merges.get(cwd))
        args = ["7"] + ([reason] if reason else [])
        done = self.run_script(*args, cwd=cwd)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stderr, "")
        return done


class SuccessTest(CloseBase):
    def test_standard(self):
        done = self.close_ok(STANDARD)
        self.assertEqual(done.stdout, "issue-close: closed issue 7 (completed)\n")
        self.assertEqual(self.calls(), [
            ["api", f"repos/{GH_REPO}/issues/7"],
            ["api", f"repos/{GH_REPO}/issues/7/comments?per_page=100&page=1"],
            ["api", f"repos/{GH_REPO}"],
            close_call(7, "completed")])

    def test_heavy(self):
        self.close_ok(HEAVY, labels=("approved", "tier:heavy"))
        self.assertEqual(len(self.closes()), 1)

    def test_light(self):
        self.close_ok(LIGHT, labels=("approved", "tier:light"))
        self.assertEqual(self.closes(), [close_call(7, "completed")])

    def test_not_planned_needs_no_label(self):
        done = self.close_ok(NOT_PLANNED, labels=(), reason="not-planned")
        self.assertEqual(done.stdout, "issue-close: closed issue 7 (not-planned)\n")
        self.assertEqual(self.closes(), [close_call(7, "not_planned")])

    def test_explicit_completed_reason(self):
        self.close_ok(STANDARD, reason="completed")

    def test_pass_at_the_same_time_as_the_engineer_comment_counts_as_after(self):
        self.close_ok([engineer(1), qa_pass(1), close_comment(2)])

    def test_pass_before_an_engineer_comment_without_a_commit_still_counts(self):
        self.close_ok([engineer(1), qa_pass(2), comment("Engineer: a note, no commit here.", 3), close_comment(4)])

    def test_a_later_pass_after_an_earlier_fail(self):
        self.close_ok([engineer(1), qa_fail(2), qa_pass(3), close_comment(4)])

    def test_highest_tier_label_wins(self):
        self.refuse_view(STANDARD, "needs 2 owner QA PASS", labels=("approved", "tier:light", "tier:heavy"))


class ArgumentTest(CloseBase):
    def test_bad_numbers_never_run_gh(self):
        for value in ("", "0123", "12 34", "1;x", "$(x)", "1234567890", "abc", "0", "-1", "1 2"):
            with self.subTest(n=value):
                (self.ghdir / "calls.log").unlink(missing_ok=True)
                done = self.run_script(value)
                self.assertEqual(done.returncode, 2)
                self.assertIn("N must", done.stderr)
                self.assertEqual(self.calls(), [])

    def test_bad_reason_never_runs_gh(self):
        for value in ("planned", "Completed", "not planned", "completed;x", "", "$(x)", "all"):
            with self.subTest(reason=value):
                (self.ghdir / "calls.log").unlink(missing_ok=True)
                done = self.run_script("7", value)
                self.assertEqual(done.returncode, 2)
                self.assertIn("REASON must be", done.stderr)
                self.assertEqual(self.calls(), [])

    def test_wrong_argument_count(self):
        for args in ((), ("1", "completed", "x")):
            done = self.run_script(*args)
            self.assertEqual(done.returncode, 2)
            self.assertIn("Usage", done.stderr)
            self.assertEqual(self.calls(), [])


class FailClosedTest(CloseBase):
    def test_gh_missing(self):
        env = dict(self.env)
        folder = self.work / "no-gh"
        folder.mkdir()
        for tool in ("python3", "bash", "head", "base64", "tr", "wc", "dirname", "cat"):
            found = shutil.which(tool)
            if found:
                os.symlink(found, folder / tool)
        env["PATH"] = str(folder)
        done = self.run_script("7", env=env)
        self.assert_refused(done, "gh was not found")

    def test_gh_view_fails(self):
        self.config(issue_view={"exit": 1})
        self.assert_refused(self.run_script("7"), "cannot read issue 7")

    def test_repo_view_fails(self):
        self.config(repo_view={"exit": 1})
        self.assert_refused(self.run_script("7"), "cannot read the repository owner")

    def test_empty_and_malformed_output(self):
        # Not a JSON object: the REST read itself fails. An object without the fields: the check cannot tell.
        for text in ("", "not json", "[]", "null", "{}", '{"state": "open"}'):
            with self.subTest(text=text):
                self.config(view=text)
                fragment = ("cannot tell whether issue 7 may be closed" if text.startswith("{")
                            else "cannot read issue 7")
                self.assert_refused(self.run_script("7"), fragment)

    def test_missing_fields(self):
        base = json.loads(issue(STANDARD))
        for field in ("state", "labels", "author"):
            with self.subTest(field=field):
                broken = dict(base)
                del broken[field]
                self.config(view=json.dumps(broken))
                self.assert_refused(self.run_script("7"), "cannot tell")

    def test_the_comments_cannot_be_read(self):
        # With `gh issue view` the comments were a field of the issue; over the REST API they are
        # a separate read, and a failed or malformed one refuses the close the same way.
        for name, comments in (("fails", {"exit": 1}), ("prints nothing", {"stdout": ""}),
                               ("not json", {"stdout": "oops"}), ("an object", {"stdout": "{}"}),
                               ("a comment is text", {"stdout": '["x"]'})):
            with self.subTest(name=name):
                self.config(comments=comments)
                self.assert_refused(self.run_script("7"), "cannot read issue 7")

    def test_malformed_comment_entry(self):
        self.config(view=issue([{"body": "QA: PASS"}]))
        self.assert_refused(self.run_script("7"), "cannot tell")

    def test_empty_owner(self):
        self.config(repo_view={"stdout": json.dumps({"owner": {"login": ""}})})
        self.assert_refused(self.run_script("7"), "cannot tell")

    def test_close_fails(self):
        self.config(close={"exit": 1})
        done = self.run_script("7")
        self.assertEqual(done.returncode, 1)
        self.assertIn("gh issue close failed", done.stderr)
        self.assertEqual(len(self.closes()), 1, "no retry")


class RefusalTest(CloseBase):
    def test_already_closed(self):
        self.refuse_view(STANDARD, "not open", state="CLOSED")

    def test_missing_approved_label(self):
        self.refuse_view(STANDARD, "approved label", labels=())
        self.refuse_view(STANDARD, "approved label", labels=("tier:heavy",))

    def test_light_needs_approved_label(self):
        self.refuse_view(LIGHT, "approved label", labels=("tier:light",))

    def test_no_qa_pass(self):
        self.refuse_view([engineer(1), close_comment(2)], "no owner QA comment")

    def test_qa_pass_from_a_non_owner_is_ignored(self):
        self.refuse_view([engineer(1), qa_pass(2, login=OTHER), close_comment(3)], "no owner QA comment")

    def test_latest_verdict_fail_even_after_an_earlier_pass(self):
        self.refuse_view([engineer(1), qa_pass(2), qa_fail(3), close_comment(4)], "latest owner QA verdict is FAIL")

    def test_a_fail_from_a_non_owner_does_not_block(self):
        self.close_ok([engineer(1), qa_pass(2), qa_fail(3, login=OTHER), close_comment(4)])

    def test_pass_older_than_an_all_digit_short_sha_commit_comment(self):
        # QA on #119 at 3af2c57: "commit 1234567" was not read as a commit, so the floor
        # stayed low and the stale PASS closed the issue.
        later = comment("Engineer: fix, commit 1234567", 3)
        self.refuse_view([engineer(1), qa_pass(2), later, close_comment(4)], "found 0")

    def test_not_pass_and_did_not_pass_are_no_verdict(self):
        for first in ("QA: NOT PASS", "QA: did not PASS", "QA: no PASS yet", "QA:PASS", "QA: passed"):
            with self.subTest(first=first):
                self.refuse_view([engineer(1), comment(first + "\n\nChecked abc1234.", 2), close_comment(3)],
                                 "no owner QA comment with a PASS verdict")

    def test_a_pass_comment_with_more_on_the_first_line_still_counts(self):
        self.close_ok([engineer(1), comment("QA: PASS (launch 1 of 1)\n\nChecked abc1234.", 2), close_comment(3)])

    def test_deleted_account_comments_are_skipped_not_blocking(self):
        ghost = {"author": None, "body": "QA: FAIL\n\nfrom a deleted account", "createdAt": at(3)}
        self.close_ok([engineer(1), qa_pass(2), ghost, close_comment(4)])

    def test_deleted_account_pass_does_not_count(self):
        ghost = {"author": None, "body": "QA: PASS\n\nChecked abc1234.", "createdAt": at(2)}
        self.refuse_view([engineer(1), ghost, close_comment(3)], "no owner QA comment")

    def test_deleted_issue_author_is_not_blocking(self):
        view = json.loads(issue(STANDARD))
        view["author"] = None
        self.config(view=json.dumps(view))
        self.assertEqual(self.run_script("7").returncode, 0)

    def test_large_comment_history_is_read_from_stdin(self):
        # QA on #119: over about 128 KB as one argument gave "Argument list too long".
        filler = [comment("Engineer: notes\n" + "x" * 4000, n) for n in range(1, 60)]
        view = issue([engineer(0)] + filler + [qa_pass(70), close_comment(71)])
        self.assertGreater(len(view), 200_000)
        self.config(view=view)
        done = self.run_script("7")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(self.closes()), 1)

    def test_pass_and_fail_in_one_first_line_is_fail(self):
        both = comment("QA: PASS and FAIL mixed up", 2)
        self.refuse_view([engineer(1), both, close_comment(3)], "FAIL")

    def test_pass_older_than_the_last_engineer_commit_comment(self):
        self.refuse_view([engineer(1), qa_pass(2), engineer(3), close_comment(4)], "found 0")

    def test_heavy_needs_two_passes(self):
        self.refuse_view(STANDARD, "needs 2 owner QA PASS comment(s)", labels=("approved", "tier:heavy"))

    def test_heavy_second_pass_must_be_after_the_engineer_comment(self):
        self.refuse_view([qa_pass(1), engineer(2), qa_pass(3), close_comment(4)], "found 1",
                         labels=("approved", "tier:heavy"))

    def test_heavy_passes_from_a_non_owner_do_not_count(self):
        self.refuse_view([engineer(1), qa_pass(2), qa_pass(3, login=OTHER), close_comment(4)], "found 1",
                         labels=("approved", "tier:heavy"))

    def test_no_close_comment(self):
        self.refuse_view([engineer(1), qa_pass(2)], "no owner Orchestrator Close comment")

    def test_close_comment_missing_a_line(self):
        for skip in ("QA PASS commit", "Merge commit", "Verify", "Summary"):
            with self.subTest(skip=skip):
                self.refuse_view([engineer(1), qa_pass(2), close_comment(3, skip=skip)],
                                 "no owner Orchestrator Close comment")

    def test_close_comment_with_bad_hex(self):
        for bad in ("abc12", "XYZ1234", "abc1234x", "A" * 7):
            with self.subTest(bad=bad):
                self.refuse_view([engineer(1), qa_pass(2), close_comment(3, qa=bad)],
                                 "no owner Orchestrator Close comment")

    def test_close_comment_before_the_latest_pass(self):
        self.refuse_view([engineer(1), qa_pass(2), close_comment(3), qa_pass(4)], "no owner Orchestrator Close")

    def test_close_comment_from_a_non_owner_is_ignored(self):
        self.refuse_view([engineer(1), qa_pass(2), close_comment(3, login=OTHER)], "no owner Orchestrator Close")

    def test_qa_pass_commit_must_appear_in_the_pass_comment(self):
        self.refuse_view([engineer(1), qa_pass(2), close_comment(3, qa="0badc0d")], "does not appear")

    def test_a_perfect_close_comment_from_another_account_for_light(self):
        other = [LIGHT[0], dict(LIGHT[1], author={"login": OTHER})]
        self.refuse_view(other, "no owner Orchestrator Close comment", labels=("approved", "tier:light"))

    def test_engineer_comment_from_a_non_owner_does_not_raise_the_floor(self):
        self.close_ok([engineer(1), qa_pass(2), engineer(3, login=OTHER), close_comment(4)])

    def test_light_needs_the_tier_check_line(self):
        no_check = [comment("Engineer: done.", 1), LIGHT[1]]
        self.refuse_view(no_check, "tier-check: PASS", labels=("approved", "tier:light"))

    def test_light_tier_check_from_a_non_owner_is_ignored(self):
        other = [dict(LIGHT[0], author={"login": OTHER}), LIGHT[1]]
        self.refuse_view(other, "tier-check: PASS", labels=("approved", "tier:light"))

    def test_light_needs_the_human_approved_diff_line(self):
        weak = [LIGHT[0], comment("Orchestrator: closing.\nMerge commit: def5678\nVerify: PASS\nSummary: s.md", 2)]
        self.refuse_view(weak, "Human approved diff", labels=("approved", "tier:light"))
        no = [LIGHT[0], dict(LIGHT[1], body=LIGHT[1]["body"].replace("yes", "no"))]
        self.refuse_view(no, "Human approved diff", labels=("approved", "tier:light"))

    def test_light_close_comment_before_the_tier_check_comment(self):
        self.refuse_view([LIGHT[1], dict(LIGHT[0], createdAt=at(5))], "no owner Orchestrator Close",
                         labels=("approved", "tier:light"))

    def test_not_planned_without_the_comment(self):
        self.refuse_view([], "Close as not planned", labels=(), reason="not-planned")
        self.refuse_view(STANDARD, "Close as not planned", reason="not-planned")

    def test_not_planned_comment_from_a_non_owner(self):
        self.refuse_view([dict(NOT_PLANNED[0], author={"login": OTHER})], "Close as not planned",
                         labels=(), reason="not-planned")

    def test_not_planned_needs_both_lines_and_a_real_date(self):
        base = NOT_PLANNED[0]["body"]
        for body in (base.replace("Human approved closure: 2026-11-03\n", ""),
                     base.replace("\nBacklog review: _session-summaries/review.md", ""),
                     base.replace("2026-11-03", "yesterday"),
                     base.replace("Orchestrator: Close as not planned", "Orchestrator: closing")):
            with self.subTest(body=body):
                self.refuse_view([comment(body, 1)], "Close as not planned", labels=(), reason="not-planned")

    def test_not_planned_on_a_closed_issue(self):
        self.refuse_view(NOT_PLANNED, "not open", labels=(), state="CLOSED", reason="not-planned")

    def test_not_planned_does_not_need_qa(self):
        self.close_ok(NOT_PLANNED, labels=("approved",), reason="not-planned")


class ProposalTierTest(CloseBase):
    """#219 C1 and C2: the PM's proposal for the current body's hash raises the tier."""

    def test_a_heavy_proposal_for_the_body_needs_two_passes(self):
        record = pm_record("heavy")
        self.refuse_view([record, engineer(2), qa_pass(3), close_comment(4)],
                         "needs 2 owner QA PASS")
        self.close_ok([record, engineer(2), qa_pass(3), qa_pass(4), close_comment(5)])

    def test_a_later_standard_proposal_for_the_same_hash_does_not_lower_it(self):
        comments = [pm_record("heavy", n=0), pm_record("standard", n=1),
                    engineer(2), qa_pass(3), close_comment(4)]
        self.refuse_view(comments, "needs 2 owner QA PASS")

    def test_a_tier_label_wins_over_a_heavy_proposal(self):
        self.close_ok([pm_record("heavy"), engineer(2), qa_pass(3), close_comment(4)],
                      labels=("approved", "tier:standard"))

    def test_a_light_proposal_needs_one_pass(self):
        self.close_ok([pm_record("light"), engineer(2), qa_pass(3), close_comment(4)])

    def test_a_proposal_outside_the_first_owner_pm_record_changes_nothing(self):
        cases = {
            "another account": (BODY, pm_record("heavy", n=1, login=OTHER)),
            "null author": (BODY, dict(pm_record("heavy", n=1), author=None)),
            "orchestrator": (BODY, comment("Orchestrator: note\nProposed tier: heavy", 1)),
            "the body": (BODY + "\nProposed tier: heavy\n", None),
        }
        for name, (body, extra) in cases.items():
            with self.subTest(name=name):
                comments = [pm_record("standard", body=body)]
                if extra is not None:
                    comments.append(extra)
                comments += [engineer(2), qa_pass(3), close_comment(4)]
                self.close_ok(comments, body=body)

    def test_the_digest_matches_body_digest_on_crlf_and_non_ascii_bodies(self):
        for body in ("line one\r\nline two\r\n", "café — naïve ☃\n"):
            with self.subTest(body=body):
                self.close_ok([pm_record("standard", body=body), engineer(2), qa_pass(3), close_comment(4)],
                              body=body)

    def test_a_crlf_proposal_is_read_for_heavy_and_standard(self):
        for tier in ("heavy", "standard"):
            with self.subTest(line_ending="CRLF", tier=tier):
                record = pm_record(tier)
                record["body"] = record["body"].replace("\n", "\r\n")
                comments = [record, engineer(2), qa_pass(3), close_comment(4)]
                if tier == "heavy":
                    self.refuse_view(comments, "needs 2 owner QA PASS")
                else:
                    self.close_ok(comments)

    def test_a_bare_cr_heavy_proposal_is_not_dropped(self):
        record = pm_record("heavy")
        record["body"] = record["body"].replace("\n", "\r")
        self.refuse_view([record, engineer(2), qa_pass(3), close_comment(4)], "needs 2 owner QA PASS")


APPROVED_BODY = "The approved text, before the body point.\n"
BETWEEN_BODY = "The text after the first of two body points.\n"


def continued_record(tier, n: int, point: str = "D-7-1", body: str = BODY) -> dict:
    """An owner `PM:` hash record of a body point's edit (#242): a `Continued:` line and, unless
    tier is None, a proposal."""
    lines = ["PM: body point", f"Continued: {point}"] + ([f"Proposed tier: {tier}"] if tier else [])
    return comment("\n".join(lines + [f"Body sha256: {issue_hash.body_digest(body)}"]), n)


class ContinuedTierTest(CloseBase):
    """#325 C6: a `Continued:` record never lowers the tier below the approved record's."""

    HEAVY_RECORD = pm_record("heavy", body=APPROVED_BODY, n=0)
    ONE_PASS = [engineer(5), qa_pass(6), close_comment(7)]

    def test_an_approved_heavy_record_keeps_two_passes(self):
        cases = {
            "a Continued record that says standard": [self.HEAVY_RECORD, continued_record("standard", 1)],
            "a Continued record with no tier line": [self.HEAVY_RECORD, continued_record(None, 1)],
            "then a record without Continued that says standard": [
                self.HEAVY_RECORD, continued_record("standard", 1), pm_record("standard", n=2)],
            "no tier line, then a record without Continued that says standard": [
                self.HEAVY_RECORD, continued_record(None, 1), pm_record("standard", n=2)],
            "two edits in a row, both standard, the first approved in between": [
                self.HEAVY_RECORD, continued_record("standard", 1, body=BETWEEN_BODY),
                pm_record("standard", body=BETWEEN_BODY, n=2), continued_record("standard", 3, point="D-7-2")],
        }
        for name, comments in cases.items():
            with self.subTest(case=name):
                self.refuse_view(comments + self.ONE_PASS, "needs 2 owner QA PASS")

    def test_the_same_result_as_today(self):
        cases = {
            "a Standard record, then a Continued record that says heavy": (
                [pm_record("standard", body=APPROVED_BODY), continued_record("heavy", 1)], ("approved",)),
            "a Continued record with no approved record before it": (
                [continued_record("standard", 1)], ("approved",)),
            "a tier:heavy label": ([self.HEAVY_RECORD, continued_record("standard", 1)], ("approved", "tier:heavy")),
        }
        for name, (comments, labels) in cases.items():
            with self.subTest(case=name):
                self.refuse_view(comments + self.ONE_PASS, "needs 2 owner QA PASS", labels=labels)

    def test_closed_after_one_pass(self):
        self.close_ok([pm_record("standard", body=APPROVED_BODY), continued_record("standard", 1)] + self.ONE_PASS)
        self.close_ok([self.HEAVY_RECORD, continued_record("standard", 1)] + self.ONE_PASS,
                      labels=("approved", "tier:standard"))

    def test_a_malformed_tier_line_on_the_approved_record_is_refused(self):
        self.refuse_view([pm_record("hevy", body=APPROVED_BODY), continued_record("standard", 1)] + self.ONE_PASS,
                         "the first owner PM: comment for the approved record's hash has 'Proposed tier: hevy'")

    def test_without_a_continued_line_the_tier_reads_as_today(self):
        # A record of an earlier hash with a Continued: line doesn't count: the current one has none.
        self.close_ok([self.HEAVY_RECORD, continued_record("heavy", 1, body=BETWEEN_BODY),
                       pm_record("standard", n=2)] + self.ONE_PASS)


class UnprovenTierTest(CloseBase):
    """#219 C3: no owner PM: comment names the body's hash, so CLOSE_UNPROVEN_TIER decides."""

    STALE = "a" * 64

    def stale_record(self):
        return pm_record("heavy", digest=self.STALE)

    def test_an_unmatched_body_refuses_by_default(self):
        folder = self.project()
        self.refuse_view([self.stale_record(), engineer(2), qa_pass(3), close_comment(4)],
                         "CLOSE_UNPROVEN_TIER", cwd=folder)

    def test_an_unmatched_body_refuses_with_refuse(self):
        folder = self.project("CLOSE_UNPROVEN_TIER=refuse")
        self.refuse_view([self.stale_record(), engineer(2), qa_pass(3), close_comment(4)],
                         "CLOSE_UNPROVEN_TIER", cwd=folder)

    def test_an_unmatched_body_closes_as_standard_with_standard(self):
        folder = self.project("CLOSE_UNPROVEN_TIER=standard")
        self.close_ok([self.stale_record(), engineer(2), qa_pass(3), close_comment(4)], cwd=folder)

    def test_no_pm_comment_at_all_follows_the_setting(self):
        for setting in (None, "CLOSE_UNPROVEN_TIER=refuse"):
            with self.subTest(setting=setting):
                folder = self.project(*([setting] if setting else []))
                self.refuse_view([engineer(2), qa_pass(3), close_comment(4)], "CLOSE_UNPROVEN_TIER",
                                 record=False, cwd=folder)
        folder = self.project("CLOSE_UNPROVEN_TIER=standard")
        self.close_ok([engineer(2), qa_pass(3), close_comment(4)], record=False, cwd=folder)

    def test_a_tier_label_never_reads_the_conf(self):
        # CLOSE_UNPROVEN_TIER=heavy would make read_settings refuse, but a tier: label settles
        # the tier and the checker must not read the conf.
        folder = self.project("CLOSE_UNPROVEN_TIER=heavy")
        self.close_ok([self.stale_record(), engineer(2), qa_pass(3), close_comment(4)],
                      labels=("approved", "tier:standard"), cwd=folder)


class CannotTellTierTest(CloseBase):
    """#219 C4: each way of being unable to tell the tier refuses with nothing closed."""

    STALE = "b" * 64

    def test_a_malformed_proposal_refuses(self):
        # The exact-line rule (pm.md, Tier line; D-287-2 q1=A): the value is exactly light,
        # standard or heavy, alone on its line. A wrong value, an empty one, or anything after
        # the word on the same line (a period or a reason) refuses.
        for value in ("Heavy", "heavily", "standardx", "heavy.", "",
                      "heavy. It changes the closing gate.", "standard. It changes the closing gate."):
            with self.subTest(value=value):
                self.refuse_view([pm_record(value), engineer(2), qa_pass(3), close_comment(4)],
                                 "Proposed tier")

    def test_a_settings_refusal_is_passed_on(self):
        folder = self.project("CLOSE_UNPROVEN_TIER=heavy")
        stale = pm_record("heavy", digest=self.STALE)
        self.refuse_view([stale, engineer(2), qa_pass(3), close_comment(4)],
                         "CLOSE_UNPROVEN_TIER has 'heavy'", cwd=folder)

    def test_a_settings_import_failure_refuses(self):
        scripts = self.work / "scripts"
        shutil.copytree(KIT / "scripts", scripts, ignore=shutil.ignore_patterns("__pycache__"))
        (scripts / "settings.py").write_text("raise RuntimeError('settings unavailable')\n", encoding="utf-8")
        folder = self.project()
        self.config(view=issue([pm_record("heavy", digest=self.STALE), engineer(2), qa_pass(3),
                                close_comment(4)]))
        done = self.run_script("7", cwd=folder, script=scripts / "issue-close.sh")
        self.assert_refused(done, "cannot tell")

    def test_a_non_text_body_cannot_tell(self):
        for body in (123, ["x"], {"a": 1}):
            with self.subTest(body=body):
                self.refuse_view([engineer(2), qa_pass(3), close_comment(4)], "cannot tell",
                                 body=body, record=False)


class WaiverTest(CloseBase):
    """#218 C1 and C2: a counted waiver lets a named gate pass; the timing decides counting."""

    def test_heavy_label_closes_with_one_pass_and_the_second_launch_waiver(self):
        self.close_ok([engineer(1), qa_pass(2), ruling(3, ["heavy-second-qa"]),
                       close_comment(4, waived=["heavy-second-qa"])],
                      labels=("approved", "tier:heavy"))

    def test_heavy_label_without_the_waiver_is_refused(self):
        self.refuse_view([engineer(1), qa_pass(2), close_comment(3)], "needs 2 owner QA PASS",
                         labels=("approved", "tier:heavy"))
        self.refuse_view([engineer(1), qa_pass(2), close_comment(3)],
                         "no `Waived: heavy-second-qa` line", labels=("approved", "tier:heavy"))

    def test_a_heavy_proposal_gets_the_same_gate(self):
        record = pm_record("heavy")
        self.close_ok([record, engineer(2), qa_pass(3), ruling(4, ["heavy-second-qa"]),
                       close_comment(5, waived=["heavy-second-qa"])])
        self.refuse_view([record, engineer(2), qa_pass(3), close_comment(4)], "needs 2 owner QA PASS")

    def test_a_commit_after_the_pass_closes_with_the_recheck_waiver(self):
        self.close_ok([engineer(1), qa_pass(2), engineer(3), ruling(4, ["qa-recheck"]),
                       close_comment(5, waived=["qa-recheck"])])

    def test_recheck_waiver_needs_an_engineer_commit_after_the_fail(self):
        self.refuse_view([engineer(1), qa_pass(2), qa_fail(3), ruling(4, ["qa-recheck"]),
                          close_comment(5, waived=["qa-recheck"])],
                         "no owner Engineer commit comment follows it")

    def test_no_owner_pass_is_refused_even_with_both_waivers(self):
        self.refuse_view([engineer(1), ruling(2, ["heavy-second-qa", "qa-recheck"]),
                          close_comment(3, waived=["heavy-second-qa", "qa-recheck"])],
                         "no owner QA comment with a PASS verdict",
                         labels=("approved", "tier:heavy"))

    def test_a_waiver_older_than_the_last_engineer_comment_does_not_count(self):
        # Standard re-check: the waiver is written before the last commit it would excuse.
        self.refuse_view([engineer(1), qa_pass(2), ruling(3, ["qa-recheck"]), engineer(4),
                          close_comment(5, waived=["qa-recheck"])],
                         "no counted `Waiver: qa-recheck")

    def test_a_waiver_followed_by_a_new_fail_does_not_count(self):
        self.refuse_view([engineer(1), qa_pass(2), ruling(3, ["qa-recheck"]), engineer(4),
                          qa_fail(5), engineer(6), close_comment(7, waived=["qa-recheck"])],
                         "no counted `Waiver: qa-recheck")

    def test_a_waiver_at_the_same_time_as_the_latest_verdict_counts(self):
        # Heavy second launch: the ruling ties the latest (only) PASS, and a tie counts.
        self.close_ok([engineer(1), qa_pass(2), ruling(2, ["heavy-second-qa"]),
                       close_comment(3, waived=["heavy-second-qa"])],
                      labels=("approved", "tier:heavy"))

    def test_a_ruling_from_another_account_does_not_count(self):
        self.refuse_view([engineer(1), qa_pass(2), ruling(3, ["heavy-second-qa"], login=OTHER),
                          close_comment(4, waived=["heavy-second-qa"])],
                         "no counted `Waiver: heavy-second-qa", labels=("approved", "tier:heavy"))

    def test_a_ruling_from_a_deleted_account_does_not_count(self):
        ghost = dict(ruling(3, ["heavy-second-qa"]), author=None)
        self.refuse_view([engineer(1), qa_pass(2), ghost,
                          close_comment(4, waived=["heavy-second-qa"])],
                         "no counted `Waiver: heavy-second-qa", labels=("approved", "tier:heavy"))


class WaiverRefusalTest(CloseBase):
    """#218 C3: every wrong `Waived:` line or waiver refuses with nothing closed."""

    def test_a_named_gate_without_a_counted_waiver(self):
        self.refuse_view([engineer(1), qa_pass(2), close_comment(3, waived=["heavy-second-qa"])],
                         "no counted `Waiver: heavy-second-qa", labels=("approved", "tier:heavy"))

    def test_a_named_gate_the_project_does_not_allow(self):
        for gate in ("approved", "protected-files", "push", "tier:heavy"):
            with self.subTest(gate=gate):
                self.refuse_view([engineer(1), qa_pass(2), close_comment(3, waived=[gate])],
                                 "WAIVABLE_GATES")

    def test_an_unneeded_second_launch_waiver_is_refused(self):
        self.refuse_view([engineer(1), qa_pass(2), close_comment(3, waived=["heavy-second-qa"])],
                         "did not need that waiver")

    def test_an_unneeded_recheck_waiver_is_refused(self):
        self.refuse_view([engineer(1), qa_pass(2), close_comment(3, waived=["qa-recheck"])],
                         "did not need that waiver")

    def test_a_waived_line_on_a_light_close_is_refused(self):
        close = comment("Orchestrator: closing.\nMerge commit: def5678\nVerify: PASS\n"
                        "Summary: s.md\nHuman approved diff: yes\nWaived: qa-recheck", 2)
        self.refuse_view([LIGHT[0], close], "a Light close has no QA gate",
                         labels=("approved", "tier:light"))

    def test_a_waived_line_on_a_not_planned_close_is_refused(self):
        body = NOT_PLANNED[0]["body"] + "\nWaived: qa-recheck"
        self.refuse_view([comment(body, 1)], "a not-planned close has no QA gate",
                         labels=(), reason="not-planned")

    def test_a_security_gate_waiver_in_the_ruling_is_refused(self):
        for gate in ("approved", "protected-files", "push"):
            with self.subTest(gate=gate):
                self.refuse_view([engineer(1), qa_pass(2), ruling(3, [gate]),
                                  close_comment(4, waived=["heavy-second-qa"])],
                                 "not a gate that can be waived", labels=("approved", "tier:heavy"))

    def test_a_ruling_without_human_ruled_is_refused(self):
        self.refuse_view([engineer(1), qa_pass(2), ruling(3, ["heavy-second-qa"], human=False),
                          close_comment(4, waived=["heavy-second-qa"])],
                         "needs a `Human ruled:", labels=("approved", "tier:heavy"))

    def test_a_waiver_with_no_reason_is_refused(self):
        empty = ruling(3, ["heavy-second-qa"]).copy()
        empty["body"] = empty["body"].replace("Waiver: heavy-second-qa - the human judged QA done",
                                              "Waiver: heavy-second-qa - ")
        self.refuse_view([engineer(1), qa_pass(2), empty,
                          close_comment(4, waived=["heavy-second-qa"])],
                         "gives no reason", labels=("approved", "tier:heavy"))


class WaiverSettingsTest(CloseBase):
    """#218 C1 and C3: the project's WAIVABLE_GATES decides which gates may be waived."""

    def heavy(self, gate):
        return [engineer(1), qa_pass(2), ruling(3, [gate]), close_comment(4, waived=[gate])]

    def recheck(self, gate):
        return [engineer(1), qa_pass(2), engineer(3), ruling(4, [gate]),
                close_comment(5, waived=[gate])]

    def test_only_the_second_launch_allowed_refuses_the_recheck(self):
        folder = self.project("WAIVABLE_GATES=heavy-second-qa")
        self.refuse_view(self.recheck("qa-recheck"), "cannot be waived here", cwd=folder)

    def test_none_refuses_both_gates(self):
        folder = self.project("WAIVABLE_GATES=none")
        self.refuse_view(self.heavy("heavy-second-qa"), "cannot be waived here", cwd=folder,
                         labels=("approved", "tier:heavy"))
        self.refuse_view(self.recheck("qa-recheck"), "cannot be waived here", cwd=folder)

    def test_the_reason_names_the_setting_and_its_value(self):
        folder = self.project("WAIVABLE_GATES=heavy-second-qa")
        self.refuse_view(self.recheck("qa-recheck"), "WAIVABLE_GATES is 'heavy-second-qa'", cwd=folder)

    def test_an_unproven_tier_is_refused_even_with_both_waivers(self):
        folder = self.project("CLOSE_UNPROVEN_TIER=refuse")
        stale = pm_record("heavy", digest="a" * 64)
        self.refuse_view([stale, engineer(2), qa_pass(3),
                          ruling(4, ["heavy-second-qa", "qa-recheck"]),
                          close_comment(5, waived=["heavy-second-qa", "qa-recheck"])],
                         "CLOSE_UNPROVEN_TIER", cwd=folder)

    def test_an_unknown_conf_line_refuses_a_close_that_needs_a_waiver(self):
        folder = self.project("NOT_A_SETTING=1")
        self.refuse_view(self.heavy("heavy-second-qa"), "unknown setting",
                         labels=("approved", "tier:heavy"), cwd=folder)

    def test_an_unknown_conf_line_does_not_affect_a_close_that_needs_none(self):
        folder = self.project("NOT_A_SETTING=1")
        self.close_ok(STANDARD, labels=("approved", "tier:standard"), cwd=folder)


class WaiverImportTest(CloseBase):
    """#218 C4: a settings.py that fails to import refuses a waiver close, not a plain one."""

    def broken_scripts(self):
        scripts = self.work / "scripts"
        shutil.copytree(KIT / "scripts", scripts, ignore=shutil.ignore_patterns("__pycache__"))
        (scripts / "settings.py").write_text("raise RuntimeError('settings unavailable')\n",
                                             encoding="utf-8")
        return scripts

    def test_a_waiver_path_cannot_tell(self):
        scripts = self.broken_scripts()
        self.config(view=issue([engineer(1), qa_pass(2), ruling(3, ["heavy-second-qa"]),
                                close_comment(4, waived=["heavy-second-qa"])],
                               labels=("approved", "tier:heavy")))
        done = self.run_script("7", script=scripts / "issue-close.sh")
        self.assert_refused(done, "cannot tell")

    def test_a_plain_tier_label_close_never_imports_settings(self):
        scripts = self.broken_scripts()
        self.config(view=issue(STANDARD, labels=("approved", "tier:standard")))
        done = self.run_script("7", script=scripts / "issue-close.sh")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(self.closes()), 1)


class Issue196Test(CloseBase):
    """#218 C5: #196's own history closes by script when the Close comment names the waivers."""

    SECOND = "5e5e5e5"

    def history(self, waived):
        return [comment("PM: Claim\nHuman approved: yes", 0), engineer(1), qa_pass(2),
                engineer(3), qa_pass(4, commit=self.SECOND), qa_fail(5), engineer(6),
                qa_fail(7), engineer(8), ruling(9, ["heavy-second-qa", "qa-recheck"]),
                close_comment(10, qa=self.SECOND, waived=waived)]

    def test_standard_needs_only_the_recheck_waiver(self):
        labels = ("approved", "tier:standard")
        self.close_ok(self.history(["qa-recheck"]), labels=labels)
        self.refuse_view(self.history([]), "no `Waived: qa-recheck` line", labels=labels)

    def test_heavy_needs_both_waivers(self):
        labels = ("approved", "tier:heavy")
        self.close_ok(self.history(["heavy-second-qa", "qa-recheck"]), labels=labels)
        self.refuse_view(self.history(["qa-recheck"]), "no `Waived: heavy-second-qa` line",
                         labels=labels)
        self.refuse_view(self.history(["heavy-second-qa"]), "no `Waived: qa-recheck` line",
                         labels=labels)

    def test_an_unproven_tier_is_refused_even_with_both_lines(self):
        self.refuse_view(self.history(["heavy-second-qa", "qa-recheck"]), "CLOSE_UNPROVEN_TIER")


class WaiverCloseCheckTest(CloseBase):
    """#218 C1: #257's close checks still run after the checker and are never waived."""

    def git(self, *args):
        return git(self.proj, self.env, *args)

    @staticmethod
    def waiver_comments():
        return [engineer(1), qa_pass(2), ruling(3, ["heavy-second-qa"]),
                close_comment(4, waived=["heavy-second-qa"])]

    def test_a_waiver_does_not_excuse_a_dirty_tree(self):
        (self.proj / "work.txt").write_text("changed\n", encoding="utf-8")
        self.refuse_view(self.waiver_comments(), "working tree has uncommitted or untracked files",
                         labels=("approved", "tier:heavy"))

    def test_a_waiver_does_not_excuse_another_branch(self):
        self.git("checkout", "-q", "main")
        self.refuse_view(self.waiver_comments(), "HEAD is not on issue 7's branch",
                         labels=("approved", "tier:heavy"))

    def test_a_waiver_does_not_excuse_a_merge_off_the_default_branch(self):
        self.git("checkout", "-q", "-b", "side", "main")
        (self.proj / "side.txt").write_text("x\n", encoding="utf-8")
        self.git("add", "side.txt")
        self.git("commit", "-q", "-m", "side")
        side = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "issue-7")
        self.config(view=issue(self.waiver_comments(), labels=("approved", "tier:heavy"))
                    .replace(HEX_MERGE, side))
        self.assert_refused(self.run_script("7"), "is not on origin/HEAD (the default branch)")

    def test_a_waiver_does_not_excuse_a_branch_commit_after_the_merge(self):
        (self.proj / "late.md").write_text("a record written after the merge\n", encoding="utf-8")
        self.git("add", "late.md")
        self.git("commit", "-q", "-m", "late record")
        self.refuse_view(self.waiver_comments(), "HEAD is not an ancestor of the Merge commit",
                         labels=("approved", "tier:heavy"))


class PaginationTest(CloseBase):
    """GitHub returns 100 comments at most per page: every page is read before the checks."""

    @staticmethod
    def filler(count):
        return [comment(f"Note {i}", 0) for i in range(count)]

    def comment_pages(self):
        return [c[1].rsplit("&page=", 1)[1] for c in self.calls() if "/comments?" in c[1]]

    def test_evidence_after_the_first_page_counts(self):
        # 253 comments: the Engineer, QA and Close comments are all on page 3.
        self.config(view=issue(self.filler(250) + [engineer(1), qa_pass(2), close_comment(3)]))
        done = self.run_script("7")
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual(self.comment_pages(), ["1", "2", "3"])
        self.assertEqual(len(self.closes()), 1)

    def test_a_fail_on_the_last_page_still_refuses(self):
        self.config(view=issue([engineer(1), qa_pass(2)] + self.filler(198) + [qa_fail(3), close_comment(4)]))
        self.assert_refused(self.run_script("7"), "the latest owner QA verdict is FAIL")
        self.assertEqual(self.comment_pages(), ["1", "2", "3"])

    def test_a_page_that_cannot_be_read_refuses(self):
        # The second page fails: the script must not decide from the first page alone.
        self.config(view=issue(self.filler(150) + STANDARD))
        gh = self.ghdir / "gh"
        gh.write_text(gh.read_text(encoding="utf-8").replace(
            "entry = config.get(kind, {})",
            'entry = config.get(kind, {})\nif query.get("page") == "2" and kind == "comments":\n    sys.exit(1)'),
            encoding="utf-8")
        self.assert_refused(self.run_script("7"), "cannot read issue 7")

    def test_exactly_one_page_of_comments_reads_a_second_empty_page(self):
        self.config(view=issue(self.filler(97) + STANDARD))
        done = self.run_script("7")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.comment_pages(), ["1", "2"])


class CloseCheckTest(CloseBase):
    """#257 C6: nothing left outside the merged pull request."""

    def git(self, *args):
        return git(self.proj, self.env, *args)

    def test_accepted_close_on_the_issue_branch(self):
        self.assertEqual(self.git("branch", "--show-current"), "issue-7")
        done = self.close_ok(STANDARD)
        self.assertEqual(done.stdout, "issue-close: closed issue 7 (completed)\n")

    def test_light_close_runs_the_check_too(self):
        (self.proj / "work.txt").write_text("changed\n", encoding="utf-8")
        self.refuse_view(LIGHT, "working tree has uncommitted or untracked files",
                         labels=("approved", "tier:light"))

    def test_modified_file_refused(self):
        (self.proj / "work.txt").write_text("changed after the merge\n", encoding="utf-8")
        self.refuse_view(STANDARD, "working tree has uncommitted or untracked files")

    def test_untracked_file_refused(self):
        (self.proj / "records.json").write_text("{}\n", encoding="utf-8")
        self.refuse_view(STANDARD, "working tree has uncommitted or untracked files")

    def test_ignored_files_do_not_count(self):
        (self.proj / ".scratch").mkdir()
        (self.proj / ".scratch" / "note.md").write_text("x\n", encoding="utf-8")
        self.close_ok(STANDARD)

    def test_unknown_merge_commit_refused(self):
        view = issue(STANDARD).replace(HEX_MERGE, "0123abc")
        self.config(view=view)
        done = self.run_script("7")
        self.assert_refused(done, "is not a commit in the local repository; run git fetch origin")

    def test_merge_commit_off_the_default_branch_refused(self):
        self.git("checkout", "-q", "-b", "side", "main")
        (self.proj / "side.txt").write_text("x\n", encoding="utf-8")
        self.git("add", "side.txt")
        self.git("commit", "-q", "-m", "side")
        side = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "issue-7")
        self.config(view=issue(STANDARD).replace(HEX_MERGE, side))
        self.assert_refused(self.run_script("7"), "is not on origin/HEAD (the default branch)")

    def test_default_branch_falls_back_to_origin_main(self):
        self.git("symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
        self.close_ok(STANDARD)
        self.git("update-ref", "-d", "refs/remotes/origin/main")
        self.config()
        self.assert_refused(self.run_script("7"), "is not on origin/main (the default branch)")

    def test_branch_commit_after_the_merge_refused(self):
        (self.proj / "late.md").write_text("a record written after the merge\n", encoding="utf-8")
        self.git("add", "late.md")
        self.git("commit", "-q", "-m", "late record")
        self.assert_refused(self.run_script("7"), "HEAD is not an ancestor of the Merge commit")

    # #257 fix round (F-257-4): the HEAD check needs HEAD on the issue's own branch.

    def test_default_branch_refused(self):
        # Local main sits at the merge commit, so HEAD is its ancestor; the branch check refuses.
        self.git("checkout", "-q", "main")
        self.assert_refused(self.run_script("7"), "HEAD is not on issue 7's branch")
        self.assertIn("'main'", self.run_script("7").stderr)

    def test_detached_head_refused(self):
        self.git("checkout", "-q", "--detach", "issue-7")
        self.assert_refused(self.run_script("7"), "HEAD is not on issue 7's branch")

    def test_another_issues_branch_refused(self):
        self.git("checkout", "-q", "-b", "issue-70")
        self.assert_refused(self.run_script("7"), "HEAD is not on issue 7's branch")
        self.git("checkout", "-q", "-b", "issue-8-x", "issue-7")
        self.assert_refused(self.run_script("7"), "HEAD is not on issue 7's branch")

    def test_slugged_and_cloud_branches_accepted(self):
        for branch in ("issue-7-close-check", "claude/session-x"):
            with self.subTest(branch=branch):
                self.git("checkout", "-q", "-b", branch, "issue-7")
                self.close_ok(STANDARD)

    def test_not_planned_closes_in_a_dirty_tree(self):
        (self.proj / "work.txt").write_text("changed\n", encoding="utf-8")
        (self.proj / "untracked.txt").write_text("x\n", encoding="utf-8")
        self.config(view=issue(NOT_PLANNED, labels=()))
        done = self.run_script("7", "not-planned")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.closes(), [close_call(7, "not_planned")])

    def test_refusal_names_no_close_and_the_script_never_fetches(self):
        text = SCRIPT.read_text(encoding="utf-8")
        # Messages (`die N "..."`) may tell the human to fetch; the code never runs it.
        code = [re.sub(r'die [0-9] "[^"]*"', "", line) for line in text.splitlines()
                if not line.lstrip().startswith("#")]
        commands = sorted({m.group(1) for line in code for m in re.finditer(r"\bgit ([a-z-]+)", line)})
        self.assertEqual(commands, ["cat-file", "merge-base", "status"])
        self.assertIn("run git fetch origin", text)


class StaticTest(unittest.TestCase):
    def code(self):
        text = SCRIPT.read_text(encoding="utf-8")
        return [line for line in text.splitlines() if not line.lstrip().startswith("#")]

    def test_gh_is_only_called_in_the_three_allowed_shapes(self):
        found = []
        for line in self.code():
            line = re.sub(r'die [0-9] "[^"]*"', "", line)
            for match in re.finditer(r"\bgh (issue|repo|api|label|pr|auth|run)\b[^)>|]*", line):
                found.append(re.sub(r"\s+2\s*$", "", match.group(0).strip()))
        self.assertEqual(sorted(found), sorted([
            'gh api "repos/$REPO/issues/$number" --method PATCH -f state=closed -f state_reason=not_planned',
            'gh api "repos/$REPO/issues/$number" --method PATCH -f state=closed -f state_reason=completed']))

    def test_nothing_else_is_written(self):
        text = "\n".join(self.code())
        for word in ("--label", "--add-label", "issue edit", "issue reopen", "issue delete",
                     "issue comment", "--body", "eval ", "xargs"):
            self.assertNotIn(word, text)

    def test_the_checker_reuses_the_settings_parser_and_names_no_gate(self):
        # #218 C4: settings.py is the only parser and the only gate list; the checker copies
        # neither. Comments (which document the gates) are already stripped by code().
        code = "\n".join(self.code())
        for definition in ("def read_settings", "def read_rulings", "def read_overrides",
                           "def load_issue"):
            self.assertNotIn(definition, code)
        for gate in ("heavy-second-qa", "qa-recheck"):
            self.assertNotIn(gate, code)

    def test_not_run_by_verify_or_the_hooks(self):
        for path in [KIT / "scripts" / "verify.sh", KIT / "scripts" / "check-staged.sh"]:
            self.assertNotIn("issue-close", path.read_text(encoding="utf-8"))
        for folder in ("githooks", "claude-code/hooks"):
            for path in (KIT / folder).rglob("*"):
                if path.is_file():
                    self.assertNotIn("issue-close", path.read_text(encoding="utf-8", errors="ignore"))


class MakeTargetTest(CloseBase):
    def make(self, *args, in_project=False):
        # in_project: run this repo's Makefile from the throwaway project, whose `agent-kit`
        # link reaches the kit, so the close check reads that project's git state.
        (self.ghdir / "calls.log").unlink(missing_ok=True)
        cwd, extra = (self.proj, ["-f", str(REPO / "Makefile")]) if in_project else (REPO, [])
        return subprocess.run(["make", "--no-print-directory", *extra, *args], cwd=str(cwd), env=self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True)

    def test_runs_the_script(self):
        done = self.make("issue-close", "N=7", in_project=True)
        self.assertEqual((done.returncode, done.stdout), (0, "issue-close: closed issue 7 (completed)\n"), done.stderr)
        self.assertEqual(self.closes(), [close_call(7, "completed")])

    def test_not_planned_reason(self):
        self.config(view=issue(NOT_PLANNED, labels=()))
        done = self.make("issue-close", "N=7", "REASON=not-planned", in_project=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.closes(), [close_call(7, "not_planned")])

    def test_bad_values_are_refused_before_any_shell_or_gh(self):
        for args in (["N=0123"], ["N=12 34"], ["N=1;x"], ["N=$(x)"], ["N=1234567890"], [],
                     ["N=1 2"], ["N=7", "REASON=planned"], ["N=7", "REASON=all"],
                     ["N=7", "REASON=completed;x"], ["N=7", "REASON=not planned"]):
            with self.subTest(args=args):
                done = self.make("issue-close", *args)
                self.assertNotEqual(done.returncode, 0)
                self.assertEqual(done.stdout, "")
                self.assertIn("Usage: make issue-close", done.stderr)
                self.assertEqual(self.calls(), [])

    def assert_injection_refused(self, reason, marker_name):
        marker = self.work / marker_name
        rel = os.path.relpath(marker, REPO)
        done = self.make("issue-close", "N=7", "REASON=" + reason.replace("MARKER", rel))
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(done.stdout, "")
        self.assertIn("Usage: make issue-close", done.stderr)
        self.assertNotIn("INJECTED", done.stdout + done.stderr)
        self.assertEqual(self.calls(), [], "gh was run")
        self.assertFalse(marker.exists(), "an injected command ran")

    def test_injection_through_reason_is_refused(self):
        # QA on #119 at 3af2c57: one valid word let the rest through to make and the shell.
        for name, reason in (
                ("multi-word", "completed not-planned"),
                ("valid word then junk", "completed junk"),
                ("info", "completed $(info INJECTED)"),
                ("shell", "completed $(shell touch MARKER)"),
                ("shell alone", "$(shell touch MARKER)"),
                ("quote and semicolon", 'completed " ; touch MARKER ; "'),
                ("semicolon no space", "completed;touch MARKER"),
                ("backticks", "completed `touch MARKER`"),
                ("dollar paren", "completed $$(touch MARKER)"),
                # A leading space is not tested: make strips it from a command-line
                # assignment, so the value is exactly "completed", which is valid.
                ("trailing space", "completed "),
                ("newline", "completed\ntouch MARKER")):
            with self.subTest(name=name):
                self.assert_injection_refused(reason, f"pwn-{name.replace(' ', '-')}")

    def test_dry_run_passes_reason_from_the_environment_never_expanded(self):
        done = self.make("-n", "issue-close", "N=7", "REASON=not-planned")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('issue-close.sh "7" "$REASON"', done.stdout)
        self.assertEqual(self.calls(), [])

    def test_both_makefiles_share_the_reason_check(self):
        for path in (REPO / "Makefile", KIT / "templates" / "Makefile.github.mk"):
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("issue-reason-ok = $(and $(filter 1,$(words $(1)))", text)
                self.assertIn("$(call issue-reason-ok,$(value REASON))", text)
                self.assertIn('"$$REASON"', text)
                self.assertNotIn('"$(REASON)"', text)

    def test_refused_by_the_script_closes_nothing(self):
        self.config(view=issue([engineer(1)]))
        done = self.make("issue-close", "N=7")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(self.closes(), [])

    def test_listed_in_help_and_in_the_module_template(self):
        self.assertIn("issue-close", self.make("help").stdout)
        module = (KIT / "templates" / "Makefile.github.mk").read_text(encoding="utf-8")
        self.assertIn("issue-close:", module)
        self.assertIn("scripts/issue-close.sh", module)


class DocsTest(unittest.TestCase):
    @staticmethod
    def flat(path):
        return " ".join(path.read_text(encoding="utf-8").split())

    def test_close_layout_names_the_matched_lines(self):
        text = self.flat(KIT / "procedures" / "orchestrator-comments.md")
        for phrase in ("`QA PASS commit: <7 to 40 hex>`", "`Merge commit: <7 to 40 hex>`",
                       "`Verify: <text>`", "`Summary: <path>`", "`Human approved diff: yes`",
                       "`Orchestrator: Close as not planned`", "`Human approved closure: <YYYY-MM-DD>`",
                       "`Backlog review: <path or comment URL>`", "make issue-close"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def close_section(self):
        text = (KIT / "procedures" / "orchestrator-comments.md").read_text(encoding="utf-8")
        return " ".join(text[text.index("## Close"):].split())

    def test_close_states_the_at_or_after_rule(self):
        # #287 C6: close_comment() takes the latest qualifying comment at or after the latest PASS.
        close = self.close_section()
        for phrase in ("`make issue-close` (`scripts/issue-close.sh`) refuses unless",
                       "an owner comment starting `Orchestrator:`, posted at or after the latest owner `QA:` PASS "
                       "(by `createdAt`)",
                       "One posted before a later PASS doesn't count, so post a new one",
                       "When several qualify, the latest counts",
                       "`Human approved diff: yes`, in a comment at or after the `tier-check: PASS` Engineer comment"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, close)

    def test_close_states_the_one_hash_rule(self):
        # line_value(..., HEX) is anchored: nothing may follow the hash on its line.
        close = self.close_section()
        self.assertIn("`QA PASS commit: <7 to 40 hex>` (its text appears in the latest owner `QA:` PASS; not for "
                      "Light) and `Merge commit: <7 to 40 hex>` (the work's pull request's merge commit on the default "
                      "branch) each hold exactly one lowercase hash with nothing after it on the line", close)
        # #294 C7 (D-294-3 q2=A): the rule's code moved to the shared module issue-close.sh imports.
        script = (KIT / "scripts" / "issue_record.py").read_text(encoding="utf-8")
        self.assertIn('HEX = r"[0-9a-f]{7,40}"', script)
        self.assertIn('r")[ \\t]*$", body, re.M)', script)

    def test_close_states_the_ancestor_rule_and_the_records_pull_request(self):
        close = self.close_section()
        self.assertIn("when a record was committed after the work's merge, `Merge commit:` names the records-only "
                      "pull request's merge commit instead: the latest merge commit HEAD is an ancestor of "
                      "(`process.md`, Records-only pull requests)", close)
        self.assertIn("HEAD on the issue branch or a `claude/...` branch, the merge commit present locally (after "
                      "`git fetch origin`) and on the default branch, and HEAD an ancestor of it", close)
        self.assertIn('git merge-base --is-ancestor HEAD "$merge"', SCRIPT.read_text(encoding="utf-8"))

    def test_close_states_the_waived_rules(self):
        close = self.close_section()
        self.assertIn("`Waived: <gate>`: one line per gate the close relied on, only a gate it needed, each backed "
                      "by a counted `Waiver:` (Ruling); never a gate `WAIVABLE_GATES` leaves out, and never on a "
                      "Light or not-planned close", close)

    def test_process_says_still_counts_is_for_readying_not_the_close(self):
        # #287 C7 (D-287-4 A): the doc follows the script's ancestor check.
        text = self.flat(KIT / "process.md")
        self.assertIn("the planning roadmap file still counts for readying, not for the close;", text)
        self.assertIn("A records-only pull request is opened only for a record written after the merge. The human "
                      "merges it before the close (Records-only pull requests).", text)
        self.assertIn("It still waits for the human to merge. The human merges it before the close, and the Close "
                      "comment's `Merge commit:` names its merge commit (`procedures/orchestrator-comments.md`, Close).",
                      text)
        self.assertIn("or a commit on the branch after the merge (Records-only pull requests).", text)

    def test_script_reads_the_labels_the_layout_names(self):
        script = SCRIPT.read_text(encoding="utf-8")
        for label in ("QA PASS commit", "Merge commit", "Verify", "Summary", "Human approved diff",
                      "Human approved closure", "Backlog review", "Close as not planned"):
            with self.subTest(label=label):
                self.assertIn(label, script)

    def test_process_names_the_wrapper_and_forbids_raw_close(self):
        text = self.flat(KIT / "process.md")
        self.assertIn("with `make issue-close N=<number>`", text)
        self.assertIn("never a raw `gh issue close`", text)
        self.assertIn("Editing an issue asks the human", text)
        self.assertNotIn("Editing or closing an issue asks the human", text)

    def test_qa_verdict_line_is_pinned(self):
        self.assertIn("The comment starts with `QA: PASS` or `QA: FAIL`",
                      self.flat(KIT / "team" / "qa-engineer.md"))

    def test_module_header_says_which_wrapper_closes(self):
        text = self.flat(KIT / "templates" / "Makefile.github.mk")
        self.assertIn("Only issue-close can close, one issue", text)

    def test_blueprints_names_the_script_and_target(self):
        text = self.flat(KIT / "blueprints.md")
        self.assertIn("`issue-close`", text)
        self.assertIn("`scripts/issue-close.sh`", text)

    def test_decision_record_is_committed_and_indexed(self):
        self.assertTrue((REPO / "_docs" / "decisions" / "119-issue-close.md").is_file())
        self.assertIn("_docs/decisions/119-issue-close.md", (REPO / "_docs" / "index.md").read_text())


if __name__ == "__main__":
    unittest.main()
