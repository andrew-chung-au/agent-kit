# Issue #289: Audit the kit docs against the kit-docs standard, and rank and narrow the standard

**Date:** 2026-12-17T02:42Z (UTC)
**Spec version:** none

## What changed and why

- C1 to C9 (6ea2a7e): Priorities in writing-kit-docs.md; row-level links (`` `file.md`, `NAME` ``) that check 4 resolves and `make doc-words ROLE=` counts as the row plus its header, so role loads fall by about 1100 words; a cap row for every kit `.md` file with the graded `Cap reset:` rule; Doc: lines on 16 scripts (check 5); the column-1 `**Reads**` label rule (C9, from F-293-2); six duplication-register rows; CHANGELOG 1.11 entry.
- First QA PASS; the Heavy second launch FAILED on F-289-4 (a shared table header counted once per row link) and F-289-5 (the CHANGELOG entry, written by the orchestrator, wrongly said a bad label fails a project's `make test`).
- Fix round 1 (7e61bab): `Unit.drop_held` counts a shared header once; the entry corrected and its figures completed (F-289-6); CHANGELOG cap 9700 -> 9800.
- QA re-check PASS (7763952213) and a fresh second launch PASS (7793113548).
- Follow-ups: #298 filed for the five C1 items (D-289-1 q1=A), with F-289-2 folded in as C7; #300 filed for the dev container TZ line (the human's request).

**What I learned:** a second QA launch must never be resumed; when one stopped at the usage limit, a fresh launch was the right move, and resuming the re-check earlier was allowed only because it was not a second launch.

## Reflection

`_docs/records/reflections/289.md`

## Launch usage

- Engineer (C1 to C9, two launches after a declined edit): 9m 45 tool uses; 207m 208 tool uses
- PM, file #298: 655m, 51 tool uses
- QA first launch: 1692m, 37 tool uses
- QA second launch (FAIL): 2051m, 52 tool uses
- PM, #298 grooming and C7 fold: 1739m, 55 tool uses
- Engineer fix round 1: 187m, 49 tool uses
- QA re-check: 415m, 30 tool uses (resumed once after a usage-limit stop)
- QA second launch after the fix: stopped at the usage limit before posting; discarded
- QA second launch, fresh: 660m, 40 tool uses
- PM, file #300: 16m, 48 tool uses

## Files created or modified

agent-kit/procedures/writing-kit-docs.md, duplication-register.md, asking-the-human.md, processes.md; agent-kit/process.md, customizing.md, README.md, CHANGELOG.md; agent-kit/team/pm.md, qa-engineer.md, software-engineer.md; agent-kit/scripts/check-claims.py, doc-words.py and Doc: lines in 13 more scripts; tests/test_claims.py, test_claims_anchors.py, test_kit_docs.py; records: decisions/289.jsonl, findings/289.json, reflections/289.md, 298.md, 300.md; _docs/planning/kit-1.11/issues/filed.md.

## Decisions made by the human

- C9 fold of F-293-2: confirmed (2026-12-12).
- A declined edit prompt during the Engineer launch was not intended: redo it.
- D-289-1: q1=A one follow-up issue (#298); q2=A caps 1600 and 400 as raises with a reason; q3=A keep the role files' opening sentence unregistered; q4=A CHANGELOG entry under 1.11. D-289-2 q1=A accept the anchor-test fixture rename.
- Approved commits 6ea2a7e and 7e61bab (with the CHANGELOG cap at 9800).
- F-289-2 folded into #298 as C7 with the check-5 tightening; #298 labelled and its revised body confirmed.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify` (fails only on the pre-existing F-196-1 and F-198-3). **Test (one file):** `make test-one T=tests/test_kit_docs.py`.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

Usage limits stopped the QA re-check (resumed) and one second launch (discarded and run fresh). Several worker restarts; the staged set was re-checked before each commit.

## Unrelated problems noticed but not fixed

- The PM's reflection proposed a `check-format KIND=issue`; noted for a later issue.
- The protected-paths draft (`.scratch/protected-draft.md`) is still waiting for the human's decision.

## Follow-ups for the next session

- Close #289 after the pull request merges; then #298, then #294 and #288; #300 waits for its label.
