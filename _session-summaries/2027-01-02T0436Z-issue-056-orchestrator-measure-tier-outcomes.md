# Issue #056: Phase 3 dry runs and measurements: tier timings, prompt counts and word metric (split from #37)

**Date:** 2027-01-02T0436Z (UTC)
**Spec version:** none

## What changed and why

- Resumed #56 after the PM re-groomed it following #199 and #201. The human answered D-56-1 with option A (retrospective only, no new dry runs) and confirmed applying `.scratch/issue-56-body.md`; the orchestrator posted Confirm https://github.com/andrew-chung-au/agent-kit/issues/56#issuecomment-8274972289, the PM recorded the new body hash (`dd9aef7f6478d9edeea88ffcb95bdae7ac6de7459af9a2fa85f121917dba0d98`), and the orchestrator posted Claim https://github.com/andrew-chung-au/agent-kit/issues/56#issuecomment-8275000539. The PM reflections from that work are in commits `b5b489c` and `8b83371`.
- Engineer implemented #56 in `8d1b943` (Standard tier): `_docs/records/2027-01-02T0358Z-measure-tier-outcomes.md`, a single measurement report at measurement commit `8b83371` and UTC `2027-01-02T03:58:17Z`, with a 49-issue cohort of non-PR issues closed strictly after `2026-11-23T01:50:50Z`, effective tier and QA rounds per issue, 70 failing findings with Impact/Effort grades and points, QA rounds by effective tier, always-loaded and total core Markdown word counts at `fac2271` and `8b83371` (+58,104 words, 441.22%, above the 15% target), and caveated aggregate permission-prompt counts from `make permission-report SINCE=2026-11-23T01:50Z`. No kit or protected file changed. Engineer comment: https://github.com/andrew-chung-au/agent-kit/issues/56#issuecomment-8298618597.
- QA PASS at `3e1d8e9` (0 fail / 0 log, comment https://github.com/andrew-chung-au/agent-kit/issues/56#issuecomment-8298931663); Assert clean passed at `3e1d8e9`, HEAD unmoved (record https://github.com/andrew-chung-au/agent-kit/issues/56#issuecomment-8298948668).

**What I learned:** the earlier Engineer launch left unverified `.scratch/` drafts; relaunching fresh and rerunning the measurement at the current commit confirmed every figure and found five `effective_tier` refusals from malformed `Proposed tier:` lines.

## Reflection

`_docs/records/reflections/56.md`

## Launch usage

- Engineer, #56 implementation: unknown, unknown.
- QA, #56 check: unknown, unknown.

## Files created or modified

- Report: `_docs/records/2027-01-02T0358Z-measure-tier-outcomes.md`.
- Records: `_docs/records/reflections/56.md`, this summary.
- No kit, test or protected file changed.

## Decisions made by the human

- 2027-01-01: answered D-56-1 with option A (retrospective only, no new dry runs) and confirmed the replacement #56 body from `.scratch/issue-56-body.md`.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify` (PASS at `3e1d8e9`: 2842 tests, 0 failed, 1 skipped; whitespace PASS; weakened tests none, no test files changed).

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

The first Engineer launch (OpenCode, 2027-01-01) stopped part-way at a usage limit. Checked: git clean with no Engineer commit, no Engineer comment, no processes started; `.scratch/` held unverified drafts (`measure-tier-outcomes.py`, `measure56/` snapshots, `permission-report-56.txt` and helpers). Relaunched fresh; the Engineer reran and verified every figure against the issue's checks.

## Unrelated problems noticed but not fixed

The report's gaps list: five issues (#58, #254, #255, #257, #277) have malformed `Proposed tier:` lines so `effective_tier` refuses and their tier reads `unknown`; F-187-1 fails under current settings despite an owner `QA: PASS` comment logged `0 fail / 1 log`; permission logs carry no issue or tier link. All are described in the report only, per the issue's Out of scope.

## Follow-ups for the next session

1. Human: push `issue-56` from the clean clone (the sandbox token is read-only), open the pull request from `.scratch/pr-56.md`, and merge it. Then run `git fetch origin`, post the Close comment naming `QA PASS commit: 3e1d8e9` and the merge commit, and run `make issue-close N=56`.
2. The due PM sweep entry `.scratch/2026-12-31T2238Z-measure-pm-sweep.md` (7 proposals) awaits the human's rulings; after rulings copy it into `_docs/records/`, append rulings to `_docs/records/findings-rulings.jsonl`, file accepted draft issues, and commit.
