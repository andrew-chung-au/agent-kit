# Issue #012: environments.md: Where am I? table, Open Folder in Container, never open a clean clone in a container

**Date:** 2027-01-01T01:10Z (UTC)
**Spec version:** none

## What changed and why

- Resumed the v1.11-track issue #12 after another agent claimed it (2026-12-31T11:53Z, cloud branch `claude/funny-turing-6jki2a`) and stopped; that branch/work was not reachable here. Created local `issue-12` from `origin/main` `bf74999`; the PM re-groom at `2f03631` still held because #323 (merged at `bf74999`) did not touch the Files paths.
- The Engineer implemented #12 in `68a2258`, the protected docs continue point D-12-1 (mode continue, impact L, effort S, `Decision: D-12-1` trailer): `agent-kit/environments.md` gains the "Where am I?" table and the "Open Folder in Container" bullet (2099 -> 2100 words, cap row unchanged at 2100), and `tests/test_kit_env_and_launch.py` gains `LocalSandboxWhereAmITest`. Engineer comment: https://github.com/andrew-chung-au/agent-kit/issues/12#issuecomment-8267556529. `make verify` PASS (2842 tests, 1 skipped).
- QA FAIL at `ea8d1a2` (1 fail / 1 log, comment https://github.com/andrew-chung-au/agent-kit/issues/12#issuecomment-8267826352): F-12-1 (M, `standard`) was fixed by the Engineer's corrected comment https://github.com/andrew-chung-au/agent-kit/issues/12#issuecomment-8267885149 (no tracked file changes); F-12-2 (L, `criterion`) went to the human, who ruled amend. The PM amended C3's Check, the human confirmed the amended body, the orchestrator posted Confirm https://github.com/andrew-chung-au/agent-kit/issues/12#issuecomment-8268980163 and the PM posted the hash record https://github.com/andrew-chung-au/agent-kit/issues/12#issuecomment-8269004298 (new body hash `0fb901be14dda434065326f2cb0c88884b715305b78e7c1b04e01dacdafe33fd`, previous `3cea4749dcb950be4036becba601ae93038660dd57a9b1080876ec4818aaa747`).
- QA re-check PASS at `150c1fc` (0 fail / 0 log, scope: changed lines plus amended C3; comment https://github.com/andrew-chung-au/agent-kit/issues/12#issuecomment-8269286410). Assert clean passed at `150c1fc`, HEAD unmoved (record https://github.com/andrew-chung-au/agent-kit/issues/12#issuecomment-8269298382). The human approved D-12-1, recorded in the ledger at `f66b9cd`.

**What I learned:** none.

## Reflection

`_docs/records/reflections/12.md`

## Launch usage

- Engineer, #12 implementation: unknown, unknown.
- QA, #12 check: unknown, unknown.
- Engineer, #12 fix round: unknown, unknown.
- PM, #12 amend: unknown, unknown.
- PM, #12 hash record: unknown, unknown.
- QA, #12 re-check: unknown, unknown.

## Files created or modified

- Kit: `agent-kit/environments.md`.
- Tests: `tests/test_kit_env_and_launch.py`.
- Records: `_docs/records/decisions/12.jsonl`, `_docs/records/reflections/12.md`, this summary.

## Decisions made by the human

- 2026-12-31: ruled "amend" on F-12-2 (C3's Check wording).
- 2027-01-01: confirmed the amended #12 body.
- 2027-01-01: approved D-12-1 (docs continue point on `issue-12`, commit `68a2258`).

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify` (PASS on `150c1fc`: 2842 tests, 0 failed, 1 skipped; whitespace PASS; weakened tests none, 4 assertion lines added, 0 removed).

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

Another agent claimed #12 on cloud branch `claude/funny-turing-6jki2a` and stopped without a reachable branch or local work; resumed on local `issue-12` from `origin/main` `bf74999`, and the PM re-check at `2f03631` still held because #323 did not touch the issue's Files paths.

## Unrelated problems noticed but not fixed

none

## Follow-ups for the next session

1. Human: push `issue-12` from the clean clone (the sandbox token is read-only), open the pull request with `Refs #12`, and merge it. Then the next session runs `git fetch origin`, posts the Close comment naming `QA PASS commit: 150c1fc` and the merge commit, and runs `make issue-close N=12`.
2. The due PM sweep entry `.scratch/2026-12-31T2238Z-measure-pm-sweep.md` (7 proposals) awaits the human's rulings; after rulings copy it into `_docs/records/`, append rulings to `_docs/records/findings-rulings.jsonl`, file accepted draft issues, and commit.
