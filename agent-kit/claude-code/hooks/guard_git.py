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
- `help.autocorrect` set in the command in any of those forms, whatever its value: git then
  runs a misspelled subcommand as the one it guesses, so
  `git -c help.autocorrect=immediate pus origin main` pushes (#310, D-310-2)
- `git for-each-repo`, whatever follows it: it runs the git command given to it in every
  repository a config key lists (`git for-each-repo --config=<key> push origin main`; #310,
  D-310-1)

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

Heredocs (#273): a body that git reads as its commit message is data, not commands
(D-273-1, D-273-3), in two forms only: `git commit -F - <<'EOF'` (also `--file -` and
`--file=-`), and `git commit -m "$(cat <<'EOF'`, the body, `EOF`, `)"` (also `--message`),
where the `$(...)` holds only `cat` and the heredoc. `git`, `commit` and `cat` are written
exactly so, with nothing before `git` but `HUMAN_APPROVED=1` and nothing between `git` and
`commit` but `-C <dir>`. git can hand its input to another program, so commit_messages()
takes a body as data only where it knows every word: the commit holds only the options in
COMMIT_FLAGS and COMMIT_VALUES, paths and one heredoc; it isn't piped, redirected or in the
background; what comes before it and on its line is plain commands, with no subshell, group,
keyword, comment or expansion; and the command defines no function or alias named `git` or
`cat`. A plain command is one in PLAIN_COMMANDS or PLAIN_GIT, or a `git commit`, with only
words listed there: none lets the text set git's configuration or change a hook, which could
make git run the message, so `git log --output=...`, `make --eval=...`, `make X=y` and `git mv`
aren't plain (F-273-1). Only `cat`, `grep`, `head` and `tail` may be given another heredoc or a
pipe, a substitution in such a heredoc included.
An unquoted message's substitutions are checked as commands; if one isn't a plain command
too, there or in any unquoted body before it, the message isn't data (F-273-2). Every other
body is read as commands, as its own text (heredocs_apart(), check_apart()), and also in
place, as before #273. So a quote in it can't pair with one outside it (F-264-9), but only up
to the first heredoc the guard can't read with certainty (below; also Known gaps). In an
unquoted body the substitutions are read as bash reads them there, where quotes are text. From
the first `$(...)` that isn't only plain words, or `${` that isn't a plain `${name}`, the guard
may misread where a substitution ends or starts: a `)` in an inner heredoc, a comment or a `case`
pattern may seem to end one, and a quoted backtick in `${x#'`'}` to start one. So from there the
rest of the body is also read line by line, and again without its quotes and backslashes, and
only the contrived ways that Known gaps names still hide a command (from_unsure_substitution(),
check_expansions(), F-273-5, F-273-6, D-273-6). Backticks count when they hold such a `$(...)` or
`${`, or a heredoc.
Either reader takes a body out only where its end is certain: the operator is `<<` or
`<<-`, outside quotes and comments, with no file descriptor glued before it and nothing
that opens_nesting() names before it; the delimiter is a plain word, bare, in one pair of
quotes or after one backslash; the operator's line ends with no quote or substitution open
and holds no comment and no backslash-newline; the body ends at the first line that is
exactly the delimiter (after leading tabs for `<<-`), and no line before that starts with
it; and an unquoted body holds no backslash-newline. After the first heredoc that isn't
certain, no later body is data and the rest is read only in place. When the raw scan runs,
it also reads the text with every body in it.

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
a comment (`git config --remove-section foo # not core`) (#283); any harmless use of
`git for-each-repo` or an in-command help.autocorrect (`git for-each-repo --config=k status`,
`git -c help.autocorrect=never status`), a plain-argument mention of one (`man git-for-each-repo`,
`rg git for-each-repo`, `ls /usr/lib/git-core/git-for-each-repo`), and a quoted message naming one
where the raw scan reads it (`git commit -m 'Refuse git for-each-repo here' # see "notes"`)
(#310); a heredoc body
line naming one, unless git reads the body as its commit message in one of the two forms
above (#273): a body of any other command (`cat <<'EOF'`, `bash <<'EOF'`, `git tag -F -`), a
message whose commit is piped or redirected (`2>&1` included), stands in a subshell or a
group, comes after a command that isn't plain (`npm test`, `make verify BASE=x`, `git rm x`,
or a substitution that isn't) or has another option, a message whose
end isn't certain (a line that starts with the delimiter, or a backslash-newline in an
unquoted one, such as just before its `EOF`), and any message when the raw scan runs, as
after a comment holding a quote; in an unquoted heredoc body, from the first `$(...)` that isn't
only plain words, such as `$(git log --format='%h')`, or `${` that isn't a plain `${name}`, such
as `${x:-y}`, on: a line naming one even in quotes (`echo "no git push"`), and a harmless read on
a line whose quotes don't pair from there, as when its `$(...)` stands in double quotes, such as
`current="$(git config --get core.hooksPath || true)"` (F-273-5, F-273-6, F-273-8, D-273-6); and a comment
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
or `git config --get core.hooksPath # the 'value'`. A comment that names none
stays allowed, apostrophes included. Where the raw scan runs, these are refused too:
a text it would refuse if its quoted words had no quotes and its backslashes were gone (#286),
such as `gh pr view 5 # the "merge" button`, `git add ".github/a.yml" # the "new" file` or
`git commit -m "Name the '-n' flag" # see "notes"`; the words
`subtree` then `push`, or `config`, a section action, then `core`, anywhere after a `git` word
in one command, even in a message (F-283-5), such as
`git commit -m 'Move the subtree docs before the push' # see "notes"` or
`git commit -m 'Let config --remove-section drop core' # see "notes"`; and
`-c` or `--config-env` before `alias.` or `help.autocorrect` in any program's command
(F-310-1), such as `grep -c help.autocorrect notes.txt # see "notes"`. Quote the words (where
the raw scan runs, that rarely helps: drop the comment's quotes), or write the message to a
file and use `git commit -F <file>`.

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
git alias defined in the command (`-c alias.`, `--config-env alias.`), help.autocorrect set
in it (`-c help.autocorrect`, `--config-env help.autocorrect`), `git for-each-repo`, `gh pr merge`, a
`gh api` `/merge` path, `--no-ver`, `git commit -n` alone or in a short cluster where `n`
comes before any letter that takes a value, `core.hooksPath`, `git config` with a section
action then `core`, broad `git add`, `.env`), with or without a path (`/usr/bin/git`) or a
backtick before `git` or `gh`. It also reads the text with `git-<sub>` as `git <sub>`
and with git's global options after a `git` word removed (#281), so
`/usr/lib/git-core/git-push` and `git --attr-source HEAD push` match, and once more with
`git`, `gh` and `git-<sub>` in lower case and without `.exe` (#283). It reads all of these
again with quoted and escaped single words unwrapped (#286, D-286-1): `$'...'` is decoded,
a pair of quotes around text with no blank, separator or other quote is dropped, and so is
a backslash before a letter, digit, `-`, `.` or `/`. So `"git" push`, `git $'push'` and
`git pu\\sh` match there, while a quoted phrase such as `"git push"` keeps its quotes. The raw scan can't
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
`ssh host "..."`), and a command given as one string to git's own options and settings
(`git rebase --exec '...'`, `git submodule foreach '...'`, `git -c core.sshCommand='...' fetch`)
(#310); `git lfs push`, which uploads file contents and moves no branch (F-283-3, D-310-3);
scripts and shell functions defined elsewhere, and git aliases
defined outside the command, as in a git config file, including one `git config` sets
earlier or in the same command (`git config alias.p push; git p origin main`; only a
`-c alias.*` or `--config-env alias.*` definition is refused, #281); help.autocorrect set
outside the command, or by `git config` in it (`git config help.autocorrect immediate; git pus
origin main`; #310); a symlink, hard link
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
`git -c core.editor=...`; #283, F-280-1); where only the raw scan reads a command, a quoted
word that holds a blank or a separator, or another quote, which keeps its quotes there
(`git -C "a b" push origin main`; #286), and a redirection between the words
(`git 2>&1 push origin main`, `git config 2>&1 --remove-section core`; F-283-2); in the parsed
check, an unquoted `$(...)` as an argument, which ends the words tied to `git`
(`git config --rename-section $(echo foo) core`, `git add $(echo f) -A`; F-283-2); a commit message run later
(`bash .git/COMMIT_EDITMSG`, `git log --format=%B | bash`), whether it came from a heredoc
or from `-m` (#273); `git` or `cat` replaced outside the command (a folder on `PATH`, an
alias or function set earlier), and git's configuration set outside it, by the project's own
`make` recipes or git hooks, by a file make builds a Makefile from by its built-in rules
(`Makefile.sh`), or in a repository or Makefile reached with `cd` or `git -C` included, to start
a program that reads git's standard input before git reads the message (`core.fsmonitor`)
(#273); a quote in a heredoc body that
pairs with a later one and hides the lines between, in or after a heredoc the guard can't read
with certainty, such as any after a `$(...)` or one with a body line that starts with its
delimiter (F-264-9's form, F-273-3); a contrived way to hide a command in an unquoted heredoc
body, where bash and the guard read something differently (F-273-7): quoting, a backslash, a `$`
or a backtick in or glued to the command's own words, such as a quoted word that is empty or holds
a blank, a separator or a line's end, or `a\\;b` (`git -C "a b" push origin main`
in `don't $(case x in x) ...;; esac) it's`), or something elsewhere in
the body whose end or quotes the guard misjudges, such as a doubled backslash at a line's end,
which leaves the heredoc uncertain (`` don't `git push origin main` it's \\\\ ``); an empty pair of
backticks or an empty variable glued to a word of the command, with or without a heredoc
(``` ``git push origin main ```, `${x}git push origin main`) (F-273-9);
outside an unquoted heredoc body, a command after a `)` that only seems to end a `$(...)` in a double-quoted
word: a `case` pattern's (`echo "$(case x in x) git push origin main;; esac)"`), or one in a
comment, `$'a\\')'` or `${x:-)}` (D-273-6), and one in backticks after a quoted backtick in such a
word (``echo "don't ${x#'`'} `git push origin main` it's"``) (F-273-6); a body fed to bash with
`<<EOF` whose doubled
backslash leaves a quote escaped once bash has read the body, so that two such quotes hide the
lines between (`echo \\\\'a`, `git push origin main`, `echo \\\\'`) (D-273-6); a
shell that ends a `$(...)` at a `)` in a heredoc body, as bash before 5.2 may (not tried)
(#273); and a substitution in a git argument that supplies the subcommand or an option
(`git "$(cat <<'EOF'`, `push`, `EOF`, `)" origin main`). Under Antigravity the branch is read in the adapter's run folder (its first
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
AUTOCORRECT_REFUSED = ("Don't set help.autocorrect in the command (git -c help.autocorrect=... or "
                       "--config-env help.autocorrect=...): git then runs a misspelled subcommand as the one "
                       "it guesses. Spell the subcommand, or ask the human.")
FOR_EACH_REPO_REFUSED = ("Don't run git for-each-repo: it runs a git command, such as a push, in every "
                         "repository a config key lists. Run the git command itself, or ask the human.")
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
    # help.autocorrect set in the command, found as an alias is (#310 C2).
    (re.compile(r"(?<![^\s;&|()<>`'\"])(?:-c[ \t]*|--config-env(?:=|[ \t]+))['\"]?(?i:help\.autocorrect)"),
     AUTOCORRECT_REFUSED),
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
    # `git for-each-repo`, whatever follows it (#310 C1).
    (re.compile(RAW_START + r"git[ \t]+for-each-repo(?=[\s;&|()<>`]|$)", re.IGNORECASE), FOR_EACH_REPO_REFUSED),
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


# A quoted or escaped single word (#286, D-286-1): `$'...'`, a pair of quotes around text with
# no blank, separator or other quote, and a backslash that means nothing before its character.
# A quoted phrase such as `"git push"` keeps its quotes. No match goes past the next unescaped
# quote, so each is one left-to-right pass in linear time.
RAW_ANSI_WORD = re.compile(r"\$'((?:[^\s;&|()<>`'\"\\]|\\\S)*)'")
RAW_QUOTED_WORD = re.compile(r"\$?\"([^\s;&|()<>`'\"]*)\"|'([^\s;&|()<>`'\"]*)'")
RAW_ESCAPE = re.compile(r"\\(?=[A-Za-z0-9./-])")


def raw_unwrapped(text: str) -> str:
    """`text` with quoted and escaped single words unwrapped, `$'...'` decoded first."""
    text = RAW_ANSI_WORD.sub(lambda match: decode_ansi_c(match.group(1)), text)
    text = RAW_QUOTED_WORD.sub(lambda match: match.group(1) or match.group(2) or "", text)
    return RAW_ESCAPE.sub("", text)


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
# The digits after `\` and after `\x`, `\u` or `\U`. They are matched in place: a copy of the
# rest of the body for each escape takes quadratic time on one long word (F-286-1).
ANSI_C_OCTAL = re.compile(r"[0-7]{1,3}")
ANSI_C_HEX = {"x": re.compile(r"[0-9A-Fa-f]{1,2}"), "u": re.compile(r"[0-9A-Fa-f]{1,4}"),
              "U": re.compile(r"[0-9A-Fa-f]{1,8}")}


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
            digits = ANSI_C_OCTAL.match(body, i + 1)
            out.append(chr(int(digits.group(0), 8) & 0xFF))
            i = digits.end()
            continue
        if nxt in ANSI_C_HEX:
            digits = ANSI_C_HEX[nxt].match(body, i + 2)
            if digits:
                value = int(digits.group(0), 16)
                out.append(chr(value) if value <= 0x10FFFF else chr(0xFFFD))
                i = digits.end()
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


# Heredocs (#273). Two readers, each one left-to-right pass over the text before any line
# continuation is joined. commit_messages() is the only one that takes text away from the
# checks, so it reads a small plain subset of bash and stops at the first thing outside it.
# heredocs_apart() only adds refusals.

# A heredoc operator and a delimiter the guard can read: a plain word, bare, in one pair of
# quotes or after one backslash.
HEREDOC = re.compile(r"<<(?P<strip>-?)[ \t]*(?:'(?P<single>[A-Za-z0-9_.-]+)'|\"(?P<double>[A-Za-z0-9_.-]+)\"|"
                     r"(?P<escape>\\?)(?P<bare>[A-Za-z0-9_.-]+))(?=[ \t\n;&|()<>]|$)")


class Heredoc:
    """One heredoc operator: its delimiter, whether `<<-` strips tabs, and whether the
    delimiter is quoted, so that bash expands nothing in the body."""

    def __init__(self, match):
        self.strip = bool(match["strip"])
        self.quoted = match["bare"] is None or bool(match["escape"])
        self.delimiter = match["single"] or match["double"] or match["bare"]

    def body(self, text: str, start: int):
        """(end, after): the body is `text[start:end]` and the text goes on at `after`, the
        end of the delimiter line. None when the guard isn't sure where bash ends it: no line
        is the delimiter, an earlier line starts with it (bash ends a body inside `$(...)` at
        `EOF)`), only leading tabs a plain `<<` keeps set it apart, or an unquoted body holds a
        backslash-newline, which bash joins."""
        i = start
        while i < len(text):
            newline = text.find("\n", i)
            after = len(text) if newline < 0 else newline
            line = text[i:after]
            word = line.lstrip("\t")
            if word.startswith(self.delimiter):
                if word != self.delimiter or (line != word and not self.strip):
                    return None
                if not self.quoted and "\\\n" in text[start:i]:
                    return None
                return i, after
            i = after + 1
        return None


# The words commit_messages() reads outside quotes, and what may follow a word.
PLAIN_CHARS = re.compile(r"[A-Za-z0-9_./,:=@%+^~-]+")
PLAIN_QUOTED = re.compile(r"'[^']*'|\"[^\"\\$`]*\"")
PLAIN_WORD_END = " \t\n;&|<>"
PLAIN_REDIRECTION = re.compile(r"[0-9]?>&[0-9](?=[ \t\n;&|]|$)|[0-9]?>>?[ \t]*/dev/null(?=[ \t\n;&|]|$)")
MESSAGE_SUBSTITUTION = re.compile(r"\"\$\([ \t]*cat[ \t]+(?=<<)")
MESSAGE_SUBSTITUTION_END = re.compile(r"\n[ \t]*\)\"(?=[ \t\n;&|]|$)")
# The commands that may come before a commit whose message is data, share its line, or stand
# in a heredoc's substitution, each with the only words that may follow it. A command that can
# set git's configuration or change a hook can make git hand the message to bash
# (`core.fsmonitor='bash -s'`). So a word is listed only when the text can't use it to choose a
# file to write (git's own index, objects, refs and logs aside), to start an editor or a program
# it names, or to pass code (F-273-1). What was prepared outside the text still counts as a
# Known gap: make's recipes, make's built-in rules (`make test` builds `test` from `test.sh`,
# and a Makefile from `Makefile.sh`) and the project's own git hooks can write files or run code
# (F-273-4). A word that doesn't match, such as an abbreviated option, means the command isn't
# plain.
ANY_WORD = r"(?s:.*)"  # for a program that only prints or changes the folder, whatever its words
NOT_AN_OPTION = r"(?!-)(?s:.*)"
# Not `--output`, which writes any file, `.git/config` included, nor `--ext-diff`.
GIT_READS = re.compile(r"--|-[ps]|-n?[0-9]+|-n|--(?:format|pretty)=(?s:.*)|--(?:cached|staged|check|stat|shortstat|numstat|"
                       r"name-only|name-status|oneline|patch|no-patch|graph|decorate|reverse)|" + NOT_AN_OPTION)
PLAIN_COMMANDS = {name: re.compile(ANY_WORD) for name in (
    "cat", "cd", "echo", "exit", "false", "grep", "head", "ls", "pwd", "tail", "true")}
# `date` with a bare word sets the clock. `make` runs the kit's checking targets only: another
# target may do anything (`make hooks` sets core.hooksPath), and an option or a `NAME=value`
# can hold a recipe or name another Makefile.
PLAIN_COMMANDS.update(date=re.compile(r"-u|\+(?s:.*)"), make=re.compile(r"assert-clean|test|verify"))
# Not `mv`, `restore` and `rm`, which change the working tree (a hook, the Makefile used), and
# no branch name, since a new branch can write git's configuration. `commit` is read by
# PlainCommand.commit().
PLAIN_GIT = {
    "add": re.compile(r"--|-[fNv]|--(?:force|intent-to-add|verbose)|" + NOT_AN_OPTION),
    "branch": re.compile(r"-a|-r|-vv?|--list|--show-current"),
    "diff": GIT_READS, "log": GIT_READS, "show": GIT_READS,
    "rev-parse": re.compile(r"--(?:abbrev-ref|git-dir|short|show-toplevel|verify)|" + NOT_AN_OPTION),
    "status": re.compile(r"--|-s|-b|-sb|--(?:short|branch|porcelain)|" + NOT_AN_OPTION),
}
# The commands that may read a heredoc or a pipe, since they only print it: a recipe, an
# editor or `make -f -` could run it.
READS_INPUT = ("cat", "grep", "head", "tail")
# The `git commit` options that may stand beside the message, each run with real git (#273
# C10). Not `-p`, which reads its answers from standard input, nor `-e`, which starts an editor.
COMMIT_FLAGS = ("-q", "--quiet", "-s", "--signoff", "--amend", "--no-edit", "--allow-empty",
                "--allow-empty-message", "--reset-author", "--no-gpg-sign")
COMMIT_VALUES = ("--author", "--date")
COMMIT_VALUES_JOINED = ("--author=", "--date=")
# A function or alias named git or cat, anywhere in the command.
REPLACES_GIT = re.compile(r"\b(?:git|cat)(?:['\"]?=|[ \t]*\([ \t]*\))|\bfunction[ \t]+['\"\\]?(?:git|cat)\b")


class PlainCommand:
    """One simple command as commit_messages() reads it."""

    def __init__(self, fed: bool = False, words: list | None = None):
        # (value, written with no quotes); the value of `"$(cat <<...)"` is None.
        self.words = words or []
        self.heredocs = 0
        self.message = None  # the body span of that `"$(cat <<...)"`
        self.fed = fed  # a pipe gives it its standard input
        self.piped = fed  # a pipe on either side
        self.redirected = False

    def after_approval(self):
        """The words after an optional `HUMAN_APPROVED=1`, the only assignment read."""
        return self.words[1:] if self.words[:1] == [("HUMAN_APPROVED=1", True)] else self.words

    def plain(self) -> bool:
        """True for no words, or a command whose every word PLAIN_COMMANDS, PLAIN_GIT or
        commit() knows, and that takes no heredoc or pipe it might run."""
        if not self.words:
            return True
        words = self.after_approval()
        fed = self.fed or self.heredocs > 0
        name = words[0][0] if words and words[0][1] else None
        if name == "git":
            sub = self.subcommand(words)
            if sub == "commit":
                commit = self.commit()
                # With no message source git starts an editor, which may read standard input.
                return commit is not None and any(commit) and (commit[0] == 1 or not fed)
            known, rest = PLAIN_GIT.get(sub), words[4 if words[1:2] == [("-C", True)] else 2:]
        else:
            known, rest = PLAIN_COMMANDS.get(name), words[1:]
        if known is None or (fed and name not in READS_INPUT) or (name == "make" and not rest):
            return False
        return all(value is not None and known.fullmatch(value) for value, _ in rest)

    @staticmethod
    def subcommand(words):
        """The subcommand of `git [-C <dir>] <subcommand>`, else None."""
        at = 3 if words[1:2] == [("-C", True)] else 1
        return words[at][0] if len(words) > at and words[at][1] else None

    def commit(self):
        """(stdin, messages, files, no_edit) for a `git commit`: how often it reads its message
        from standard input, its `-m` values, its message files, and whether `--no-edit` is
        there. None for any other command, or one with a word that isn't known to leave the
        message alone."""
        words = self.after_approval()
        if words[:1] != [("git", True)] or self.subcommand(words) != "commit":
            return None
        rest = iter([value for value, _ in words[4 if words[1] == ("-C", True) else 2:]])
        stdin, messages, files, no_edit = 0, [], [], False
        for word in rest:
            if word is None:
                return None
            if word == "--":
                break
            if word == "--file=-":
                stdin += 1
            elif word in ("-F", "--file"):
                source = next(rest, None)
                if source is None:
                    return None
                if source == "-":
                    stdin += 1
                else:
                    files.append(source)
            elif word in ("-m", "--message"):
                messages.append(next(rest, ""))
            elif word in COMMIT_VALUES:
                if next(rest, None) is None:
                    return None
            elif word.startswith("-") and word not in COMMIT_FLAGS and not word.startswith(COMMIT_VALUES_JOINED):
                return None
            no_edit = no_edit or word == "--no-edit"
        return stdin, messages, files, no_edit

    def message_source(self):
        """`-F` for a `git commit` that reads its message from its heredoc, `-m` for one that
        takes it from self.message, else None (commit())."""
        commit = None if self.piped or self.redirected or self.heredocs > 1 else self.commit()
        if commit is None or commit[2]:
            return None
        stdin, messages = commit[:2]
        if stdin == 1 and not messages and self.heredocs == 1:
            return "-F"
        return "-m" if None in messages and not stdin and not self.heredocs else None


def commit_messages(text: str) -> list:
    """The heredoc bodies of `text`, a whole command, that git reads only as a commit message:
    a (start, end, quoted) for each (#273 C1).

    It reads from the start of the command and stops, keeping what it found, at the first
    thing outside its plain subset: a character or quoting not in PLAIN_CHARS or PLAIN_QUOTED,
    a comment, a subshell, group or keyword, a command that isn't PlainCommand.plain(), a
    redirection to a file, a single `&`, a heredoc whose end isn't certain, or an unquoted body
    with a substitution that isn't plain (message_substitutions()), whoever reads it. So nothing
    it doesn't know can come before a body it returns: every later body is read as commands.
    """
    spans = []
    command, waiting = PlainCommand(), []
    i, length = 0, len(text)
    if "\0" in text:
        return spans
    while True:
        while text[i:i + 1] in (" ", "\t"):
            i += 1
        ch, pair = text[i:i + 1], text[i:i + 2]
        if ch in ("", "\n", ";", "|") or pair == "&&":
            if pair in (";;", ";&", "|&") or not command.plain():
                return spans
            command.piped = command.piped or (ch == "|" and pair != "||")
            if command.message and command.message_source() == "-m":
                spans.append(command.message)
            if ch == "\n":
                i += 1
                for heredoc, reader in waiting:
                    found = heredoc.body(text, i)
                    if found is None or not (heredoc.quoted or plain_body(
                            text[i:found[0]], reader.fed or reader.heredocs > 1)):
                        return spans
                    if reader.message_source() == "-F":
                        spans.append((i, found[0], heredoc.quoted))
                    i = found[1] + 1
                waiting = []
            else:
                i += 2 if pair in ("&&", "||") else 1
            if i >= length:
                return spans
            # A pipe still feeds the command on the line after `|`.
            command = PlainCommand(fed=pair != "||" if ch == "|" else ch == "\n" and command.fed and not command.words)
            continue
        redirection = PLAIN_REDIRECTION.match(text, i)
        if redirection:
            command.redirected = True
            i = redirection.end()
            continue
        if ch in "<>&#":
            match = HEREDOC.match(text, i)
            if not match:
                return spans
            command.heredocs += 1
            waiting.append((Heredoc(match), command))
            i = match.end()
            continue
        match = MESSAGE_SUBSTITUTION.match(text, i)
        if match:
            operator = HEREDOC.match(text, match.end())
            if (waiting or command.message or not operator
                    or command.words[-1:] not in ([("-m", True)], [("--message", True)])):
                return spans
            start = operator.end()
            while text[start:start + 1] in (" ", "\t"):
                start += 1
            if text[start:start + 1] != "\n":
                return spans
            heredoc = Heredoc(operator)
            found = heredoc.body(text, start + 1)
            end = found and MESSAGE_SUBSTITUTION_END.match(text, found[1])
            if not end or not (heredoc.quoted or plain_body(text[start + 1:found[0]], command.fed)):
                return spans
            command.message = (start + 1, found[0], heredoc.quoted)
            command.words.append((None, False))
            i = end.end()
            continue
        start, value, bare = i, [], True
        while i < length and text[i] not in PLAIN_WORD_END:
            if text[i] == "#" and i > start:
                part = "#"
                i += 1
            else:
                match = PLAIN_CHARS.match(text, i) or PLAIN_QUOTED.match(text, i)
                if not match:
                    return spans
                part, i = match.group(), match.end()
                if waiting and "\n" in part:
                    return spans  # a quote open at the end of an operator's line
                if part[0] in "'\"":
                    part, bare = part[1:-1], False
            value.append(part)
        word = "".join(value)
        if text[i:i + 1] in ("<", ">") and word.isdigit():
            return spans  # a file descriptor: `3<<EOF`
        command.words.append((word, bare))


# What an unquoted message may hold for its substitutions to be found with certainty: plain
# words in `$(...)` or backticks, and a plain `${name}`.
PLAIN_EXPANSION = re.compile(r"\$\((?P<paren>[A-Za-z0-9_./,:=@%+^ -]*)\)|`(?P<tick>[A-Za-z0-9_./,:=@%+^ -]*)`|"
                             r"\$\{[A-Za-z_][A-Za-z0-9_]*\}")


def message_substitutions(body: str, fed: bool = False):
    """The commands an unquoted message runs: the text of each `$(...)` and backtick. In a
    heredoc body bash reads `'` and `"` as text, and a backslash escapes only `$`, a backtick
    and itself. None when one isn't plain words (PLAIN_EXPANSION) or isn't a command that may
    come before a commit (PlainCommand.plain()): bash runs it before git reads the message, so
    it could set git's configuration (F-273-2). `fed` says that a pipe or an earlier heredoc of
    the body's reader is the standard input, which each substitution shares."""
    found = []
    i = 0
    while i < len(body):
        pair = body[i:i + 2]
        if body[i] == "\\":
            i += 2 if pair[1:] in ("$", "`", "\\") else 1
        elif body[i] == "`" or pair in ("$(", "${", "$["):
            match = PLAIN_EXPANSION.match(body, i)
            if not match:
                return None
            command = match["paren"] or match["tick"] or ""
            if not PlainCommand(fed, [(word, True) for word in command.split()]).plain():
                return None
            found.append(command)
            i = match.end()
        else:
            i += 1
    return found


def plain_body(body: str, fed: bool = False) -> bool:
    """True when bash runs only plain commands in an unquoted heredoc body."""
    return message_substitutions(body, fed) is not None


def without_messages(command: str):
    """(text, commands): `command` with each body that git reads as a commit message taken out
    (its operator and delimiter line stay), and the text of the substitutions bash runs in
    those bodies."""
    kept, commands, at = [], [], 0
    for start, end, quoted in commit_messages(command) if "<<" in command else ():
        commands += [] if quoted else message_substitutions(command[start:end])
        kept.append(command[at:start])
        at = end
    text = "".join(kept) + command[at:]
    return (command, []) if REPLACES_GIT.search(text) else (text, commands)


def heredocs_apart(text: str, in_body: bool = False):
    """(outer, bodies): `text` with the body of each heredoc the guard can read with certainty
    taken out, at this level and inside each `$(...)`, and a (body, quoted) for each (#273 C2).
    With `in_body`, `text` is an unquoted heredoc body: at its own level only a `$(` and a
    backtick mean anything, and a backslash escapes only `$`, a backtick and itself (F-273-5).

    A level is the text itself or the text of one `$(...)`. Reading stops at the first
    heredoc that isn't certain (Heredoc.body(); an operator after a part of its level that
    opens_nesting() names, or with a file descriptor glued to it; a comment, a
    backslash-newline, or an open quote or substitution on its line): the rest is kept as it
    is. The bodies taken out are checked as commands of their own, and the whole text is still
    checked too, so a wrong reading here can only refuse more.
    """
    outer, bodies = [], []
    if "<<" not in text:
        return text, bodies
    levels = []  # (in double quotes, parentheses open, opened, heredocs waiting) outside this one
    dquote, parens, opened, waiting, held = False, 0, False, [], 0
    i, copied, length, word_start = 0, 0, len(text), True
    while i < length:
        ch, pair = text[i], text[i:i + 2]
        start = i
        if in_body and not levels and pair != "$(" and ch != "`":
            i += 2 if ch == "\\" and pair[1:] in ("$", "`", "\\") else 1
            continue
        if ch == "\\":
            i += 2
        elif pair == "$(":
            levels.append((dquote, parens, True, waiting))
            held += len(waiting)
            dquote, parens, opened, waiting, word_start = False, 0, False, [], True
            i += 2
            continue
        elif ch == "`":
            opened = True
            i = closing_backtick(text, i + 1) + 1
        elif dquote:
            dquote = ch != '"'
            opened = opened or opens_substitution(text, i)
            i += 1
        elif ch == "'":
            end = text.find("'", i + 1)
            i = length if end < 0 else end + 1
        elif pair == "$'":
            i += 2
            while i < length and text[i] != "'":
                i += 2 if text[i] == "\\" else 1
            i += 1
        elif ch == '"':
            dquote = True
            i += 1
        elif ch == "#" and word_start and not opened:
            if waiting:
                break
            end = text.find("\n", i)
            i = length if end < 0 else end
            continue
        elif ch == ")" and not parens and levels:
            if waiting:
                break
            dquote, parens, opened, waiting = levels.pop()
            held -= len(waiting)
            i += 1
        elif text.startswith("<<<", i):
            i += 3
        elif pair == "<<":
            word = i
            while word > copied and text[word - 1] not in WORD_BREAKS:
                word -= 1
            match = HEREDOC.match(text, i)
            if opened or not match or FD_WORD.fullmatch(text[word:i]):
                break
            waiting.append(Heredoc(match))
            i = match.end()
        elif ch == "\n" and waiting:
            if held:
                break
            i += 1
            for heredoc in waiting:
                found = heredoc.body(text, i)
                if found is None:
                    break
                outer.append(text[copied:i])
                bodies.append((text[i:found[0]], heredoc.quoted))
                copied = found[0]
                i = found[1] + 1
            else:
                waiting, word_start = [], True
                continue
            break
        else:
            opened = opened or opens_nesting(text, i, word_start)
            parens += (ch == "(") - (ch == ")" and parens > 0)
            i += 1
        if (waiting or held) and "\n" in text[start:i]:
            break
        word_start = not dquote and ch in WORD_BREAKS
    return "".join(outer) + text[copied:], bodies


def closing_backtick(text: str, start: int) -> int:
    """The index of the backtick that closes one whose text starts at `start`, else len(text)."""
    i = start
    while i < len(text) and text[i] != "`":
        i += 2 if text[i] == "\\" else 1
    return min(i, len(text))


def heredoc_substitutions(body: str) -> list:
    """The text inside each `$(...)` and backtick of an unquoted heredoc body, where bash reads
    `'` and `"` as text and a backslash escapes only `$`, a backtick and itself (#273 C3)."""
    found = []
    i = 0
    while i < len(body):
        if body[i] == "\\":
            i += 2 if body[i + 1:i + 2] in ("$", "`", "\\") else 1
        elif body[i] == "`" or body.startswith("$(", i):
            # substitutions() reads from here, so no quote before it counts.
            end = closing_paren(body, i + 2) + 1 if body[i] == "$" else closing_backtick(body, i + 1) + 1
            found += substitutions(body[i:end])
            i = end
        else:
            i += 1
    return found


# A `$(...)` of plain words or a plain `$((...))`, whose `)` ends it in any reading (a `case`
# pattern's `)` doesn't), or a plain `${name}`; and what makes the text in backticks unsure: any
# other `$(` or `${`, or a heredoc operator (not the here-string `<<<`).
SURE = (r"(?:\$\((?![^)]*\bcase\b)(?:\([A-Za-z0-9_+*/% -]*\)|[A-Za-z0-9_./,:=@%+^ -]*)\)|"
        r"\$\{[A-Za-z_][A-Za-z0-9_]*\})")
SURE_SUBSTITUTION = re.compile(SURE)
UNSURE_IN_BACKTICKS = re.compile(r"(?!" + SURE + r")\$[({]|(?<!<)<<(?!<)-?[ \t]*(?=[^\s;&|()<>])")
# What could hide a word or a later line; a backtick only ends a word.
NO_QUOTING = str.maketrans({"'": None, '"': None, "\\": None, "`": " "})


def from_unsure_substitution(body: str) -> str:
    """An unquoted heredoc body from its first `$(...)` or `${...}` that the guard may misread to
    the body's end, or "" when there is none. A `)` or a quote in an inner heredoc or a comment,
    a `case` pattern's `)`, `$'a\\')'` or `${x:-)}` may seem to close a `$(...)` (F-273-5,
    D-273-6), and a quoted backtick in `${x#'`'}` to open a substitution, so that every later
    backtick pairs the wrong way (F-273-6). So only a SURE_SUBSTITUTION is trusted. bash ends a
    backtick substitution at the next unescaped backtick, so there only what the text inside
    holds counts (UNSURE_IN_BACKTICKS)."""
    i = 0
    while i < len(body):
        if body[i] == "\\":
            i += 2 if body[i + 1:i + 2] in ("$", "`", "\\") else 1
        elif body[i] == "`":
            end = closing_backtick(body, i + 1) + 1
            if UNSURE_IN_BACKTICKS.search(body, i, end):
                return body[i:]
            i = end
        elif body.startswith(("$(", "${"), i):
            sure = SURE_SUBSTITUTION.match(body, i)
            if not sure:
                return body[i:]
            i = sure.end()
        else:
            i += 1
    return ""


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
    - autocorrect[k]: the git global options from k set help.autocorrect, in any case,
      refused whatever its value (#310, D-310-2).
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
        self.autocorrect = [False] * (n + 2)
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
            self.autocorrect[k] = (entry.startswith("help.autocorrect")
                                   or (j is not None and self.autocorrect[j]))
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
        if sub == "for-each-repo":
            return FOR_EACH_REPO_REFUSED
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
        if self.autocorrect[start + 1]:
            return AUTOCORRECT_REFUSED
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


def raw_scan(command: str, whole: str | None = None) -> None:
    """Refuse the high-risk patterns in text that can't be parsed (module docstring), and in
    `whole`, the same text with the heredoc bodies taken out of it still in (#273 C6)."""
    if whole is not None:
        raw_scan(whole)
    # An unclosed quote (an apostrophe in a heredoc body) stops the join, so the scan
    # also reads the text with every backslash-newline removed (F-266-1). It only refuses.
    stripped = command.replace("\\\n", "")
    # Without one the two are the same text, read once.
    texts = list(dict.fromkeys((command, stripped)))
    # The unwrapped words are more texts, never in place of the ones above (#286).
    texts += [text for text in map(raw_unwrapped, texts) if text not in texts]
    for original in list(texts):
        # The names in lower case are one more text, not a change to the last one, so the
        # scan still refuses all it refused before (#283).
        for text in (raw_simplified(original), raw_simplified(raw_named(original))):
            if text not in texts:
                texts.append(text)
    for pattern, reason in RAW_RISK:
        if any(pattern.search(text) for text in texts):
            block(reason, raw=True)


MAX_DEPTH = 20


def check_text(text: str, cwd: str | None, top: bool, depth: int = 0, whole: str | None = None,
               apart: set | None = None) -> None:
    """Refuse a forbidden command in `text` (already joined); returns when it is allowed.

    `top` is True for the whole command: only there can the push opt-in apply. The text
    inside a substitution is checked the same way, with `top` False. Substitutions nested
    deeper than MAX_DEPTH raise, so main() fails closed. `whole` is the text with its heredoc
    bodies still in, for the raw scan, and `apart`, when it isn't None, reads each
    substitution with check_apart() (#273).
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
        raw_scan(text, whole)
    else:
        readings.append((normal, parsed))
    starts = []
    kept = normalize(text, comments="keep", found=starts)
    others = [normalize(text, comments="drop"), kept]
    if starts and segments(kept) is None:
        # The no-drop reading can't be parsed, as when a comment holds an apostrophe
        # (`# it's`). Fail closed without refusing a plain comment: the raw scan reads the
        # text from the first comment on, and the comments whose quotes close stay kept.
        raw_scan(text[starts[0]:], whole)
        others.append(normalize(text, comments="balanced"))
    elif any(comment_has_quote(text, start) for start in starts):
        # A kept comment holds a quote (F-264-12, D-264-10): bash ignores a real comment's
        # quotes, but every reading here pairs them, so they can swallow a later line in
        # each reading while bash runs it. Fail closed: the raw scan reads the whole text.
        raw_scan(text, whole)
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
        if apart is not None:
            check_apart(body, apart, depth + 1)
        else:
            check_text(body, cwd, top=False, depth=depth + 1)


def check_apart(text: str, seen: set, depth: int = 0, whole: str | None = None) -> None:
    """Refuse a forbidden command in `text` read with each heredoc body as its own text, so a
    quote in a body can't pair with one outside it (#273 C2, F-264-9): the text around the
    bodies, then each body, then the substitutions bash runs in an unquoted body (C3). The push
    opt-in never applies, and no body in a body is data. `seen` holds the texts already read
    this way, so a body is read once however it is reached (#273 C9)."""
    if depth > MAX_DEPTH:
        raise ValueError("heredocs nested too deeply")
    if text in seen:
        return
    seen.add(text)
    outer, bodies = heredocs_apart(text)
    if whole is None and bodies:
        whole = text
    check_joined(outer, None, False, depth, whole, apart=seen)
    for body, quoted in bodies:
        check_apart(body, seen, depth + 1)
        if not quoted:
            check_expansions(body, seen, depth + 1)


def check_expansions(body: str, seen: set, depth: int) -> None:
    """Refuse a forbidden command in a substitution bash runs in an unquoted heredoc body (#273
    C3). When the guard may misread one (from_unsure_substitution()), they are also looked for with
    the inner heredoc bodies taken out, and everything from there to the end of the body is read
    twice more: each line by itself, and the whole with no quoting left to hide a line (F-273-5,
    F-273-6, D-273-6). Each reading only adds refusals. `seen` holds (body,) for a body read
    here."""
    if (body,) in seen:
        return
    seen.add((body,))
    found = heredoc_substitutions(body)
    rest = from_unsure_substitution(body)
    if rest:
        outer, inner = heredocs_apart(body, in_body=True)
        found += heredoc_substitutions(outer)
        for inner_body, quoted in inner:
            check_apart(inner_body, seen, depth)
            if not quoted:
                check_expansions(inner_body, seen, depth + 1)
        found += rest.split("\n")
        check_joined(rest.translate(NO_QUOTING), None, False, depth)
    for text in found:
        check_apart(text, seen, depth)


def check_joined(command: str, cwd: str | None, top: bool, depth: int = 0, whole: str | None = None,
                 apart: set | None = None) -> None:
    """check_text() on `command` with its line continuations joined."""
    # Every reading below, the raw scan included, sees the line bash runs (#266).
    joined = join_continuations(command)
    check_text(joined, cwd, top, depth, whole, apart)
    # Where bash reads a `#` as text, a backslash-newline after it is a continuation too,
    # so the text joined as if no `#` started a comment is also checked (F-264-11).
    kept = join_continuations(command, keep_comments=True)
    if kept != joined:
        check_text(kept, cwd, top, depth, whole, apart)


def run_checks(command: str, cwd: str | None = None) -> None:
    # A commit message is data (#273 C1). What is left gets every check: with the other
    # heredoc bodies each read as its own text, and as it stands, the only reading before #273.
    # So nothing outside a commit message is allowed that was refused before it.
    text, commands = without_messages(command)
    whole = command if text != command else None
    if "<<" in text:
        check_apart(text, set(), whole=whole)
    check_joined(text, cwd, True, whole=whole)
    for substitution in commands:
        check_joined(substitution, cwd, False)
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
