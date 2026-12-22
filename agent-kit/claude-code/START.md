# Claude Code layer

Start here if you run the agent kit with Claude Code. The core kit works with any AI coding tool, but it can only ask agents to follow its rules; the git hooks catch problems at commit and push. This layer adds Claude Code's own enforcement on top, so the same rules are checked before a command runs or an agent finishes.

The process, roles, verify gate and git hooks are the core kit's and apply unchanged. Nothing here replaces them.

## What it adds

| File | Installed as | What it does |
|---|---|---|
| `CLAUDE.md.template` | `CLAUDE.md` in the project folder | Loads `AGENTS.md`, and points Claude Code's scratch files at `.scratch/` |
| `agents/pm.md`, `agents/software-engineer.md`, `agents/qa-engineer.md` | `.claude/agents/` | Role definitions, so the orchestrator launches each role by name. Each points to its file in `team/`. The PM can write and edit only under `.scratch/`; QA can write only there and can't edit. The Engineer carries the verify hook. |
| `skills/sweep/SKILL.md` | `.claude/skills/sweep/SKILL.md` | The sweep skill: `/sweep` points at `procedures/sweep.md`. Only you can run it, by typing `/sweep`; Claude can't call it. The orchestrator starts a sweep by launching the PM with `sweep.md` in the prompt. |
| `hooks/guard_git.py` | Runs in place from the kit | Before any shell command: blocks broad staging (`git add .`/`-A`/`-u`, including clusters and unambiguous prefixes), `git commit -a`/`--all`, `--no-verify` (including `--no-ver`), `git commit -n`, every `git push` but the opt-in push of the current issue branch (below), `gh pr merge` and a `gh api` `/merge` path, and changes to `core.hooksPath` (including `git -c core.hooksPath=...`), with the reason and the allowed alternative. The hook command ends with `\|\| exit 2`, so a crash blocks too |
| `hooks/verify_on_stop.py` | Runs in place from the kit | When the Engineer tries to finish: runs `make verify` and sends it back to fix any failure, up to three times, then lets it stop and warns you. It skips when nothing but Markdown changed since the branch point with the main branch (the same base `make verify` chooses), or when the folder matches the last pass |
| `hooks/log_permission.py` | Runs in place from the kit | When Claude Code asks you to approve something: appends one record (tool, type, a redacted pattern, session) to `.agent-kit/logs/permissions/`. It only observes; the prompt and your decision are unchanged. Format: `procedures/permission-log.md` |
| `settings.json` | Merged into `.claude/settings.json` | Pre-approves `make` targets, read-only git and the prompt-free edit classes (scratch, records, tests and the kit's release prose); asks before every other edit; blocks reading `.env` files; allows `git push -u origin issue-*` and `git push -u origin claude/*` and denies force, delete, mirror, all, tag, `:` and `+` and default-branch pushes (change `main` in `Bash(git push * main *)` if yours differs); registers the git guard, which also blocks shell commands naming `.env` files, and the permission logger; sets commit attribution |

The hooks run from `_docs/agent-kit/claude-code/hooks/`, so upgrading the kit upgrades them too.

**The agent push (#257).** The settings' allows only spare the orchestrator a prompt; the guard is the exact check. It lets a push through only with `AGENT_KIT_PUSH=1` (set in `.claude/settings.json` `env`), an environment marker (`CLAUDE_CODE_REMOTE=true` in a cloud session, `CODESPACES=true`, or `AGENT_KIT_SANDBOX=1` from the sandbox's `containerEnv`), the plain `git push -u origin <current branch>` as the whole command, and an `issue-<n>[-<slug>]` branch (or `claude/...` in a cloud session) that isn't the default branch. With no marker, the "Local, no sandbox" profile, every push stays blocked. `AGENT_KIT_CLOUD_PUSH` is no longer read. Known gap: a token that can push can merge its own pull request through the API; the guard's refusal of `gh pr merge` and `gh api .../merge`, the ask on `gh api` and your review stop it (`environments.md`).

## Install

Setup does this when you say you use Claude Code (`setup.md`, Tool layers). To do it by hand, from the project folder:

1. **Start Claude Code in the project folder**, not the repository root. The hooks find the kit through `$CLAUDE_PROJECT_DIR`, which is the folder the session started in.
2. **`CLAUDE.md`:** copy `claude-code/CLAUDE.md.template` as `CLAUDE.md`, or merge its two lines into an existing `CLAUDE.md`.
3. **Role definitions:** copy the three files in `claude-code/agents/` into `.claude/agents/`, and `claude-code/skills/sweep/` into `.claude/skills/sweep/`.
4. **Settings:** merge `claude-code/settings.json` into `.claude/settings.json`, keeping any settings already there. This installs the permission logger too (its `PermissionRequest` entry); leave that entry out if you don't want the log. Then make the `ask` list match the project's `PROTECTED` list in `agent-kit.conf`: one `Edit(/<pattern>)` rule per entry. For example, `incident-response/probe.py` becomes `Edit(/incident-response/probe.py)`. A folder pattern ending in `/*` becomes `/**`, because in these rules `*` doesn't cross into subfolders: `_docs/agent-kit/*` becomes `Edit(/_docs/agent-kit/**)`. The template already allows the prompt-free edit classes (scratch, records, tests and the kit's release prose), and ask beats allow, so don't add a blanket `Edit(/_docs/agent-kit/**)` ask: it would re-ask `_docs/agent-kit/README.md`, `_docs/agent-kit/CHANGELOG.md` and `_docs/agent-kit/releasing.md`. Add asks only for protected paths outside those classes. If the project's secrets use other names, add a `Read(...)` deny rule for each one.
5. **Protection:** add `'.claude/*'` to `PROTECTED` in `agent-kit.conf`. These files decide what agents may do.
6. **Check it.** Restart Claude Code and accept the workspace trust prompt; the Engineer's hook only runs in a trusted folder. Then check:
   - `/agents` lists `pm`, `software-engineer` and `qa-engineer`;
   - `/hooks` lists the git guard;
   - `/permissions` shows the rules;
   - `/hooks` also lists the permission logger under `PermissionRequest`.

   To test the guard, ask Claude to run `git add .`. It should be blocked with the message "Stage explicit paths only".

   To test the permission log, allow one prompt and deny another. `.agent-kit/logs/permissions/<today>.jsonl` should hold an `ask` line for each, and the prompts should look as before. Add `.agent-kit/logs/` to `.gitignore`. `make permission-report` summarises the log; `make permission-logs-prune DAYS=<n>` deletes old files and asks for your approval first.

## Limits

- The permission log has asks only: the `PermissionRequest` event carries no outcome and no call id, so the report shows "-" for allowed, always and denied. It is complete for OpenCode and, for Claude Code, only to that extent. Tested against payloads from the hooks reference and a capture on 2.1.221 (anthropics/claude-code#83748); no real session has run it yet. Note your version here after the check in Install, step 6.
- The hooks and rules apply only inside Claude Code. The core kit's git hooks still cover every tool, and your review of the diff is still the real control.
- Rules and the git guard match the commands Claude usually writes. They aren't a security boundary: a command written another way can get past them, for example a push run through `bash -c` or `xargs`, or a `GIT_CONFIG_*` variable. The guard now catches unambiguous flag prefixes, `git add` clusters, and `git -c core.hooksPath=...`, and it fails closed on its own errors; the remaining gaps are documented in its docstring. The git hooks and your review catch what gets past.
- PM and QA have the Write tool, and the PM the Edit tool, so they can use `.scratch/`. Their role text limits them to `.scratch/`; no hook or path rule enforces it, so the tools themselves don't stop a write elsewhere; **Assert clean** after QA catches any change to the project's files.
- **`make`:** `Bash(make *)` allows the project's targets; `Bash(make -*)`, `Bash(make * -*)`, `Bash(make *$*)`, `Bash(make *SHELL=*)`, `Bash(make *.SHELLFLAGS=*)` and `Bash(make *MAKEFILES=*)` ask, so a leading option, an option after the target, a `$` in a command-line variable and the three variables stop for approval.

## Projects that already have a Claude Code setup

Nothing here is version-specific. If the project already has its own Claude Code setup (subagents, skills, hooks, settings, an older kit), setup works out what each piece does and compares it with this layer and the core kit, following "Existing agent setups" in `setup.md`.

1. Pause at a clean point and exit Claude Code. `git status --short` should show nothing.
2. Copy or unzip the kit into the project folder.
3. Start Claude Code and say: "Set up this project using `_docs/agent-kit/setup.md`, including the Claude Code layer in `_docs/agent-kit/claude-code/START.md`. Show me every diff and the exact `git add` paths, and wait for my approval."
4. In the proposal, check that every existing agent file is accounted for (kept, merged, superseded or out of scope), with a reason, and that project-specific content is carried over rather than lost.
5. Approve, commit with `HUMAN_APPROVED=1`, run `make hooks`, and start a fresh session.
