#!/usr/bin/env python3
"""Claude Code PreToolUse hook (Bash): block shell commands the kit's rules forbid (see "Enforced by hooks" in AGENTS.md).

Blocks, with the reason and the allowed alternative:
- any command with an argument naming a `.env` file (`.env`, or `.env.*` other than
  exactly `.env.example`), whatever the command: `cat .env`, `ls .env`, `cp .env.example .env`.
  Use `.env.example`, or ask the human.
- broad staging: `git add .`, `-A`, `--all`, `-u`, `--update`, `:/`, `*`, and
  unambiguous prefixes such as `--al`; short clusters such as `-Av` and `-uA`
- `git commit -a` / `--all` (also in clusters such as `-am`, and prefixes such as `--al`)
- skipping hooks: `--no-verify` and unambiguous prefixes such as `--no-ver`, and
  `git commit -n` (also in clusters such as `-nm`)
- `git push`, except the opt-in push of the agent's own issue branch (below)
- merging a pull request: `gh pr merge` (also with options before `merge`, such as
  `gh pr -R o/r merge`, and with a redirection between or glued to the words, such as
  `gh pr 2>/dev/null merge` or `gh pr merge>out.txt`), a `gh api` call whose path ends in `/merge`
  (before any `?query` or `#fragment`), and a `gh api` call naming the GraphQL mutation
  `mergePullRequest` or `enablePullRequestAutoMerge`, at any setting (only the human
  merges into the default branch)
- changing `core.hooksPath`, including `git -c core.hooksPath=...`,
  `git -c core.hooksPath ...` and `git --config-env=core.hooksPath=...`, in any case

Line continuations (#266): a backslash-newline outside single quotes and comments is
joined before any check, as bash does, so every check (the parsed ones and the raw scan)
sees the line bash runs: `gh pr` and `merge 5` written on two lines with a backslash
ending the first are read as `gh pr merge 5`, and a backslash-newline inside a word or
double quotes joins the word. A backslash-newline inside single quotes stays, as bash
keeps it; one ending a comment (an unquoted `#` at the start of a word) is not a
continuation, so the next line stays its own command; an escaped backslash before a
newline is not one either.

Fails closed: invalid JSON, an unexpected payload, or an internal error exits 2 with a
message. `claude-code/settings.json` registers the hook as
`python3 .../guard_git.py || exit 2`, so a crash blocks instead of letting the command run.
When the command cannot be parsed, a raw scan still blocks the high-risk patterns (`git
push`, `gh pr merge`, a `gh api` `/merge` path, `--no-ver`, `core.hooksPath`, broad
`git add`, `.env`). It reads the joined text and also the text with every
backslash-newline removed, since a quote that never closes (an apostrophe in a heredoc
body, such as `don't`) stops the join for the rest of the command.

Agent push (opt-in, #257): a push is let through only when all of these hold:
- `AGENT_KIT_PUSH=1` (the project opts in, for example in `.claude/settings.json` `env`);
- an environment marker showing the push can't use the human's own login:
  `CLAUDE_CODE_REMOTE=true` (Claude Code cloud), `CODESPACES=true` (Codespaces) or
  `AGENT_KIT_SANDBOX=1` (the local sandbox's dev container, set in its `containerEnv`).
  With no marker (the "Local, no sandbox" profile) every push stays blocked;
- the whole command is exactly `git push origin <b>` or `git push -u|--set-upstream origin <b>`,
  with nothing before `git`, no other option and no other command chained to it;
- `<b>` is the current branch, is not the default branch (the target of
  `refs/remotes/origin/HEAD`, else `main`), and fully matches the issue-branch expression
  `issue-[1-9][0-9]*(-[a-z0-9]+)*` or, with `CLAUDE_CODE_REMOTE=true` only, a `claude/...`
  name. Names are matched with a regular expression in full, never with a shell glob,
  where `*` crosses `/` (`issue-*` would match `issue-1/../main`).
Force, delete, tags, `--all`, `--mirror`, `HEAD`, `:` refspecs, the default branch and every
other form stay blocked. `AGENT_KIT_CLOUD_PUSH` (the old cloud-only opt-in) is no longer
read; when it is set and `AGENT_KIT_PUSH` isn't, the block message names the rename.

`HUMAN_APPROVED=1 git commit ...` is allowed: Claude Code asks the human before
any command with an environment prefix, and that prompt is the approval check.

Exit 2 blocks the tool call and shows the message to Claude. Invalid input or an
internal error also exits 2, so a crash blocks rather than lets the command run.
Claude Code's own permission checks and the git hooks still apply. This is a guard
against habits, not a security boundary.

Known gaps (documented, not fixed): wrappers and indirection the parser can't see
(`bash -c "git push"`, `xargs git push`, `eval`, scripts, `GIT_CONFIG_*` variables,
globs such as `cat .e*`, variables such as `f=.env; cat $f`, and a command that never
names `.env` but reads it, such as `cat *` in a folder that has one). Shell keywords and
wrappers `strip_prefix` doesn't know, such as `time`, `nohup`, `env -i`, `{`, `!` and
`$'...'` quoting, get past every check (`time git push origin main`), and so do a
redirection glued after the subcommand (`git push>log origin main`) and, in the raw scan
of a command that can't be parsed, a path before the command (`/usr/bin/git push`);
#264 covers these. A line continuation inside a heredoc body or inside a string that a
shell runs later (`bash -c '...'`, `eval`) is read as the rest of the command text, not
as the shell that runs it would read it. This is a habit guard, not a security boundary: the token's permissions, the repository's rulesets
(`environments/local-sandbox/rulesets/`), the git hooks and the human's review are the
boundary. A token that can push can also merge its own pull request through the API, and
no ruleset can stop that, because GitHub can't tell the agent's token from the human:
this guard's merge refusal, each layer's ask on `gh api` and the human's review are what
stop it. A GraphQL merge whose query comes from a file (`gh api graphql --input f`,
`-F query=@f`) isn't seen either; the ask on `gh api` still prompts. The guard checks the
branch name, not where the push lands: `git push origin <b>` follows `remote.origin.push`
(a refspec such as `refs/heads/<b>:refs/heads/main`) and the remote's URL, which it
doesn't read, and it doesn't refuse `git config remote.origin.push ...`. On GitHub the
default-branch ruleset is the boundary for that; a repository without the rulesets has
none. OpenCode and Kiro run no guard, so there the push prompt is the only check of
the marker and the branch. A wrapper can skip the pre-commit hook, so the `--no-verify`
catch matters; a breach is a visible rule violation, not an accident. OpenCode's
template denies `.env` shell commands by a text pattern instead (also not a boundary).
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys

OPERATOR_CHARS = ";&|\n()"
GIT_GLOBAL_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
BROAD_ADD = {".", "./", "-A", "--all", "-u", "--update", ":/", "*", "--no-ignore-removal"}
# Long options this guard checks. Git accepts any unambiguous prefix of a long option,
# so `--no-ver` and `--al` must be read as `--no-verify` and `--all`.
FORBIDDEN_LONG = ("--no-verify", "--all", "--update")
# Options whose next token is a value, not a flag. A commit message may name `--no-verify`
# without running it.
MESSAGE_OPTS = ("-m", "--message", "-F", "--file")
# When the command cannot be parsed, these patterns are still checked in the raw text.
PUSH_REFUSED = ("Don't push. Only the orchestrator pushes its own issue branch, as the plain "
                "`git push -u origin <current branch>` under the project's push opt-in "
                "(AGENT_KIT_PUSH=1 and an environment marker); the human merges.")
MERGE_REFUSED = ("Don't merge a pull request (gh pr merge, a gh api call to a /merge path, or a "
                 "gh api graphql merge mutation). Only the human merges into the default branch.")
RAW_RISK = (
    (re.compile(r"(?:^|[;&|()\s])git\s+push(?:[\s;&|()]|$)", re.IGNORECASE), PUSH_REFUSED),
    # `<` and `>` count as word breaks too, so a redirection glued to `pr` or `merge` matches.
    (re.compile(r"(?:^|[;&|()<>\s])gh(?=[\s<>])[\s\S]*?(?<=[\s<>&])pr(?=[\s<>])[\s\S]*?"
                r"(?<=[\s<>&])merge(?=[\s;&|()<>]|$)", re.IGNORECASE),
     MERGE_REFUSED),
    (re.compile(r"(?:^|[;&|()\s])gh\s+(?:\S+\s+)*api\s.*/merge\b", re.IGNORECASE), MERGE_REFUSED),
    (re.compile(r"(?:^|[;&|()\s])gh\s+(?:\S+\s+)*api\s.*(?:mergePullRequest|enablePullRequestAutoMerge)",
                re.IGNORECASE), MERGE_REFUSED),
    (re.compile(r"--no-ver", re.IGNORECASE),
     "Never skip git hooks (--no-verify). If a hook blocks you, fix the cause or ask the human."),
    (re.compile(r"core\.hookspath", re.IGNORECASE),
     "Don't change core.hooksPath: it switches off the kit's git hooks. Ask the human."),
    (re.compile(r"(?:^|[;&|()\s])git\s+add\s+(?:\.|-A(?=[\s;&|()]|$)|-u(?=[\s;&|()]|$)|"
                r"--all(?=[\s;&|()]|$)|--al(?=[\s;&|()]|$))", re.IGNORECASE),
     "Stage explicit paths only (git add path/to/file), never everything at once."),
    (re.compile(r"\.env(?!\.example)(?:$|[\s;&|)'\"])", re.IGNORECASE),
     "don't open, print or copy `.env` files from the shell. Use `.env.example`, or ask the human."),
)


# The characters after which an unquoted `#` starts a word, and so a comment.
WORD_BREAKS = " \t\n;&|()<>"


def join_continuations(command: str) -> str:
    """Remove each backslash-newline pair that bash reads as a line continuation (#266).

    bash removes a backslash followed by a newline before it splits the line into words,
    unquoted or inside double quotes. It keeps both characters inside single quotes, and
    in a comment (an unquoted `#` at the start of a word, up to the newline), where the
    newline still ends the comment. An escaped backslash (`\\\\`) is not a continuation.
    The text is read once, left to right, so a pair removed before a `#` decides whether
    that `#` starts a word, as in bash (`a\\<newline>#b` is the word `a#b`). A backslash
    right before the newline that ends a comment is dropped and the newline kept, so the
    next line stays its own command for segments(), as bash runs it (shlex would read the
    pair as an escaped newline and glue it to the next word). Everything else is returned
    unchanged; an unclosed quote keeps its text as it is.
    """
    out = []
    quote = None
    comment = False
    word_start = True
    i, length = 0, len(command)
    while i < length:
        ch = command[i]
        if comment:
            if ch == "\\" and command[i + 1:i + 2] == "\n":
                # bash ignores the comment, so the backslash means nothing; dropped, it
                # can't make the newline part of a word for segments().
                i += 1
                continue
            out.append(ch)
            comment = ch != "\n"
            word_start = not comment
            i += 1
            continue
        if quote == "'":
            out.append(ch)
            if ch == "'":
                quote = None
            i += 1
            continue
        if ch == "\\":
            if command[i + 1:i + 2] == "\n":
                i += 2
                continue
            out.append(command[i:i + 2])
            word_start = False
            i += 2
            continue
        if quote == '"':
            if ch == '"':
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and word_start:
            comment = True
        out.append(ch)
        word_start = quote is None and not comment and ch in WORD_BREAKS
        i += 1
    return "".join(out)


def segments(command: str):
    """Split a shell command into simple commands, respecting quotes.

    Returns a list of token lists, or None if the command can't be parsed.
    """
    lexer = shlex.shlex(command, posix=True, punctuation_chars=OPERATOR_CHARS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:
        return None
    result, current = [], []
    for token in tokens:
        if token and all(ch in OPERATOR_CHARS for ch in token):
            if current:
                result.append(current)
            current = []
        else:
            current.append(token)
    if current:
        result.append(current)
    return result


REDIRECT_CHARS = "<>"
# The file-descriptor word before a redirection: `2>`, `{fd}>`.
FD_WORD = re.compile(r"[0-9]+|\{[A-Za-z_][A-Za-z0-9_]*\}")


def segments_without_redirections(command: str):
    """Split a command like segments(), with shell redirections removed (#257, F-257-13).

    `<` and `>` are read as operators here, so `gh pr 2>/dev/null merge 5`,
    `gh pr merge>out.txt 5` and `gh pr<<<y merge 5` give `gh pr merge 5`, the words bash
    passes to gh. A redirection drops its operator (`>`, `>>`, `>&`, `&>`, `>|`, `<<<`),
    the file-descriptor word before it (`2`, `{fd}`) and the word after it. A digit word
    before an operator is dropped even with a space between them, which leans to refusing.
    shlex joins a separator and a redirection written together (`;>`, `&&>`, `|>`, a
    newline then `>`) into one token; such a token is split at its first `<` or `>` (an
    `&` right before `>` stays with the redirection, as in `&>`), so the part before still
    separates the simple commands (#257, F-257-15): `true;>x gh pr merge 5` gives
    `true` and `gh pr merge 5`. Quoted `<` and `>` stay in their word. Returns None if the
    command can't be parsed.
    """
    lexer = shlex.shlex(command, posix=True, punctuation_chars=OPERATOR_CHARS + REDIRECT_CHARS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:
        return None
    result, current, skip_target = [], [], False
    for token in tokens:
        operator = bool(token) and all(ch in OPERATOR_CHARS + REDIRECT_CHARS for ch in token)
        if operator and any(ch in REDIRECT_CHARS for ch in token):
            start = min(token.index(ch) for ch in REDIRECT_CHARS if ch in token)
            if start and token[start - 1] == "&" and token[start] == ">":
                start -= 1
            if start:
                # A separator glued to the redirection (F-257-15): end the simple command.
                if current:
                    result.append(current)
                current = []
            if current and FD_WORD.fullmatch(current[-1]):
                current.pop()
            skip_target = True
            continue
        if operator:
            if current:
                result.append(current)
            current, skip_target = [], False
            continue
        if skip_target:
            skip_target = False
            continue
        current.append(token)
    if current:
        result.append(current)
    return result


def names_env_file(tokens) -> bool:
    """True if any token names a forbidden `.env` file.

    Source: `agent-kit.conf` (FORBIDDEN `.env`, `.env.*`; ALLOWED `.env.example`).
    A token matches when its last path component, after stripping a leading `<`/`>`
    redirect (`<`, `>`, `>>`, `2>`) and quotes or backticks, and also for the value of `--opt=value`, is
    exactly `.env` or starts with `.env.` and is not exactly `.env.example`.
    Whole-name, case-sensitive.
    """
    for token in tokens:
        token = re.sub(r"^[0-9]*[<>]+", "", token).strip("`'\"")
        candidates = [token]
        if "=" in token:
            candidates.append(token.split("=", 1)[1].strip("`'\""))
        for candidate in candidates:
            name = candidate.rsplit("/", 1)[-1]
            if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
                return True
    return False


def strip_prefix(tokens):
    """Drop environment assignments (VAR=value) and simple wrappers before the command."""
    while tokens and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0]) or tokens[0] in {"command", "env", "sudo"}):
        tokens = tokens[1:]
    return tokens


MERGE_MUTATIONS = re.compile(r"mergePullRequest|enablePullRequestAutoMerge", re.IGNORECASE)


def pr_subcommand_may_be_merge(args) -> bool:
    """True when `merge` may be the `gh pr` subcommand in `args` (the tokens after `pr`).

    Options can come before the subcommand (`gh pr -R o/r merge`, `--repo o/r`, `--repo=o/r`).
    An option without `=` may take the next word as its value, so a word after one isn't
    taken as the subcommand: any `merge` up to the first word that can only be the
    subcommand counts. That refuses some non-merges (`gh pr --help merge`). It sees only the
    words it is given: run_checks also passes the words with redirections removed
    (segments_without_redirections), and forms the parser can't see, the Known gaps in the
    module docstring, still get past.
    """
    may_be_value = False
    for arg in args:
        if arg.startswith("-"):
            may_be_value = "=" not in arg
            continue
        if arg == "merge":
            return True
        if not may_be_value:
            return False
        may_be_value = False
    return False


def merges_pull_request(tokens) -> bool:
    """True for `gh pr merge ...`, a `gh api` call whose path ends in `/merge` (before any
    `?query` or `#fragment`), and a `gh api graphql` call naming a merge mutation."""
    tokens = strip_prefix(tokens)
    if not tokens or tokens[0].rsplit("/", 1)[-1] != "gh":
        return False
    # Any `pr` word, so a global option's value (`gh -R o/r pr merge`) can't hide it.
    for i, token in enumerate(tokens[1:], start=1):
        if token == "pr" and pr_subcommand_may_be_merge(tokens[i + 1:]):
            return True
    if "api" in tokens[1:]:
        rest = tokens[tokens.index("api") + 1:]
        for token in rest:
            path = re.split(r"[?#]", token, maxsplit=1)[0].rstrip("/")
            if path.endswith("/merge"):
                return True
        # `gh api graphql -f query='mutation { mergePullRequest(...) }'`, in any argument.
        if any(MERGE_MUTATIONS.search(token) for token in rest):
            return True
    return False


def git_parts(tokens):
    """Return (subcommand, args) if the simple command runs git, else None."""
    tokens = strip_prefix(tokens)
    if not tokens or tokens[0].rsplit("/", 1)[-1] != "git":
        return None
    rest = tokens[1:]
    while rest and rest[0].startswith("-"):
        opt = rest.pop(0)
        if opt in GIT_GLOBAL_OPTS_WITH_VALUE and rest:
            rest.pop(0)
    if not rest:
        return None
    return rest[0], rest[1:]


def short_cluster_has(args, letter: str) -> bool:
    return any(a.startswith("-") and not a.startswith("--") and letter in a[1:] for a in args)


PUSH_PREFIXES = (["origin"], ["-u", "origin"], ["--set-upstream", "origin"])
# The issue-branch name (#257 C1), matched in full: `issue-<n>` or `issue-<n>-<slug>`.
ISSUE_BRANCH = re.compile(r"issue-[1-9][0-9]*(-[a-z0-9]+)*")
CLOUD_BRANCH = re.compile(r"claude/[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*")
# Environment markers: each shows the push can't use the human's own login.
PUSH_MARKERS = (("CLAUDE_CODE_REMOTE", "true"), ("CODESPACES", "true"), ("AGENT_KIT_SANDBOX", "1"))


def issue_branch_name_ok(name: str) -> bool:
    """True when `name` is an issue branch name: the whole name matches ISSUE_BRANCH."""
    return ISSUE_BRANCH.fullmatch(name) is not None


def git_output(*args) -> str | None:
    try:
        out = subprocess.run(["git", *args], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def current_branch() -> str | None:
    return git_output("rev-parse", "--abbrev-ref", "HEAD")


def default_branch() -> str:
    """The target of refs/remotes/origin/HEAD, else `main`."""
    target = git_output("symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    prefix = "refs/remotes/origin/"
    if target and target.startswith(prefix) and len(target) > len(prefix):
        return target[len(prefix):]
    return "main"


def push_allowed(parsed) -> bool:
    """True only for the exact opt-in push of the agent's own branch (module docstring)."""
    if os.environ.get("AGENT_KIT_PUSH") != "1":
        return False
    if not any(os.environ.get(name) == value for name, value in PUSH_MARKERS):
        return False
    if len(parsed) != 1:
        return False
    tokens = parsed[0]
    if len(tokens) < 4 or tokens[0] != "git" or tokens[1] != "push":
        return False
    args = tokens[2:]
    branch = args[-1]
    if args[:-1] not in PUSH_PREFIXES:
        return False
    cloud = os.environ.get("CLAUDE_CODE_REMOTE") == "true"
    if not (issue_branch_name_ok(branch)
            or (cloud and CLOUD_BRANCH.fullmatch(branch) and ".." not in branch)):
        return False
    if branch == default_branch():
        return False
    return branch == current_branch()


def push_refused_reason() -> str:
    if os.environ.get("AGENT_KIT_CLOUD_PUSH") and os.environ.get("AGENT_KIT_PUSH") is None:
        return (PUSH_REFUSED + " AGENT_KIT_CLOUD_PUSH is no longer read: it was renamed "
                "AGENT_KIT_PUSH (agent-kit CHANGELOG, #257).")
    return PUSH_REFUSED


def canonical_long(arg: str) -> str:
    """The forbidden long option this is an unambiguous prefix of, or the arg itself."""
    if not arg.startswith("--") or "=" in arg:
        return arg
    matches = [full for full in FORBIDDEN_LONG if full.startswith(arg)]
    return matches[0] if len(matches) == 1 else arg


def value_indices(args) -> set:
    """Indices of tokens that are values of a message or file option, not flags.

    `git commit -m "--no-verify"` mentions the flag in its message; it must not be read
    as the flag. Handles separate and attached forms.
    """
    values = set()
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in MESSAGE_OPTS:
            if i + 1 < len(args):
                values.add(i + 1)
            i += 2
            continue
        if arg.startswith(("--message=", "--file=")):
            i += 1
            continue
        if (arg.startswith("-m") and arg != "-m") or (arg.startswith("-F") and arg != "-F"):
            i += 1
            continue
        i += 1
    return values


def hooks_path_override(tokens) -> bool:
    """True if a git global option sets core.hooksPath, in any case or form.

    Catches `git -c core.hooksPath=...`, `git -c core.hooksPath ...`,
    `git -c CORE.HOOKSPATH=...` and `git --config-env=core.hooksPath=...`, including
    after another global option such as `-C <dir>`.
    """
    i = 1
    while i < len(tokens):
        arg = tokens[i]
        if arg in ("-c", "--config-env"):
            value = tokens[i + 1] if i + 1 < len(tokens) else ""
            if value.lower().startswith("core.hookspath"):
                return True
            i += 2
            continue
        if arg.startswith("--config-env="):
            if arg.split("=", 1)[1].lower().startswith("core.hookspath"):
                return True
            i += 1
            continue
        if arg.startswith("-c") and arg != "-c":
            if arg[2:].lower().startswith("core.hookspath"):
                return True
            i += 1
            continue
        if arg in GIT_GLOBAL_OPTS_WITH_VALUE:
            i += 2
            continue
        if not arg.startswith("-"):
            break
        i += 1
    return False


def check(sub: str, args) -> str | None:
    values = value_indices(args)
    flags = [canonical_long(a) for i, a in enumerate(args) if i not in values]
    if "--no-verify" in flags:
        return "Never skip git hooks (--no-verify). If a hook blocks you, fix the cause or ask the human."
    if sub == "add":
        if any(a in BROAD_ADD for a in flags) or short_cluster_has(flags, "A") or short_cluster_has(flags, "u"):
            return "Stage explicit paths only (git add path/to/file), never everything at once."
    if sub == "commit":
        if "--all" in flags or short_cluster_has(flags, "a"):
            return "Don't use git commit -a. Stage explicit paths with git add, then commit."
        if short_cluster_has(flags, "n"):
            return "Never skip git hooks (git commit -n). If a hook blocks you, fix the cause or ask the human."
    if sub == "push":
        return push_refused_reason()
    if (sub == "config" and any(a.lower() == "core.hookspath" for a in flags)
            and not any(a.startswith("--get") for a in flags)):
        return "Don't change core.hooksPath: it switches off the kit's git hooks. Ask the human."
    return None


def run_checks(command: str) -> None:
    # Every reading below, the raw scan included, sees the line bash runs (#266).
    command = join_continuations(command)
    parsed = segments(command)
    if parsed is None:
        # An unclosed quote (an apostrophe in a heredoc body) stops the join, so the scan
        # also reads the text with every backslash-newline removed (F-266-1). It only refuses.
        stripped = command.replace("\\\n", "")
        for pattern, reason in RAW_RISK:
            if pattern.search(command) or pattern.search(stripped):
                print(f"Blocked by the agent kit: {reason} The command could not be parsed, so it "
                      "was checked for high-risk patterns; simplify it and try again.", file=sys.stderr)
                sys.exit(2)
        sys.exit(0)
    for tokens in parsed:
        if names_env_file(tokens):
            print("Blocked by the agent kit: don't open, print or copy `.env` files from the shell. "
                  "Use `.env.example`, or ask the human.", file=sys.stderr)
            sys.exit(2)
        if hooks_path_override(tokens):
            print("Blocked by the agent kit: Don't change core.hooksPath: it switches off the kit's "
                  "git hooks. Ask the human.", file=sys.stderr)
            sys.exit(2)
        if merges_pull_request(tokens):
            print(f"Blocked by the agent kit: {MERGE_REFUSED}", file=sys.stderr)
            sys.exit(2)
        parts = git_parts(tokens)
        if not parts:
            continue
        if parts[0] == "push" and push_allowed(parsed):
            continue
        reason = check(*parts)
        if reason:
            print(f"Blocked by the agent kit: {reason}", file=sys.stderr)
            sys.exit(2)
    # A redirection between or glued to `pr` and `merge` (F-257-13): check the words gh gets.
    if any(merges_pull_request(tokens) for tokens in segments_without_redirections(command) or []):
        print(f"Blocked by the agent kit: {MERGE_REFUSED}", file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


def main() -> None:
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError("the hook payload is not an object")
        tool = payload.get("tool_name")
        if tool is not None and not isinstance(tool, str):
            raise ValueError("tool_name is not text")
        if tool and tool != "Bash":
            sys.exit(0)
        tool_input = payload.get("tool_input")
        if tool_input is not None and not isinstance(tool_input, dict):
            raise ValueError("tool_input is not an object")
        command = (tool_input or {}).get("command")
        if command is None:
            command = ""
        if not isinstance(command, str):
            raise ValueError("the command is not text")
        run_checks(command)
    except SystemExit:
        raise
    except Exception as exc:
        print("Blocked by the agent kit: the git guard could not check this command "
              f"({type(exc).__name__}). Ask the human to check the hook.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
