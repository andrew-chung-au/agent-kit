# Issue #311: The two tests that failed in the cloud container pass there, on Python 3.12 and 3.13

**Date:** 2026-12-23T23:54Z (UTC)
**Spec version:** none

## What changed and why

- With the kit's hooks on, the pre-push hook runs `make verify`, and the two known failures (F-196-1, F-198-3) blocked every push from the container, #273's fix included. The PM found that both faults were in the tests, not the kit, and #311 was filed to fix them before #273's pull request.
- ea4cbc4 (C1 to C6), tests only: the symlink loop test resolves strictly, which raises on 3.12 and 3.13, and new tests pin that `kit-map` and `kit-compare` refuse a real loop with their own checks; the missing-`gh` test keeps the machine's `PATH` and removes only `gh`, and a new test reproduces the `rm` wrapper that caused F-198-3.
- QA PASS on the first launch, one Low finding logged (F-311-1, a comment that claims too much; 8013134289). Assert clean record posted (8013663873). `make verify` prints PASS in the container for the first time, and the branch was pushed with the hooks on.
- F-196-1 and F-198-3 are fixed. Their entries stay in the logs of #196 and #198, which are written once; the next sweep rules them closed. The orchestrator first removed them, `tests/test_findings.py` caught it at the push, and they were restored.

**What I learned:** a failure that every issue excuses as known hides its cost. These two were matched by hand in each launch for a month, and the fix was a small change to two test files.

## Reflection

`_docs/records/reflections/311.md`

## Launch usage

- PM, draft: 74 tool uses
- PM, filing and hash record: 24 tool uses
- Engineer: 56 tool uses
- QA: unknown (a container restart dropped the notification)

## Files created or modified

tests/test_kit_fs_errors.py; tests/test_issue_dump.py; records: reflections/311.md, findings/311.json; _docs/planning/kit-1.11/issues/filed.md (one row).

## Decisions made by the human

- File the issue, and make the fix on its own branch from `main` in this session.
- Approved #311 with the label.
- `make hooks` in the new container. Later agreed to switch the hooks off around #273's pushes; the git guard refused that command, so it was not done.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=aa8d5bc` (PASS, in the container and in CI). **Test (one file):** `make test-one T=tests/test_kit_fs_errors.py` and `make test-one T=tests/test_issue_dump.py`.

## Proposed AGENTS.md changes

none

## Temporary changes

`core.hooksPath` is set to `.githooks` in this container by `make hooks`, approved by the human. It stays on. Undo: `git config --unset core.hooksPath`.

## Interruptions

The container was replaced once before this issue, losing an unfinished #273 fix, and restarted during QA's return; the branches and scratch files were checked and nothing of #311 was lost.

## Unrelated problems noticed but not fixed

- The installed `.githooks/pre-push` is older than the kit's `agent-kit/githooks/pre-push`, which fails closed when a git command fails. Both carry the same hook version, so `make hooks` leaves the old one in place. No upgrade reaches a project that installed the earlier copy.
- Noted on #141: a wrong line in the `kit_map.fs()` docstring, and two tracebacks on a symlink loop under Python 3.12.
- F-219-7 (Impact M) and the refusal-traceback and wording groups are follow-up candidates.

## Follow-ups for the next session

- Close #311 after the pull request merges, once its CI run on the head commit is confirmed.
- Merge `main` into `claude/funny-turing-6jki2a` with the human's approval, push #273's five commits, post its Engineer comment (`.scratch/eng-273-fix2-comment.md`), then QA's re-check and a fresh second launch.
- At the next sweep, rule F-196-1 and F-198-3 closed: #311 fixed them.
- Draft the follow-up for the two forms of D-273-6 q2, next to #286. Re-check #310 after #273 merges.
