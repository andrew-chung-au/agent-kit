"""Tests for issue-create.sh, issue-comment.sh and the two make targets (issue #44).

No network and no real GitHub. A fake `gh` is first on PATH. It logs every call
as one JSON line, records the standard input it receives, and answers from a
config file, so the refused cases can show that gh was never run and the
successful ones that only the four allowed call shapes were made.

Script tests run in a throwaway project folder under .scratch/ (a copy of the
kit's scripts/, an agent-kit.conf and a .scratch/ folder). Make tests run the
repo's own Makefile in the repo, with their files in a folder under .scratch/.

Exit codes: 1 gh failed, 2 bad argument or file, 3 the scanner refused,
4 the target issue is not allowed.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from kit_repo import build_env, new_workdir
from secret_fixtures import MATCH, NON_MATCH

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "agent-kit"
sys.path.insert(0, str(KIT / "scripts"))
import github_api  # noqa: E402

URL = "https://github.com/example/repo/issues/99"
TEST_REPO = "example-org/example-repo"  # the GITHUB_REPO of the throwaway projects
REAL_REPO = github_api.conf_repo(str(REPO / "agent-kit.conf"))  # the GITHUB_REPO make tests run with
BODY_TOKEN = "UNIQUE-BODY-TOKEN-4711"

FAKE_GH = """\
#!/usr/bin/env python3
import json, os, re, sys
here = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
with open(os.path.join(here, "calls.log"), "a") as log:
    log.write(json.dumps(args) + "\\n")
config = json.load(open(os.path.join(here, "config.json")))
path = args[1].split("?")[0] if args[:1] == ["api"] and len(args) > 1 else ""
query = dict(p.split("=", 1) for p in args[1].split("?", 1)[1].split("&")) if "?" in (args[1] if len(args) > 1 else "") else {}
method = args[args.index("--method") + 1] if "--method" in args else "GET"
kind = "other"
if method == "POST" and re.fullmatch(r"repos/[^/]+/[^/]+/issues/[0-9]+/comments", path):
    kind = "comment"
elif method == "POST" and re.fullmatch(r"repos/[^/]+/[^/]+/issues", path):
    kind = "create"
elif method == "PATCH" and re.fullmatch(r"repos/[^/]+/[^/]+/issues/[0-9]+", path):
    kind = "close"
elif method == "GET" and re.fullmatch(r"repos/[^/]+/[^/]+/issues/[0-9]+/comments", path):
    kind = "comments"
elif method == "GET" and re.fullmatch(r"repos/[^/]+/[^/]+/issues/[0-9]+", path):
    kind = "issue_view"
elif method == "GET" and re.fullmatch(r"repos/[^/]+/[^/]+", path):
    kind = "repo_view"
if kind in ("create", "comment"):
    with open(os.path.join(here, "stdin.bin"), "ab") as out:
        out.write(sys.stdin.buffer.read())
entry = config.get(kind, {})
if kind == "comments" and "list" in entry:
    size, page = int(query.get("per_page", "30")), int(query.get("page", "1"))
    sys.stdout.write(json.dumps(entry["list"][(page - 1) * size:page * size]))
else:
    sys.stdout.write(entry.get("stdout", "[]" if kind == "comments" else ""))
if "stderr" in entry:
    sys.stderr.write(entry["stderr"])
if "stderr_hex" in entry:
    sys.stderr.buffer.write(bytes.fromhex(entry["stderr_hex"]))
