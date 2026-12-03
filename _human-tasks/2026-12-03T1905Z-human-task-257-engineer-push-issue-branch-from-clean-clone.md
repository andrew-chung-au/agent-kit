# Push the sandbox's issue branch from the clean clone

## Purpose

Where the agent can't push (the read-only sandbox token, or a repository without the push setup), fetch the issue branch into the clean clone, read it and push that branch, then open its pull request. Issue: #257. It replaces the steps of `2026-11-02T1220Z-human-task-engineer-push-review-from-clean-clone.md`, which merged and pushed `main` and stays as the record of that flow. The reasons are in `agent-kit/environments.md` (Fallback); this file holds only the commands.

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

Expected: git lists updated branches, or prints nothing.
If different: stop, and tell the orchestrator what was printed.

### Step 3: Confirm the issue branch is there

```
git branch -r
```

Expected: the list includes `origin/main` and `sandbox/<branch>`, where `<branch>` is the issue branch the orchestrator named (`issue-<n>` or `issue-<n>-<slug>`).
If different: stop, and tell the orchestrator the list.

### Step 4: Read the list of changed files

```
git diff --stat origin/main...sandbox/<branch>
```

Expected: only files that the issue's Constraints name, plus its records (`_docs/records/`, the session summary).
If different: for any other file, especially under `.devcontainer/`, `.github/` or `.githooks/`, stop and ask the orchestrator before going on.

### Step 5: Read the full diff

```
git diff origin/main...sandbox/<branch>
```

Expected: the changes match the issue and its session summary. A clean QA report is not proof of a clean diff.
If different: stop, don't push, and tell the orchestrator which hunk you do not understand.

### Step 6: Push the issue branch, not main

```
git push origin sandbox/<branch>:refs/heads/<branch>
```

Expected: the push check runs your tests in a throwaway container and prints their output, then the push creates or updates `<branch>` on GitHub.
If different: if the push check fails, stop, don't skip it, and send the printed output to the orchestrator. Do not use `--no-verify`.
Risk: publishes the issue branch. It doesn't touch `main`; delete the branch on GitHub to undo.

### Step 7: Open the pull request

```
https://github.com/<owner>/<repo>/compare/main...<branch>
```

Expected: open this address in your browser and create the pull request, with `Refs #<n>` in its body. Review and merge it there as usual, with a merge commit.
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

Step 6 publishes the issue branch. Steps 1 to 5 change nothing outside your clean clone. Nothing here pushes `main`.
