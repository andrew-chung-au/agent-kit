# Issue #223: make verify default to the branch point with main

**Date:** 2026-12-03T04:17Z (UTC)
**Spec version:** none

## What changed and why

With no `BASE`, `agent-kit/scripts/verify.sh` now compares against the merge base of `HEAD` and a bounded main branch (`origin/main`, the branch named by `refs/remotes/origin/HEAD`, then local `main`), skipping a candidate whose merge base is `HEAD`. It keeps today's `@{upstream}` then `HEAD` fallback, prints `BASE: <resolved commit> (<reason>)`, and prints a covers-no-change note when the base is `HEAD`. An explicit `BASE=<commit>` still wins, and both push hooks still pass their own base. This fixes the cloud/after-push flow where the old upstream default compared a commit with itself and the weakened-test check saw no test changes.

The Heavy ADR is `_docs/decisions/223-verify-default-base.md`, with its row in `_docs/index.md`. `agent-kit/procedures/verify.md` and `agent-kit/CHANGELOG.md` describe the new default. `tests/test_gate_verify.py` gains a pushed-branch case (upstream equals `HEAD`, removed assertion must WARN) and a no-main-branch fallback case; the two no-base cases were rewritten to assert the new `BASE:` line and note, as their own comment anticipated.

The first QA launch passed at `0c2a4f2` with two Low findings; the fresh Heavy second launch passed at the same code commit with no new findings. Follow-ups #254, #255 and #256 were filed unlabelled for the `check-tier.sh` base, the stop-hook bypass and the unborn-HEAD edge.

**What I learned:** the default base has more than one caller: `verify.sh` was fixed, but the Engineer stop hook still decides by `@{upstream}` and can skip the new gate before it runs, so a gate change has to name every path that reaches it.

## Reflection

`_docs/records/reflections/223.md`

## Launch usage

- pm: groom #223 on the label-first path, active time unknown, tool uses unknown
- software-engineer: implement #223 to the protected-commit gate, active time unknown, tool uses unknown
- software-engineer: commit, final Verify and Engineer comment (resumed), active time unknown, tool uses unknown
- qa: first launch (PASS at 0c2a4f2), active time unknown, tool uses unknown
- qa: fresh Heavy second launch, Code review only (PASS at 0c2a4f2), active time unknown, tool uses unknown
- pm: file the three follow-up issues, active time unknown, tool uses unknown

## Files created or modified

- `agent-kit/scripts/verify.sh`, `agent-kit/procedures/verify.md`, `agent-kit/CHANGELOG.md`
- `tests/test_gate_verify.py`
- `_docs/decisions/223-verify-default-base.md` (new), `_docs/index.md`
- `_docs/records/reflections/223.md` (new), `_docs/records/findings/223.json` (new)
- `_docs/planning/kit-1.11/issues/filed.md` (#254 to #256 placed)
- Issues #254, #255 and #256 filed unlabelled (GitHub only)
- This summary

## Decisions made by the human

- Named #223 as the current task, ahead of #213.
- Confirmed the groomed body, the Heavy Decision record and the effective Heavy tier from the PM proposal, on the label-first path (2026-12-02).
- Approved the protected commit `0c2a4f2` (6 files) in session.
- Chose a follow-up issue for `check-tier.sh`'s identical base, and then follow-up issues for both QA findings F-223-1 and F-223-2.

## Mismatches with the spec or design docs

- No spec file exists (`_docs/specs.md` absent).
- The repo still has no roadmap file; #223 was not in `filed.md`, and the human's direction was taken as its place. The three follow-ups were placed by PM recommendation and should be confirmed at the next backlog review.
- The issue has no `tier:heavy` label, so the effective tier is Heavy from the approved PM proposal. `make issue-close` reads tier labels only and will see Standard; two Heavy QA PASS comments were posted anyway.
- The filed C3 said "existing tests pass unchanged", which was false for the two no-base cases; grooming rewrote it to name only the explicit-base cases.

## Commands to validate

**Verify:** `make verify BASE=HEAD~1` at `0c2a4f2`: PASS WITH WARNINGS, 1989 tests, 0 failed; whitespace PASS; weakened tests reported the two removed `Changes in this folder since HEAD` assertions, both replaced by the new `BASE:` and covers-no-change assertions (the change C2 allows). **Assert clean:** passed after the QA launches; rerun before close.

## Proposed AGENTS.md changes

None.

## Temporary changes

None. All probes and throwaway repositories were under `.scratch/`; `make clean-scratch` ran at the end of the session.

## Interruptions

None. The Engineer stopped at the protected-commit gate by design and was resumed after the human's approval.

## Unrelated problems noticed but not fixed

- `make settings N=223` twice reported `gh could not return valid JSON for issue 223` while `make issue-dump N=223` succeeded immediately before and after; a retry of `make settings` worked. The dump is re-read by each target.
- The kit's make targets share `.scratch/issue-<n>.json.tmp`; running `settings`, `decisions`, `route-findings` and `issue-dump` in parallel can collide (already recorded on #58).

## Follow-ups for the next session

- The human reviews the diff and pushes; the sandbox cannot push.
- #256 (unborn HEAD, Heavy) and #255 (stop-hook bypass) are placed immediately after #223 and before #228/#213; #254 (`check-tier.sh`) follows. All are unlabelled until the human approves them.
- F-223-1 and F-223-2 are logged in `_docs/records/findings/223.json` for the sweep; `make sweep-due` says no sweep is recorded, so the first sweep still waits for the human.
- #213 rewrites `verify.sh` output and should build on this base selection.
