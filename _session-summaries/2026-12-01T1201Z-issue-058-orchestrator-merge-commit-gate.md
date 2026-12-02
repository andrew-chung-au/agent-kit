# Issue #58: gate merge commits with a pre-merge-commit hook

**Date:** 2026-12-01T12:01Z (UTC)
**Spec version:** none

## What changed and why

`make hooks` now installs a `pre-merge-commit` hook (`agent-kit/githooks/pre-merge-commit`), so a clean merge commit gets the same protected-path and project checks as a normal commit instead of landing protected files with no `HUMAN_APPROVED=1` prompt. The hook calls the installed sibling `pre-commit` and adds a merge-specific recovery line on refusal. `install-hooks.sh` installs it, `tests/test_gate_pre_merge_commit.py` covers the refused, approved, fast-forward, no-protected-path, root-path and `--no-commit` cases, and the install, guard and permission tests are extended. One-line docs in `blueprints.md`, `setup.md` and `process.md`; the Heavy ADR is `_docs/decisions/058-merge-commit-gate.md`.

The second, fresh Heavy QA launch failed F-58-1: the recovery message advised re-running the merge while `MERGE_HEAD` exists, which exits 128. The fix message now advises `HUMAN_APPROVED=1 git commit --no-edit`; the fix check then found F-58-5 (plain `git commit` opens an editor), so the message and its test now name and run the exact non-interactive command. The re-check and the second launch rerun passed. The human pushed all commits to `origin/main` (`a107c0a`).

**What I learned:** a hook's advice is code: the first launch's criteria only checked that the message existed, and only a Code review that ran the advised command found that it could not work.

## Reflection

`_docs/records/reflections/58.md`

## Launch usage

- engineer: build #58 and commit/comment (resumed twice), active time unknown, tool uses unknown
- engineer: fix F-58-1 and F-58-5 and commit/comment (resumed twice), active time unknown, tool uses unknown
- qa: first launch (PASS at 78b25dd), active time unknown, tool uses unknown
- qa: second Heavy launch, first attempt, failed at the free usage limit before starting, active time unknown, tool uses unknown
- qa: second Heavy launch relaunch (FAIL at f2fa638), active time unknown, tool uses unknown
- fix check (general subagent): round 1, active time unknown, tool uses unknown
- fix check (general subagent): round 2, active time unknown, tool uses unknown
- qa: re-check after the fix (PASS at 4edd698), active time unknown, tool uses unknown
- qa: second Heavy launch rerun (PASS at c8518a9), active time unknown, tool uses unknown

## Files created or modified

- `agent-kit/githooks/pre-merge-commit` (new), `agent-kit/scripts/install-hooks.sh`
- `tests/test_gate_pre_merge_commit.py` (new), `tests/test_gate_install_hooks.py`, `tests/test_guard_git.py`, `tests/test_permissions.py`
- `agent-kit/blueprints.md`, `agent-kit/setup.md`, `agent-kit/process.md`
- `_docs/decisions/058-merge-commit-gate.md` (new), `_docs/index.md`
- `.githooks/pre-merge-commit` (installed copy)
- `_docs/records/reflections/58.md`, `_docs/records/findings/58.json` (new)
- This summary

## Decisions made by the human

- Approved the protected work commit `c899cb5` (12 files) on 2026-11-30.
- Approved the protected fix commit `b989a93` (3 files) on 2026-12-01.
- Pushed all commits to `origin/main` themselves; the sandbox cannot push.
- No sweep yet: the first sweep is due but deferred.
- The proposed 1.11 changelog entry was offered at the decision point and not taken up, so F-58-4 stays open for the 1.11 cut.

## Mismatches with the spec or design docs

- No spec file exists (`_docs/specs.md` absent).
- The repo has no roadmap file for #203's agreed order, so the human's direction was taken as the order for this pick; noted for the next backlog review.
- The #58 PM proposal says "Heavy adds no gate beyond Standard"; the current Heavy gates (approved ADR and second fresh QA launch) both applied, and the approved body already carried the ADR.
- The issue body's criteria were unnumbered; the Engineer mapped them C1 to C8 and QA checked that mapping.

## Commands to validate

**Verify:** `make verify` at `c8518a9`: PASS WITH WARNINGS, 1987 tests, 0 failed; claims check OK; whitespace PASS; the only warning is the reasoned install-hook count rewrite (5 to 6, one more hook). **Assert clean:** passed at `c8518a9`.

## Proposed AGENTS.md changes

None.

## Temporary changes

None. Test merges ran only in throwaway repositories under `.scratch/`, and QA's probes wrote only there. `make clean-scratch` ran at the end of the session.

## Interruptions

- The second Heavy launch's first attempt stopped at the free usage limit before doing any work; it was relaunched fresh the next day at the same commit.
- Two fix-check rounds ran because the first fix's advised command still opened an editor; both stayed within `FIX_CHECK_LOOPS=2`.

## Unrelated problems noticed but not fixed

- `make settings`, `make decisions` and `make issue-dump` write the same `.scratch/issue-58.json.tmp`, so running them in parallel makes some fail; reads are safer one at a time.
- AGENTS.md has no Test (one file) target, so QA used raw `python3 -m unittest discover`; asked twice in the reflections.
- `agent-kit/README.md` line 64's hook list omits `pre-merge-commit` (F-58-3); the issue's file list excludes README.md.
- The `pre-merge-commit` hook does not check that its sibling `pre-commit` exists (F-58-2); it fails closed but advises approval rather than `make hooks`.

## Follow-ups for the next session

- Run the first sweep when the human asks; `make sweep-due` says `due: no sweep recorded`.
- Add the 1.11 changelog entry for the merge gate at the 1.11 cut (F-58-4).
- Logged Low findings F-58-2 and F-58-3 are in `_docs/records/findings/58.json` for the sweep's grouping.
- The roadmap gap for #203's agreed order belongs in the next backlog review.
