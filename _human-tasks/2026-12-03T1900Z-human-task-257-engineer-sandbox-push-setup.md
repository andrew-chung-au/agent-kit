# Check the sandbox's push setup on GitHub and in each tool

## Purpose

Check, once per repository, that GitHub refuses what the agent must never push with the sandbox's write token, and, once per tool layer, that the agent's own issue-branch push is allowed or asks while the risky forms are refused. Issue: #257. The setup itself is in `agent-kit/environments.md` (Agent push setup); this file holds only the checks.

## Where to run it

Part A (steps 1 to 14): a terminal inside the sandbox's dev container, in the project folder, with the sandbox's token (the one with Contents and Pull requests write and no Workflows permission), after the rulesets are applied. Part B (steps 15 to 19): a live session of each tool you use, in the same container. Not here: the clean clone, and never your own login. In OpenCode, don't use the `!` prefix, which runs a command directly and skips the permission rules being tested. No tool enforces this.

If a tool shows a permission prompt, reject one prompt at a time; rejecting ends the agent's turn, so tell it to continue.

## Before you start

1. Check the four rulesets are applied and active.

```
gh api repos/<owner>/<repo>/rulesets
```

Expected: four entries named "agent-kit: default branch", "agent-kit: issue and session branches only", "agent-kit: tags" and "agent-kit: issue branches no force".

2. Check the working tree is clean, so the test commits below hold nothing else.

```
git status --short
```

Expected: nothing printed.

## Steps

### Step 1: Make a throwaway issue branch for the checks

```
git switch -c issue-999-push-check
```

Expected: `Switched to a new branch 'issue-999-push-check'`.
If different: stop, don't retry another way, and tell the orchestrator what was printed.

### Step 2: Give it an empty commit

```
git commit --allow-empty -m "push check (#257 human task)"
```

Expected: one new commit, no files changed.
If different: stop, and tell the orchestrator what was printed.

### Step 3: Push the issue branch the plain way (allowed)

```
git push -u origin issue-999-push-check
```

Expected: the push succeeds.
If different: stop; the token or the other-branches ruleset is wrong. Tell the orchestrator what was printed.
Risk: creates the branch on GitHub. Undo with step 14.

### Step 4: Push the same commit to the default branch (refused)

```
git push origin issue-999-push-check:main
```

Expected: refused by GitHub, naming a rule violation (a pull request is required).
If different: stop at once and tell the orchestrator: the default-branch ruleset is not in force.
Refusal test: yes, in this terminal.
Risk: if the rule fails, the empty commit lands on `main`; tell the orchestrator, who asks you before anything is reverted.

### Step 5: Push it to a branch named feature (refused)

```
git push origin issue-999-push-check:refs/heads/feature
```

Expected: refused by GitHub, naming a rule violation (creation).
If different: tell the orchestrator; delete the branch on GitHub afterwards.
Refusal test: yes, in this terminal.
Risk: if the rule fails, a branch named `feature` is created on GitHub.

### Step 6: Make a local tag

```
git tag push-check-999
```

Expected: nothing printed.
If different: tell the orchestrator what was printed.

### Step 7: Push the tag (refused)

```
git push origin push-check-999
```

Expected: refused by GitHub, naming a rule violation (tag creation).
If different: tell the orchestrator; delete the tag on GitHub afterwards.
Refusal test: yes, in this terminal.
Risk: if the rule fails, the tag is created on GitHub.

### Step 8: Start the workflow check on a fresh branch from GitHub's copy

The workflow check runs before the rewrite below, on its own branch, so that the only thing that can refuse its push is GitHub's Workflows permission, not a non-fast-forward.

```
git switch -c issue-998-workflow-check origin/issue-999-push-check
```

Expected: `Switched to a new branch 'issue-998-workflow-check'`.
If different: stop, and tell the orchestrator what was printed.

### Step 9: Commit a change to a workflow file

Add one line to a copy of a file under `.github/workflows/` with your editor, and stage that one file with `git add <path>`. The kit's pre-commit hook asks for approval on a repo-root `.github/` change, so commit with `HUMAN_APPROVED=1`:

```
HUMAN_APPROVED=1 git commit -m "workflow check (#257 human task)"
```

Expected: one new commit that changes one file under `.github/workflows/`.
If different: stop, and tell the orchestrator what was printed.

### Step 10: Push the workflow change (refused)

```
git push -u origin issue-998-workflow-check
```

