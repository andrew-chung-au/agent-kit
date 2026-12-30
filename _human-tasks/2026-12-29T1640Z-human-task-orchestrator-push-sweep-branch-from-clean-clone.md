# Push the sweep branch from the clean clone and open its pull request

## Purpose

Where the agent can't push (the read-only sandbox token), fetch the sweep branch into the clean clone, read it and push that branch, then open its pull request. Issue: none (periodic sweep). The sweep entry's Cutoff is `658ef6a`; `main` has since moved to `4896dbe` (PR #330 merged) and the branch is rebased onto `4896dbe`. The reasons are in `agent-kit/environments.md` (Fallback); this file holds only the commands.

## Where to run it

A terminal on your own machine, inside the clean clone, `<repo>`. Not here: the sandbox folder or the dev container, and never `make` of any kind in the clean clone (`make hooks`, `make verify` and `make test` would run the agent's Makefile with your login).

If a tool shows a permission prompt, reject one prompt at a time; rejecting ends the agent's turn, so tell it to continue.

## Before you start

1. Check the clean clone has no local changes.

```
git status --short
```

Expected: nothing printed.

2. Check Docker is running, because the push check runs in a throwaway container.

```
docker --version
```

Expected: a version line.

## Steps

### Step 1: Fetch the sandbox's branches into the clean clone

```
git fetch sandbox
```

Expected: git lists the sandbox's updated branches, or prints nothing when there is nothing new.
If different: for an error such as "No such remote", stop, don't retry another way, and tell the orchestrator what was printed.

### Step 2: Fetch GitHub's main, so the diff below compares against it

```
git fetch origin
```

Expected: git lists updated branches, or prints nothing. The branch is based on `4896dbe`; if `origin/main` is newer, note it for the orchestrator.
If different: stop, and tell the orchestrator what was printed.

### Step 3: Confirm the sweep branch is there

```
git branch -r
```

Expected: the list includes `origin/main` and `sandbox/sweep-2026-12-29`.
If different: stop, and tell the orchestrator the list.

### Step 4: Read the list of changed files

```
git diff --stat origin/main...sandbox/sweep-2026-12-29
```

Expected: two files, `_docs/records/2026-12-29T1242Z-measure-pm-sweep.md` and `_human-tasks/2026-12-29T1640Z-human-task-orchestrator-push-sweep-branch-from-clean-clone.md`.
If different: for any other file, especially under `.devcontainer/`, `.github/` or `.githooks/`, stop and ask the orchestrator before going on.

### Step 5: Read the full diff

```
git diff origin/main...sandbox/sweep-2026-12-29
```

Expected: the first PM sweep entry (187 lines, 17 proposals) and this human task file. The entry's Cutoff is `658ef6a`; the branch is rebased onto `4896dbe` because PR #330 moved `main`. A clean QA report is not proof of a clean diff.
If different: stop, don't push, and tell the orchestrator which hunk you do not understand.

### Step 6: Push the sweep branch, not main

```
git push origin sandbox/sweep-2026-12-29:refs/heads/sweep-2026-12-29
```

Expected: the push check runs `make -C . verify` in a throwaway container (several minutes) and prints its output, then the push creates `sweep-2026-12-29` on GitHub.
If different: if the push check fails, stop, don't skip it, and send the printed output to the orchestrator. Do not use `--no-verify`.
Risk: publishes the sweep branch. It doesn't touch `main`; delete the branch on GitHub to undo.

### Step 7: Open the pull request

```
https://github.com/andrew-chung-au/agent-kit/compare/main...sweep-2026-12-29
```

Expected: the compare page shows two commits: `1fbb46f` ("Record first PM sweep entry") and the tip commit ("Add human task to push the sweep branch from the clean clone"). Create the draft pull request with:
Title: Record first PM sweep entry
Body:
  Refs #3

  ## What changed
  Add `_docs/records/2026-12-29T1242Z-measure-pm-sweep.md`, the first PM sweep entry, plus the human task file for this push. Cutoff `658ef6a`; the branch is rebased onto `4896dbe` after PR #330 moved `main`. No kit files changed.

  ## Verify
  `make verify` was not run on this branch (`_docs/records/` and `_human-tasks/` files only; no kit file changed); the push check runs it in the throwaway container.

  ## Protected paths
  none

  ## Not verified
  none
After the pull request's CI passes, mark the draft ready for review on the pull request page; the orchestrator's token is read-only.
If different: tell the orchestrator what the page showed.

## Record the result

Paste the output or write pass or fail for each step. Commit this file with the result so a later run can compare. Results contain no secrets either.

| Step | Pass or fail | Output or note |
|---|---|---|
| Before 1 | | |
| Before 2 | | |
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |
| 5 | | |
| 6 | | |
| 7 | | |

## Risk

Step 6 publishes the sweep branch. Steps 1 to 5 change nothing outside your clean clone. Nothing here pushes `main`.
