# Issue #257: a branch per issue in every environment, records in the work's pull request

**Date:** 2026-12-04T19:53Z (UTC)
**Spec version:** none

## What changed and why

- #257 (Heavy): every profile works one branch per issue; the orchestrator pushes it under `AGENT_KIT_PUSH=1` and an environment marker and opens the draft pull request; only the human merges; records land in that pull request (Lifecycle step 8) and `make issue-close` refuses while anything is outside it. A pushing sandbox gets a token without Workflows permission and four rulesets (cdc1208, 87a2432, db1d6d4).
- Fix round 1 (ba75d11): guard merge forms, the close check's branch rule (D-257-4 A), the push-destination gap, stale push text.
- Fix rounds 2 to 4 hardened the guard's `gh pr merge` refusal: options before `merge` (932fda3, F-257-9), redirections around `pr`/`merge` (eaeea6c, F-257-13), a separator glued to a redirection (080e4d9, F-257-15); Known gaps name #264 (F-257-14, F-257-18).
- Fix round 5 (cc692ba): the findings log is written in step 8 everywhere (F-257-21); the other-branches ruleset's side effects are noted (F-257-22).
- QA: both Heavy launches passed (second launch on befff2f), every re-check passed; last re-check PASS on cc692ba. Seven findings logged.
- Filed follow-ups #263 (approved), #264 (with F-257-16, -19, -23 folded in), #266 (F-257-17, approved Standard) and #267 (kit efficiency review); order recorded in `filed.md`.

**What I learned:** a Heavy second launch runs again after a fix that follows its own FAIL; a QA recommendation to close after a re-check alone must be checked against that rule. Append reflections after each launch, not in a batch at close.

## Reflection

`_docs/records/reflections/257.md`

## Launch usage

- Launches before the context summary (PM grooming and hash, Engineer first build and fix rounds 1 to 3, QA first launch, re-checks 1 and 2, the first Heavy second launch, PM follow-ups oldhash and guardprefix): unknown, the figures were lost when the context was summarized.
- QA re-check after fix 3: 12714s (includes a usage-limit wait), 40 tool uses.
- PM follow-ups (#264 comment, #266): 4570s, 25 tool uses.
- Engineer fix 4: 727s, 40 tool uses.
- QA re-check after fix 4: 914s, 42 tool uses.
- PM F-257-19/20 to #264: 117s, 14 tool uses.
- QA Heavy second launch (rerun): 1080s, 51 tool uses.
- PM #267 filing: 1028s, 22 tool uses.
- PM F-257-23 to #264: 1261s, 21 tool uses.
- Engineer fix 5: 1745s, 45 tool uses.
- QA re-check after fix 5: 1104s, 34 tool uses.

## Files created or modified

- Kit (approved): `agent-kit/claude-code/hooks/guard_git.py`, `agent-kit/environments.md`, `agent-kit/process.md`, `agent-kit/procedures/formats.md`, `agent-kit/team/qa-engineer.md`, `agent-kit/scripts/findings.py`, `agent-kit/scripts/issue-close.sh`, `agent-kit/environments/local-sandbox/rulesets/`, `agent-kit/CHANGELOG.md` and the other files of cdc1208.
- Tests: `tests/test_guard_git.py`, `tests/test_findings.py`, `tests/test_branch_flow.py`, `tests/test_issue_close.py` and others in cdc1208.
- Records: `_docs/records/decisions/257.jsonl`, `263.jsonl`; `_docs/records/findings/257.json`; `_docs/records/reflections/257.md`; `_docs/index.md`; `_docs/planning/kit-1.11/issues/filed.md`.

## Decisions made by the human

- D-257-1 to D-257-4 answered (ledger). D-263-1: q1=A, q2=A.
- Fix-or-log calls: F-257-13 fix, F-257-14 follow-up; "1 fix, 2 #264, 3 new" (F-257-15, -18 fix; F-257-16 to #264; F-257-17 new issue); "1 #264, 2 log" (F-257-19, -20); "1 fix, 2 fix, 3 #264" (F-257-21, -22, -23). Low findings F-257-5, -7, -8, -10, -11, -12 kept logged.
- Commits of fix rounds 2 to 5 approved. Order #257, #266, #264, #262, #260, #263, #242, #258, #267, then the rest; #266 approved Standard; #267 filed.
- #264 grooming direction: the docstring is the single source of the guard's Known gaps; other docs agree or point to it.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify` (fails only on the pre-existing F-196-1 and F-198-3).

## Proposed AGENTS.md changes

`.scratch/proposed-257-agents-md.diff` (the human applies it; protected).

## Temporary changes

none

## Interruptions

- The first QA re-check was lost in a container restart and relaunched fresh.
- The fix-3 Engineer hit the usage limit and was resumed after the reset.
- Context was summarized mid-issue; launch figures before it are unknown.
- Reflections were appended in one batch at step 8 instead of after each launch (a process slip; each was appended unchanged).

## Unrelated problems noticed but not fixed

- F-196-1 and F-198-3 still fail.
- The fix-3 Engineer ran two read-only commands outside the command-shape rule (a chained `wc; git status; git log`, an inline `python3 -c`).
- `make issue-dump N=264` failed in one Engineer session; the existing dump was read instead.

## Follow-ups for the next session

- Human: review and merge the pull request; then the orchestrator posts the Close comment and runs `make issue-close N=257`.
- Human: the sandbox push setup task, `.scratch/proposed-257-agents-md.diff` and `.scratch/proposed-257-devcontainer.diff`.
- Version bump and changelog lines for #257 at the decision point.
- Next: groom #266 (approved, Standard).
