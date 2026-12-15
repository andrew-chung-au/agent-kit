# Issue #192: Install guide: fix four wording slips left after issue #181 and issue #182, and pin the kit-check report words in the README

**Date:** 2026-12-15T21:30Z (UTC)
**Spec version:** none

## What changed and why

**What I learned:** The previous session groomed the issue and left the branch with the human's planning row (`45800db`); the Engineer's first run stored its edits before a server restart, so the second launch finished and committed `be36556` rather than rebuilding.

- `agent-kit/install-and-upgrade.md`: situation 2 step 4 now says "Continue with situation 1, steps 3 to the end"; situation 3 step 1 names both the `kept ... differs` and kit `ok ... matches` outcomes; situation 4 step 7 gives each other clean clone its own `cp` and `chmod` for `.git/hooks/pre-push`.
- `tests/test_tool_layer_map.py`: new `ReadmeReportSentenceTest` derives `unchanged`, `local, ignored`, `drift` and `missing` from `kit_map.report_lines` over four fixtures and fails if one leaves the `make kit-check` sentence in `agent-kit/README.md`.
- `agent-kit/procedures/writing-kit-docs.md`: `install-and-upgrade.md` joins the cap table at 4700 words; `agent-kit/CHANGELOG.md` cap raised 9500 to 9700 for the new 1.11 entry, which both are committed in `be36556`.
- The branch also carries `45800db`, the human's 1.11 order row placing #192 before #211.
- Records: this summary, `_docs/records/reflections/192.md`, and the findings log `_docs/records/findings/192.json` (F-192-1).

## Reflection

`_docs/records/reflections/192.md`

## Launch usage

- engineer: active time unknown, tool uses unknown (first launch aborted by a server restart; second launch finished)
- qa: active time unknown, tool uses unknown (first launch aborted by a server restart; second launch finished)

## Files created or modified

- `agent-kit/CHANGELOG.md`, `agent-kit/install-and-upgrade.md`, `agent-kit/procedures/writing-kit-docs.md`, `tests/test_tool_layer_map.py` (`be36556`)
- `_docs/planning/kit-1.11/issues/filed.md` (`45800db`)
- `_docs/records/findings/192.json`, `_docs/records/reflections/192.md`, this summary

## Decisions made by the human

- Approved the groomed body by adding `approved` on 2026-12-13; the recorded body hash matched (`5db6726b…`).
- Chose "Approve, then start the Engineer".
- Approved the protected-file commit `be36556` on 2026-12-15.
- Previously (2026-12-12): placed #192 before #211 in the 1.11 order.

## Mismatches with the spec or design docs

None. The issue title still says "four wording slips" while three remain (point 3 was fixed by #277); the PM left the title unchanged and recorded why.

## Commands to validate

**Verify:** `make verify` (QA re-ran it: PASS, 2369 tests)

## Proposed AGENTS.md changes

None.

## Temporary changes

None.

## Interruptions

- The first Engineer launch and the first QA launch were each aborted by a server restart. The Engineer had already written the four-file diff; the second Engineer launch reviewed and completed it before committing. The aborted QA launch posted nothing and left the tree clean.

## Unrelated problems noticed but not fixed

- QA's finding F-192-1 (logged, Impact L): the new test's substring check accepts a status inside a longer word.
- Grooming proposed two unlabelled follow-ups: verify install-guide situation 6 in a real run, and decide whether the nested `socboard/` kit copy belongs in "Intended copies".

## Follow-ups for the next session

- The sandbox token is read-only, so the human pushes `issue-192` and opens/merges the pull request.
- After the merge: post the Close comment naming the merge commit and run `make issue-close N=192`.
