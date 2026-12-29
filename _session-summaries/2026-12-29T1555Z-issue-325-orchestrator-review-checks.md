# Issue #325: check the review block and a `Continued:` hash record against what was logged and approved

**Date:** 2026-12-29T15:55Z (UTC)
**Spec version:** none

## What changed and why

#258 was merged by the human (658ef6a) and closed; its Close comment is https://github.com/andrew-chung-au/agent-kit/issues/258#issuecomment-8181126303. Then:

- #327 and #328 were groomed (GROOM_AHEAD=6 ruling on #258, comment 8177773108) and carry `[groomed]`; no label yet.
- #325 (Heavy): the PM re-checked and recorded its hash; the human labelled it. Claim comment 8181742909.
- The Engineer built C1 to C7 in 64d3d9e. QA failed it on F-325-1 (a trailing-space compare in `check_review_line`); fix round 1 is 1f0e42d. Fresh fix check clean; QA re-check PASS; fresh second QA PASS; Assert clean after each.
- Results: `make check-format KIND=message N=<n>` compares each review line with the ledger; `make next` refuses an edited body nothing backs and has a `body-rework-due` state; a `Continued:` record can't lower the tier.
- The human approved both protected commits after seeing the diff. Draft pull request: #330.

**What I learned:** `git push` runs the full verify (about 10 minutes); run it in the foreground with a long timeout.

## Reflection

`_docs/records/reflections/325.md`.

## Launch usage

- PM, #325 re-check: unknown, unknown.
- Engineer, build: unknown, unknown.
- Fix check, build: unknown, unknown.
- QA, first launch: unknown, unknown.
- Engineer, fix round 1: unknown, unknown.
- Fix check, fix round 1: unknown, unknown.
- QA, re-check: unknown, unknown.
- QA, second launch: unknown, unknown.
- PM, grooming #327 and #328: unknown, unknown.

## Files created or modified

- Kit: `agent-kit/scripts/check-format.py`, `decisions.py`, `issue-close.sh`, `issue_record.py`, `next.py`; `agent-kit/process.md`, `procedures/formats.md`, `procedures/writing-kit-docs.md`, `CHANGELOG.md`; the decision record `_docs/decisions/325-review-checks.md` and its docs index row; tests `test_check_format.py`, `test_groom_ahead.py`, `test_issue_close.py`, `test_next.py`.
- Records: `_docs/records/decisions/325.jsonl`, `_docs/records/findings/325.json`, `_docs/records/reflections/325.md`, this summary.

## Decisions made by the human

- Labelled #325 `approved`; approved the commits 64d3d9e and 1f0e42d.
- D-325-1: accept F-325-2 as the design and log it. D-325-2: the sweep runs after #325 merges.
- Defaults stand for #327 and #328's grooming questions (merge-driver race: a stated limit; F-258-20: judge the folder when `agent-kit.conf` changes; other-branch merges: run the dropped-change check).

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=658ef6a` (PASS: 2726 tests, 0 failed, 1 skipped, a root-user test; the warning is a resource warning in `tests/test_dup_report.py`, which this issue doesn't touch).

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

none

## Unrelated problems noticed but not fixed

- F-325-2 (accepted design), F-325-3 (`process.md`, Tiers still says no script computes the tier) and F-325-4 (the `Continued:` pattern is quadratic on a malformed owner-written line) are in `_docs/records/findings/325.json`.
- `make sweep-due` says due; it runs after #325 merges (D-325-2).

## Follow-ups for the next session

1. The human reviews and merges pull request #330. Then: `git fetch origin`, the Close comment, `make issue-close N=325`, `make clean-scratch`.
2. Run the sweep (`make sweep-due`).
3. Then #269, #316, #317; #327 and #328 wait for the human's label and stay last.
