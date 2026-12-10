# Issue #287: the kit-docs writing standard and its checks

**Date:** 2026-12-09T23:54Z (UTC)
**Spec version:** none

## What changed and why

#287 adds a writing standard for kit docs (`procedures/writing-kit-docs.md`, `_docs/standards/kit-docs.md`, the duplication register), the checks that enforce it (check 4 and the cap table in `scripts/check-claims.py`, the new `scripts/doc-words.py` and `make doc-words`), and states the closing rules where each role applies them (QA's Definition of done, the PM's tier line, the Close comment read by `scripts/issue-close.sh`). Heavy tier.
- a56f779: the standard, the checks, the role and procedure changes, the 1.11 CHANGELOG entry, `_docs/decisions/287-kit-docs-standard.md` and its index row.
- 37153fe, 87cc640, 5aee9af, 9d0a493 (the earlier fix rounds): gaps QA found in check 4's relative paths, the repeat check, the reminder pair and the cap table.
- 7007716 (fix 6, F-287-18): the CHANGELOG's expected word counts.
- 749396f (fix 7, F-287-21) and 4296d93 (fix 8, F-287-23): QA's role-return `Recommendation:`. Fix 8 replaced the restated per-tier PASS count with a pointer to `process.md`, Second QA launch (the human approved the pointer approach), and the test now refuses a restated count on that line.
- Final round: QA re-check PASS (comment 7568344980) and fresh second launch PASS (comment 7569834708), both at 4296d93, with Assert clean after each.

**What I learned:** a role file that restates a rule a script already enforces drifts from it. F-287-21 and F-287-23 were both on one line that restated the second-launch count, and F-287-23 came from the orchestrator's own brief wording. Pointing to the rule's one home ended the loop. The same lesson motivates the `make next` proposal below.

## Reflection

`_docs/records/reflections/287.md`

## Launch usage

Figures for launches before the last context reset were not kept. Those available:
- Engineer, #287 fix 8: 10599 s active, 38 tool uses, 105437 tokens (redirected mid-run to the pointer wording)
- QA re-check, #287 round 8: 2917 s active, 63 tool uses, 201337 tokens
- QA second launch, #287 round 8: 4184 s active, 47 tool uses, 210318 tokens

## Files created or modified

- Kit and tests (a56f779 to 4296d93): `AGENTS.md`, `Makefile`, `_docs/decisions/287-kit-docs-standard.md`, `_docs/index.md`, `_docs/standards/kit-docs.md`, `agent-kit/CHANGELOG.md`, `agent-kit/README.md`, `agent-kit/blueprints.md`, `agent-kit/procedures/asking-the-human.md`, `agent-kit/procedures/duplication-register.md`, `agent-kit/procedures/formats.md`, `agent-kit/procedures/orchestrator-comments.md`, `agent-kit/procedures/writing-kit-docs.md`, `agent-kit/process.md`, `agent-kit/scripts/check-claims.py`, `agent-kit/scripts/doc-words.py`, `agent-kit/scripts/issue-close.sh`, `agent-kit/team/pm.md`, `agent-kit/team/qa-engineer.md`, `agent-kit/team/software-engineer.md`, `agent-kit/templates/AGENTS.md.template`, `agent-kit/templates/Makefile.mk`, `agent-kit/templates/task-template.md`, `tests/test_branch_flow.py`, `tests/test_claims.py`, `tests/test_heavy_gates.py`, `tests/test_issue_close.py`, `tests/test_kit_docs.py`, `tests/test_orchestrator_comments.py`
- Records: `_docs/records/decisions/287.jsonl`, `_docs/records/reflections/287.md`, `_docs/records/findings/287.json`, `_docs/planning/kit-1.11/issues/filed.md`

`agent-kit/scripts/check-claims.py`, `doc-words.py` and `issue-close.sh` run live from the working tree: this issue's edits changed `make verify` and the close check for its own work.

## Decisions made by the human

- D-287-1 to D-287-10, all q1=A, at grooming. D-287-7: answer #219's F-219-5 with "amend C4" (still to post).
- D-287-11 q1=A: the test_branch_flow.py pin on process.md's word count (C7).
- In session, not a ledger decision: word counts are not hard limits during this restructure; they guide it, and the limits are reset afterwards. (Corrected 2026-12-10: earlier text cited this as D-287-11. The human then asked for a graded per-issue reset rule, now #289 C4.)
- Ruling 1: resolves F-287-7 (the AGENTS.md and template trigger line). Ruling 3 (comment 7561790887): F-287-22 ships and goes to a focused follow-up; Markdown-parse findings on input no current kit doc contains are logged, not failed.
- Ship and follow up, instead of a parallel session, for the Markdown-parse class (the stopped round-8 attempt is saved as `.scratch/eng-287-f22-wip.patch`, unreviewed).
- Fix 8 uses the pointer wording. Every protected commit was approved after review of the exact staged diff.
- Workflow as code: option 2, a read-only `make next` advisor, drafted by the PM after #287 closes.

## Mismatches with the spec or design docs

none

## Commands to validate

- **Test (all):** `make test`
- **Verify:** `make verify BASE=ccf4201` (fails only on the pre-existing F-196-1 and F-198-3)
- **Assert clean:** `make assert-clean`

## Proposed AGENTS.md changes

none

## Temporary changes

none. No background process is left running by this issue's work.

## Interruptions

- Each fresh second launch found a new nearby defect (F-287-18, -21, -22, -23), so the issue took eight fix rounds. A full Verify runs 2320 tests per step, and a second launch took up to about five hours.
- Process deviations:
  - One round launched two QA runs in parallel instead of in sequence.
  - QA runs broke the command shape: an empty heredoc, a redirect with a chained `tail`, and an inline `python3 -c` on a scratch script. Assert clean passed every time.
  - Launch reflections were not appended and committed after each launch as Reading a return requires; they were appended together at the end.
  - One QA launch overwrote an earlier `.scratch/reflection-287-qa.md`, so that launch's reflection is lost.
- The account usage limit stopped one second launch, which was resumed.

## Unrelated problems noticed but not fixed

- START.md line 46 is stale about xargs.
- `make issue-close` checks the comment order but not that the findings log and reflections were committed before the close; the order gap is left to the orchestrator.

## Follow-ups for the next session

- After the human merges the pull request: post the Close comment and run `make issue-close N=287`.
- The PM drafts, unlabelled: (1) the Markdown-parse follow-up (F-287-16, -20, -22, -25, and optionally a `make test-one` target to speed fix loops); (2) the `make next` read-only advisor (option 2, plan in `.scratch/orch-pending-make-next.md`).
- Post D-287-7's answer on #219 (F-219-5: "amend C4").
- Reset the doc word limits by the graded `Cap reset:` rule #289 C4 adds.
- #289, #283 and #273 await labels; #288 needs grooming; #280 is held; folding F-281-6 into #283 is unanswered.
