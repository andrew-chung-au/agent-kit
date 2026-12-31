# Issue #187: `issue-comment.sh` discards gh's stderr, so a failed post shows no cause

**Date:** 2026-12-29T01:45Z (UTC)
**Spec version:** none

## What changed and why

- Closed #187 after verifying the QA'd script and tests (`a17a874`, QA PASS with 0 fail / 0 log) are byte-identical to the change already on `main` in `a7e89de` and `ddbd979`. It had been implemented and QA'd on 2026-11-22 but never closed.
- No code changed. Posted the Close comment (https://github.com/andrew-chung-au/agent-kit/issues/187#issuecomment-8170831416) and ran `make issue-close N=187` on an `issue-187` branch taken from the default-branch tip `942577b`. The Close line names `942577b` because #187 landed directly on `main` with no pull request, and the close gate requires a commit on the default branch containing the fix.

## Reflection

none

## Launch usage

none

## Files created or modified

- `_session-summaries/2026-12-29T0145Z-issue-187-orchestrator-close-merged-fix.md`
- Scratch files in `.scratch/` for the dump and Close comment only.

## Decisions made by the human

- 2026-12-29: approved closing #187 ("close this: #187 ...").

## Mismatches with the spec or design docs

none (no spec)

## Commands to validate

**Assert clean:** `make assert-clean`.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

none

## Unrelated problems noticed but not fixed

- `make next N=187` reported `confirm-missing` for the old label-first Confirm comment because it records the hash as `New body sha256:` rather than the current `Body sha256:` form; `make issue-close` did not read that line and closed cleanly.

## Follow-ups for the next session

- Continue the older-issues review the human asked for; #322 stays paused on `issue-322`.
- The older-issues candidates discussed with the human: closing #142, #15, #17 and #26 as not planned, and older work with little human input and no 1.11 file overlap (#3/#6 review-only after label; #90 checklist).