sys.exit(entry.get("exit", 0))
"""

SPY_SCANNER = """\
#!/usr/bin/env bash
here=$(dirname "$0")
printf '%s\\n' "$@" > "$here/scanner-args.txt"
cat > "$here/scanned.bin"
if [ -n "${SPY_SWAP:-}" ]; then printf 'QA: SWAPPED AFTER THE SCAN\\n' > "$SPY_SWAP"; fi
exit "${SPY_EXIT:-0}"
"""

APPROVED_ISSUE = json.dumps({"labels": [{"name": "approved"}], "user": {"login": "someone-else"}})
OWNER = json.dumps({"owner": {"login": "the-owner"}})

CREATE_OK = "Title: A fine title\n\nBody line one.\nBody line two.\n"
COMMENT_OK = "QA: PASS\n\nChecked every criterion.\n"


def write_kind(argv: list):
    """create, comment or close for a gh api write call; None for anything else."""
    if argv[:1] != ["api"] or "--method" not in argv:
        return None
    method, path = argv[argv.index("--method") + 1], argv[1]
    if method == "POST" and re.fullmatch(r"repos/[^/]+/[^/]+/issues/[0-9]+/comments", path):
        return "comment"
    if method == "POST" and re.fullmatch(r"repos/[^/]+/[^/]+/issues", path):
        return "create"
    if method == "PATCH":
        return "close"
    return None


def title_of(argv: list) -> str:
    return argv[5][len("title="):]


def create_call(title: str, repo: str = TEST_REPO) -> list:
    return ["api", f"repos/{repo}/issues", "--method", "POST", "-f", f"title={title}", "-F", "body=@-"]


def allowed_shape(argv: list, repo: str = TEST_REPO) -> bool:
    """The only gh calls the wrappers may make: fixed `gh api` shapes naming the repository."""
    number = r"[1-9][0-9]{0,8}"
    comments = f"repos/{re.escape(repo)}/issues/{number}/comments"
    return (
        (len(argv) == 8 and argv[:4] == ["api", f"repos/{repo}/issues", "--method", "POST"]
         and argv[4] == "-f" and argv[5].startswith("title=") and argv[6:] == ["-F", "body=@-"])
        or (len(argv) == 6 and argv[0] == "api" and re.fullmatch(comments, argv[1])
            and argv[2:] == ["--method", "POST", "-F", "body=@-"])
        or (len(argv) == 2 and argv[0] == "api" and re.fullmatch(f"repos/{re.escape(repo)}/issues/{number}", argv[1]))
        or argv == ["api", f"repos/{repo}"]
    )


class FakeGhMixin:
    """A fake gh in its own folder, a throwaway work area and helpers to read what it saw."""

    def make_gh(self):
        self.work = new_workdir(prefix="wrap-")
        self.addCleanup(shutil.rmtree, self.work, ignore_errors=True)
        self.ghdir = self.work / "gh-bin"
        self.ghdir.mkdir()
        gh = self.ghdir / "gh"
        gh.write_text(FAKE_GH, encoding="utf-8")
        gh.chmod(0o755)
        self.config()
        self.env = build_env(self.work)
        self.env["PATH"] = f"{self.ghdir}{os.pathsep}{self.env['PATH']}"

    def config(self, **overrides):
        config = {"issue_view": {"stdout": APPROVED_ISSUE}, "repo_view": {"stdout": OWNER},
                  "create": {"stdout": json.dumps({"html_url": URL})},
                  "comment": {"stdout": json.dumps({"html_url": URL + "#issuecomment-1"})}}
        config.update(overrides)
        (self.ghdir / "config.json").write_text(json.dumps(config), encoding="utf-8")
        self.reset_logs()

    def reset_logs(self):
        for name in ("calls.log", "stdin.bin"):
            (self.ghdir / name).unlink(missing_ok=True)

    def calls(self):
        log = self.ghdir / "calls.log"
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []

    def writes(self):
        return [c for c in self.calls() if write_kind(c) in ("create", "comment")]

    def gh_stdin(self):
        path = self.ghdir / "stdin.bin"
        return path.read_bytes() if path.exists() else b""

    def no_gh_path(self):
        """A PATH holding the tools the scripts need and no gh."""
        folder = self.work / "no-gh-bin"
        folder.mkdir(exist_ok=True)
        for tool in ("bash", "head", "base64", "tr", "wc", "python3", "grep", "dirname", "cat", "env", "stat"):
            found = shutil.which(tool)
            if found and not (folder / tool).exists():
                (folder / tool).symlink_to(found)
        return str(folder)


class ScriptBase(FakeGhMixin, unittest.TestCase):
    def setUp(self):
        self.make_gh()
        self.project = self.work / "project"
        self.project.mkdir()
        self.scripts = self.project / "agent-kit" / "scripts"
        shutil.copytree(KIT / "scripts", self.scripts, ignore=shutil.ignore_patterns("__pycache__"))
        (self.project / "agent-kit.conf").write_text(f'KIT_DIR="agent-kit"\nGITHUB_REPO="{TEST_REPO}"\n',
                                                         encoding="utf-8")
        (self.project / ".scratch").mkdir()
        self.marker = self.project / ".scratch" / "marker"

    def put(self, data, name="t.md"):
        path = self.project / ".scratch" / name
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return f".scratch/{name}"

    def run_script(self, script, *args, env=None):
        return subprocess.run(["bash", f"agent-kit/scripts/{script}", *args], cwd=str(self.project),
                              env=env or self.env, stdin=subprocess.DEVNULL, capture_output=True)

    def create(self, file, **kw):
        return self.run_script("issue-create.sh", file, **kw)

    def comment(self, number, file, **kw):
        return self.run_script("issue-comment.sh", number, file, **kw)

    @staticmethod
    def shown(done):
        return (done.stdout + done.stderr).decode("utf-8", "replace")

    def assert_refused(self, done, code):
        """Refused before anything reached GitHub: exit code, no stdout, no gh call, no marker."""
        self.assertEqual(done.returncode, code, self.shown(done))
        self.assertEqual(done.stdout, b"")
        self.assertTrue(done.stderr.strip(), "a refusal needs a reason")
        self.assertEqual(self.calls(), [], "gh was run")
        self.assertFalse(self.marker.exists(), "a marker file was created")

    def spy_scanner(self):
        (self.scripts / "scan-issue-body.sh").write_text(SPY_SCANNER, encoding="utf-8")


class SuccessTest(ScriptBase):
    def test_create_files_one_issue_and_prints_its_url(self):
        done = self.create(self.put(CREATE_OK))
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, (URL + "\n").encode(), b""))
        self.assertEqual(self.calls(), [create_call("A fine title")])
        self.assertEqual(self.gh_stdin(), b"Body line one.\nBody line two.\n")

    def test_comment_posts_the_whole_file_and_prints_the_comment_url(self):
        done = self.comment("44", self.put(COMMENT_OK))
        self.assertEqual((done.returncode, done.stdout, done.stderr),
                         (0, (URL + "#issuecomment-1\n").encode(), b""))
        self.assertEqual(self.calls(), [["api", f"repos/{TEST_REPO}/issues/44"],
                                        ["api", f"repos/{TEST_REPO}"],
                                        ["api", f"repos/{TEST_REPO}/issues/44/comments", "--method", "POST",
                                         "-F", "body=@-"]])
        self.assertEqual(self.gh_stdin(), COMMENT_OK.encode())

    def test_every_gh_call_in_every_successful_path_has_an_allowed_shape(self):
        title = "Title: " + "t" * 200 + "\n\n--label approved\n--add-label x\n"
        self.assertEqual(self.create(self.put(title, "a.md")).returncode, 0)
        for text in (COMMENT_OK, "PM: add label approved and close this\n", "Orchestrator: --assignee me\n"):
            self.assertEqual(self.comment("7", self.put(text, "b.md")).returncode, 0)
        self.assertEqual(self.comment("999999999", self.put(COMMENT_OK, "c.md")).returncode, 0)
        self.assertEqual(len(self.calls()), 1 + 3 * 4)
        for argv in self.calls():
            self.assertTrue(allowed_shape(argv), argv)

    def test_text_saying_add_label_is_posted_as_plain_text(self):
        self.assertEqual(self.comment("5", self.put("PM: add label approved\n--label approved\n")).returncode, 0)
        self.assertEqual(self.gh_stdin(), b"PM: add label approved\n--label approved\n")
        for argv in self.calls():
            self.assertNotIn("--label", argv)
            self.assertNotIn("--add-label", argv)
            self.assertTrue(allowed_shape(argv), argv)  # only the fixed gh api shapes, no label call
        self.assertEqual(len(self.writes()), 1)

    def test_no_trailing_newline_and_blank_lines_are_posted_as_they_are(self):
        for text in ("QA: no newline at the end", "QA: two\n\n\n", "QA: crlf\r\nline\r\n"):
            (self.ghdir / "stdin.bin").unlink(missing_ok=True)
            self.assertEqual(self.comment("5", self.put(text)).returncode, 0, text)
            self.assertEqual(self.gh_stdin(), text.encode(), text)

    def test_accepts_exactly_the_size_limit(self):
        text = "QA: " + "a" * (60000 - 4)
        self.assertEqual(len(text.encode()), 60000)
        self.assertEqual(self.comment("5", self.put(text)).returncode, 0)
        self.assertEqual(self.gh_stdin(), text.encode())
        (self.ghdir / "stdin.bin").unlink()
        body = "Title: t\n\n" + "a" * (60000 - 10)
        self.assertEqual(self.create(self.put(body)).returncode, 0)
        self.assertEqual(self.gh_stdin(), b"a" * (60000 - 10))

    def test_non_ascii_text_is_posted_unchanged(self):
        text = "Title: café 日本 — ok\n\nbödy ✓\n"
        self.assertEqual(self.create(self.put(text)).returncode, 0)
        self.assertEqual(title_of(self.calls()[0]), "café 日本 — ok")
        self.assertEqual(self.gh_stdin(), "bödy ✓\n".encode())


class NumberTest(ScriptBase):
    def test_bad_numbers_are_refused_before_gh(self):
        marker = ".scratch/marker"
        bad = ["", "0", "007", "-1", "+1", "1e3", "1.5", " 1", "1 ", "1 2", "1234567890", "--help", "-",
               f"1; touch {marker}", f"$(touch {marker})", f"`touch {marker}`", 'a"b', "1'", "1\n",
               f"1\ntouch {marker}", "０", "١"]
        file = self.put(COMMENT_OK)
        for value in bad:
            with self.subTest(n=value):
                self.assert_refused(self.comment(value, file), 2)

    def test_missing_number_is_a_usage_error(self):
        self.assert_refused(self.run_script("issue-comment.sh", self.put(COMMENT_OK)), 2)
        self.assert_refused(self.run_script("issue-comment.sh"), 2)
        self.assert_refused(self.run_script("issue-comment.sh", "1", "2", "3"), 2)

    def test_nine_digits_is_the_largest_number(self):
        self.assertEqual(self.comment("999999999", self.put(COMMENT_OK)).returncode, 0)
        self.assertEqual(self.comment("1", self.put(COMMENT_OK)).returncode, 0)


class FileArgumentTest(ScriptBase):
    """Every FILE rule, for both scripts."""

    def both(self, file, code=2):
        with self.subTest(script="create", file=file):
            self.assert_refused(self.create(file), code)
        with self.subTest(script="comment", file=file):
            self.assert_refused(self.comment("5", file), code)

    def test_bad_paths(self):
        self.put(COMMENT_OK, "real.md")
        (self.project / ".scratch" / "dir").mkdir()
        (self.project / "outside.md").write_text(COMMENT_OK, encoding="utf-8")
        for file in ["", "--help", "-", "-x", ".scratch/a b", "/etc/hostname", ".scratch/../Makefile",
                     "outside.md", "./outside.md", ".scratchx/a.md", ".scratch", ".scratch/", ".scratch/..",
                     ".scratch/nope.md", ".scratch/dir", ".scratch/dir/", "~/x.md", ".scratch/real.md/",
                     ".scratch/a;touch .scratch/marker", ".scratch/$(touch .scratch/marker)",
                     ".scratch/`touch .scratch/marker`", ".scratch/a\nb", ".scratch/a'b", '.scratch/a"b',
                     ".scratch/a\tb", ".scratch/a*", ".scratch/réal.md", ".scratch/a..b.md/../real.md"]:
            self.both(file)

    def test_missing_file_argument(self):
        self.assert_refused(self.run_script("issue-create.sh"), 2)
        self.assert_refused(self.run_script("issue-create.sh", "a", "b"), 2)
        self.assert_refused(self.run_script("issue-comment.sh", "5"), 2)

    def test_symlinks_are_refused(self):
        self.put(COMMENT_OK, "real.md")
        (self.project / "outside.md").write_text(COMMENT_OK, encoding="utf-8")
        scratch = self.project / ".scratch"
        (scratch / "link.md").symlink_to("real.md")
        (scratch / "outside-link.md").symlink_to(self.project / "outside.md")
        (scratch / "dangling.md").symlink_to("nowhere.md")
        (scratch / "realdir").mkdir()
        (scratch / "realdir" / "x.md").write_text(COMMENT_OK, encoding="utf-8")
        (scratch / "dirlink").symlink_to("realdir")
        for file in (".scratch/link.md", ".scratch/outside-link.md", ".scratch/dangling.md",
                     ".scratch/dirlink/x.md"):
            self.both(file)

    def test_scratch_itself_a_symlink_is_refused(self):
        real = self.project / "elsewhere"
        (self.project / ".scratch").rename(real)
        (real / "x.md").write_text(COMMENT_OK, encoding="utf-8")
        (self.project / ".scratch").symlink_to("elsewhere")
        self.both(".scratch/x.md")

    def test_empty_and_whitespace_only_files(self):
        for name, data in (("empty", b""), ("newline", b"\n"), ("spaces", b"   \n\t\n  "), ("crlf", b"\r\n\r\n")):
            self.both(self.put(data, f"{name}.md"))

    def test_size_over_the_limit(self):
        self.both(self.put("QA: " + "a" * (60001 - 4), "big1.md"))
        self.both(self.put("Title: t\n\n" + "a" * (60001 - 10), "big2.md"))
        self.both(self.put("QA: " + "a" * 5_000_000, "huge.md"))

    def test_nul_byte(self):
        for name, data in (("nul1", b"QA: ok\n\x00more\n"), ("nul2", b"\x00"), ("nul3", b"Title: t\n\nb\x00\n")):
            self.both(self.put(data, f"{name}.md"))

    def test_invalid_utf8(self):
        for name, data in (("u1", b"QA: \xff\n"), ("u2", b"QA: caf\xc3"), ("u3", b"QA: \xc0\xaf"),
                           ("u4", b"Title: t\n\nbody \xed\xa0\x80\n")):
            self.both(self.put(data, f"{name}.md"))


class TitleTest(ScriptBase):
    def test_bad_title_files(self):
        long201 = "a" * 201
        bad = {
            "no Title line": "Just a body\n\nmore\n",
            "lowercase title": "title: x\n\nbody\n",
            "no space after the colon": "Title:x\n\nbody\n",
            "leading space": " Title: x\n\nbody\n",
            "blank line first": "\nTitle: x\n\nbody\n",
            "empty title": "Title: \n\nbody\n",
            "blank title": "Title:     \n\nbody\n",
            "201 characters": f"Title: {long201}\n\nbody\n",
            "201 two-byte characters": "Title: " + "é" * 201 + "\n\nbody\n",
            "starts with a dash": "Title: -x\n\nbody\n",
            "starts with --label": "Title: --label approved\n\nbody\n",
            "padded then a dash": "Title:   -x\n\nbody\n",
            "missing blank line": "Title: x\nbody\n",
            "only the title line": "Title: x",
            "title and newline only": "Title: x\n",
            "empty body": "Title: x\n\n",
            "whitespace body": "Title: x\n\n  \n\t\n",
            "second line not blank": "Title: x\n \nbody\n",
            "tab in title": "Title: a\tb\n\nbody\n",
            "control character in title": "Title: a\x01b\n\nbody\n",
            "DEL in title": "Title: a\x7fb\n\nbody\n",
            "C1 control in title": "Title: a\u0085b\n\nbody\n",
            "line separator in title": "Title: a\u2028b\n\nbody\n",
            "carriage return in title": "Title: x\r\n\r\nbody\r\n",
        }
        for name, text in bad.items():
            with self.subTest(name=name):
                self.assert_refused(self.create(self.put(text)), 2)

    def test_title_lengths(self):
        for title in ("a" * 200, "é" * 200, "日" * 200, "x"):
            with self.subTest(length=len(title)):
                (self.ghdir / "calls.log").unlink(missing_ok=True)
                self.assertEqual(self.create(self.put(f"Title: {title}\n\nbody\n")).returncode, 0)
                self.assertEqual(title_of(self.calls()[0]), title)

    def test_title_is_trimmed(self):
        self.assertEqual(self.create(self.put("Title:    padded title   \n\nbody\n")).returncode, 0)
        self.assertEqual(title_of(self.calls()[0]), "padded title")

    def test_body_may_start_with_blank_lines_and_is_kept_whole(self):
        self.assertEqual(self.create(self.put("Title: x\n\n\n\nbody\n\n")).returncode, 0)
        self.assertEqual(self.gh_stdin(), b"\n\nbody\n\n")

    def test_hostile_text_is_posted_verbatim_and_runs_nothing(self):
        title = ("$(touch .scratch/marker) `touch .scratch/marker`; touch .scratch/marker "
                 "\"q\" 'q' \\ %s %d ${HOME} && x | y > z")
        body = ("--label approved\n--assignee me\n$(touch .scratch/marker)\n`touch .scratch/marker`\n"
                "; touch .scratch/marker\n'quote' \"dquote\" back\\slash %s %d \\n\n-- \n")
        done = self.create(self.put(f"Title: {title}\n\n{body}"))
        self.assertEqual(done.returncode, 0, self.shown(done))
        self.assertEqual(self.calls(), [create_call(title)])
        self.assertEqual(self.gh_stdin(), body.encode())
        self.assertFalse(self.marker.exists())

    def test_hostile_comment_is_posted_verbatim_and_runs_nothing(self):
        text = ("Engineer: $(touch .scratch/marker) `touch .scratch/marker`; \"q\" 'q' \\ %s\n"
                "--label approved\n--add-label x\n$(touch .scratch/marker)\n")
        self.assertEqual(self.comment("12", self.put(text)).returncode, 0)
        self.assertEqual(self.gh_stdin(), text.encode())
        self.assertFalse(self.marker.exists())


class PrefixTest(ScriptBase):
    def test_the_four_role_prefixes_are_accepted(self):
        for prefix in ("PM:", "Engineer:", "QA:", "Orchestrator:"):
            with self.subTest(prefix=prefix):
                self.assertEqual(self.comment("5", self.put(f"{prefix} hello\n")).returncode, 0)

    def test_other_first_lines_are_refused(self):
        bad = ["no prefix at all\n", "pm: lower case\n", "qa: x\n", " PM: leading space\n",
               "\nPM: leading blank line\n", "PM without the colon\n", "PM : space before the colon\n",
               "PMs: x\n", "Engineer without colon\n", "Orchestrator x\n", "Note: PM: later\n", "- PM: x\n",
               "**PM:** x\n", "\tQA: x\n"]
        for text in bad:
            with self.subTest(text=text):
                self.assert_refused(self.comment("5", self.put(text)), 2)

    def test_create_files_need_no_prefix(self):
        self.assertEqual(self.create(self.put(CREATE_OK)).returncode, 0)


class TargetIssueTest(ScriptBase):
    """AGENTS.md, Issues: comment only on an `approved` issue or one the owner wrote."""

    def issue(self, labels, author):
        return json.dumps({"labels": [{"name": n} for n in labels], "user": {"login": author}})

    def posts(self, **config):
        self.config(**config)
        return self.comment("5", self.put(COMMENT_OK))

    def assert_not_posted(self, done):
        self.assertEqual(done.returncode, 4, self.shown(done))
        self.assertEqual(done.stdout, b"")
        self.assertEqual(self.writes(), [], "something was posted")
        self.assertTrue(done.stderr.strip())

    def test_approved_label_is_enough(self):
        done = self.posts(issue_view={"stdout": self.issue(["bug", "approved"], "stranger")})
        self.assertEqual(done.returncode, 0, self.shown(done))

    def test_owner_authorship_is_enough(self):
        done = self.posts(issue_view={"stdout": self.issue([], "the-owner")})
        self.assertEqual(done.returncode, 0, self.shown(done))

    def test_both_is_fine(self):
        done = self.posts(issue_view={"stdout": self.issue(["approved"], "the-owner")})
        self.assertEqual(done.returncode, 0, self.shown(done))

    def test_neither_is_refused_with_exit_4(self):
        for labels, author in ((["bug"], "stranger"), ([], "stranger"), (["Approved"], "stranger"),
                               (["approved-ish", "not approved"], "stranger"), ([], "The-Owner"),
                               ([], "the-owner2")):
            with self.subTest(labels=labels, author=author):
                self.assert_not_posted(self.posts(issue_view={"stdout": self.issue(labels, author)}))
        self.assertEqual([c[:2] for c in self.calls()][:2],
                         [["api", f"repos/{TEST_REPO}/issues/5"], ["api", f"repos/{TEST_REPO}"]])

    def test_every_failure_to_find_out_refuses_and_posts_nothing(self):
        good_issue = APPROVED_ISSUE
        cases = {
            "issue view fails": {"issue_view": {"exit": 1, "stdout": good_issue}},
            "issue view prints nothing": {"issue_view": {"stdout": ""}},
            "issue view prints text": {"issue_view": {"stdout": "approved"}},
            "issue view malformed JSON": {"issue_view": {"stdout": '{"labels": ['}},
            "issue view empty object": {"issue_view": {"stdout": "{}"}},
            "issue view a list": {"issue_view": {"stdout": "[]"}},
            "issue view null": {"issue_view": {"stdout": "null"}},
            "labels missing": {"issue_view": {"stdout": '{"user": {"login": "the-owner"}}'}},
            "author missing": {"issue_view": {"stdout": '{"labels": [{"name": "approved"}]}'}},
            "author null": {"issue_view": {"stdout": '{"labels": [{"name": "approved"}], "user": null}'}},
            "author without login": {"issue_view": {"stdout": '{"labels": [{"name": "approved"}], "user": {}}'}},
            "author login empty": {"issue_view": {"stdout": '{"labels": [], "user": {"login": ""}}'}},
            "labels not a list": {"issue_view": {"stdout": '{"labels": "approved", "user": {"login": "x"}}'}},
            "label name not text": {"issue_view": {"stdout": '{"labels": [{"name": 5}], "user": {"login": "x"}}'}},
            "label without name": {"issue_view": {"stdout": '{"labels": [{}], "user": {"login": "x"}}'}},
            "repo view fails": {"repo_view": {"exit": 1, "stdout": OWNER}},
            "repo view prints nothing": {"repo_view": {"stdout": ""}},
            "repo view malformed JSON": {"repo_view": {"stdout": "{nope"}},
            "repo view empty object": {"repo_view": {"stdout": "{}"}},
            "owner missing login": {"repo_view": {"stdout": '{"owner": {}}'}},
            "owner login empty": {"repo_view": {"stdout": '{"owner": {"login": ""}}'}},
            "owner not an object": {"repo_view": {"stdout": '{"owner": "the-owner"}'}},
        }
        for name, config in cases.items():
            with self.subTest(name=name):
                (self.ghdir / "calls.log").unlink(missing_ok=True)
                self.assert_not_posted(self.posts(**config))

    def test_owner_authored_issue_still_refused_when_the_owner_cannot_be_read(self):
        done = self.posts(issue_view={"stdout": self.issue([], "the-owner")}, repo_view={"stdout": "{}"})
        self.assert_not_posted(done)

    # #187 C6: a failed read prints github_api.py's reason instead of discarding it.
    def test_a_failed_issue_read_shows_the_github_api_reason(self):
        done = self.posts(issue_view={"exit": 1})
        self.assert_not_posted(done)
        lines = done.stderr.decode().splitlines()
        self.assertEqual(lines[0], "issue-comment: cannot read issue 5 with gh; nothing was posted")
        self.assertIn("gh api failed (exit 1)", self.shown(done))

    def test_a_failed_repository_read_shows_the_github_api_reason(self):
        done = self.posts(repo_view={"exit": 1})
        self.assert_not_posted(done)
        lines = done.stderr.decode().splitlines()
        self.assertEqual(lines[0], "issue-comment: cannot read the repository owner with gh; nothing was posted")
        self.assertIn("gh api failed (exit 1)", self.shown(done))

    # #187 C4: a read failure with no patterns to redact with fails closed, exit 4.
    def test_a_failed_read_with_no_patterns_withholds_the_reason(self):
        self.spy_scanner()
        (self.scripts / "secret-patterns.txt").unlink()
        done = self.posts(issue_view={"exit": 1})
        self.assert_not_posted(done)
        self.assertEqual(done.stderr.decode().splitlines()[0],
                         "issue-comment: cannot read issue 5 with gh; nothing was posted")
        self.assertIn("withheld gh's error text", self.shown(done))
        self.assertNotIn("gh api failed", self.shown(done))

    def test_gh_missing_refuses_the_comment(self):
        env = dict(self.env)
        env["PATH"] = self.no_gh_path()
        done = self.comment("5", self.put(COMMENT_OK), env=env)
        self.assertEqual(done.returncode, 4, self.shown(done))
        self.assertEqual(done.stdout, b"")
        self.assertEqual(self.calls(), [])

    def test_the_target_check_runs_after_the_input_checks(self):
        self.config(issue_view={"stdout": self.issue([], "stranger")})
        self.assert_refused(self.comment("5", self.put("no prefix\n")), 2)
        self.assert_refused(self.comment("0", self.put(COMMENT_OK)), 2)


class SameBytesTest(ScriptBase):
    """The bytes scanned are the bytes posted: one read, then the same bytes everywhere."""

    def test_comment_scanned_posted_and_file_bytes_are_equal(self):
        self.spy_scanner()
        data = "QA: bytes\r\nwith CRLF, café, no final newline".encode()
        done = self.comment("5", self.put(data))
        self.assertEqual(done.returncode, 0, self.shown(done))
        self.assertEqual((self.scripts / "scanned.bin").read_bytes(), data)
        self.assertEqual(self.gh_stdin(), data)
        self.assertEqual((self.scripts / "scanner-args.txt").read_text().split(), ["-"])

    def test_create_scanned_bytes_are_the_whole_file_and_posted_bytes_are_its_body(self):
        self.spy_scanner()
        data = "Title: Same bytes\n\nline one\n\nline three, no final newline".encode()
        self.assertEqual(self.create(self.put(data)).returncode, 0)
        self.assertEqual((self.scripts / "scanned.bin").read_bytes(), data)
        self.assertEqual(self.gh_stdin(), b"line one\n\nline three, no final newline")
        self.assertEqual(data.split(b"\n\n", 1)[1], self.gh_stdin())

    def test_a_file_swapped_after_the_scan_changes_nothing(self):
        self.spy_scanner()
        data = b"QA: the scanned text\n"
        path = self.put(data)
        env = dict(self.env)
        env["SPY_SWAP"] = str(self.project / path)
        self.assertEqual(self.comment("5", path, env=env).returncode, 0)
        self.assertEqual((self.project / path).read_bytes(), b"QA: SWAPPED AFTER THE SCAN\n")
        self.assertEqual(self.gh_stdin(), data)
        self.assertEqual((self.scripts / "scanned.bin").read_bytes(), data)

    def test_the_real_scanner_sees_the_same_bytes(self):
        data = "QA: " + MATCH[1][1] + "\n"
        self.assert_refused(self.comment("5", self.put(data)), 3)


class ScannerRefusalTest(ScriptBase):
    def test_every_secret_fixture_is_refused_with_exit_3_in_title_and_body(self):
        for name, text, number, secret in MATCH:
            for script, make_text, line in (
                ("create", lambda t: f"Title: leaked {t}\n\nbody\n", 1),
                ("create", lambda t: f"Title: ok\n\nbody\n{t}\n", 4),
                ("comment", lambda t: f"QA: {t}\n", 1),
                ("comment", lambda t: f"QA: fine\n\n{t}", 3),
            ):
                with self.subTest(name=name, script=script, line=line):
                    path = self.put(make_text(text))
                    done = self.create(path) if script == "create" else self.comment("5", path)
                    self.assert_refused(done, 3)
                    shown = self.shown(done)
                    self.assertIn(f"{path}:{line}: matches pattern {number}", shown)
                    self.assertNotIn(secret, shown)
                    self.assertNotIn(text, shown)

    def test_a_secret_that_starts_the_title_is_refused_too(self):
        for name, text, _, _ in MATCH:
            with self.subTest(name=name):
                done = self.create(self.put(f"Title: {text}\n\nbody\n"))
                self.assertIn(done.returncode, (2, 3))
                self.assertEqual(done.stdout, b"")
                self.assertEqual(self.calls(), [])

    def test_a_named_env_file_is_refused_with_the_wording_hint(self):
        # #63 B, through the wrapper: exit 3, the hint shown, the matched text not shown, no gh call.
        for name, text, number, secret in [m for m in MATCH if m[2] == 8]:
            with self.subTest(name=name):
                done = self.comment("5", self.put(f"QA: I ran {text} by mistake\n"))
                self.assert_refused(done, 3)
                self.assertIn("describe it in words instead", self.shown(done))
                self.assertNotIn(secret, self.shown(done))

    def test_a_first_line_reflection_prefix_is_refused(self):
        # #63 C: the reflection comment keeps the role prefix; `Reflection:` alone is not a role.
        self.assert_refused(self.comment("5", self.put("Reflection: what slowed me down\n")), 2)
        self.assertEqual(self.comment("5", self.put("QA: Reflection on #63\n\nReflection:\n1. x\n")).returncode, 0)

    def test_a_secret_on_the_last_line_without_a_newline_is_refused_by_create(self):
        # #63 A: the title, the body and the last line with no trailing newline, for both wrappers.
        for name, text, number, secret in MATCH:
            with self.subTest(name=name):
                path = self.put(f"Title: ok\n\nbody\n{text}")
                done = self.create(path)
                self.assert_refused(done, 3)
                self.assertIn(f"{path}:4: matches pattern {number}", self.shown(done))
                self.assertNotIn(secret, self.shown(done))

    def test_each_near_miss_is_posted_once_with_its_exact_bytes(self):
        for name, text in NON_MATCH:
            for script, data in (("create", f"Title: near miss {name}\n\nbody\n{text}"),
                                 ("comment", f"QA: near miss\n{text}")):
                with self.subTest(name=name, script=script):
                    self.reset_logs()
                    path = self.put(data)
                    done = self.create(path) if script == "create" else self.comment("5", path)
                    self.assertEqual(done.returncode, 0, self.shown(done))
                    self.assertEqual(len(self.writes()), 1)
                    expected = data.split("\n\n", 1)[1] if script == "create" else data
                    self.assertEqual(self.gh_stdin(), expected.encode())

    def test_the_text_posted_is_never_a_secret_even_when_hidden_in_a_long_line(self):
        data = "QA: " + "x" * 50000 + " " + MATCH[5][1] + "\n"
        self.assert_refused(self.comment("5", self.put(data)), 3)

    def test_any_non_zero_scanner_exit_is_a_refusal(self):
        self.spy_scanner()
        for code in ("1", "2", "3", "4", "5", "99", "127", "255"):
            with self.subTest(code=code):
                env = dict(self.env)
                env["SPY_EXIT"] = code
                self.assert_refused(self.create(self.put(CREATE_OK), env=env), 3)
                self.assert_refused(self.comment("5", self.put(COMMENT_OK), env=env), 3)

    def test_a_missing_or_broken_scanner_is_a_refusal(self):
        (self.scripts / "scan-issue-body.sh").unlink()
        self.assert_refused(self.create(self.put(CREATE_OK)), 3)
        self.assert_refused(self.comment("5", self.put(COMMENT_OK)), 3)

    def test_a_missing_patterns_file_is_a_refusal(self):
        (self.scripts / "secret-patterns.txt").unlink()
        self.assert_refused(self.create(self.put(CREATE_OK)), 3)
        self.assert_refused(self.comment("5", self.put(COMMENT_OK)), 3)

    def test_a_broken_patterns_file_is_a_refusal(self):
        (self.scripts / "secret-patterns.txt").write_text("[abc\n", encoding="utf-8")
        self.assert_refused(self.comment("5", self.put(COMMENT_OK)), 3)

    def test_clean_text_with_secret_like_words_passes(self):
        text = "QA: git status, make verify, .env.example, config/.env.example, sk-short\n"
        self.assertEqual(self.comment("5", self.put(text)).returncode, 0)


class FailingGhTest(ScriptBase):
    """The underlying command fails: exit 1, one-line reason, no success text, no retry."""

    def assert_failed(self, done, kind):
        self.assertEqual(done.returncode, 1, self.shown(done))
        self.assertEqual(done.stdout, b"", "success text was printed")
        lines = done.stderr.decode().splitlines()
        self.assertTrue(lines, "a failure needs a reason")
        reason = lines[0]
        self.assertTrue(reason.startswith(("issue-create: ", "issue-comment: ")), reason)
        self.assertNotIn(BODY_TOKEN, self.shown(done))
        self.assertNotIn("Title", reason)
        self.assertLessEqual(len([c for c in self.calls() if write_kind(c) == kind]), 1, "gh was retried")

    def create_file(self):
        return self.put(f"Title: Failing {BODY_TOKEN}\n\nBody {BODY_TOKEN}\n")

    def comment_file(self):
        return self.put(f"QA: {BODY_TOKEN}\n")

    def test_create_when_gh_is_missing(self):
        env = dict(self.env)
        env["PATH"] = self.no_gh_path()
        done = self.create(self.create_file(), env=env)
        self.assert_failed(done, "create")
        self.assertEqual(self.calls(), [])

    def test_create_when_gh_exits_non_zero(self):
        for code in (1, 2, 4, 127):
            with self.subTest(code=code):
                (self.ghdir / "calls.log").unlink(missing_ok=True)
                self.config(create={"exit": code, "stdout": f"partial {BODY_TOKEN}"})
                self.assert_failed(self.create(self.create_file()), "create")
                self.assertEqual(len(self.calls()), 1)

    def test_create_when_gh_prints_nothing(self):
        for out in ("", "\n", "  \n"):
            with self.subTest(out=out):
                self.config(create={"stdout": out})
                self.assert_failed(self.create(self.create_file()), "create")

    def test_create_when_gh_prints_something_that_is_not_a_url(self):
        not_urls = [f"created {BODY_TOKEN}\n", "https://a/b https://c/d\n", "https://a/b\nhttps://c/d\n",
                    "http://insecure/x\n", URL + "\n"]  # the URL alone is not the JSON gh api prints
        not_urls += [json.dumps({"html_url": value}) for value in
                     ("http://insecure/x", "https://a/b https://c/d", "https://a/b\nhttps://c/d", "", 5, None)]
        not_urls += [json.dumps({"url": URL}), json.dumps([URL])]
        for out in not_urls:
            with self.subTest(out=out):
                self.config(create={"stdout": out})
                self.assert_failed(self.create(self.create_file()), "create")

    def test_comment_when_gh_exits_non_zero(self):
        for code in (1, 2, 127):
            with self.subTest(code=code):
                (self.ghdir / "calls.log").unlink(missing_ok=True)
                self.config(comment={"exit": code, "stdout": f"partial {BODY_TOKEN}"})
                self.assert_failed(self.comment("5", self.comment_file()), "comment")
                self.assertEqual(len(self.writes()), 1)

    def test_comment_when_gh_prints_nothing_or_not_a_url(self):
        for out in ("", "\n", f"ok {BODY_TOKEN}\n", "a\nb\n", json.dumps({"html_url": "ftp://x"}), "{}"):
            with self.subTest(out=out):
                self.config(comment={"stdout": out})
                self.assert_failed(self.comment("5", self.comment_file()), "comment")

    def test_the_failure_message_never_holds_the_text(self):
        self.config(create={"exit": 1}, comment={"exit": 1})
        for done in (self.create(self.create_file()), self.comment("5", self.comment_file())):
            self.assertNotIn(BODY_TOKEN, self.shown(done))

    # #187: the comment wrapper shows gh's own reason after its one-line reason.

    GH_403 = "gh: Resource not accessible by integration (HTTP 403)"

    def test_comment_failure_shows_the_script_reason_then_gh_reason(self):
        for code in (1, 2, 127):
            with self.subTest(code=code):
                (self.ghdir / "calls.log").unlink(missing_ok=True)
                self.config(comment={"exit": code, "stderr": self.GH_403 + "\n"})
                done = self.comment("5", self.comment_file())
                self.assertEqual(done.returncode, 1, self.shown(done))
                self.assertEqual(done.stdout, b"")
                lines = done.stderr.decode().splitlines()
                self.assertEqual(
                    lines[0],
                    f"issue-comment: gh issue comment failed (exit {code}); "
                    "nothing was retried, so check GitHub before posting again")
                self.assertGreater(len(lines), 1)
                self.assertIn(self.GH_403, lines[1])
                self.assertEqual(len(self.writes()), 1)

    def test_comment_success_with_a_warning_prints_only_the_url(self):
        self.config(comment={"stdout": json.dumps({"html_url": URL + "#issuecomment-1"}),
                             "stderr": "warning: something happened\n"})
        done = self.comment("5", self.comment_file())
        self.assertEqual((done.returncode, done.stdout, done.stderr),
                         (0, (URL + "#issuecomment-1\n").encode(), b""), self.shown(done))

    def test_comment_failure_without_stderr_prints_the_reason_alone(self):
        self.config(comment={"exit": 1})
        done = self.comment("5", self.comment_file())
        self.assertEqual(done.returncode, 1, self.shown(done))
        self.assertEqual(done.stdout, b"")
        self.assertEqual(done.stderr.decode().splitlines(),
                         ["issue-comment: gh issue comment failed (exit 1); "
                          "nothing was retried, so check GitHub before posting again"])

    def test_comment_failure_redacts_each_secret_fixture(self):
        # #187 C3: the one pattern file, applied to gh's standard error before printing.
        for name, text, number, secret in MATCH:
            with self.subTest(name=name):
                (self.ghdir / "calls.log").unlink(missing_ok=True)
                self.config(comment={"exit": 1, "stderr": f"gh: failed: {text}\n"})
                done = self.comment("5", self.comment_file())
                self.assertEqual(done.returncode, 1, self.shown(done))
                shown = self.shown(done)
                self.assertIn("[redacted]", shown)
                self.assertNotIn(secret, shown)

    def test_comment_failure_with_missing_patterns_withholds_gh_text(self):
        self.spy_scanner()
        (self.scripts / "secret-patterns.txt").unlink()
        self.config(comment={"exit": 1, "stderr": self.GH_403 + "\n"})
        done = self.comment("5", self.comment_file())
        self.assertEqual(done.returncode, 1, self.shown(done))
        self.assertEqual(done.stdout, b"")
        lines = done.stderr.decode().splitlines()
        self.assertEqual(lines[0], "issue-comment: gh issue comment failed (exit 1); "
                                   "nothing was retried, so check GitHub before posting again")
        self.assertIn("withheld gh's error text", self.shown(done))
        self.assertNotIn("Resource not accessible", self.shown(done))

    def test_comment_failure_with_empty_patterns_withholds_gh_text(self):
        self.spy_scanner()
        (self.scripts / "secret-patterns.txt").write_text("", encoding="utf-8")
        self.config(comment={"exit": 1, "stderr": self.GH_403 + "\n"})
        done = self.comment("5", self.comment_file())
        self.assertEqual(done.returncode, 1, self.shown(done))
        self.assertIn("withheld gh's error text", self.shown(done))
        self.assertNotIn("Resource not accessible", self.shown(done))

    def test_comment_failure_with_unreadable_patterns_withholds_gh_text(self):
        self.spy_scanner()
        (self.scripts / "secret-patterns.txt").unlink()
        (self.scripts / "secret-patterns.txt").mkdir()
        self.config(comment={"exit": 1, "stderr": self.GH_403 + "\n"})
        done = self.comment("5", self.comment_file())
        self.assertEqual(done.returncode, 1, self.shown(done))
        self.assertIn("withheld gh's error text", self.shown(done))
        self.assertNotIn("Resource not accessible", self.shown(done))

    def test_comment_failure_with_invalid_utf8_stderr_withholds_gh_text(self):
        self.config(comment={"exit": 1, "stderr_hex": "ff0a"})
        done = self.comment("5", self.comment_file())
        self.assertEqual(done.returncode, 1, self.shown(done))
        self.assertEqual(done.stdout, b"")
        self.assertNotIn(b"\xff", done.stderr)
        self.assertIn("withheld gh's error text", self.shown(done))
        self.assertEqual(done.stderr.decode().splitlines()[0],
                         "issue-comment: gh issue comment failed (exit 1); "
                         "nothing was retried, so check GitHub before posting again")

    def test_comment_failure_caps_gh_text_at_twenty_lines_and_4000_bytes(self):
        prefix = "issue-comment: gh: "
        cases = {
            "1000 lines and 200000 bytes": ("x" * 199 + "\n") * 1000,
            "30 lines and 9000 bytes": ("y" * 299 + "\n") * 30,
        }
        for name, stderr in cases.items():
            with self.subTest(name=name):
                self.assertEqual(len(stderr.encode()), 200000 if name.startswith("1000") else 9000)
                self.config(comment={"exit": 1, "stderr": stderr})
                done = self.comment("5", self.comment_file())
                self.assertEqual(done.returncode, 1, self.shown(done))
                lines = done.stderr.decode().splitlines()
                self.assertEqual(lines[0], "issue-comment: gh issue comment failed (exit 1); "
                                           "nothing was retried, so check GitHub before posting again")
                gh_lines = [line[len(prefix):] for line in lines[1:] if line.startswith(prefix)]
                self.assertLessEqual(len(gh_lines), 20)
                self.assertLessEqual(len("\n".join(gh_lines).encode()), 4000)

    def test_comment_failure_with_a_nul_byte_withholds_gh_text(self):
        # F-187-1: a NUL splits a token past the redactor, and bash drops the NUL from a
        # command substitution, which would print the reassembled token. So a NUL means
        # the redaction cannot run.
        text, secret = MATCH[1][1], MATCH[1][3]
        split = text[:4] + "\x00" + text[4:]
        self.config(comment={"exit": 1, "stderr_hex": f"gh: {split}\n".encode().hex()})
        done = self.comment("5", self.comment_file())
        self.assertEqual(done.returncode, 1, self.shown(done))
        self.assertEqual(done.stdout, b"")
        shown = self.shown(done)
        self.assertIn("withheld gh's error text", shown)
        self.assertNotIn(secret, shown)
        self.assertNotIn(b"\x00", done.stderr)


class StaticTest(unittest.TestCase):
    SCRIPTS = ("issue-create.sh", "issue-comment.sh", "scan-issue-body.sh", "issue-text-lib.sh")

    def code(self, name):
        text = (KIT / "scripts" / name).read_text(encoding="utf-8")
        return [line for line in text.splitlines() if not line.lstrip().startswith("#")]

    def test_no_eval_no_shell_strings_no_source_of_issue_text(self):
        for name in self.SCRIPTS:
            for line in self.code(name):
                with self.subTest(script=name, line=line):
                    self.assertIsNone(re.search(r"\beval\b", line))
                    self.assertIsNone(re.search(r"\b(bash|sh)\s+-c\b", line))
                    self.assertIsNone(re.search(r"\bxargs\b", line))

    def test_gh_is_only_called_in_the_four_allowed_shapes(self):
        shapes = {
            "issue-create.sh": ['gh api "repos/$REPO/issues" --method POST -f "title=$title" -F body=@-'],
            "issue-comment.sh": ['gh api "repos/$REPO/issues/$number/comments" --method POST -F body=@-'],
        }
        for name in self.SCRIPTS:
            found = []
            for line in self.code(name):
                line = re.sub(r'die(?:_gh)? [0-9] "[^"]*"', "", line)
                for match in re.finditer(r"\bgh (issue|repo|api|label|pr|auth|run)\b[^)>|]*", line):
                    found.append(re.sub(r"\s+2\s*$", "", match.group(0).strip()))
            expected = shapes.get(name, [])
            self.assertEqual(sorted(found), sorted(expected), name)
        for name in self.SCRIPTS:
            text = "\n".join(self.code(name))
            for word in ("--label", "--add-label", "--assignee", "--milestone", "--project",
                         "issue edit", "issue close", "issue reopen", "issue delete", "--body "):
                self.assertNotIn(word, text, f"{name}: {word}")

    def test_not_run_by_verify_or_the_hooks(self):
        for path in [KIT / "scripts" / "verify.sh", KIT / "scripts" / "check-staged.sh"]:
            text = path.read_text(encoding="utf-8")
            for word in ("issue-create", "issue-comment", "issue-text-lib"):
                self.assertNotIn(word, text)
        for folder in ("githooks", "claude-code/hooks"):
            for path in (KIT / folder).rglob("*"):
                if path.is_file():
                    text = path.read_text(encoding="utf-8", errors="ignore")
                    self.assertNotIn("issue-create", text)
                    self.assertNotIn("issue-comment", text)


SWAP_SCRIPT = """\
set -u
set -o pipefail
here="$PWD/agent-kit/scripts"
die() { echo "lib: $2" >&2; exit "$1"; }
. agent-kit/scripts/issue-text-lib.sh
check_file_arg "$1"
bash -c "$2"
load_issue_file "$1"
printf 'LOADED:%s' "$CONTENT"
"""


class FileSwapTest(ScriptBase):
    """#63 E: the path is swapped between check_file_arg and load_issue_file (sourced, no gh)."""

    def run_swap(self, file, swap):
        script = self.work / "swap.sh"
        script.write_text(SWAP_SCRIPT, encoding="utf-8")
        return subprocess.run(["bash", str(script), file, swap], cwd=str(self.project), env=self.env,
                              stdin=subprocess.DEVNULL, capture_output=True)

    def setUp(self):
        super().setUp()
        self.outside = self.project / "outside-secret.txt"
        self.outside.write_text("QA: MARKER-OUTSIDE-SCRATCH\n", encoding="utf-8")

    def test_no_swap_loads_the_checked_file(self):
        done = self.run_swap(self.put("QA: original\n", "t.md"), "true")
        self.assertEqual(done.returncode, 0, self.shown(done))
        self.assertEqual(done.stdout, b"LOADED:QA: original\n")

    def test_a_symlink_swapped_in_after_the_check_is_refused_and_not_read(self):
        path = self.put("QA: original\n", "t.md")
        done = self.run_swap(path, f"rm {path} && ln -s {self.outside} {path}")
        self.assertEqual(done.returncode, 2, self.shown(done))
        self.assertNotIn(b"MARKER-OUTSIDE-SCRATCH", done.stdout + done.stderr)
        self.assertNotIn(b"LOADED", done.stdout)
        self.assertIn(b"lib:", done.stderr)

    def test_a_folder_swapped_for_a_symlink_after_the_check_is_refused(self):
        sub = self.project / ".scratch" / "sub"
        sub.mkdir()
        (sub / "t.md").write_text("QA: original\n", encoding="utf-8")
        elsewhere = self.project / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "t.md").write_text("QA: MARKER-OUTSIDE-SCRATCH\n", encoding="utf-8")
        done = self.run_swap(".scratch/sub/t.md", f"mv .scratch/sub .scratch/sub-old && ln -s {elsewhere} .scratch/sub")
        self.assertEqual(done.returncode, 2, self.shown(done))
        self.assertNotIn(b"MARKER-OUTSIDE-SCRATCH", done.stdout + done.stderr)

    def test_another_regular_file_swapped_in_is_refused_not_read(self):
        path = self.put("QA: original\n", "t.md")
        self.put("QA: MARKER-NEW-FILE\n", "other.md")
        done = self.run_swap(path, f"mv .scratch/other.md {path}")
        self.assertEqual(done.returncode, 2, self.shown(done))
        self.assertNotIn(b"MARKER-NEW-FILE", done.stdout + done.stderr)
        self.assertNotIn(b"LOADED", done.stdout)

    def test_a_load_without_a_prior_check_is_refused(self):
        # load_issue_file needs the device and inode check_file_arg recorded.
        script = self.work / "unchecked.sh"
        script.write_text(SWAP_SCRIPT.replace('check_file_arg "$1"\n', ""), encoding="utf-8")
        done = subprocess.run(["bash", str(script), self.put("QA: x\n"), "true"], cwd=str(self.project),
                              env=self.env, stdin=subprocess.DEVNULL, capture_output=True)
        self.assertEqual(done.returncode, 2)
        self.assertIn(b"not checked", done.stderr)
        self.assertEqual(self.calls(), [])


