# Issue #226: Decide which role edits stop prompting, without weakening the protected-path gate

**Date:** 2026-12-21T16:39Z (UTC)
**Spec version:** none

## What changed and why

- New `agent-kit/permissions.md` lists every edit-class rule per layer with its class and reason; `_docs/decisions/226-role-edit-permissions.md` fixes the class list (prompt-free: `.scratch/**`, records, tests, release prose; every other edit asks; deny rows unchanged).
- Every layer carries the class list in its own syntax: Claude Code, CodeBuddy and OpenCode templates and this repo's copies, the Kiro fragment, and Antigravity's documented block (its global block is outside the repo and posted as a diff in the Engineer's comment for the human to apply). Links and cap rows updated; `tests/test_permissions.py` adds the inventory, parity and refusal cases; three test files carry the four accepted rewritten-assertion warnings.
- Commits: `076328f` (decision record), `8bfd86a` (17 approved paths), `e07baaa` (merge of `origin/main` 40c3a56, #301), `3fe611f` (F-226-2), `13c0f66` (F-226-3), `5604351` (F-226-6, F-226-4, F-226-5).
- QA: launch 1 FAIL on F-226-1 (criterion; C6 amended), re-check PASS `a8fd504`; Heavy second launch FAIL on F-226-3 (Constraints amended), re-check PASS `a6d3551` with logged F-226-4/F-226-5; fresh second launch FAIL on F-226-6 (Constraints amended), Engineer fix `5604351`, re-check PASS `0f7f186` and fresh Heavy second launch PASS `b869238` — both after the last Engineer comment. `make decisions N=226` prints `none`.
- Verify at base `40c3a56`: PASS WITH WARNINGS — 2411 tests passed, 0 failed, claims OK, whitespace PASS, same four accepted rewritten-assertion warnings.
- Still for the human: resolve the pre-existing `.devcontainer/devcontainer.json` working-tree change so `make assert-clean` passes, apply the Antigravity global block diff, push `issue-226`, open and merge the PR; then the Close comment and `make issue-close N=226`.

**What I learned:** each frozen-Constraints doc QA found cost a PM amend and confirm; checking every layer doc against a permission change at fix time would have saved two rounds.

## Reflection

`_docs/records/reflections/226.md`

## Launch usage

- PM #226 grooming: active time unknown, tool uses unknown
- Engineer #226 commit 1 (ADR): active time unknown, tool uses unknown
- Engineer #226 commit 2: active time unknown, tool uses unknown
- PM #226 Constraints amend (2026-12-17): active time unknown, tool uses unknown
- Engineer #226 merge of main: active time unknown, tool uses unknown
- QA #226 launch 1 (FAIL): active time unknown, tool uses unknown
- PM #226 C6 amend: active time unknown, tool uses unknown
- Engineer #226 F-226-2 fix: active time unknown, tool uses unknown
- QA #226 re-check (PASS a8fd504): active time unknown, tool uses unknown
- QA #226 Heavy second launch 1 (FAIL c52b195): active time unknown, tool uses unknown
- PM #226 F-226-3 Constraints amend: active time unknown, tool uses unknown
- Engineer #226 F-226-3 fix: active time unknown, tool uses unknown
- QA #226 re-check (PASS a6d3551): active time unknown, tool uses unknown
- QA #226 Heavy second launch 2 (FAIL 215c02d): active time unknown, tool uses unknown
- PM #226 F-226-6 Constraints amend: active time unknown, tool uses unknown
- Engineer #226 F-226-6 fix: active time unknown, tool uses unknown
- QA #226 re-check (PASS 0f7f186): active time unknown, tool uses unknown
- QA #226 Heavy second launch 3 (PASS b869238): active time unknown, tool uses unknown
- PM #141 regroom: active time unknown, tool uses unknown

## Files created or modified

`agent-kit/permissions.md` (new); `_docs/decisions/226-role-edit-permissions.md` (new); `agent-kit/claude-code/settings.json`, `agent-kit/codebuddy/settings.json`, `agent-kit/opencode/opencode.json`, `agent-kit/kiro/permissions.yaml`, `agent-kit/antigravity/START.md`; `.claude/settings.json`, `opencode.json`; `agent-kit/blueprints.md`, `agent-kit/README.md`, `agent-kit/CHANGELOG.md`, `agent-kit/procedures/permission-review.md`, `agent-kit/procedures/writing-kit-docs.md`; `agent-kit/claude-code/START.md`, `agent-kit/codebuddy/START.md`, `agent-kit/opencode/START.md`, `agent-kit/kiro/PERMISSIONS.md`; `_docs/index.md`; `tests/test_permissions.py`, `tests/test_repo_opencode.py`, `tests/test_codebuddy_settings.py`; records: `_docs/records/decisions/226.jsonl`, `_docs/records/reflections/226.md`, `_docs/records/reflections/141.md`. `.devcontainer/devcontainer.json` has a pre-existing human change, untouched.

## Decisions made by the human

- D-226-1 q1=A (allow `tests/**`); D-226-2 q1=A (add one `agent-kit/blueprints.md` row for `permissions.md`).
- Confirmed the groomed body and each amend: Constraints (2026-12-17, adds `blueprints.md` and the cap reasons), C6 dotenv clause (2026-12-18), Constraints for `kiro/PERMISSIONS.md` (2026-12-19), Constraints for the three START docs and cap rises (2026-12-21).
- Approved commits `8bfd86a`, the merge `e07baaa` (2026-12-18), `3fe611f`, `13c0f66`, and `5604351`.
- Ship-or-fix answers: F-226-1 amend; F-226-3 amend and fix; F-226-6 amend and fix (folding in F-226-4 and F-226-5).

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=40c3a56` (or `make verify` on the branch). **Test (one file):** `make test-one T=tests/test_permissions.py`.

## Proposed AGENTS.md changes

none

## Temporary changes

none (no servers or watchers started). `make clean-scratch` ran.

## Interruptions

One QA re-check launch hit the free-tier usage limit before posting and was retried with the same prompt.

## Unrelated problems noticed but not fixed

- The human's pre-existing `.devcontainer/devcontainer.json` modification stays uncommitted and makes `make assert-clean` fail; it blocks the close.
- Reflection change proposals (kit-docs cap headroom, amend-record layout, Makefile temp-file race) are recorded in the reflection files; none filed here.

## Follow-ups for the next session

- Human: resolve `.devcontainer/devcontainer.json` (commit, revert or stash), apply the Antigravity global block diff from the Engineer's comment on a machine, push `issue-226`, open and merge the PR; then post the Close comment and run `make issue-close N=226`.
- #141 is regroomed at body hash `b5c8c423…` and awaits `confirm 141`.
