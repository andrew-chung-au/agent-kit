# Issue #323: Exit 2 with one line, not a traceback, when a kit script is given a symlink loop, and correct the kit_map.fs() docstring (follow-up from #141)

**Date:** 2026-12-31T17:58Z (UTC)
**Spec version:** none

## What changed and why

- Resumed the alternative track with #323 on branch `issue-323` from `origin/main` `4ddabb4`. The PM groomed the body (hash `d867754efb33919e9b5fb5a7daa6963fa21b6806001581c6ac11e5ae3770e5d7`); the human added the `approved` label; Claim comment: https://github.com/andrew-chung-au/agent-kit/issues/323#issuecomment-8247450656. Effective tier: standard (from the PM proposal; no `tier:` label).
- The Engineer implemented C1 to C7 in `84df3df`: `kit-feedback.py`, `check-claims.py` and `doc-words.py` exit 2 with one stderr line on a symlink loop; the `kit-map.py` `fs()` docstring is corrected; tests are in four files; `agent-kit/CHANGELOG.md` has a 33-word entry and the `CHANGELOG.md` cap row in `agent-kit/procedures/writing-kit-docs.md` rises to 12800. The human approved D-323-1; the protected commit was made with `HUMAN_APPROVED=1` (`84df3df`), after the ledger answer `0610d6d`.
- QA posted PASS at `84df3df` (0 fail / 0 log, comment https://github.com/andrew-chung-au/agent-kit/issues/323#issuecomment-8252123756); `make verify` passed (2821 tests, 0 failed, 1 skipped). Assert clean passed at `84df3df`, HEAD unmoved; Assert clean record: https://github.com/andrew-chung-au/agent-kit/issues/323#issuecomment-8252143749.
- `make sweep-due` says due (7 closed since 2026-12-29); D-323-2: the human chose to run the sweep after #323 merges.
- `origin/main` moved to `2f03631` (#328 merged in PR #341); merged it cleanly into `issue-323` at `059bb7c` (no conflicts; the `CHANGELOG.md` cap row 12800 was already identical on both sides) and `make verify` passed on `059bb7c` (2841 tests, 0 failed, 1 skipped).

**What I learned:** none.

## Reflection

`_docs/records/reflections/323.md`

## Launch usage

- PM, #323 grooming: unknown, unknown.
- Engineer, #323 implementation: unknown, unknown.
- QA, #323 check: unknown, unknown.

## Files created or modified

- Kit: `agent-kit/scripts/kit-feedback.py`, `agent-kit/scripts/check-claims.py`, `agent-kit/scripts/doc-words.py`, `agent-kit/scripts/kit-map.py`, `agent-kit/CHANGELOG.md`, `agent-kit/procedures/writing-kit-docs.md` (the `CHANGELOG.md` cap row only).
- Tests: `tests/test_kit_feedback.py`, `tests/test_claims.py`, `tests/test_kit_docs.py`, `tests/test_dup_report.py`.
- Records: `_docs/records/decisions/323.jsonl`, `_docs/records/reflections/323.md`, this summary.
- Merged `origin/main` `2f03631` into `issue-323` at `059bb7c`.

## Decisions made by the human

- 2026-12-31: added the `approved` label to the groomed #323 body.
- 2026-12-31: answered "continue" to D-323-1, treated as approve option A (commit the staged files with `HUMAN_APPROVED=1`); recorded as `approve` in the ledger.
- 2026-12-31: D-323-2 approve: the sweep runs after #323 merges.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify` (PASS on `059bb7c`: 2841 tests, 0 failed, 1 skipped; earlier PASS on `84df3df`: 2821 tests, 0 failed, 1 skipped; whitespace PASS; weakened tests none, 49 assertion lines added, 0 removed).

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

none

## Unrelated problems noticed but not fixed

none

## Follow-ups for the next session

1. Human: push `issue-323` from the clean clone (the sandbox token is read-only), open the pull request with `Refs #323`, and merge it. Then the next session runs `git fetch origin`, posts the Close comment naming `QA PASS commit: 84df3df` and the merge commit, and runs `make issue-close N=323`.
2. The sweep is due and runs after #323 merges (D-323-2): launch a fresh PM following `agent-kit/procedures/sweep.md`; copy the entry into `_docs/records/` once the human has seen the proposals and commit it.
3. After #323 merges: Alt 4 is #324 (its wait for #258 is met; #258 merged in PR #326).
