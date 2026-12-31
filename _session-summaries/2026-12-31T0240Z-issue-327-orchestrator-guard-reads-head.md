# Issue #327: make the commit guard read what protects a commit from the parent commit and the git folder

**Date:** 2026-12-31T02:40Z (UTC)
**Spec version:** none

## What changed and why

#317 was merged (a131485) and closed; its Close comment is https://github.com/andrew-chung-au/agent-kit/issues/317#issuecomment-8215635680. The rule built in #316 (continue the plan unless one area holds three of the last five closes) said to continue with #327. Then #327 (Heavy, groom-first, approved by the human):

- Claim comment 8215655843. The Engineer built C1 to C6 in 1a1622a: `load_guard_conf` reads the folder's `agent-kit.conf` from HEAD, a hand-set `GIT_DIR` is refused, and the merge-driver race is stated as a limit in `blueprints.md`. Installed hooks: pre-commit 7 and commit-msg 4 (1e80239).
- QA failed it twice and passed it three times. First QA failed on F-327-1 (a nested project fell back to the working tree) and F-327-2 (CHANGELOG entry misplaced); fix round 1 is bd48bb2. The re-check passed. The second QA failed on F-327-7 (a newline in a folder name poisoned the `has_conf` cache); fix round 2 is 98293a7, with pre-commit 8 installed in e628c5f. A fresh re-check and a fresh second QA passed (comments 8241094641 and 8241350677). Assert clean after each. CI green.
- D-327-1: the human chose option 1 for the three out-of-scope Critical findings (F-327-4, F-327-9, F-327-10): one unlabelled draft issue, #338, placed last in the order, behind #328.
- The human approved each protected commit after seeing its diff, and the `.githooks/` commits. I ran `make hooks` once before the human had approved that step on its own (after fix round 2); it was disclosed and the human then approved the `.githooks/` commit.
- Draft pull request: #337.

**What I learned:** a guard change needs the installed-hook re-check every round: three of the four QA findings were in the hooks' own edge cases (nested folders, newline names), which the tests of the first build did not cover.

## Reflection

`_docs/records/reflections/327.md`.

## Launch usage

- Engineer, build and two fix rounds: unknown, unknown.
- Fix checks (two): unknown, unknown.
- QA, first launch, re-check, second launches (four) : unknown, unknown.
- PM, #338 draft: unknown, unknown.

## Files created or modified

- Kit: `agent-kit/scripts/lib.sh`, `check-staged.sh`, `check-commit-msg.sh`, `agent-kit/githooks/pre-commit`, `commit-msg`, `.githooks/pre-commit`, `.githooks/commit-msg`, `agent-kit/blueprints.md`, `agent-kit/CHANGELOG.md`, `agent-kit/procedures/writing-kit-docs.md`, tests `test_gate_commit_msg.py`, `test_gate_pre_commit.py`, `test_gate_pre_commit_names.py`, the decision record `_docs/decisions/327-commit-guard-reads-head.md` and its docs index row.
- Records: `_docs/records/decisions/327.jsonl`, `_docs/records/findings/327.json`, `_docs/records/reflections/327.md`, `_docs/planning/kit-1.11/issues/filed.md` (row 9), this summary.

## Decisions made by the human

- Approved: the protected commits 1a1622a, bd48bb2, 98293a7, the `.githooks/` commits 1e80239 and e628c5f.
- D-327-1 q1=A: one draft issue (#338) for F-327-4, F-327-9 and F-327-10, placed last.
- Earlier, at grooming: the merge-driver race is a stated limit, not a new check.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=a131485` (PASS WITH WARNINGS: 2799 tests, 0 failed, 2 skipped; the warning is the hook-version assertions of the earlier rounds).

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

none

## Unrelated problems noticed but not fixed

- F-327-3, F-327-5, F-327-6, F-327-8 and F-327-11 (a Low slowdown: committing 1500 files took 27 s against 11 s on the base) are in `_docs/records/findings/327.json`.
- F-327-4, F-327-9 and F-327-10 are in the unlabelled draft #338.
- The parked project-stage setting idea is still not built and not filed.

## Follow-ups for the next session

1. The human reviews and merges pull request #337. Then: `git fetch origin`, the Close comment, `make issue-close N=327`, `make clean-scratch`.
2. Then #328 (groomed, approved). #338 waits for grooming and a label, after #328.
