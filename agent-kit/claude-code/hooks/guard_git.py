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
- `git push`, except the opt-in push of the agent's own issue branch (below), and git's
  plumbing pushes `git send-pack` and `git http-push` (#281, D-281-2); also `git subtree
  push`, read as any word `push` after `git subtree`, since its options may come first
  (`git subtree -P d push`; #283, D-283-1)
- a git remote helper run directly: any `git remote-<name>` or `git-remote-<name>`, such as
  `git remote-https`, which can push, or `git remote-ext`, which runs the command its URL
  names (#283, D-283-1)
- merging a pull request: `gh pr merge` (also with options before `merge`, such as
  `gh pr -R o/r merge`, and with a redirection between or glued to the words, such as
  `gh pr 2>/dev/null merge` or `gh pr merge>out.txt`), a `gh api` call whose path ends in `/merge`
  (before any `?query` or `#fragment`), and a `gh api` call naming the GraphQL mutation
  `mergePullRequest`, `enablePullRequestAutoMerge` or `enqueuePullRequest` (a merge
  queue merges what it holds), at any setting (only the human merges into the default branch)
- changing `core.hooksPath`, including `git -c core.hooksPath=...`,
  `git -c core.hooksPath ...` and `git --config-env=core.hooksPath=...`, in any case.
  `git config` writes to core.hooksPath are refused; a read (`--get` and the other git
  config read options: `--get-all`, `--get-regexp`, `--get-urlmatch`, `--get-color`,
  `--get-colorbool`) is let through only where git reads it as an option, before the key,
  and no negated form (`--no-get`) turns it off (#280). So `git config core.hooksPath /x
  --get` and `git config -f --get core.hooksPath /x` are refused. It fails closed: an
  option before the key that the guard can't place (unknown, or an abbreviation of one that
  takes a value), another action (`--unset`, `--list`), or a redirection before `--get`
  means the command isn't read as a read. `git config` renaming or removing a section
  (`--rename-section`, `--remove-section`, a unique prefix such as `--ren`, or git 2.46's
  `rename-section` and `remove-section`) is refused when a later word is `core`, in any
  case: it can set or drop core.hooksPath without naming it (#283, F-280-1)
- a git alias defined in the command, whatever it runs (#281, D-281-1): `git -c alias.<name>=...`,
  `git -calias.<name>=...`, `git --config-env alias.<name>=...` and
  `git --config-env=alias.<name>=...`, in any case, also after other global options

Finding the command (#264): in each simple command, the checks start from every word
whose last path part is `git` or `gh`, not only from the first word, so a keyword or
wrapper before it doesn't hide it: `time`, `if ...; then`, `do`, `{`, `!`, `coproc`,
`nohup`, `exec`, `nice -n 5`, `timeout 5`, `env -i`, `sudo -u x`, `command -p`, `stdbuf`,
`setsid`, `xargs`, `find -exec`, a redirection (`>x git push origin main`) or an
assignment. A word whose last path part is `git-<sub>`, git's dashed program in its exec
path (`/usr/lib/git-core/git-push`, `"$(git --exec-path)"/git-push`), is read as
`git <sub>` (#281). These three names, `git`, `gh` and `git-<sub>`, are read in any case
and with or without a trailing `.exe` (`GIT`, `/usr/bin/Git`, `gh.exe`, `git-push.exe`),
as a case-insensitive disk or WSL finds them; git under any other name is a known gap
(#283, D-283-2). The subcommand is read in any case too (`git HTTP-PUSH`), but the push
opt-in needs `git push` exactly. It is the first word after git's global options, and
the git 2.43 options that take the next word as their value read it that way: `-C`,
`-c`, `--git-dir`, `--work-tree`, `--namespace`, `--attr-source`, `--config-env` and
`--shallow-file` (so `git --attr-source HEAD push` is `git push`). Before the checks,
`$'...'` is decoded as bash decodes ANSI-C quoting (hex, octal, `u` and `U` Unicode,
control and letter escapes; decode_ansi_c) and `$"..."` is read as `"..."`, so
`git $'push'` and its hex-escaped form are `git push`.
Comments are read three ways, and the command is refused if any reading refuses
(D-264-9): with every comment dropped; with an unquoted `#` comment dropped, as bash
ignores it, until a `$(`, a backtick, a `${` or a `$[` has appeared outside single
quotes, or, outside any quotes, a part where bash reads a `#` at the start of a word as
text (an arithmetic command `((`, also `for ((`, a compound assignment `=(`, the regex
word after `=~`, an extglob pattern such as `@(`, or an array subscript `a[`), after
which comments are kept; and with no comment dropped, every `#` and the words after it
checked as words, since bash may read a `#` as text in a place the guard doesn't know
(F-264-10). Every reading is then taken again on the text joined as if no `#` started
a comment (run_checks(), F-264-11): there every backslash-newline outside single quotes
is removed, comments or not, and one inside single quotes stays, as bash keeps it. When
it can't be parsed, as when a comment holds an apostrophe (`# it's`), it fails closed
without refusing plain comments: the text from the first comment to the end gets the
raw scan below, and the
command is also read with only the comments whose quotes don't close dropped. When it
can be parsed but a comment holds a quote (`'` or `"`), the whole text gets the raw scan
(F-264-12, D-264-10): bash ignores the quotes in a real comment, but every reading pairs
them, so a quote in one comment can pair with one in a later comment and hide the lines
between in every reading while bash runs them. The git and gh checks read each
simple command twice, as written and with its redirections removed, and refuse if either
reading refuses, so a redirection glued to a word (`git push>log origin main`) doesn't
hide it. The text inside backticks
and `$(...)`, unquoted or inside double quotes, is checked as its own commands;
single quotes and a backslash keep it literal, as in bash.

Over-refused by design (#264, failing closed): a bare `git` or `gh` word followed by a
forbidden subcommand as plain arguments, such as `echo git push origin main`,
`man git push`, `rg git push`, `git log --grep git push` and `true &>x gh pr merge 5`
(bash runs `true` with those words as arguments); a `git-<sub>` word read as a command
(#281), such as `man git-push` or `ls /usr/lib/git-core/git-push`; a harmless git alias
defined in the command (D-281-1), such as `git -c alias.st=status st`; a word `push` after
`git subtree` that isn't its command, such as `git subtree split -P push` or a branch named
`push` (#283); a remote helper run only to read (`git remote-https` fed `list`), any
`git-remote-<name>` word, such as `ls /usr/lib/git-core/git-remote-https`, and text read as
commands that says `git remote-tracking` (#283); the names in another case, such as
`echo GIT push`, or a commit message naming `GIT push` where the raw scan reads it (#283); a
word `core` after a `git config` section action that leaves the repository's core section
alone, such as a scratch file's own section (`git config --file x --remove-section core`) or
a comment (`git config --remove-section foo # not core`) (#283); a heredoc body
line naming one, such as a commit message line `Refuse time git push origin main` or a
backticked command in `git commit -F - <<'EOF'`, because heredoc bodies are read as
commands; and a comment
naming a forbidden git or gh command, wherever it is (D-264-9), such as
`true # git push origin main`, a comment line `# then git push origin main`,
`x=$(date) # then git push origin main` or `(( n++ )) # then git push origin main`
(one reading keeps every comment, above). Its words count as the command's own, so a
comment after a git command that names a forbidden option of it (`git status # never
--no-verify`), and a comment naming a `.env` file (`ls # not .env`), are refused too,
as they were before #264. After a comment whose quotes don't close
(`# it's`), the rest of the command gets the raw scan, which can't trust quotes, so a
later line naming a forbidden command or option even in quotes is refused, such as
`git status # it's` followed by `git commit -m 'fix -n handling'`. After a comment
whose quotes do close (`# a "quoted" note`), the whole command gets the raw scan
(D-264-10), so a forbidden command or option named anywhere in it, even in quotes or in a
heredoc body, is refused, such as `git commit -m "Fix --no-verify docs" # see "notes"`,
`git config --get core.hooksPath # the 'value'`, or a heredoc commit message with a line
`Guard fix (#264, "fix 5")` and a line naming `--no-verify`. A comment that names none
stays allowed, apostrophes included. Quote the words, or write the message to a file and
use `git commit -F <file>`.

Line continuations (#266): a backslash-newline outside single quotes and comments is
joined before any check, as bash does, so every check (the parsed ones and the raw scan)
sees the line bash runs: `gh pr` and `merge 5` written on two lines with a backslash
ending the first are read as `gh pr merge 5`, and a backslash-newline inside a word or
double quotes joins the word. A backslash-newline inside single quotes stays, as bash
keeps it; one ending a comment (an unquoted `#` at the start of a word) is not a
continuation, so the next line stays its own command (the no-drop reading above also
joins it, failing closed); an escaped backslash before a newline is not one either.

Fails closed: invalid JSON, an unexpected payload, or an internal error exits 2 with a
message. `claude-code/settings.json` registers the hook as
`python3 .../guard_git.py || exit 2`, so a crash blocks instead of letting the command run.
When the command cannot be parsed, a raw scan still blocks the high-risk patterns (`git
push`, `git send-pack`, `git http-push`, `git subtree` then `push`, `git remote-<name>`, a
git alias defined in the command (`-c alias.`, `--config-env alias.`), `gh pr merge`, a
`gh api` `/merge` path, `--no-ver`, `git commit -n` alone or in a short cluster where `n`
comes before any letter that takes a value, `core.hooksPath`, `git config` with a section
action then `core`, broad `git add`, `.env`), with or without a path (`/usr/bin/git`) or a
backtick before `git` or `gh`. It also reads the text with `git-<sub>` as `git <sub>`
and with git's global options after a `git` word removed (#281), so
`/usr/lib/git-core/git-push` and `git --attr-source HEAD push` match, and once more with
`git`, `gh` and `git-<sub>` in lower case and without `.exe` (#283). The raw scan can't
trust quotes, so it also refuses a message naming such a flag, such as
`git commit -m 'fix -n handling'`. It reads the joined text and also the text with every
backslash-newline removed, since a quote that never closes (an apostrophe in a heredoc
body, such as `don't`) stops the join for the rest of the command.

Agent push (opt-in, #257): a push is let through only when all of these hold:
- `AGENT_KIT_PUSH=1` (the project opts in, for example in `.claude/settings.json` `env`);
- an environment marker showing the push can't use the human's own login:
  `CLAUDE_CODE_REMOTE=true` (Claude Code cloud), `CODESPACES=true` (Codespaces) or
  `AGENT_KIT_SANDBOX=1` (the local sandbox's dev container, set in its `containerEnv`).
  With no marker (the "Local, no sandbox" profile) every push stays blocked;
- the whole command is exactly `git push origin <b>` or `git push -u|--set-upstream origin <b>`,
  as written (no `$'...'` quoting, comment, redirection or substitution), with nothing
  before `git`, no other option and no other command chained to it;
- `<b>` is the current branch, is not the default branch (the target of
  `refs/remotes/origin/HEAD`, else `main`), and fully matches the issue-branch expression
  `issue-[1-9][0-9]*(-[a-z0-9]+)*` or, with `CLAUDE_CODE_REMOTE=true` only, a `claude/...`
  name. Names are matched with a regular expression in full, never with a shell glob,
  where `*` crosses `/` (`issue-*` would match `issue-1/../main`).
The current and default branch are read in the folder the payload's `cwd` names (#264),
where the command runs; with no `cwd` they are read in the hook's own folder. A `cwd`
that isn't text exits 2; one that doesn't exist or isn't in a git repository refuses
the push.
Force, delete, tags, `--all`, `--mirror`, `HEAD`, `:` refspecs, the default branch and every
other form stay blocked. `AGENT_KIT_CLOUD_PUSH` (the old cloud-only opt-in) is no longer
read; when it is set and `AGENT_KIT_PUSH` isn't, the block message names the rename.

`HUMAN_APPROVED=1 git commit ...` is allowed: Claude Code asks the human before
any command with an environment prefix, and that prompt is the approval check.

Exit 2 blocks the tool call and shows the message to Claude. Invalid input or an
internal error also exits 2, so a crash blocks rather than lets the command run.
Claude Code's own permission checks and the git hooks still apply. This is a guard
against habits, not a security boundary.

Known gaps (documented, not fixed; this docstring is the full list): commands in a
string a shell runs later (`bash -c "git push"`, `sh -c`, `eval`, `env -S "..."`,
`ssh host "..."`); scripts and shell functions defined elsewhere, and git aliases
defined outside the command, as in a git config file, including one `git config` sets
earlier or in the same command (`git config alias.p push; git p origin main`; only a
`-c alias.*` or `--config-env alias.*` definition is refused, #281); a symlink, hard link
or copy of git or gh under another basename (`ln -s /usr/bin/git .scratch/g; .scratch/g push
origin main`), and `.exe` on a subcommand after `git` (`git http-push.exe`; not tried on
Windows) (#283); a variable holding
the command or a word of it (`$cmd`, `git $sub`) or the env file's name
(`f=.env; cat $f`); a substitution that supplies the command word, the subcommand, or
an option or its value such as an alias definition or the `-c` before it
(`$(echo git) push origin main`, `` `echo git` push origin main ``,
`git $(echo push) origin main`, `git -c $(printf alias.p=push) p origin main`): the text
inside it is checked as its own command, not what it prints; globs such as `cat .e*`; a
command that never names the env file but reads it, such as `cat *` in a folder that
has one; a broad add through pathspec magic, such as `git add ':(top)'`; `GIT_CONFIG_*`
variables; the routes that set core.hooksPath without naming the key in a `git config`
or `git -c` command (D-280-1): `git config include.path <file>` (or
`git -c include.path=<file>`) with a file another command wrote that sets it,
`.git/config` edited with a file tool, and `git config --edit` (`-e`, or git 2.46's
`git config edit`) with an editor given in the command that writes it (`GIT_EDITOR=...`,
`git -c core.editor=...`; #283, F-280-1); in the raw scan of a command that can't be
parsed, quoting read literally (`git $'push'` is not
decoded there); so the F-264-12 forms whose forbidden word is quoted (D-264-10): when a
quote in a real comment pairs with a later quote in every reading, the lines between get
only that raw scan, so `"git" push origin main`, `git $'push' origin main`,
`gh pr "merge" 5`, `git commit --no-v''erify` and `git add "-A"` there get past, whether
every reading parses or the no-drop reading can't. Heredoc bodies are read as commands, not as data (the over-refusal
above; #273). Under Antigravity the branch is read in the adapter's run folder (its first
workspace folder), because the adapter forwards no `cwd`. A line continuation inside a heredoc body or inside a string that a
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

import bisect
import json
import os
import re
import shlex
import subprocess
import sys

OPERATOR_CHARS = ";&|\n()"
# The git 2.43 global options that take the next word as their value (#281 C3): the
# usage text of git 2.43.0 (`git` with no arguments) and `git <option> <value> version`
# run for each candidate. `--attr-source` and the undocumented `--shallow-file` are not in
# the usage text; `--exec-path`, `--list-cmds` and `--super-prefix` take no separate value.
GIT_GLOBAL_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace",
                              "--attr-source", "--config-env", "--shallow-file"}
# git's own name for a dashed program in its exec path: `git-push` runs `git push` (#281).
GIT_DASHED = "git-"
# The git subcommands that push: `push`, and the plumbing `send-pack` and `http-push`
# (#281 C10, D-281-2).
PUSH_SUBCOMMANDS = ("push", "send-pack", "http-push")
BROAD_ADD = {".", "./", "-A", "--all", "-u", "--update", ":/", "*", "--no-ignore-removal"}
# Long options this guard checks. Git accepts any unambiguous prefix of a long option,
# so `--no-ver` and `--al` must be read as `--no-verify` and `--all`.
FORBIDDEN_LONG = ("--no-verify", "--all", "--update")
# Options whose next token is a value, not a flag. A commit message may name `--no-verify`
# without running it.
MESSAGE_OPTS = ("-m", "--message", "-F", "--file")
PUSH_REFUSED = ("Don't push. Only the orchestrator pushes its own issue branch, as the plain "
                "`git push -u origin <current branch>` under the project's push opt-in "
                "(AGENT_KIT_PUSH=1 and an environment marker); the human merges.")
MERGE_REFUSED = ("Don't merge a pull request (gh pr merge, a gh api call to a /merge path, or a "
                 "gh api graphql merge mutation). Only the human merges into the default branch.")
NO_VERIFY_REFUSED = "Never skip git hooks (--no-verify). If a hook blocks you, fix the cause or ask the human."
COMMIT_N_REFUSED = ("Never skip git hooks (git commit -n). If a hook blocks you, fix the cause or "
                    "ask the human.")
HOOKS_PATH_REFUSED = "Don't change core.hooksPath: it switches off the kit's git hooks. Ask the human."
BROAD_ADD_REFUSED = "Stage explicit paths only (git add path/to/file), never everything at once."
ALIAS_REFUSED = ("Don't define a git alias in the command (git -c alias.<name>=... or "
                 "--config-env alias.<name>=...); run the git command itself, or ask the human.")
REMOTE_HELPER_REFUSED = ("Don't run a git remote helper (git remote-<name>, git-remote-<name>) directly: it can "
                         "push, or run a command its URL names. Use git fetch or git ls-remote, or ask the "
                         "human.")
CORE_SECTION_REFUSED = ("Don't rename a git config section to or from `core`, or remove `core`: it holds "
                        "core.hooksPath (the kit's git hooks) and git's other core settings. Ask the human.")
ENV_REFUSED = "don't open, print or copy `.env` files from the shell. Use `.env.example`, or ask the human."
# What may come before `git` or `gh` in the raw scan (#264 C6, C7): a word break, a
# backtick, and a path (`/usr/bin/`, `./`).
RAW_START = r"(?:^|[;&|()<>\s`])(?:[^\s;&|()<>`]*/)?"


class InOrder:
    """Words in order, as one regex `w1[\\s\\S]*?w2[\\s\\S]*?w3` reads them, in linear time.

    Each step is a regex for one word, its context in lookarounds; each later word may
    start anywhere from the end of the one before. Taking the first match of each step
    leaves the most room for the next, so one pass decides it. The single regex with
    unbounded gaps backtracks over every pair of earlier words: cubic time (#264 fix 6).
    """

    def __init__(self, *steps, flags=0):
        self.steps = [re.compile(step, flags) for step in steps]

    def search(self, text: str) -> bool:
        pos = 0
        for step in self.steps:
            match = step.search(text, pos)
            if not match:
                return False
            pos = match.end()
        return True


class GhApiCall:
    """`gh`, a later word `api`, then `tail` on the rest of the line after `api` and the
    whitespace character after it: the regex `gh\\s+(?:\\S+\\s+)*api\\s.*<tail>` in
    O(n log n) time instead of quadratic (#264 fix 6)."""

    GH = re.compile(RAW_START + r"gh(?=\s)", re.IGNORECASE)
    API = re.compile(r"(?<=\s)(?=api\s)", re.IGNORECASE)

    def __init__(self, tail: str):
        self.tail = re.compile(r"(?=(?:%s))" % tail, re.IGNORECASE)

    def search(self, text: str) -> bool:
        gh = self.GH.search(text)
        if not gh:
            return False
        tails = [match.start() for match in self.tail.finditer(text, gh.end())]
        newlines = [i for i, char in enumerate(text) if char == "\n"]
        for api in self.API.finditer(text, gh.end()):
            rest = api.start() + 4  # where `.*` starts: after `api` and one whitespace
            t = bisect.bisect_left(tails, rest)
            n = bisect.bisect_left(newlines, rest)
            if t < len(tails) and (n == len(newlines) or tails[t] < newlines[n]):
                return True
        return False


class InOneCommand:
    """`git`, then a match of each of `steps` in order, all in one command, such as
    `git commit` then `-n`: `git[ \\t](?:[^;&|\\n]*?[ \\t])?commit[ \\t](?:[^;&|\\n]*?[ \\t])?-n`
    in linear time. Per command (text up to `;`, `&`, `|` or a newline), the first `git` and
    the first match of each step leave the most room; the single regex was cubic on one long
    line (#264 fix 6)."""

    GIT = re.compile(RAW_START + r"git(?=[ \t])", re.IGNORECASE)
    BREAK = re.compile(r"[;&|\n]")

    def __init__(self, *steps):
        self.steps = [re.compile(step) for step in steps]

    def search(self, text: str) -> bool:
        pos = 0
        while True:
            git = self.GIT.search(text, pos)
            if not git:
                return False
            stop = self.BREAK.search(text, git.end())
            end = stop.start() if stop else len(text)
            at = git.end()
            for step in self.steps:
                match = step.search(text, at, end)
                if not match:
                    break
                at = match.end()
            else:
                return True
            if not stop:
                return False
            pos = end  # the break may start the next `git` match


# The words after `git` that InOneCommand looks for. The subcommand is compared in any case (#283).
RAW_COMMIT = r"(?<=[ \t])(?i:commit)(?=[ \t])"
# `n` before any letter that takes the rest of the cluster as its value (git reads a
# cluster left to right: `m`, `F`, `c`, `C`, `t`, `S`, `u`). Case matters here.
RAW_COMMIT_N = r"(?<=[ \t])-(?:(?![mFcCtSu])[A-Za-z])*n"
# A whole word, in quotes or not; `%s` is the word (#283 C1, C10).
RAW_WHOLE = r"(?<=[ \t'\"])%s(?=[\s;&|()<>`'\"]|$)"
RAW_SUBTREE_PUSH = (RAW_WHOLE % "(?i:subtree)", RAW_WHOLE % "push")
# `--ren...` and `--rem...` hold every unique prefix of the two options (SECTION_ACTIONS).
RAW_CORE_SECTION = (RAW_WHOLE % "(?i:config)", RAW_WHOLE % r"(?:--re[nm][a-z-]*|(?:rename|remove)-section)",
                    RAW_WHOLE % "(?i:core)")


# When the command cannot be parsed, these patterns are still checked in the raw text.
# Each runs in linear or near-linear time in the text's length (#264 fix 6): the hook runs
# on every Bash call, and one that runs past the tool's hook timeout may let it through.
RAW_RISK = (
    (re.compile(RAW_START + r"git\s+(?:push|send-pack|http-push)(?:[\s;&|()<>`]|$)", re.IGNORECASE),
     PUSH_REFUSED),
    # A git alias defined in the command (#281 C2, C9), the key in any case, with or
    # without a space or a quote after `-c`, and `--config-env` with `=` or a space.
    (re.compile(r"(?<![^\s;&|()<>`'\"])(?:-c[ \t]*|--config-env(?:=|[ \t]+))['\"]?(?i:alias\.)"),
     ALIAS_REFUSED),
    # `<` and `>` count as word breaks too, so a redirection glued to `pr` or `merge` matches.
    (InOrder(RAW_START + r"gh(?=[\s<>])", r"(?<=[\s<>&])pr(?=[\s<>])",
             r"(?<=[\s<>&])merge(?=[\s;&|()<>`]|$)", flags=re.IGNORECASE),
     MERGE_REFUSED),
    (GhApiCall(r"/merge\b"), MERGE_REFUSED),
    (GhApiCall(r"mergePullRequest|enablePullRequestAutoMerge|enqueuePullRequest"), MERGE_REFUSED),
    (re.compile(r"--no-ver", re.IGNORECASE), NO_VERIFY_REFUSED),
    # `git commit -n` within one command (#264 C8).
    (InOneCommand(RAW_COMMIT, RAW_COMMIT_N), COMMIT_N_REFUSED),
    # `git subtree` then `push`, a remote helper, and `git config` renaming or removing the
    # core section (#283 C1, C2, C10).
    (InOneCommand(*RAW_SUBTREE_PUSH), PUSH_REFUSED),
    (re.compile(RAW_START + r"git[ \t]+remote-[^\s;&|()<>`]", re.IGNORECASE), REMOTE_HELPER_REFUSED),
    (InOneCommand(*RAW_CORE_SECTION), CORE_SECTION_REFUSED),
    (re.compile(r"core\.hookspath", re.IGNORECASE), HOOKS_PATH_REFUSED),
    (re.compile(RAW_START + r"git\s+add\s+(?:\.|-A(?=[\s;&|()<>`]|$)|-u(?=[\s;&|()<>`]|$)|"
                r"--all(?=[\s;&|()<>`]|$)|--al(?=[\s;&|()<>`]|$))", re.IGNORECASE),
     BROAD_ADD_REFUSED),
    (re.compile(r"\.env(?!\.example)(?:$|[\s;&|)'\"])", re.IGNORECASE), ENV_REFUSED),
)

# The raw scan also reads the text with git's other spellings rewritten to `git <sub>`
# (#281 C9), so RAW_RISK's patterns match them: a `git-` at the start of a word or after
# a `/` becomes `git ` (`/usr/lib/git-core/git-push` reads as `.../git push`), and the
# global options after a `git` word are removed, a value-taking one with its value
# (`git --attr-source HEAD push` reads as `git push`). Each is one left-to-right pass with
# nothing after the repeated group that can fail, so it runs in linear time.
RAW_WORD = r"[^\s;&|()<>`]+"
RAW_DASHED = re.compile(r"(?<![^\s;&|()<>`/])git-")
RAW_GLOBAL_OPTIONS = re.compile(
    r"(?<![^\s;&|()<>`/])(git)(?:[ \t]+(?:(?:%s)[ \t]+%s|-%s))+"
    % ("|".join(re.escape(opt) for opt in sorted(GIT_GLOBAL_OPTS_WITH_VALUE)), RAW_WORD, RAW_WORD))


def raw_simplified(text: str) -> str:
    """`text` with `git-<sub>` read as `git <sub>` and git's global options removed."""
    return RAW_GLOBAL_OPTIONS.sub(r"\1", RAW_DASHED.sub("git ", text))


# `git`, `gh` or `git-<sub>` in any case, with or without `.exe`, as the last path part of a
# word (#283 C3): command_name() for the raw scan.
RAW_NAME = re.compile(r"(?<![^\s;&|()<>`/])(git-[^\s;&|()<>`/]*?|git|gh)(?:\.exe)?(?=[\s;&|()<>`]|$)",
                      re.IGNORECASE)


def raw_named(text: str) -> str:
    """`text` with each RAW_NAME word in lower case and without `.exe`."""
    return RAW_NAME.sub(lambda match: match.group(1).lower(), text)


# The characters after which an unquoted `#` starts a word, and so a comment.
WORD_BREAKS = " \t\n;&|()<>"


def opens_substitution(text: str, i: int) -> bool:
    """True when a `$(`, a backtick, a `${` or a `$[` starts at `text[i]` (F-264-5, F-264-7)."""
    return text[i] == "`" or (text[i] == "$" and text[i + 1:i + 2] in ("(", "{", "["))


# A name and `[` at the start of a word: an array subscript, which bash reads up to its
# `]` as one word, `#` and blanks included (`declare -A a; a[x #]=1`).
SUBSCRIPT_START = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\[")


def opens_nesting(text: str, i: int, word_start: bool) -> bool:
    """True when, outside quotes, `text[i]` starts a part of the command where bash may
    read a later `#` at the start of a word as text, not as a comment (F-264-5, F-264-7).

    Besides opens_substitution(): an arithmetic command `((` (also `for ((`), a compound
    assignment `=(` (its `[...]` subscripts), the regex word after `=~` in `[[ ... ]]`, an
    extglob pattern (`?(`, `*(`, `+(`, `@(`, `!(`) and a name followed by `[` at the start
    of a word. bash reads each of these up to its closing character, where a `#` is text.
    """
    if opens_substitution(text, i):
        return True
    pair = text[i:i + 2]
    if pair in ("((", "=(") or (pair[1:] == "(" and pair[0] in "?*+@!"):
        return True
    if not word_start:
        return False
    if pair == "=~" and text[i + 2:i + 3] in ("", " ", "\t", "\n"):
        return True
    return SUBSCRIPT_START.match(text, i) is not None


def join_continuations(command: str, keep_comments: bool = False) -> str:
    """Remove each backslash-newline pair that bash reads as a line continuation (#266).

    bash removes a backslash followed by a newline before it splits the line into words,
    unquoted or inside double quotes. It keeps both characters inside single quotes, and
    in a comment (an unquoted `#` at the start of a word, up to the newline), where the
    newline still ends the comment. An escaped backslash (`\\\\`) is not a continuation.
    The text is read once, left to right, so a pair removed before a `#` decides whether
    that `#` starts a word, as in bash (`a\\<newline>#b` is the word `a#b`). A backslash
    right before the newline that ends a comment is dropped and the newline kept, so the
    next line stays its own command for segments(), as bash runs it (shlex would read the
    pair as an escaped newline and glue it to the next word). Inside ANSI-C quoting
    (`$'...'`) a backslash escapes the next character, so `\\'` doesn't close it (#264).
    Once a `$(`, a backtick, a `${` or a `$[` has appeared outside single quotes, or
    another part opens_nesting() names (such as `((`) outside quotes, no later `#` starts
    a comment (F-264-1, F-264-5, F-264-7), as in normalize(): this flat reading can't
    follow what is nested inside them, so it fails closed and joins.
    With `keep_comments`, no `#` starts a comment, so every backslash-newline outside
    single quotes is joined: the text for check_text()'s reading that drops no comment
    (D-264-9), as bash joins it when it reads a `#` as text (F-264-11).
    Everything else is returned unchanged; an unclosed quote keeps its text as it is.
    """
    out = []
    quote = None
    comment = False
    word_start = True
    opened = False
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
        if quote == "$'":
            if ch == "\\":
                out.append(command[i:i + 2])
                i += 2
                continue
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
            elif opens_substitution(command, i):
                opened = True
        elif ch == "$" and command[i + 1:i + 2] == "'":
            out.append("$'")
            quote = "$'"
            word_start = False
            i += 2
            continue
        elif ch in "'\"":
            quote = ch
        elif opens_nesting(command, i, word_start):
            opened = True
        elif ch == "#" and word_start and not opened and not keep_comments:
            comment = True
        out.append(ch)
        word_start = quote is None and not comment and ch in WORD_BREAKS
        i += 1
    return "".join(out)


ANSI_C_LETTERS = {"a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "n": "\n",
                  "r": "\r", "t": "\t", "v": "\v", "\\": "\\", "'": "'", '"': '"', "?": "?"}
ANSI_C_NUMERIC = (("x", 16, 2), ("u", 16, 4), ("U", 16, 8))


def decode_ansi_c(body: str) -> str:
    """Decode the text of `$'...'` as bash does (#264 C3).

    The letter escapes of the bash manual (`\\a`, `\\b`, `\\e`, `\\E`, `\\f`, `\\n`, `\\r`,
    `\\t`, `\\v`, `\\\\`, `\\'`, `\\"`, `\\?`), `\\NNN` (one to three octal digits), `\\xHH`
    (one or two hex digits), `\\uHHHH`, `\\UHHHHHHHH` and `\\cX` (control-X). Any other
    backslash is kept with the character after it, as bash keeps it.
    """
    out = []
    i, length = 0, len(body)
    while i < length:
        ch = body[i]
        if ch != "\\" or i + 1 >= length:
            out.append(ch)
            i += 1
            continue
        nxt = body[i + 1]
        if nxt in ANSI_C_LETTERS:
            out.append(ANSI_C_LETTERS[nxt])
            i += 2
            continue
        if nxt in "01234567":
            digits = re.match(r"[0-7]{1,3}", body[i + 1:]).group(0)
            out.append(chr(int(digits, 8) & 0xFF))
            i += 1 + len(digits)
            continue
        numeric = next((spec for spec in ANSI_C_NUMERIC if spec[0] == nxt), None)
        if numeric:
            match = re.match(r"[0-9A-Fa-f]{1,%d}" % numeric[2], body[i + 2:])
            if match:
                value = int(match.group(0), numeric[1])
                out.append(chr(value) if value <= 0x10FFFF else chr(0xFFFD))
                i += 2 + len(match.group(0))
                continue
        if nxt == "c" and i + 2 < length:
            out.append(chr(ord(body[i + 2]) & 0x1F))
            i += 3
            continue
        out.append(body[i:i + 2])
        i += 2
    return "".join(out)


def single_quoted(text: str) -> str:
    """`text` as one single-quoted shell word."""
    return "'" + text.replace("'", "'\\''") + "'"


def comment_leaves_quote_open(text: str, start: int) -> bool:
    """True when a quote opened in the comment whose `#` is at `text[start]` is still open
    at the end of its line. The comment's own text runs to its newline or to the next
    unquoted `#` at the start of a word, which is read as a comment of its own."""
    quote = None
    word_start = False
    i, length = start + 1, len(text)
    while i < length:
        ch = text[i]
        if quote == "'":
            if ch == "'":
                quote = None
            elif ch == "\n":
                return True
            i += 1
            continue
        if quote is None and (ch == "\n" or (ch == "#" and word_start)):
            return False
        if ch == "\\":
            word_start = False
            i += 2
            continue
        if quote is not None:
            if ch == "\n":
                return True
            if ch == ("'" if quote == "$'" else '"'):
                quote = None
        elif ch == "$" and text[i + 1:i + 2] == "'":
            quote = "$'"
            i += 1
        elif ch in "'\"":
            quote = ch
        word_start = quote is None and ch in WORD_BREAKS
        i += 1
    return quote is not None


def comment_has_quote(text: str, start: int) -> bool:
    """True when the line of the comment whose `#` is at `text[start]` holds a `'` or a `"`
    after the `#` (F-264-12)."""
    end = text.find("\n", start)
    line = text[start:] if end < 0 else text[start:end]
    return "'" in line or '"' in line


def normalize(command: str, comments: str = "auto", found: list | None = None) -> str:
    """Read the quoting and comments bash reads before the checks (#264 C3, C11).

    Drops each unquoted `#` comment up to its newline (the newline stays), rewrites
    `$'...'` as the single-quoted word bash decodes it to, and reads `$"..."` as `"..."`.
    Single quotes, double quotes and backslash escapes are copied as they are, so the
    result splits into the words bash passes. An unclosed quote keeps the rest of the text
    as it is, so the command stays unparseable and goes to the raw scan.

    This reading is flat: it can't follow the quotes nested inside a `$(...)`, a backtick,
    a `${...}` or a `$[...]` (F-264-1, F-264-5), nor where bash reads a `#` at the start of
    a word as text, such as inside `(( ... ))` (F-264-7; opens_nesting() has the list). So
    once one of them has opened outside single quotes (the others outside any quotes), no
    later `#` starts a comment: the rest of the text is kept and checked, failing closed.
    The text inside each substitution is still checked on its own by
    substitutions(), where its own comments are dropped. That is `comments="auto"`.
    check_text() also reads the other forms (D-264-9): `"drop"`, where every `#` at the
    start of a word drops its line, as before #264's fix 1, so a kept comment that makes
    the command unparseable can't hide what follows; `"keep"`, where no comment is
    dropped (F-264-10); and `"balanced"`, where only a comment whose quotes don't close
    by its newline is dropped, for when the `"keep"` form can't be parsed. `found`, when
    given, collects the index of each `#` that starts a comment in this reading.
    """
    out = []
    i, length = 0, len(command)
    word_start = True
    dquote = False
    opened = False
    while i < length:
        ch = command[i]
        if dquote:
            if ch == "\\":
                out.append(command[i:i + 2])
                i += 2
                continue
            if opens_substitution(command, i):
                opened = True
            out.append(ch)
            if ch == '"':
                dquote = False
            i += 1
            continue
        if ch == "\\":
            out.append(command[i:i + 2])
            word_start = False
            i += 2
            continue
        if ch == "'":
            end = command.find("'", i + 1)
            if end < 0:
                out.append(command[i:])
                break
            out.append(command[i:end + 1])
            word_start = False
            i = end + 1
            continue
        if ch == "$" and command[i + 1:i + 2] == "'":
            j = i + 2
            while j < length and command[j] != "'":
                j += 2 if command[j] == "\\" else 1
            if j >= length:
                out.append(command[i:])
                break
            out.append(single_quoted(decode_ansi_c(command[i + 2:j])))
            word_start = False
            i = j + 1
            continue
        if ch == "$" and command[i + 1:i + 2] == '"':
            out.append('"')
            dquote = True
            word_start = False
            i += 2
            continue
        if ch == '"':
            out.append(ch)
            dquote = True
            word_start = False
            i += 1
            continue
        if opens_nesting(command, i, word_start):
            opened = True
        elif ch == "#" and word_start:
            end = command.find("\n", i)
            if end < 0:
                end = length
            if found is not None:
                found.append(i)
            if (comments == "drop" or (comments == "auto" and not opened)
                    or (comments == "balanced" and comment_leaves_quote_open(command, i))):
                i = end
                continue
        out.append(ch)
        word_start = ch in WORD_BREAKS
        i += 1
    return "".join(out)


def closing_paren(text: str, start: int) -> int:
    """The index of the `)` that closes a `$(` whose text starts at `start`, else len(text)."""
    depth = 1
    i, length = start, len(text)
    while i < length:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "'":
            end = text.find("'", i + 1)
            i = length if end < 0 else end + 1
            continue
        if ch == '"':
            i += 1
            while i < length and text[i] != '"':
                i += 2 if text[i] == "\\" else 1
            i += 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return length


def substitutions(text: str) -> list:
    """The text inside each backtick and `$(...)` substitution of `text` (#264 C6).

    As bash reads them: unquoted or inside double quotes, never inside single quotes or
    after a backslash. Inside backticks, `\\``, `\\$` and `\\\\` stand for the character.
    An unclosed substitution runs to the end of the text. Nested substitutions are found
    when the returned text is read in turn.
    """
    bodies = []
    i, length = 0, len(text)
    dquote = False
    while i < length:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "'" and not dquote:
            end = text.find("'", i + 1)
            i = length if end < 0 else end + 1
            continue
        if ch == '"':
            dquote = not dquote
            i += 1
            continue
        if ch == "`":
            body = []
            j = i + 1
            while j < length and text[j] != "`":
                if text[j] == "\\" and j + 1 < length:
                    body.append(text[j + 1] if text[j + 1] in "`$\\" else text[j:j + 2])
                    j += 2
                    continue
                body.append(text[j])
                j += 1
            bodies.append("".join(body))
            i = j + 1
            continue
        if ch == "$" and text[i + 1:i + 2] == "(":
            end = closing_paren(text, i + 2)
            bodies.append(text[i + 2:end])
            i = end + 1
            continue
        i += 1
    return bodies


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


def command_name(word: str) -> str:
    """The last path part of a word, in lower case and without `.exe` (#283 C3):
    `/usr/bin/git`, `GIT` and `git.exe` give `git`."""
    name = word.rsplit("/", 1)[-1].lower()
    return name[:-4] if name.endswith(".exe") else name


def starts_command(word: str) -> bool:
    """True for a word the git and gh checks start from: its command_name() is `git`, `gh`
    or `git-<sub>`, git's dashed program for `git <sub>` (#281 C1)."""
    name = command_name(word)
    return name in ("git", "gh") or name.startswith(GIT_DASHED)


# `enqueuePullRequest` adds a pull request to a merge queue, which merges it (#281 C6).
MERGE_MUTATIONS = re.compile(r"mergePullRequest|enablePullRequestAutoMerge|enqueuePullRequest",
                             re.IGNORECASE)


def names_merge(word: str) -> bool:
    """True for a `gh api` argument whose path ends in `/merge` (before any `?query` or
    `#fragment`), or that names a merge mutation (`gh api graphql -f query='mutation {
    mergePullRequest(...) }'`)."""
    path = re.split(r"[?#]", word, maxsplit=1)[0].rstrip("/")
    return path.endswith("/merge") or MERGE_MUTATIONS.search(word) is not None


def short_cluster(arg: str, letter: str) -> bool:
    """True when `arg` is a short option or cluster (`-n`, `-am`) holding `letter`."""
    return arg.startswith("-") and not arg.startswith("--") and letter in arg[1:]


PUSH_PREFIXES = (["origin"], ["-u", "origin"], ["--set-upstream", "origin"])
# The issue-branch name (#257 C1), matched in full: `issue-<n>` or `issue-<n>-<slug>`.
ISSUE_BRANCH = re.compile(r"issue-[1-9][0-9]*(-[a-z0-9]+)*")
CLOUD_BRANCH = re.compile(r"claude/[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*")
# Environment markers: each shows the push can't use the human's own login.
PUSH_MARKERS = (("CLAUDE_CODE_REMOTE", "true"), ("CODESPACES", "true"), ("AGENT_KIT_SANDBOX", "1"))


def issue_branch_name_ok(name: str) -> bool:
    """True when `name` is an issue branch name: the whole name matches ISSUE_BRANCH."""
    return ISSUE_BRANCH.fullmatch(name) is not None


def git_output(*args, cwd: str | None = None) -> str | None:
    """git's output run in `cwd` (the hook's own folder when None), or None on any failure."""
    try:
        out = subprocess.run(["git", *args], capture_output=True, text=True, timeout=10, cwd=cwd)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def current_branch(cwd: str | None = None) -> str | None:
    return git_output("rev-parse", "--abbrev-ref", "HEAD", cwd=cwd)


def default_branch(cwd: str | None = None) -> str:
    """The target of refs/remotes/origin/HEAD, else `main`."""
    target = git_output("symbolic-ref", "--quiet", "refs/remotes/origin/HEAD", cwd=cwd)
    prefix = "refs/remotes/origin/"
    if target and target.startswith(prefix) and len(target) > len(prefix):
        return target[len(prefix):]
    return "main"


def push_allowed(parsed, cwd: str | None = None) -> bool:
    """True only for the exact opt-in push of the agent's own branch (module docstring).

    `parsed` is the reading of the whole command as written; the branches are read in `cwd`.
    """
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
    if branch == default_branch(cwd):
        return False
    return branch == current_branch(cwd)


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


def global_config_step(tokens, i: int):
    """Read the git global option at `tokens[i]`: (entry, j), where `entry` is the lowered
    config entry it sets (`-c <entry>`, `-c<entry>`, `--config-env <entry>` or
    `--config-env=<entry>`), else None, and the global options go on at `tokens[j]`; `j`
    is None when `tokens[i]` isn't an option, which ends them."""
    arg = tokens[i]
    if arg in ("-c", "--config-env"):
        return (tokens[i + 1] if i + 1 < len(tokens) else "").lower(), i + 2
    if arg.startswith("--config-env="):
        return arg.split("=", 1)[1].lower(), i + 1
    if arg.startswith("-c"):
        return arg[2:].lower(), i + 1
    if arg in GIT_GLOBAL_OPTS_WITH_VALUE:
        return None, i + 2
    if not arg.startswith("-"):
        return None, None
    return None, i + 1


# The options `git config -h` of git 2.43.0 prints (#280), the source for the lists below.
CONFIG_READ_OPTS = ("--get", "--get-all", "--get-regexp", "--get-urlmatch", "--get-color",
                    "--get-colorbool")
CONFIG_VALUE_OPTS = ("--file", "--blob", "--type", "--default")  # the next word is the value
CONFIG_VALUE_LETTERS = "ft"  # `-f <file>`, `-t <type>`
CONFIG_FLAG_OPTS = ("--global", "--system", "--local", "--worktree", "--fixed-value", "--null",
                    "--name-only", "--includes", "--show-origin", "--show-scope")
CONFIG_TYPE_OPTS = ("--bool", "--int", "--bool-or-int", "--bool-or-str", "--path",
                    "--expiry-date")  # no `--no-` form
CONFIG_ACTION_OPTS = ("--replace-all", "--add", "--unset", "--unset-all", "--rename-section",
                      "--remove-section", "--list", "--edit")
# What a word after `git config` is: a read option, an option that takes the next word, an
# option that changes nothing here, one that means the command isn't a read, or the end of
# the options.
CONFIG_READ, CONFIG_VALUE, CONFIG_PLAIN, CONFIG_NOT_READ, CONFIG_END = range(5)


def config_long_options() -> dict:
    """Each long option of `git config`, its `--no-` form included, with its CONFIG_ kind."""
    options = {}
    for names, kind, negated in ((CONFIG_READ_OPTS, CONFIG_READ, CONFIG_NOT_READ),
                                 (CONFIG_VALUE_OPTS, CONFIG_VALUE, CONFIG_PLAIN),
                                 (CONFIG_FLAG_OPTS, CONFIG_PLAIN, CONFIG_PLAIN),
                                 (CONFIG_TYPE_OPTS, CONFIG_PLAIN, None),
                                 (CONFIG_ACTION_OPTS, CONFIG_NOT_READ, CONFIG_NOT_READ)):
        for name in names:
            options[name] = kind
            if negated is not None:
                options["--no-" + name[2:]] = negated
    return options


CONFIG_LONG = config_long_options()


def section_actions() -> frozenset:
    """The words that make `git config` rename or remove a section (#283 C10): the two
    options, each unique prefix of them, and the subcommands of git 2.46 and later."""
    words = set()
    for name in ("rename-section", "remove-section"):
        words.add(name)
        option = "--" + name
        words.update(option[:end] for end in range(3, len(option) + 1)
                     if [o for o in CONFIG_LONG if o.startswith(option[:end])] == [option])
    return frozenset(words)


SECTION_ACTIONS = section_actions()


def config_option_step(word: str):
    """Read `word` where `git config` reads an option: (kind, step), where `kind` is
    CONFIG_READ, CONFIG_PLAIN, CONFIG_NOT_READ or CONFIG_END and the options go on `step`
    words later (#280).

    git stops at the first word that isn't an option, at `--` and at `--end-of-options`. It
    takes a unique prefix of a long option. What the guard can't place is CONFIG_NOT_READ,
    failing closed: an unknown or ambiguous option, an abbreviation of one that takes a
    value, `=` on one that takes none, and git's other actions (`--unset`, `--list`)."""
    if not word.startswith("-") or word in ("-", "--", "--end-of-options"):
        return CONFIG_END, 1
    if not word.startswith("--"):
        for i in range(1, len(word)):
            if word[i] in CONFIG_VALUE_LETTERS:
                return CONFIG_PLAIN, 1 if i + 1 < len(word) else 2
            if word[i] != "z":
                return CONFIG_NOT_READ, 1
        return CONFIG_PLAIN, 1
    name, equals, _ = word.partition("=")
    matches = [name] if name in CONFIG_LONG else [o for o in CONFIG_LONG if o.startswith(name)]
    if len(matches) != 1:
        return CONFIG_NOT_READ, 1
    kind = CONFIG_LONG[matches[0]]
    if kind == CONFIG_VALUE:
        if name != matches[0]:
            return CONFIG_NOT_READ, 1
        return CONFIG_PLAIN, 1 if equals else 2
    return CONFIG_NOT_READ if equals else kind, 1


def hooks_path_step(tokens, i: int):
    """Read the git global option at `tokens[i]` for hooks_path_override(): (True, None)
    when it sets core.hooksPath, (False, j) to go on at `tokens[j]`, or (False, None) when
    `tokens[i]` isn't an option, which ends the global options."""
    entry, j = global_config_step(tokens, i)
    if entry is not None and entry.startswith("core.hookspath"):
        return True, None
    return False, j


def hooks_path_override(tokens) -> bool:
    """True if a git global option sets core.hooksPath, in any case or form.

    Catches `git -c core.hooksPath=...`, `git -c core.hooksPath ...`,
    `git -c CORE.HOOKSPATH=...` and `git --config-env=core.hooksPath=...`, including
    after another global option such as `-C <dir>`.
    """
    i = 1
    while i is not None and i < len(tokens):
        found, i = hooks_path_step(tokens, i)
        if found:
            return True
    return False


# What a word after the git subcommand is, read as a flag (canonical_long): one bit each.
FLAG_NO_VERIFY, FLAG_BROAD_ADD, FLAG_COMMIT_ALL, FLAG_COMMIT_N, FLAG_GET = 1, 2, 4, 8, 16


def flag_bits(arg: str) -> int:
    """The FLAG_ bits of one word after the git subcommand."""
    flag = canonical_long(arg)
    bits = 0
    if flag == "--no-verify":
        bits |= FLAG_NO_VERIFY
    if flag in BROAD_ADD or short_cluster(flag, "A") or short_cluster(flag, "u"):
        bits |= FLAG_BROAD_ADD
    if flag == "--all" or short_cluster(flag, "a"):
        bits |= FLAG_COMMIT_ALL
    if short_cluster(flag, "n"):
        bits |= FLAG_COMMIT_N
    if flag.startswith("--get"):
        bits |= FLAG_GET
    return bits


def check(sub: str, flags: int) -> str | None:
    """The reason to refuse `git <sub>`, given the FLAG_ bits of its flags (CommandTails)."""
    if flags & FLAG_NO_VERIFY:
        return NO_VERIFY_REFUSED
    if sub == "add" and flags & FLAG_BROAD_ADD:
        return BROAD_ADD_REFUSED
    if sub == "commit":
        if flags & FLAG_COMMIT_ALL:
            return "Don't use git commit -a. Stage explicit paths with git add, then commit."
        if flags & FLAG_COMMIT_N:
            return COMMIT_N_REFUSED
    if sub in PUSH_SUBCOMMANDS:
        return push_refused_reason()
    return None


class CommandTails:
    """What the git and gh checks find in each tail of one simple command (#264 fix 7).

    The checks start from every word whose last path part is `git`, `gh` or `git-<sub>`
    (starts_command()), not only the first word, so a keyword, wrapper, redirection or
    assignment before it can't hide it (#264, D-264-1 B). Each check reads only the words
    after its start, and reads them the
    same way whatever came before, so one pass from the last word to the first records, for
    each position k, what each check finds in `tokens[k:]`; each start then costs a few
    lookups. Reading every tail on its own walked all the later words once per start:
    quadratic time in the number of git or gh words, and a hook that runs past the tool's
    hook timeout may let the command through.

    For each position k (each list has two spare entries past the end, so `k + 2` is safe):
    - pr_merge[k]: a `pr` word at k or later has `merge` as a possible subcommand after
      it. Options can come before the subcommand (`gh pr -R o/r merge`, `--repo o/r`,
      `--repo=o/r`). An option without `=` may take the next word as its value, so a word
      after one isn't taken as the subcommand: any `merge` up to the first word that can
      only be the subcommand counts. That refuses some non-merges (`gh pr --help merge`).
      Any `pr` word counts, so a global option's value (`gh -R o/r pr merge`) can't hide it.
    - next_api[k]: the first `api` word at k or later (len(tokens) if none), and
      merge_word[k]: a word at k or later names a `/merge` path or a merge mutation
      (names_merge()); a `gh api` call refuses when a word after its first `api` does.
    - hooks_path[k]: the git global options from k set core.hooksPath (hooks_path_step()).
    - alias[k]: the git global options from k define a git alias (`alias.<name>`, in any
      case; global_config_step()), refused whatever it runs (#281, D-281-1).
    - subcommand[k]: where the git subcommand is after the global options from k, a global
      option in GIT_GLOBAL_OPTS_WITH_VALUE taking the next word (len(tokens) if none).
    - flags[k]: the FLAG_ bits of the flags from k. The word after a message or file option
      (MESSAGE_OPTS) is its value, not a flag: `git commit -m "--no-verify"` mentions the
      flag in its message and isn't read as it. An attached value (`-mtext`,
      `--message=text`) is one word.
    - hooks_key[k]: a word at k or later is `core.hooksPath` in any case, and
      config_read[k]: the `git config` options from k make it a read (True), don't (None),
      or hold one that means it isn't, whatever the order (False; config_option_step()).
      `git config` naming the key is refused unless its options make it a read (#280).
    - push_word[k]: a word at k or later is `push`, refused after `git subtree` (#283 C1).
    - core_section[k]: a word in SECTION_ACTIONS at k or later has a later word `core`, in
      any case, refused after `git config` (#283 C10).
    A start at a `git-<sub>` word (git's dashed program) is read as `git <sub>`: its
    subcommand is `<sub>` and its flags start at the next word (#281 C1).
    The checks see only the words they are given: check_text also passes the words with
    redirections removed (segments_without_redirections), and forms the parser can't see,
    the Known gaps in the module docstring, still get past.
    """

    def __init__(self, tokens):
        self.tokens = tokens
        n = len(tokens)
        merge_from = [False] * (n + 2)  # `merge` may be the gh pr subcommand from k
        merge_after_option = [False] * (n + 2)  # the same when an option before k may take k
        self.pr_merge = [False] * (n + 2)
        self.next_api = [n] * (n + 2)
        self.merge_word = [False] * (n + 2)
        self.hooks_path = [False] * (n + 2)
        self.alias = [False] * (n + 2)
        self.subcommand = [n] * (n + 2)
        self.flags = [0] * (n + 2)
        self.hooks_key = [False] * (n + 2)
        self.config_read = [None] * (n + 2)
        self.push_word = [False] * (n + 2)
        core_word = [False] * (n + 2)  # a word at k or later is `core`, in any case
        self.core_section = [False] * (n + 2)
        for k in range(n - 1, -1, -1):
            word = tokens[k]
            if word.startswith("-"):
                after = merge_from[k + 1] if "=" in word else merge_after_option[k + 1]
                merge_from[k] = merge_after_option[k] = after
            elif word == "merge":
                merge_from[k] = merge_after_option[k] = True
            else:
                merge_after_option[k] = merge_from[k + 1]
            self.pr_merge[k] = (word == "pr" and merge_from[k + 1]) or self.pr_merge[k + 1]
            self.next_api[k] = k if word == "api" else self.next_api[k + 1]
            self.merge_word[k] = names_merge(word) or self.merge_word[k + 1]
            entry, j = global_config_step(tokens, k)
            entry = entry or ""
            self.hooks_path[k] = (entry.startswith("core.hookspath")
                                  or (j is not None and self.hooks_path[j]))
            self.alias[k] = entry.startswith("alias.") or (j is not None and self.alias[j])
            if word.startswith("-"):
                self.subcommand[k] = self.subcommand[k + 2 if word in GIT_GLOBAL_OPTS_WITH_VALUE else k + 1]
            else:
                self.subcommand[k] = k
            self.flags[k] = flag_bits(word) | self.flags[k + 2 if word in MESSAGE_OPTS else k + 1]
            self.hooks_key[k] = word.lower() == "core.hookspath" or self.hooks_key[k + 1]
            self.push_word[k] = word == "push" or self.push_word[k + 1]
            core_word[k] = word.lower() == "core" or core_word[k + 1]
            self.core_section[k] = ((word in SECTION_ACTIONS and core_word[k + 1])
                                    or self.core_section[k + 1])
            kind, step = config_option_step(word)
            if kind == CONFIG_NOT_READ:
                self.config_read[k] = False
            elif kind == CONFIG_READ:
                self.config_read[k] = self.config_read[k + step] is not False
            elif kind == CONFIG_PLAIN:
                self.config_read[k] = self.config_read[k + step]

    def check_from(self, sub: str, k: int) -> str | None:
        """The reason to refuse `git <sub>` whose words after the subcommand start at k.

        `sub` is read in any case: git-subtree, git-http-push and the remote helpers are
        programs of their own, which a case-insensitive disk finds under any case (#283)."""
        sub = sub.lower()
        if sub.startswith("remote-"):
            return REMOTE_HELPER_REFUSED
        if sub == "subtree" and self.push_word[k]:
            return push_refused_reason()
        if sub == "config" and self.core_section[k]:
            return CORE_SECTION_REFUSED
        if sub == "config" and self.hooks_key[k]:
            # FLAG_GET, the only test before #280, also skips a word after `-m`, `-F` or
            # `--file`. Keeping it means nothing refused before #280 is allowed now.
            if not (self.config_read[k] and self.flags[k] & FLAG_GET):
                return HOOKS_PATH_REFUSED
        return check(sub, self.flags[k])

    def refusal(self, start: int, push_ok: bool) -> str | None:
        """The reason to refuse the command that starts at `tokens[start]` (a starts_command()
        word)."""
        tokens, n = self.tokens, len(self.tokens)
        name = command_name(tokens[start])
        if name == "gh":
            api = self.next_api[start + 1]
            if self.pr_merge[start + 1] or (api < n and self.merge_word[api + 1]):
                return MERGE_REFUSED
        if self.hooks_path[start + 1]:
            return HOOKS_PATH_REFUSED
        if name.startswith(GIT_DASHED):
            # git's dashed program (`git-push`) runs `git <sub>`; the push opt-in reads only
            # the plain `git push` (#281 C1).
            return self.check_from(name[len(GIT_DASHED):], start + 1)
        if name != "git":
            return None
        if self.alias[start + 1]:
            return ALIAS_REFUSED
        sub = self.subcommand[start + 1]
        if sub >= n:
            return None
        if tokens[sub] == "push" and push_ok:
            return None
        return self.check_from(tokens[sub], sub + 1)


def first_refusal(tokens, push_ok: bool) -> str | None:
    """The reason to refuse the first command in `tokens` (one simple command) that starts
    at a `git`, `gh` or `git-<sub>` word and is refused, else None (CommandTails)."""
    starts = [i for i, token in enumerate(tokens) if starts_command(token)]
    if not starts:
        return None
    tails = CommandTails(tokens)
    for start in starts:
        reason = tails.refusal(start, push_ok)
        if reason:
            return reason
    return None


def block(reason: str, raw: bool = False) -> None:
    if raw:
        print(f"Blocked by the agent kit: {reason} The command could not be parsed, so it "
              "was checked for high-risk patterns; simplify it and try again.", file=sys.stderr)
    else:
        print(f"Blocked by the agent kit: {reason}", file=sys.stderr)
    sys.exit(2)


def raw_scan(command: str) -> None:
    """Refuse the high-risk patterns in text that can't be parsed (module docstring)."""
    # An unclosed quote (an apostrophe in a heredoc body) stops the join, so the scan
    # also reads the text with every backslash-newline removed (F-266-1). It only refuses.
    stripped = command.replace("\\\n", "")
    texts = [command, stripped]
    for original in (command, stripped):
        # The names in lower case are one more text, not a change to the last one, so the
        # scan still refuses all it refused before (#283).
        for text in (raw_simplified(original), raw_simplified(raw_named(original))):
            if text not in texts:
                texts.append(text)
    for pattern, reason in RAW_RISK:
        if any(pattern.search(text) for text in texts):
            block(reason, raw=True)


MAX_DEPTH = 20


def check_text(text: str, cwd: str | None, top: bool, depth: int = 0) -> None:
    """Refuse a forbidden command in `text` (already joined); returns when it is allowed.

    `top` is True for the whole command: only there can the push opt-in apply. The text
    inside a substitution is checked the same way, with `top` False. Substitutions nested
    deeper than MAX_DEPTH raise, so main() fails closed.
    """
    if depth > MAX_DEPTH:
        raise ValueError("substitutions nested too deeply")
    # Three readings of the comments, each refusing on its own (F-264-5, D-264-9): kept
    # once a substitution or another opener has appeared (normalize()), every comment
    # dropped, and no comment dropped. The raw scan of the whole text runs when the first
    # can't be parsed, or when a comment the last keeps holds a quote (D-264-10).
    readings = []
    normal = normalize(text)
    parsed = segments(normal)
    if parsed is None:
        raw_scan(text)
    else:
        readings.append((normal, parsed))
    starts = []
    kept = normalize(text, comments="keep", found=starts)
    others = [normalize(text, comments="drop"), kept]
    if starts and segments(kept) is None:
        # The no-drop reading can't be parsed, as when a comment holds an apostrophe
        # (`# it's`). Fail closed without refusing a plain comment: the raw scan reads the
        # text from the first comment on, and the comments whose quotes close stay kept.
        raw_scan(text[starts[0]:])
        others.append(normalize(text, comments="balanced"))
    elif any(comment_has_quote(text, start) for start in starts):
        # A kept comment holds a quote (F-264-12, D-264-10): bash ignores a real comment's
        # quotes, but every reading here pairs them, so they can swallow a later line in
        # each reading while bash runs it. Fail closed: the raw scan reads the whole text.
        raw_scan(text)
    for other in others:
        if any(other == reading for reading, _ in readings):
            continue
        other_parsed = segments(other)
        if other_parsed is not None:
            readings.append((other, other_parsed))
    if not readings:
        return
    # The push opt-in reads the words as written, before any decoding (#264 C9), so
    # `git $'push' origin <b>` or a trailing comment still refuses the push.
    as_written = segments(text) if top else None
    push_ok = as_written is not None and push_allowed(as_written, cwd)
    bodies = []
    for reading, parsed in readings:
        for tokens in parsed:
            if names_env_file(tokens):
                block(ENV_REFUSED)
            if hooks_path_override(tokens):
                block(HOOKS_PATH_REFUSED)
            reason = first_refusal(tokens, push_ok)
            if reason:
                block(reason)
        # The words bash passes, with redirections removed (F-257-13, #264 C4 and C5). The
        # push opt-in was decided on the words as written, so any redirection refuses a push.
        for tokens in segments_without_redirections(reading) or []:
            reason = first_refusal(tokens, push_ok)
            if reason:
                block(reason)
        bodies += [body for body in substitutions(reading) if body not in bodies]
    for body in bodies:
        check_text(body, cwd, top=False, depth=depth + 1)


def run_checks(command: str, cwd: str | None = None) -> None:
    # Every reading below, the raw scan included, sees the line bash runs (#266).
    joined = join_continuations(command)
    check_text(joined, cwd, top=True)
    # Where bash reads a `#` as text, a backslash-newline after it is a continuation too,
    # so the text joined as if no `#` started a comment is also checked (F-264-11).
    kept = join_continuations(command, keep_comments=True)
    if kept != joined:
        check_text(kept, cwd, top=True)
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
        # The folder the command runs in (#264 C10); none keeps the hook's own folder.
        cwd = payload.get("cwd")
        if cwd is not None and not isinstance(cwd, str):
            raise ValueError("cwd is not text")
        run_checks(command, cwd)
    except SystemExit:
        raise
    except Exception as exc:
        print("Blocked by the agent kit: the git guard could not check this command "
              f"({type(exc).__name__}). Ask the human to check the hook.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
