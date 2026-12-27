# Issue #286: The git guard's raw scan reads quoted and escaped words

**Date:** 2026-12-27T00:40Z (UTC)
**Spec version:** none

## What changed and why

- #310 was merged first (#315) and closed with `make issue-close`.
- #286 was groomed from a stub. The human answered D-286-1 and D-286-2 and approved the text (body 3aedd899...). At the human's explicit request the orchestrator added the `approved` label, because the mobile app didn't offer it. The Claim (8090306728) records this as a one-time exception.
- f301c34 (C1 to C8): where the guard can't trust a command's quotes, it now also reads the text with quoted and escaped single words unwrapped, so `"git" push`, `gh pr "merge" 5` and `git pu\sh` are refused there. A quoted phrase keeps its quotes. The docstring names the new over-refusals and what stays open. The decision record is `_docs/decisions/286-guard-raw-scan-quoted-words.md`.
- The first QA launch failed it on F-286-1 (8093285194): one very long word of escapes took 25 s against 7 s before. da7b965 matches the digits in place; the slow input now takes as long as before #286.
- Heavy tier: the fix check found nothing, the QA re-check passed (8107263381), and a fresh second launch passed (8107727708). Assert clean: 8093292901, 8107267979, and one after the second launch.
- The human set a new order after #286: #242, #258, #269, then the two new research issues #316 and #317. It is in `_docs/planning/kit-1.11/issues/filed.md`.
- #242 was re-checked ahead of its Claim, and the human approved the revised text (body 182ad7af...; Confirm 8101056320, hash record 8101056921).

**What I learned:** the orchestrator kept taking guard follow-ups next: 4 of the 13 issues completed since 2026-12-12 were guard work, and the human had to ask whether that was what mattered. When asked, it then read far more issue bodies than the choice needed. #316 and #317 come from this.

## Reflection

`_docs/records/reflections/286.md`

## Launch usage

- Engineer: 162 tool uses, build and fix round together
- Fix check: 14 tool uses, about 4 minutes
- QA first launch: 68 tool uses, about 25 minutes
- QA re-check: cut once by a usage limit; 14 tool uses, about 9 minutes after the restart
- QA second launch: 60 tool uses, about 24 minutes
- PM re-check of #242: 94 tool uses, about 7 minutes

Active time for the others: unknown. The tool's figure includes waits.

## Files created or modified

agent-kit/claude-code/hooks/guard_git.py; tests/test_guard_git.py; agent-kit/CHANGELOG.md; agent-kit/procedures/writing-kit-docs.md (one cap row); _docs/decisions/286-guard-raw-scan-quoted-words.md, _docs/index.md; _docs/planning/kit-1.11/issues/filed.md; records: decisions/286.jsonl, findings/286.json, reflections/286.md. On GitHub: the bodies of #286 and #242 (approved edits), and new issues #316 and #317.

## Decisions made by the human

- D-286-1 q1=A: unwrap single words only. D-286-2 q1=A: write the docstring lines of F-283-2, F-283-5 and F-310-1 here.
- Approved commits f301c34 (CHANGELOG cap at 11100) and da7b965, and chose to fix F-286-1 in this issue.
- D-242-2 q1=A: until #258 lands, a doc commit waits for the human's approval, as today. Approved #242's revised text.
- The order after #286. After those issues, guard issues don't come next by default; when it isn't clear what matters most, look over the open issues' titles first.
- Declined an issue about the time the full test run takes.
- Approved filing #316 and #317, placed after #269.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=02fc44e`: PASS WITH WARNINGS, 2526 tests, 0 failures, 1 skipped; two removed assertion lines, both allowed by C6. **Test (one file):** `make test-one T=tests/test_guard_git.py`. Blocked forms are tested as text only, never run as commands.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

A usage limit stopped the QA re-check before its results were in. It was resumed after the reset, and the state was checked first.

## Unrelated problems noticed but not fixed

- Commit messages aren't checked for closing keywords, though `make pr-open` checks the pull request's text (from #310).
- For the next sweep: this issue closes F-264-12, F-283-2, F-283-5 and F-310-1. F-196-1 and F-198-3 were closed by #311. F-257-20 and F-264-17 look fixed already; check them.
- `make sweep-due` said a sweep is due, at #310: none is recorded.
- For #279: one word of 400000 wide characters takes over 45 s, before and after this change.
- D-242-2 isn't in a ledger file yet; write `_docs/records/decisions/242.jsonl` when #242 starts.

## Follow-ups for the next session

- Close #286 after the pull request merges.
- Then #242: the text is approved and labelled, and needs a Claim. Check first whether a commit since 02fc44e touched its files.
- #316 and #317 wait for the human's `approved` label.
