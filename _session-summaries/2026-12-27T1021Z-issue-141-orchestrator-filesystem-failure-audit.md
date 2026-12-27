# Issue #141: Investigate filesystem-failure handling and exit codes across the kit's scripts and hooks

**Date:** 2026-12-27T10:21Z (UTC)
**Spec version:** none

## What changed and why

- New record `_docs/records/2026-12-24-filesystem-failure-audit.md` (`63e480a`): 38 scripts and hooks read at `8887aba`, each unguarded filesystem call with file and line, every item from the issue's comments accounted for, and 13 numbered follow-up proposals. No code or test changed.
- Its answer: neither one shared helper nor one guard test ends the spot-by-spot fixing alone; it needs both, plus targeted fixes for failures that raise nothing (silent skips, FIFOs, output encoding, shell exit codes).
- QA: PASS at `cac21fa`, 0 findings, so no findings log. Assert clean passed. `make decisions N=141` prints `none`.
- Verify: PASS at `cac21fa` (2500 tests, QA's run). Not re-run since: the later commits are the QA reflection and this summary.
- `origin/main` moved to `727bd42` after the branch point; a trial merge has no conflicts. #311 landed there and fixes the test the record leaves to it.

**What I learned:** the record's proposed tiers were not checked against `LIGHT_ALLOWED` (see Follow-ups).

## Reflection

`_docs/records/reflections/141.md`

## Launch usage

- PM #141 regroom (2026-12-16): active time unknown, tool uses unknown
- Engineer #141: active time unknown, tool uses unknown
- QA #141: active time unknown, tool uses unknown

## Files created or modified

`_docs/records/2026-12-24-filesystem-failure-audit.md` (new), `_docs/records/reflections/141.md`, this summary.

## Decisions made by the human

- Confirmed the regroomed body, 2026-12-22 (body sha256 `b5c8c423...`).
- Not answered when this was written: which of the 13 proposals to file, and whether to run the sweep `make sweep-due` says is due.

## Mismatches with the spec or design docs

none (no spec)

## Commands to validate

**Verify:** `make verify`.

## Proposed AGENTS.md changes

none

## Temporary changes

- Set `user.name` and `user.email` (the noreply address of the existing commits) in this repository's local git config, approved by the human on 2026-12-27, because the container had no git identity. Kept, not undone; undo with `git config --local --unset user.name` and the same for `user.email`.
- Local `main` fast-forwarded from `eafb8cd` to `727bd42` at the human's request.

`make clean-scratch` has not run yet: `.scratch/` still holds the record's demonstrations until the human has read it.

## Interruptions

The work paused after Assert clean on 2026-12-24 and resumed on 2026-12-27. The tree was clean, with no partial output.

## Unrelated problems noticed but not fixed

none

## Follow-ups for the next session

- Human: push `issue-141` from the clean clone, open the pull request with `Refs #141` and merge it. Then the Close comment and `make issue-close N=141`.
- Human: choose which proposals to file; each filed issue is added to the agreed order in `_docs/planning/kit-1.11/issues/filed.md`.
- When filing proposal 2, use Standard, not Light: its paths are not in `LIGHT_ALLOWED`.
- When filing proposal 10, consider splitting out `check-staged.sh` line 22: a failed `git diff` there gives an empty list, so the protected-file check is skipped. It is narrow, because the second `git diff` at line 41 also fails when the git failure persists.
