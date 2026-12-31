# Issue #322: Exit 2 with "nothing written" when kit-manifest.py can't write the manifest, and never leave or record its temporary file

**Date:** 2026-12-31T03:10Z (UTC)
**Spec version:** none

## What changed and why

- The alternative-track issue #322 resumed from the paused `issue-322` branch. Before Claim, the PM re-checked the groomed body twice as `origin/main` moved from `942577b` to `f01b3fe` and then `a131485`; both times `agent-kit/CHANGELOG.md` and `agent-kit/procedures/writing-kit-docs.md` had changed, so the body's Cap reset numbers and merged-track notes were revised. The human confirmed both revised bodies; the PM re-recorded the new hashes (`f01b3fe`: `964211c9…`, `a131485`: `6b7572f4…`).
- Merged `origin/main` `a131485` into `issue-322` at `25dd74f`; the Claim comment is https://github.com/andrew-chung-au/agent-kit/issues/322#issuecomment-8240772087.
- The Engineer implemented C1 to C6 in commit `7bbe2b5` (`agent-kit/scripts/kit-manifest.py`, `tests/test_kit_manifest.py`, `agent-kit/CHANGELOG.md`, and the `CHANGELOG.md` cap row in `agent-kit/procedures/writing-kit-docs.md` raised to 12500 for 12454 words). `_failed` removes only the run's own `MANIFEST.sha256.tmp`, preserves the first reason and appends `; temporary file left` when cleanup fails; a pre-existing temporary file is refused before any write. The human approved D-322-1 and the protected commit, made with `HUMAN_APPROVED=1`.
- QA posted PASS at `de44ef5` (0 fail / 0 log, comment https://github.com/andrew-chung-au/agent-kit/issues/322#issuecomment-8242639371); `make verify` passed (2783 tests, 0 failed, 1 skipped). Assert clean passed at `de44ef5` and HEAD did not move.

**What I learned:** main moved twice between grooming and Claim, forcing two Confirm rounds; merging `origin/main` before Claim and checking its Files diff first avoids a stale Cap reset line.

## Reflection

`_docs/records/reflections/322.md`

## Launch usage

- PM, #322 re-check at f01b3fe: unknown, unknown.
- PM, #322 hash record after first Confirm: unknown, unknown.
- PM, #322 re-check at a131485: unknown, unknown.
- PM, #322 hash record after second Confirm: unknown, unknown.
- Engineer, #322 implementation: unknown, unknown.
- Engineer, #322 follow-up comment: unknown, unknown.
- QA, #322 check: unknown, unknown.

## Files created or modified

- Kit: `agent-kit/scripts/kit-manifest.py`, `tests/test_kit_manifest.py`, `agent-kit/CHANGELOG.md`, `agent-kit/procedures/writing-kit-docs.md` (the `CHANGELOG.md` cap row only).
- Records: `_docs/records/decisions/322.jsonl`, `_docs/records/reflections/322.md`, this summary.

## Decisions made by the human

- 2026-12-31: confirmed the revised body at `f01b3fe` ("Confirm the revised issue body").
- 2026-12-31: confirmed the revised body at `a131485` ("Confirm the revised issue body").
- 2026-12-31: approved D-322-1 and the protected commit `7bbe2b5` ("Approve D-322-1 and commit").

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify` (PASS: 2783 tests, 0 failed, 1 skipped; whitespace PASS; weakened tests none, 52 assertion lines added, 0 removed).
**Test (one file):** `make test-one T=tests/test_kit_manifest.py` (82 tests OK).

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

none

## Unrelated problems noticed but not fixed

none

## Follow-ups for the next session

1. Human: push `issue-322` from the clean clone (the sandbox token is read-only), open the pull request with `Refs #322`, and merge it. Then the next session runs `git fetch origin`, posts the Close comment naming `QA PASS commit: de44ef5` and the merge commit, and runs `make issue-close N=322`.
2. After #322 merges: Alt 3 is #323 (after #321 and #322); Alt 4 is #324 (its wait for #258 is met; #258 merged in PR #326).
3. `make sweep-due` says not due (4 closed since 2026-12-29).
