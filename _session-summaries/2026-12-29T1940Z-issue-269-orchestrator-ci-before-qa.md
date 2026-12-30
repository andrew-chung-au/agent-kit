# Issue #269: workflow efficiency: CI read before QA, an unresolvable BASE fails, role Artifact tools denied

**Date:** 2026-12-29T19:40Z (UTC)
**Spec version:** none

## What changed and why

#325 was merged by the human (4896dbe) and closed (Close comment https://github.com/andrew-chung-au/agent-kit/issues/325#issuecomment-8192572438). Then:

- The first PM sweep ran (`_docs/records/2026-12-29T1703Z-measure-pm-sweep.md`). The human approved 25 findings rulings (19 dropped, 6 issued to #313), two small changes folded into existing work, and parked the `make issue-edit` proposal. `make findings` fell from 184 to 159 open.
- #269 was label-first, so the PM groomed it to the template; the human answered D1 to D5 and confirmed the body (Confirm comment 8193626280). Tier Heavy; Claim comment 8193646827.
- The Engineer built C2, C3, C15, C18, C19 and C21 in d842b10. QA passed first time (comment 8196402909) and the fresh second QA passed (comment 8196794900, after one cancelled launch that was discarded). Assert clean passed after each. CI was green on the head.
- Results: the orchestrator reads CI for the head before each QA launch and a new CI failure goes to the Engineer; `make verify` with a `BASE` that names no commit fails under its own name; the Claude Code role files deny the three Artifact tools; `procedures/verify.md` states the suite's run time, the foreground rule and `make test-one`.
- The human approved the protected commit after seeing the diff. Draft pull request: #332.

**What I learned:** a cancelled QA launch leaves nothing tracked, so `make assert-clean` plus a fresh launch is enough; discard it.

## Reflection

`_docs/records/reflections/269.md`.

## Launch usage

- PM, grooming: unknown, unknown.
- Engineer, build: unknown, unknown.
- QA, first launch: unknown, unknown.
- QA, second launch (one cancelled before it returned, one completed): unknown, unknown.
- PM, sweep: unknown, unknown.

## Files created or modified

- Kit: `agent-kit/process.md`, `agent-kit/scripts/verify.sh`, `agent-kit/procedures/verify.md`, `agent-kit/procedures/writing-kit-docs.md`, `agent-kit/CHANGELOG.md`, `agent-kit/claude-code/agents/*.md`, `.claude/agents/*.md`, the decision record `_docs/decisions/269-ci-before-qa.md` and its docs index row, tests `test_gate_verify.py`, `test_pull_request_flow.py`, `test_role_definitions.py`.
- Records: the sweep entry, `_docs/records/findings-rulings.jsonl`, `_docs/records/decisions/269.jsonl`, `_docs/records/findings/269.json`, `_docs/records/reflections/269.md`, this summary.

## Decisions made by the human

- Sweep: D-SW-1 approved (25 rulings), D-SW-2 approved (the `verify.md` paragraph in #269; the PM grooming rule for guard issues is still to be written), D-SW-3 parked (`make issue-edit`, no issue filed).
- #269 grooming: D1 drop the protected-list change, D2 a CI failure goes to the Engineer and QA starts without waiting, D3 clean-checkout verify and records automation out, D4 an unresolvable BASE fails, D5 deny only the three Artifact tools.
- D-269-1: F-269-4 stays logged, no amend of C2. The protected commit d842b10 was approved after the diff.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=4896dbe` (PASS: 2737 tests, 0 failed, 2 skipped).

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

One second QA launch was cancelled before it returned. The tree was clean (`make assert-clean`), its verdict was discarded and a fresh launch ran.

## Unrelated problems noticed but not fixed

- F-269-1 to F-269-4 are in `_docs/records/findings/269.json`.
- The sweep's approved PM grooming rule for guard issues (about 45 words in `team/pm.md`) is not written yet; it needs the human's approval of its exact diff.

## Follow-ups for the next session

1. The human reviews and merges pull request #332. Then: `git fetch origin`, the Close comment, `make issue-close N=269`, `make clean-scratch`.
2. Write the approved PM grooming rule for guard issues, as its own approved protected commit.
3. Then #316 and #317; #327 and #328 wait for the human's label and stay last.
