# Issue #266: the git guard reads line continuations as bash does; CI verify gets a real base

**Date:** 2026-12-05T05:19Z (UTC)
**Spec version:** none

## What changed and why

- #266 (Standard): `join_continuations()` in `agent-kit/claude-code/hooks/guard_git.py` joins a backslash-newline outside single quotes and comments before any check, so a command split over lines is refused like its one-line form (ba3b4a8). Fix round 1: the raw scan also reads the text with every backslash-newline removed, so an apostrophe in a heredoc body no longer stops the join for the raw scan (c0c2a82, F-266-1).
- `.github/workflows/verify.yml` gets `fetch-depth: 0` and the template's event-based `BASE` (F-257-24, pulled forward from #269); CI's whitespace and weakened-test checks now see the branch's change. Pinned by a test.
- QA: first launch PASS on ba3b4a8; re-check PASS on c0c2a82. No findings logged: F-266-1 fixed, F-266-2 to #269, F-266-3 amended C15, F-266-4 (raw scan's short `-n`/`-a`) to #264 as its proposed C15.
- Filed or shaped this session: #269 (workflow efficiency) gained C17 to C19 proposals; #270 (design philosophy review, two human checkpoints) filed and revised; #264 gained C14 and C15 proposals.

**What I learned:** opening the draft pull request at the first push and subscribing caught CI's state before QA, as the process asks; on #257 it wasn't done and CI failed unseen for a day.

## Reflection

`_docs/records/reflections/266.md`

## Launch usage

- PM #266 grooming: 318s, 55 tool uses.
- PM #266 hash record: 2223s, 7 tool uses.
- Engineer #266: 1091s, 65 tool uses.
- QA #266 first launch: 1103s, 59 tool uses.
- PM #269 F-266-2 and #266 C15 amend: 2664s, 40 tool uses.
- Engineer #266 fix 1: 3080s, 40 tool uses.
- QA #266 re-check: stopped at the usage limit and resumed; 390s, 16 tool uses after resuming, earlier figures unknown.
- PM #264 raw-scan `-n` comment: stopped at the usage limit and resumed; 16s, 1 tool use after resuming, earlier figures unknown.
- PM #270 filing: 109s, 23 tool uses; #270 revision: 620s, 20 tool uses.

## Files created or modified

- Kit (approved): `agent-kit/claude-code/hooks/guard_git.py`, `agent-kit/CHANGELOG.md`.
- Tests and CI: `tests/test_guard_git.py`, `tests/test_antigravity_layer.py`, `tests/test_gate_ci_template.py`, `.github/workflows/verify.yml`.
- Records: `_docs/records/reflections/266.md`, `264.md`, `257.md`; `_docs/planning/kit-1.11/issues/filed.md`. No findings log for #266 (nothing left to log).

## Decisions made by the human

- "pull it forward into #266" (the CI base fix); D-266-1 A; "#266 body confirmed"; `approved` label added.
- "#266 commit approved"; "fix, 2 #269, 3 amend" (F-266-1 fix, F-266-2 to #269, F-266-3 amend C15); "#266 fix 1 approved"; "recommendation approved" (F-266-4 to #264).
- #270 filed ("approve your recommendation"), with the human's correction that misaligned choices are traced to their competing principles and brought back for a second review.
- #267 and #269 labelled.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify` (fails only on the pre-existing F-196-1 and F-198-3); CI passes with a real base.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

- Both the #266 re-check QA and the #264 PM stopped at the usage limit; both resumed with SendMessage after the reset. The PM had already posted, so it didn't repost.
- One worker restart during the #266 Confirm; the body edit had gone through and was checked by hash.

## Unrelated problems noticed but not fixed

- F-196-1 and F-198-3 still fail locally.
- The parsed check over-refuses attached option values (`git commit -mnote`, `-uno`, `-Fnotes.txt`); noted on #264 for grooming.
- I chained two commands once while checking #266's live body; read-only.

## Follow-ups for the next session

- Human: review and merge #271; then the orchestrator posts the Close comment and runs `make issue-close N=266`.
- Next: groom #264 (with C12 to C15 proposals and the human's Known-gaps direction).