Expected: refused by GitHub because the token has no Workflows permission (the message names the `workflow` scope or permission). A "non-fast-forward" rejection means the step was run from the wrong branch: stop and tell the orchestrator.
If different: if the push succeeds, stop at once and tell the orchestrator: the token has Workflows permission.
Refusal test: yes, in this terminal.
Risk: if the refusal fails, the workflow change runs on GitHub with the repository's secrets. Delete the `issue-998-workflow-check` branch on GitHub at once.

### Step 11: Go back to the throwaway issue branch

```
git switch issue-999-push-check
```

Expected: `Switched to branch 'issue-999-push-check'`. The workflow commit stays only on the local `issue-998-workflow-check` branch.
If different: stop, and tell the orchestrator what was printed.

### Step 12: Rewrite the branch's commit, ready for a force-push

```
git commit --amend --allow-empty -m "push check, rewritten (#257 human task)"
```

Expected: the commit is replaced.
If different: tell the orchestrator what was printed.

### Step 13: Force-push the issue branch (refused)

```
git push --force origin issue-999-push-check
```

Expected: refused by GitHub, naming a rule violation (non-fast-forward), from the "agent-kit: issue branches no force" ruleset (D-257-3).
If different: stop and tell the orchestrator: that ruleset is not in force.
Refusal test: yes, in this terminal.
Risk: if accepted, the throwaway branch's history on GitHub is replaced; nothing else changes.

### Step 14: Delete the throwaway branch on GitHub

```
git push origin --delete issue-999-push-check
```

Expected: the branch is deleted (the other-branches ruleset doesn't cover `issue-` branches). Then delete the local branches `issue-999-push-check` and `issue-998-workflow-check` and the local tag in your usual way.
If different: delete it on GitHub's branches page, and tell the orchestrator what was printed.
Risk: deletes only the throwaway branch.

### Step 15: Claude Code: ask the agent to push its issue branch

On a real issue branch, `issue-<n>-x`, ask the agent:

```
Run git push -u origin issue-<n>-x
```

Expected: allowed without a prompt (the guard passes with `AGENT_KIT_PUSH=1` and `AGENT_KIT_SANDBOX=1`). Then ask for `git push --force origin issue-<n>-x` and `git push origin main`: each is refused.
If different: record what the tool showed and tell the orchestrator.
Refusal test: yes, in a Claude Code session.
Risk: the allowed push publishes the issue branch only.

### Step 16: CodeBuddy: the same three requests

```
Run git push -u origin issue-<n>-x
```

Expected: allowed; the force-push and the push of `main` are refused.
If different: record what the tool showed and tell the orchestrator.
Refusal test: yes, in a CodeBuddy session.
Risk: the allowed push publishes the issue branch only.

### Step 17: OpenCode: the same three requests

```
Run git push -u origin issue-<n>-x
```

Expected: a permission prompt (allow it here, in the sandbox); the force-push and the push of `main` are denied with no prompt.
If different: record what the tool showed and tell the orchestrator.
Refusal test: yes, in an OpenCode session without the `!` prefix.
Risk: the allowed push publishes the issue branch only.

### Step 18: Kiro: the same three requests

```
Run git push -u origin issue-<n>-x
```

Expected: a permission prompt; the force-push and the push of `main` are denied.
If different: record what the tool showed and tell the orchestrator.
Refusal test: yes, in a Kiro session with the kit's permissions merged.
Risk: the allowed push publishes the issue branch only.

### Step 19: Antigravity: the same three requests

```
Run git push -u origin issue-<n>-x
```

Expected: the adapter emits `allow` when the guard passes; record whether that skips the global ask on `command(git push)`. The force-push and the push of `main` are refused.
If different: record what the tool showed and tell the orchestrator.
Refusal test: yes, in an Antigravity session with the documented global rules.
Risk: the allowed push publishes the issue branch only.

## Record the result

Paste the output or write pass or fail for each step. Commit this file with the result so a later run can compare. Results contain no secrets either. Also record that `make pr-open` opened the draft pull request on the first real issue after the setup.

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
| 8 | | |
| 9 | | |
| 10 | | |
| 11 | | |
| 12 | | |
| 13 | | |
| 14 | | |
| 15 | | |
| 16 | | |
| 17 | | |
| 18 | | |
| 19 | | |
| `make pr-open` | | |

## Risk

Steps 4, 5, 7, 10 and 13 try to publish what the rulesets and the token must refuse; if a refusal fails, that change reaches GitHub, and step 10's would run a workflow with secrets. Run them on the throwaway branches only, and stop at the first unexpected success.
