# Issue #283: The git guard refuses more pushes, other spellings of git, and core section changes

**Date:** 2026-12-22T08:18Z (UTC)
**Spec version:** none

## What changed and why

- F-280-1 was folded in at the human's request (C10, C11), with a re-check of the rest at e8788f0. The human approved the text and the new title, then labelled the issue (body ad655c42...).
- 5beb644 (C1 to C11): the guard refuses `git subtree push`, remote helpers run directly, git and gh in another case or with `.exe`, and `git config` renaming or removing the `core` section. Links and copies of git, and `git config --edit` with an editor given in the command, are named as known gaps. The CHANGELOG's #281 entry and environments.md now describe the alias and substitution gaps as the docstring does. The decision record is `_docs/decisions/283-guard-pushes-names-core-section.md`.
- First QA PASS (7942388935) and a fresh second launch PASS (7942753273), Heavy tier. Assert clean records: 7942394741 and 7942763021.
- 0025fd6: merge of main after #226. The only conflict was the CHANGELOG cap row, set to 10800 because the merged file is 10709 words. #226 did not touch the guard or its tests.

**What I learned:** both launches passed, yet the second one found a one-command push that grooming, the build and the first launch had all missed (F-283-4). The search had covered only the programs beside git, not git's own subcommands that run another command.

## Reflection

`_docs/records/reflections/283.md`

## Launch usage

- PM fold and re-check: 82 tool uses
- Engineer: 102 tool uses
- QA first launch: 56; QA second launch: 52

## Files created or modified

agent-kit/claude-code/hooks/guard_git.py; tests/test_guard_git.py; agent-kit/environments.md, CHANGELOG.md; agent-kit/procedures/writing-kit-docs.md (one cap row); _docs/decisions/283-guard-pushes-names-core-section.md, _docs/index.md; _docs/planning/kit-1.11/issues/filed.md; records: findings/283.json, reflections/283.md. The #283 issue body and title (approved edit).

## Decisions made by the human

- Fold F-280-1 into #283; approved the revised text and labelled it.
- Approved commit 5beb644, and the merge 0025fd6 with the CHANGELOG cap at 10800.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=0088c7e` before the merge (fails only on the pre-existing F-196-1 and F-198-3). After the merge, all 88 test files and the claims check were run on the merged tree, with the same two failures. **Test (one file):** `make test-one T=tests/test_guard_git.py`. Blocked forms are tested as text only, never run.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

none

## Unrelated problems noticed but not fixed

- F-283-4 (Impact M, scope out): `git for-each-repo` runs a git command given as plain words, a push included, and the guard allows it. Proposed to the human as a small follow-up issue.
- F-283-1, -2, -3 and -5 (L) are logged; most ask for a line in the guard's Known gaps, so one docs issue could take them with F-264-3, F-264-17 and F-280-2.
- F-219-7 (Impact M) and the refusal-traceback and wording groups are follow-up candidates.
- The protected-paths draft (`.scratch/protected-draft.md`) predates #226, which has now merged; check whether it is still needed.

## Follow-ups for the next session

- Close #283 after the pull request merges.
- #273 next in the 1.11 order; it is labelled and needs a groomed-ahead re-check, because #280 and #283 changed the guard.
