# Issue #255 and #254: the stop hook's and tier-check's base after a push (with #257, #242, #258 grooming)

**Date:** 2026-12-03T16:24Z (UTC)
**Spec version:** none

## What changed and why

- #255: `agent-kit/claude-code/hooks/verify_on_stop.py` takes its base from #223's branch-point selection, so a pushed branch no longer skips the Engineer's stop-hook Verify (dd9d831, tests caf9690). QA PASS, no findings.
- #254: the selection moved from `verify.sh` into `select_default_base` in `agent-kit/scripts/lib.sh` (D-254-1 A); `check-tier.sh` and `verify.sh` call it, and `verify.sh`'s output is unchanged (a728a0e, tests 0eb8784). QA PASS, F-254-1 and F-254-2 logged.
- Groomed and hash-recorded #257 (branch per issue, agent push in every tool layer), #255 and #254; #242 and #258 hashes recorded earlier. Filed #260 (OpenCode and Kiro push guard). Merged main (5644f61) into the session branch with the human's approval (7d82007).

**What I learned:** a QA brief must not ask QA to write the findings log; that is the orchestrator's at close (F from #255's QA reflection).

## Reflection

`_docs/records/reflections/255.md`, `_docs/records/reflections/254.md`, `_docs/records/reflections/257.md`

## Launch usage

- PM #257 grooming (resumed after the usage limit): unknown active time, 33 tool uses; revision 43 tool uses; hash record 10 tool uses.
- PM #255/#254 grooming: 646s, 64 tool uses; hash and trim 24 tool uses; #254 hash 8 tool uses.
- Engineer #255: 17 tool uses (stopped by the usage limit, resumed), commit 7 tool uses.
- QA #255: 1050s, 49 tool uses.
- Engineer #254: 1033s, 44 tool uses; commit 6 tool uses.
- QA #254: 1091s, 50 tool uses.

## Files created or modified

- Kit (approved): `agent-kit/claude-code/hooks/verify_on_stop.py`, `agent-kit/claude-code/START.md`, `agent-kit/scripts/lib.sh`, `agent-kit/scripts/check-tier.sh`, `agent-kit/scripts/verify.sh`, `agent-kit/CHANGELOG.md`.
- Tests: `tests/test_verify_on_stop_base.py`, `tests/test_tier_check.py`.
- Records: `_docs/records/decisions/254.jsonl`, `257.jsonl`; `_docs/records/findings/254.json` (#255 had no findings, so no file); reflections 254, 255, 257; `_docs/planning/kit-1.11/issues/filed.md`.

## Decisions made by the human

- D-257-1: q1=A, q2=A, q3=A ("I agree but q3 should be all"), q4=A, q5=B. #257 text approved; #260 filed as the OpenCode/Kiro guard follow-up.
- #255 and #254 texts approved; D-254-1 A; merge of main approved.
- #255 and #254 protected commits approved. One pull request for both (option A).

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify` (fails only on the pre-existing F-196-1 and F-198-3, which fail the same way on 5644f61).

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

The #255 Engineer stopped at the usage limit mid-docs; resumed from its checkpoint with SendMessage. Its staged diff was checked against the approved patch before commit.

## Unrelated problems noticed but not fixed

- F-196-1 and F-198-3 still fail on main.
- #223's "covers no change" note overstates when uncommitted changes are still compared (PM finding, proposed for #213).

## Follow-ups for the next session

- Human merges the pull request; then post Close comments and close #255 and #254.
- Next: #257 (approved, Heavy), then #260 (groom), #242, #258.
