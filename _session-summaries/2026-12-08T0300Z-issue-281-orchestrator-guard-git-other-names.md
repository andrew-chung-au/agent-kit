# Issue #281: the git guard refuses git run under another name or an in-command alias

**Date:** 2026-12-08T03:00Z (UTC)
**Spec version:** none

## What changed and why

The shared git guard (`agent-kit/claude-code/hooks/guard_git.py`) closes four single-command bypasses of its hook-skip, push and staging refusals found under #264 (F-264-17, -18, -20, -21). Heavy tier.
- 7fbc2ae: a `git-<sub>` word is checked as `git <sub>` (parsed check and raw scan); any alias defined in the command (`-c alias.*`, `--config-env alias.*`, any case) is refused with a new message (D-281-1 q1=A); `--attr-source`, `--config-env` and `--shallow-file` take the next word when finding the subcommand; `git send-pack` and `git http-push` are refused as pushes (D-281-2 q1=A) and `enqueuePullRequest` as a merge; Known gaps completed, including the indirect core.hooksPath routes (D-280-1 q1=B); messages checked on every refused test case (C5). Also environments.md, the 1.11 CHANGELOG entry, `_docs/decisions/281-guard-git-other-names.md` and its index row.
- 141e425 (fix 1, F-281-1 and F-281-5, D-281-3 q2=A): docstring only. The alias gap line now says only `-c alias.*`/`--config-env alias.*` definitions are refused and an alias set by `git config` is a gap; the substitution gap line covers substitutions that supply an option or its value.
- First QA PASS (comment 7496620479), second QA launch PASS (comment 7498447152), re-check PASS after fix 1 (comment 7502472062).

**What I learned:** a Known gaps line written as the inverse of a new refusal ("one defined in the command is refused") overclaims as soon as there is a second way to reach the same state in one command; wording gaps by the forms actually checked holds up better.

## Reflection

`_docs/records/reflections/281.md`

## Launch usage

- Engineer, #281: 13366 s active, 120 tool uses, 337007 tokens
- QA, #281: 2218 s active, 61 tool uses, 202437 tokens
- QA second launch, #281: 5156 s active, 24 tool uses, 157700 tokens (stopped once by the usage limit and resumed; figures as reported at the end)
- PM, follow-up #283: 911 s active, 22 tool uses, 120349 tokens
- Engineer, #281 fix 1: 2593 s active, 59 tool uses, 144687 tokens
- QA re-check, #281: 686 s active, 11 tool uses, 102353 tokens (resumed after a container restart; figures as reported at the end)

## Files created or modified

- `agent-kit/claude-code/hooks/guard_git.py`, `tests/test_guard_git.py`, `agent-kit/environments.md`, `agent-kit/CHANGELOG.md`, `_docs/decisions/281-guard-git-other-names.md`, `_docs/index.md` (7fbc2ae); `agent-kit/claude-code/hooks/guard_git.py` (141e425)
- `_docs/records/decisions/281.jsonl`, `_docs/records/decisions/280.jsonl`, `_docs/records/reflections/281.md`, `_docs/records/findings/281.json`
- `_docs/planning/kit-1.11/issues/filed.md` (#283 row)

## Decisions made by the human

- At grooming: D-281-1 q1=A (refuse every in-command alias), D-281-2 q1=A (refuse send-pack and http-push here), D-280-1 q1=B (indirect core.hooksPath routes named in #281's Known gaps).
- D-281-3: q1=A follow-up issue for F-281-2 (filed as #283, unlabelled); q2=A fix the gap wording for F-281-1 and F-281-5 now; q3=A F-281-4 into #283.
- Both protected commits approved after review of the exact staged diff.

## Mismatches with the spec or design docs

none

## Commands to validate

- **Test (all):** `make test`
- **Verify:** `make verify BASE=a27e9a0` (fails only on the pre-existing F-196-1 and F-198-3)
- **Assert clean:** `make assert-clean`

## Proposed AGENTS.md changes

none

## Temporary changes

none. No background process is left running by this issue's work.

## Interruptions

- The guard is a live hook: both Engineer rounds worked on a copy under `.scratch/` and confirmed with `cmp`. Fix 1 applied the tested text to the live file in five docstring-only Edits instead of one Write; the code was never changed.
- C3 names the man page or git.c as the option list's source; neither was reachable to the Engineer (man page not installed, git.c repository not enabled). QA read git.c v2.43.0 from raw.githubusercontent.com and confirmed the list matches (F-281-3, logged).
- The second QA launch stopped once on the account usage limit and was resumed; the re-check was stopped by a container restart and resumed. One `make issue-dump` run by the second QA was declined; it used the saved copy, whose body matches the recorded hash.

## Unrelated problems noticed but not fixed

none beyond the logged findings (F-281-2 and F-281-4 are routed to #283).

## Follow-ups for the next session

- After the human merges the pull request: post the Close comment and run `make issue-close N=281`.
- #280 next (approved): re-check it against #281's guard_git.py changes before its Claim.
- #283 waits for the human's label and placement confirmation.
