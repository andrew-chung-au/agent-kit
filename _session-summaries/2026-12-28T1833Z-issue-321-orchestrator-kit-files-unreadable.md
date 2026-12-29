# Issue #321: Make kit_files refuse an unreadable folder instead of skipping it

**Date:** 2026-12-27T13:14Z (UTC)
**Spec version:** none

## What changed and why

- On alternative-track branch `issue-321` from `origin/main` at `bf7f62e`, `kit_files` in `agent-kit/scripts/kit-manifest.py` now walks with `os.scandir`, wraps unreadable folders and other `OSError`s in a one-line `KitError` naming the folder relative to the kit (quoted, `"."` for the root), skips `__pycache__` without listing it, and never returns a partial tree. The five callers catch `KitError` and `OSError` and exit 2 with one line and no output. Implements all six criteria; implementation commit `53b3f6b`.
- QA's first check failed on F-321-1: the recursive `_scan_folder` hit Python's recursion limit on deep trees and escaped as tracebacks and exit 1. The fix round replaced it with an explicit folder stack in the same sorted depth-first order and added `DeepTreeTest` tests; fix commit `020cbe2`.
- Docstrings in `kit-check.py`, `kit-compare.py` and `kit-map.py` (docstrings only) now match the scan's error boundary; `agent-kit/CHANGELOG.md` has one 61-word entry and the `CHANGELOG.md` cap row in `agent-kit/procedures/writing-kit-docs.md` rose from 11500 to 11600.
- QA re-check PASS at `020cbe2`, 0 findings, after `make verify` PASS (2586 tests, whitespace PASS, weakened tests 80 added / 0 removed). Assert clean passed at `020cbe2`. `make decisions N=321` prints `none`; no findings log file.
- Live code note: `agent-kit/scripts/` runs live from the working tree, so these edits change `make verify`, pre-commit checks and Claude Code's guards for this change and after.
- Alternative track: #321 was groomed under the human's one-off allowance past `GROOM_AHEAD`; the handover records stay on the local `issue-141-follow-ups` branch, which the human said need not be pushed.

**What I learned:** a rewritten walk needs a test past Python's recursion limit; QA's reflection proposes adding that to the QA Code review.

## Reflection

`_docs/records/reflections/321.md`

## Launch usage

- pm #321 groom: active time unknown, tool uses unknown
- software-engineer #321 implementation (first launch, interrupted): active time unknown, tool uses unknown
- software-engineer #321 implementation (resumed): active time unknown, tool uses unknown
- software-engineer #321 commit attempt (completed without response; changed nothing): active time unknown, tool uses unknown
- software-engineer #321 post Engineer comment: active time unknown, tool uses unknown
- qa-engineer #321 initial check: active time unknown, tool uses unknown
- software-engineer #321 fix round F-321-1: active time unknown, tool uses unknown
- software-engineer #321 post fix-round comment: active time unknown, tool uses unknown
- general #321 fix check: active time unknown, tool uses unknown
- qa-engineer #321 re-check: active time unknown, tool uses unknown

## Files created or modified

- `agent-kit/scripts/kit-manifest.py`, `kit-check.py`, `kit-compare.py`, `kit-feedback.py`, `kit-baseline.py`, `kit-map.py` (docstrings only)
- `tests/test_kit_manifest.py`, `test_kit_fs_errors.py`, `test_kit_compare.py`, `test_kit_feedback.py`, `test_kit_baseline.py`
- `agent-kit/CHANGELOG.md`, `agent-kit/procedures/writing-kit-docs.md` (`CHANGELOG.md` cap row only)
- `_docs/records/reflections/321.md` and this summary

## Decisions made by the human

- 2026-12-27: no need to push the handover; work the alternative track here, and allowed grooming #321 past the `GROOM_AHEAD` quota for this track ("allow groom different track different quota").
- 2026-12-27: agreed to the groomed #321 text and added the `approved` label.
- 2026-12-28: approved the protected implementation commit `53b3f6b`.
- 2026-12-28: approved the protected fix-round commit `020cbe2`.
- 2026-12-28: declined the due sweep at the decision point ("no sweep").

## Mismatches with the spec or design docs

none (no spec)

## Commands to validate

**Verify:** `make verify`.

## Proposed AGENTS.md changes

none

## Temporary changes

- `user.name` and `user.email` remain set in this repository's local git config from earlier sessions, with the human's approval; kept, not undone.
- `make clean-scratch` has not run: `.scratch/` still holds the #141 audit demonstrations as well as this issue's scratch files. The handover asks for the human's approval before deleting them.
- No processes or other system changes were made in this session.

## Interruptions

- The Engineer's implementation launch was interrupted while a verbose test run was in progress. Checked: 13 modified unstaged files in the expected paths, no commit, no Engineer comment, no reflection file, no test process still running; the partial test log was treated as unverified. The role was resumed, re-checked the diff, completed `make verify` and returned the approval request.
- A follow-up Engineer launch to commit the approved staged files completed without a text response and changed nothing (permission prompt); the orchestrator made the approved `HUMAN_APPROVED=1` commit, and a fresh Engineer launch posted the comment.

## Unrelated problems noticed but not fixed

- `tests/test_guard_git.py` has two timing-sensitive raw-scan subcases (10s bound) that failed transiently under load in this sandbox at 11.205s and 10.186s, then passed on rerun and standalone; pre-existing, not caused by #321.
- The handover's known `agent-kit/githooks/pre-commit` line 38 gap remains untouched.

## Follow-ups for the next session

- Human: push `issue-321` from the clean clone using the refspec form in `_human-tasks/2026-12-03T1905Z-human-task-257-engineer-push-issue-branch-from-clean-clone.md`, open the pull request with `Refs #321`, and merge it. Then the next session posts the Close comment and runs `make issue-close N=321`.
- Human: decide whether to run `make clean-scratch` (it deletes the #141 audit demonstrations in `.scratch/`).
- Alternative track: Alt 2 is #322 after #321 merges; Alt 3 is #323 after #321 and #322; Alt 4 is #324 after #258 merges on the main track.
- The sweep is still due (`make sweep-due`); the human declined it on 2026-12-27 and 2026-12-28; propose again at the next decision point.
