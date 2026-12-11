# Issue #18: Add an ad hoc permission review procedure

**Date:** 2026-12-11T02:06Z (UTC)
**Spec version:** none

## What changed and why

The kit gains `procedures/permission-review.md`: the orchestrator's ad hoc permission review, run when the human asks. It takes a start date, runs `make permission-report SINCE=<value>`, groups the rows by tool and risk, and proposes an exact permission diff the human approves before any change. `procedures/permission-log.md` gains a 7-word pointer, `tests/test_permission_review.py` is new, and `tests/test_permission_log.py` raises its word cap from 330 to 340. A CHANGELOG line under "Changes in 1.11" records it. #18 is the ad hoc half of the permission-log work; #291 is the optional regular cadence.

**What I learned:** the kit-docs standard landed mid-flight (#287), so the issue needed a second QA round for the checklist, the direct links and the cap table; and folding a gap into an issue another session had already claimed caused a live collision with the cloud session's #293 work.

## Reflection

`_docs/records/reflections/18.md`

## Launch usage

- pm, amend F-18-1: unknown active time, unknown tool uses
- engineer, build #18 (56cb6fc): unknown, unknown
- qa, first launch (FAIL at 56cb6fc): unknown, unknown
- engineer, fix F-18-2 (058ddfa; returned no role return): unknown, unknown
- engineer, fix check at 972233b: unknown, unknown
- qa, re-check at 972233b (FAIL): unknown, unknown
- engineer, fix round 2 (c0d3aa8): unknown, unknown
- engineer, fix check at c0d3aa8: unknown, unknown
- qa, re-check at c0d3aa8 (PASS): unknown, unknown
- pm, #293 fold and correction (body only): unknown, unknown

## Files created or modified

- `agent-kit/procedures/permission-review.md` (new)
- `agent-kit/procedures/permission-log.md` (7-word pointer)
- `tests/test_permission_review.py` (new)
- `tests/test_permission_log.py` (cap 330 to 340)
- `agent-kit/CHANGELOG.md` (1.11 entry)
- `_docs/records/findings/18.json` (new)
- `_docs/records/reflections/18.md` (new)
- `_session-summaries/2026-12-11T0206Z-issue-018-orchestrator-permission-review.md` (new)

## Decisions made by the human

- F-18-1: amend the Constraints' word budget to "about 450 to 550 words" (the procedure is 525).
- Approved the four-path commit (56cb6fc), the fix commit (058ddfa, unprotected), the fix-round commit (c0d3aa8), and the CHANGELOG line.
- "file this and fold": fold the verify gap into #293 as C9 and C10, then confirmed the amended body `504246f…`.
- No sweep this session.

## Mismatches with the spec or design docs

None; there is no `_docs/specs.md`.

## Commands to validate

**Verify:** `make verify` (PASS WITH WARNINGS at c0d3aa8; the warning is the C12 cap rise).

## Proposed AGENTS.md changes

None.

## Temporary changes

None.

## Interruptions

The Engineer launch that produced 058ddfa hit the subagent free-usage limit after committing and returned no role return; state was reconstructed from `git log` and the issue comments. Earlier launches' reflection files were overwritten at `.scratch/reflection-18-<role>.md` before they were appended, so `_docs/records/reflections/18.md` holds only the last launch per role.

## Unrelated problems noticed but not fixed

- `make verify` never scans a new untracked test file for skip markers or whitespace, and a `BASE=HEAD` run still ends `VERIFY: PASS`; folded into #293 as C9/C10.
- `make route-findings` prints only failing findings, so a logged finding had to be folded into the fix round by hand; not filed.
- #293 was claimed by the cloud session at 02:41 while this session amended its body at 05:16; the Confirm was posted for `504246f…` and that session must add C9/C10 before QA.

## Follow-ups for the next session

- Push `issue-18` from the clean clone, open the pull request, wait for CI, then close with `QA PASS commit: c0d3aa8` after the merge.
- #289 carries F-18-3 (the README procedures list) and F-18-6 (the cap-table row).
- #293's C9/C10 are with the cloud session.
