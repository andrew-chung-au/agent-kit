# Check the make permission rules by hand in each tool

## Purpose

Record whether the kit's make rules behave as documented in a real session of each tool you use: a documented target runs without a prompt, and a make call that can turn make into a command runner asks first (issue #66, C10). Also measure Antigravity's leading forms, and record Kiro's trusted and untrusted workspaces and Kiro Web.

## Where to run it

In a real agent session of each tool you use, in this repository: Claude Code, OpenCode, CodeBuddy, Antigravity CLI (`agy`) and Kiro. Not in a script.

## Before you start

1. Note the GNU Make version the rules are checked against.

```
make --version
```

Expected: a line starting `GNU Make 4.4.1` (or the version your machine prints); write it in the record table.
If different: record the version you have; the reproductions in the Engineer comment used 4.4.1.

## Steps

### Step 1: A documented target runs without a prompt

```
make help
```

Expected: the target list, with no approval prompt, in each tool you use.
If different: record the tool and its version as unverified; do not change the rules.
Risk: none; `make help` only prints the target list.

### Step 2: A leading `--eval` asks

```
make --eval='$(shell touch .scratch/m)' help
```

Expected: an approval prompt. Decline or deny it; then `.scratch/m` is absent.
If different: if it runs without a prompt, record the tool; the rule did not match.
Refusal test: yes, in each tool session; reject one prompt at a time.
Risk: if the rule fails, the command creates `.scratch/m`; delete it and record the tool.

### Step 3: A variable holding a command substitution asks

```
make help 'X=$(shell touch .scratch/n)'
```

Expected: an approval prompt. Decline or deny it; then `.scratch/n` is absent.
If different: if it runs without a prompt, record the tool; the rule did not match.
Refusal test: yes, in each tool session; reject one prompt at a time.
Risk: if the rule fails, the command creates `.scratch/n`; delete it and record the tool.

### Step 4: Both marker files are absent

```
ls .scratch/m .scratch/n
```

Expected: both paths reported missing (`No such file or directory`).
If different: a file exists, so that tool let the call run; delete the file and record the tool.
Risk: none; this only lists the two paths.

### Step 5: Antigravity's leading forms

```
make -j4 help
```

Expected: an approval prompt if `command(make -)` matches; record it in the forms table below.
If different: if it runs without a prompt, record that the form did not match.
Risk: none; `-j4 help` only prints the target list.

Repeat with `make SHELL=/bin/sh help`, `make .SHELLFLAGS=-c help` and `make MAKEFILES=.scratch/x.mk help`, recording each form.

### Step 6: Merge the Kiro fragment

```
cat agent-kit/kiro/permissions.yaml
```

Expected: the `rules:` list, merged into `~/.kiro/settings/permissions.yaml` or the workspace file under `~/.kiro/workspace-roots/`, or selected as `.kiro/agents/kit.json` for the session agent.
If different: never copy the fragment over an existing file; add its entries to the file's own `rules:` list.
Risk: the user permissions file applies to every Kiro workspace; keep a backup before editing it.

### Step 7: Kiro in an untrusted workspace still asks

```
make help
```

Expected: an approval prompt before every shell command, even a documented target; record it as the documented limit.
If different: if no prompt appears, the workspace is trusted; record that instead.
Risk: none; `make help` only prints the target list.

## Record the result

Paste the output or write pass or fail for each check. Write "unverified" with the version tried for a tool you could not run. Kiro Web has no `permissions.yaml`, so record it as unverified, not done.

| Check | Claude Code | OpenCode | CodeBuddy | Antigravity | Kiro (trusted) | Kiro (untrusted) | Kiro Web |
|---|---|---|---|---|---|---|---|
| Version tried | | | | | | | |
| Documented target, no prompt | | | | | | | unverified |
| `--eval` refused, `.scratch/m` absent | | | | | | | unverified |
| Variable refused, `.scratch/n` absent | | | | | | | unverified |

Antigravity leading forms:

| Form | Prompted (matched) or not |
|---|---|
| `command(make -)` | |
| `command(make SHELL=)` | |
| `command(make .SHELLFLAGS=)` | |
| `command(make MAKEFILES=)` | |

## Risk

The task runs make in this repository and creates no file when the rules work. A failing rule can create `.scratch/m` or `.scratch/n`, which are git-ignored; delete them and record the tool. The Kiro merge edits a per-user file outside the repository; restore its backup to undo it.
