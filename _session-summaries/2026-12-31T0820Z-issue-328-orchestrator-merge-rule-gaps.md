# Issue #328: judge the merges the commit guard's rule for the default branch leaves out

**Date:** 2026-12-31T08:20Z (UTC)
**Spec version:** none

## What changed and why

#327 was merged (3cbffd2) and closed; its Close comment is https://github.com/andrew-chung-au/agent-kit/issues/327#issuecomment-8242798124. The #316 rule (continue the plan unless one area holds three of the last five closes) said to continue with #328. Then #328 (Heavy):

- The PM's re-check found the approved plan no longer fit after #327 (the guard now reads `agent-kit.conf` from HEAD, so listing a new conf in the merge check changed nothing). The human accepted the recommendation on 2026-12-31: D-328-1 q1=A and a Confirm of the amended body (comment 8242945596), with a new C8 (the merge's conf is read from the merge tree, never the working tree). Claim comment 8242958946.
- The Engineer built C1 to C8 in 33cd6a6 (`commit-msg` version 5 installed in 7a1ad54). QA failed it first on F-328-1 (a staged weaker conf for a new folder passed) and F-328-2 (a planted `.git/shallow` hid `main` from the dropped-change check). Fix round 1 is 06aa966 (`commit-msg` version 6, installed in cac2d6c). A fresh fix check cleared both with the installed hook; the full QA re-check passed (comment 8247979466) and the fresh second QA passed at 945fd76 (comment 8248565658). Assert clean after each. CI green.
- `main` moved to 4ddabb4 (#322, `kit-manifest`) while the work ran. I merged it into the branch (ed7e8cb, clean). The merged CHANGELOG held 12757 words, over its 12700 cap, so a continued docs point D-328-2 raised the cap row to 12800 (760c7a1).
- The human approved each protected commit and each `.githooks/` commit after seeing its diff.
- Draft pull request: #339.

**What I learned:** a merge-rule change gets its failures from the two inputs the agent controls in a merge: the staged files and `.git`. The first QA found one of each, so the next merge-rule issue should test both from the start.

## Reflection

`_docs/records/reflections/328.md`.

## Launch usage

- PM, re-check: unknown, unknown.
- Engineer, build and fix round 1: unknown, unknown.
- Fix check: unknown, unknown.
- QA, first launch, re-check and second launch: unknown, unknown.

## Files created or modified

- Kit: `agent-kit/githooks/commit-msg` and `.githooks/commit-msg`, `agent-kit/scripts/check-commit-msg.sh`, `agent-kit/scripts/lib.sh`, `agent-kit/process.md`, `agent-kit/blueprints.md`, `agent-kit/CHANGELOG.md`, `agent-kit/procedures/writing-kit-docs.md`, `tests/test_gate_commit_msg.py`, the decision record `_docs/decisions/328-merge-rule-gaps.md` and its docs index row.
- Records: `_docs/records/decisions/328.jsonl`, `_docs/records/findings/328.json`, `_docs/records/reflections/328.md`, this summary.

## Decisions made by the human

- D-328-1 q1=A (amend, with D-328-2 confirm): the merge's conf and HEAD's both count; the dropped-change check runs only for merges not judged; the body gains C8.
- Approved: the protected commits 33cd6a6 and 06aa966, and the `.githooks/` commits 7a1ad54 and cac2d6c.
- D-328-2 (continued, `docs`): the CHANGELOG cap row raised to 12800 after the merge of `main`; to be reviewed by the human.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=3cbffd2` (PASS WITH WARNINGS: 2819 tests, 0 failed, 2 skipped; the warning is the `commit-msg` version pin).

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

none

## Unrelated problems noticed but not fixed

- F-328-3 (a stale sentence in `blueprints.md`), F-328-4 (a nested conf that does not list itself in PROTECTED can be changed by a merge without approval) and F-328-5 (a stale figure in the decision record) are in `_docs/records/findings/328.json`.
- `make sweep-due` says due (6 closed since 2026-12-29).
- #338 (F-327-4, F-327-9, F-327-10) is the unlabelled draft last in the order.
- The parked project-stage setting idea is still not built and not filed.

## Follow-ups for the next session

1. The human reviews and merges pull request #339. Then: `git fetch origin`, the Close comment, `make issue-close N=328`, `make clean-scratch`.
2. Run the sweep (`make sweep-due`).
3. Then #338 needs grooming and the human's label; the next issue otherwise follows the #316 rule (`procedures/choosing-next-issue.md`).