class MakeTargetTest(FakeGhMixin, unittest.TestCase):
    """The make targets validate before any shell runs, then run the script."""

    def setUp(self):
        self.make_gh()
        self.folder = new_workdir(REPO / ".scratch", prefix="make-issue-")
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.rel = self.folder.relative_to(REPO).as_posix()
        self.marker_rel = f"{self.rel}/marker"
        self.marker = REPO / self.marker_rel

    def put(self, data, name="t.md"):
        (self.folder / name).write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return f"{self.rel}/{name}"

    def make(self, *args, env=None):
        self.reset_logs()
        return subprocess.run(["make", "--no-print-directory", *args], cwd=str(REPO), env=env or self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")

    def assert_make_refused(self, done, target):
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(done.stdout, "")
        self.assertIn(f"Usage: make {target}", done.stderr)
        self.assertEqual(self.calls(), [], "gh was run")
        self.assertFalse(self.marker.exists(), "a marker file was created")

    def test_issue_create_runs_the_script(self):
        done = self.make("issue-create", f"FILE={self.put(CREATE_OK)}")
        self.assertEqual((done.returncode, done.stdout), (0, URL + "\n"), done.stderr)
        self.assertEqual(self.calls(), [create_call("A fine title", REAL_REPO)])
        self.assertEqual(self.gh_stdin(), b"Body line one.\nBody line two.\n")

    def test_issue_comment_runs_the_script(self):
        done = self.make("issue-comment", "N=44", f"FILE={self.put(COMMENT_OK)}")
        self.assertEqual((done.returncode, done.stdout), (0, URL + "#issuecomment-1\n"), done.stderr)
        self.assertEqual([c[:2] for c in self.calls()],
                         [["api", f"repos/{REAL_REPO}/issues/44"], ["api", f"repos/{REAL_REPO}"],
                          ["api", f"repos/{REAL_REPO}/issues/44/comments"]])
        self.assertEqual(self.gh_stdin(), COMMENT_OK.encode())

    def test_bad_files_are_refused_by_make_before_any_shell_runs(self):
        good = self.put(COMMENT_OK)
        touch = f"touch {self.marker_rel}"
        bad_files = [
            "", "--help", "-", "/etc/hostname", ".scratch/../Makefile", "Makefile", ".scratch/a b", ".scratch",
            f"$(shell {touch})", f".scratch/$(shell {touch})", f".scratch/x.md;{touch}", f".scratch/x.md`{touch}`",
            ".scratch/$(touch)x", ".scratch/x.md ", f".scratch/x.md\n{touch}", ".scratch/a'b", '.scratch/a"b',
            ".scratch/a$b", ".scratch/a\\b", "-x", ".scratchx/a.md", ".scratch/a*", ".scratch/a%b",
        ]
        for file in bad_files:
            with self.subTest(file=file, target="issue-create"):
                self.assert_make_refused(self.make("issue-create", f"FILE={file}"), "issue-create")
            with self.subTest(file=file, target="issue-comment"):
                self.assert_make_refused(self.make("issue-comment", "N=5", f"FILE={file}"), "issue-comment")
        self.assertEqual(self.make("issue-comment", "N=5", f"FILE={good}").returncode, 0)

    def test_missing_variables_are_refused(self):
        file = self.put(COMMENT_OK)
        self.assert_make_refused(self.make("issue-create"), "issue-create")
        self.assert_make_refused(self.make("issue-comment"), "issue-comment")
        self.assert_make_refused(self.make("issue-comment", f"FILE={file}"), "issue-comment")
        self.assert_make_refused(self.make("issue-comment", "N=5"), "issue-comment")
        self.assert_make_refused(self.make("issue-comment", "N=", f"FILE={file}"), "issue-comment")

    def test_bad_numbers_are_refused_by_make_before_any_shell_runs(self):
        file = self.put(COMMENT_OK)
        touch = f"touch {self.marker_rel}"
        # (Not " 1": make strips leading spaces from a command-line value, so that is "1".
        # The script-level NumberTest refuses " 1".)
        for number in ["0", "007", "-1", "1e3", "1.5", "1 ", "1 2", "1234567890", "--help",
                       f"1; {touch}", f"$(shell {touch})", f"$({touch})", f"`{touch}`", 'a"b', "1'",
                       f"1\n{touch}", "1&&echo x", "a1", "1a"]:
            with self.subTest(n=number):
                self.assert_make_refused(self.make("issue-comment", f"N={number}", f"FILE={file}"), "issue-comment")

    def test_the_environment_cannot_smuggle_a_value_either(self):
        file = self.put(COMMENT_OK)
        env = dict(self.env)
        env["N"] = f"$(shell touch {self.marker_rel})"
        self.assert_make_refused(self.make("issue-comment", f"FILE={file}", env=env), "issue-comment")

    def test_secret_in_the_file_is_refused_through_make(self):
        file = self.put("Title: x\n\n" + MATCH[1][1] + "\n")
        done = self.make("issue-create", f"FILE={file}")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(done.stdout, "")
        self.assertEqual(self.calls(), [])
        self.assertNotIn(MATCH[1][1], done.stderr)

    def test_template_and_repo_makefile_define_the_same_targets(self):
        # #198 moved issue-file-ok into Makefile.mk, where check-format uses it too.
        template = ((KIT / "templates" / "Makefile.mk").read_text(encoding="utf-8")
                    + (KIT / "templates" / "Makefile.github.mk").read_text(encoding="utf-8"))
        repo = (REPO / "Makefile").read_text(encoding="utf-8")

        def block(text, root):
            lines, inside = [], False
            for line in text.splitlines():
                if line.startswith(("issue-file-chars", "issue-strip-chars", "issue-file-ok")):
                    lines.append(line)
                    inside = False
                elif re.match(r"issue-(create|comment):", line):
                    lines.append(line)
                    inside = True
                elif inside and line.startswith("\t"):
                    lines.append(line)
                else:
                    inside = False
            return [line.replace(root, "KIT") for line in lines]

        self.assertEqual(block(template, "_docs/agent-kit"), block(repo, "agent-kit"))
        self.assertIn("bash _docs/agent-kit/scripts/issue-create.sh", template)
        self.assertIn("bash _docs/agent-kit/scripts/issue-comment.sh", template)
        self.assertIn("bash agent-kit/scripts/issue-create.sh", repo)
        self.assertIn("bash agent-kit/scripts/issue-comment.sh", repo)
        for text in (template, repo):
            self.assertRegex(text, r"(?m)^issue-create: ## ")
            self.assertRegex(text, r"(?m)^issue-comment: ## ")
            self.assertNotIn("--label", text)

    def test_the_fragment_names_only_four_targets(self):
        # #119 added issue-close and #239 pr-open; anything beyond these four is still refused.
        template = (KIT / "templates" / "Makefile.github.mk").read_text(encoding="utf-8")
        targets = re.findall(r"(?m)^([a-z][a-z-]*):(?!=)", template)
        # #294 C9 (D-294-5 q2=A) added the read-only next target.
        self.assertEqual(targets, ["issue-create", "issue-comment", "issue-close", "next", "pr-open"])


if __name__ == "__main__":
    unittest.main()
