# Issue #219: Make make issue-close read the tier as process.md does (C4 amend and close)

**Date:** 2026-12-18T09:42Z (UTC)
**Spec version:** none

## What changed and why

- Earlier sessions: cc6a1c4 and f7deb05 (F-219-3) were merged to main in 8164b80. The second QA launch FAILed on F-219-5 (2026-12-06): C4 accepted a same-line reason after the tier word, which the script refuses.
- The human had answered D-287-2 q1=A (exact-line tier rule) and D-287-7 q1=A (answer F-219-5 by amending C4; #219 closes on its own re-check).
- This session: the live body had been edited after the 2026-12-04 Confirm (66d66b5f…, not e7e8749a…). The PM rewrote C4 and its Check to the exact-line rule and split the Constraints tier line. With the human's approval the body was PATCHed (stored hash 3a4cc310…; GitHub trimmed the payload's trailing newline), the PM recorded the hash (7828806997), and the human confirmed (7828826208).
- 12999ee: four refusal cases in `tests/test_issue_close.py` (`heavily`, `standardx`, two same-line reasons). No script change.
- QA re-check PASS (7833050444, F-219-6 logged) and a fresh second launch PASS (7836573049, F-219-7, -8, -9 logged).

**What I learned:** check the body hash against the approved record before treating an approved issue as ready; here an unconfirmed body edit contradicted a later human decision. GitHub trims a trailing newline on a body PATCH, so the PM's precomputed hash was off by that byte.

## Reflection

`_docs/records/reflections/219.md`

## Launch usage

- PM amend: 41 tool uses
- Engineer test cases: 25 tool uses
- QA re-check: 39 tool uses
- QA second launch: 68 tool uses

## Files created or modified

tests/test_issue_close.py; records: findings/219.json, reflections/219.md. The #219 issue body (C4, its Check, the Constraints tier line).

## Decisions made by the human

- Start #219 before #294 and #288, beginning with the D-287-7 answer.
- Amend path approved; the body PATCH approved (with the Constraints tier line split); the revised body confirmed (hash 3a4cc310…).

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=83d2410` (fails only on the pre-existing F-196-1 and F-198-3). **Test (one file):** `make test-one T=tests/test_issue_close.py`.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

One worker restart after the Confirm; the Claim and Engineer launch continued from there.

## Unrelated problems noticed but not fixed

- The QA second launch called the Artifact tool (blocked, nothing published) and an inline command started a second `make verify`, which it stopped; that left the git-ignored `.scratch/guard-git-3s27or_f/`, for `make clean-scratch`.
- F-219-7 (Impact M, scope out): tier-line look-alikes fail open at the closing gate; a follow-up issue candidate.
- The protected-paths draft (`.scratch/protected-draft.md`) is still waiting for the human's decision.

## Follow-ups for the next session

- Close #219 after the pull request merges; then #294, then #288; #300 waits for its label.
