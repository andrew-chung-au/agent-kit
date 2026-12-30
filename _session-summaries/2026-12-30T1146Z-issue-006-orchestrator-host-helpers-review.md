# Issue #006: Review host helper commands (from proposals/) for one copy in the kit as helpers.sh

**Date:** 2026-12-30T11:46Z (UTC)
**Spec version:** none

## What changed and why

- The PM reconciled and applied the approved issue #6 body (body sha256 `2ebb036da3bf5776bcd2f2434d38094168a1641fcacb512fccddb65d2621ae9a`, PM record 8211759233, Orchestrator Confirm 8211774506) after the human approved D-6-1=A, Q1=A, Q2=A, reconciliation option 1, and the Heavy `## Decision record` on 2026-12-30.
- Engineer commits: `889def4` added the approved Heavy ADR `_docs/decisions/6-host-helpers.md` and its `_docs/index.md` row under `## Canonical docs`; `b50e3c0` added `tests/test_host_helpers.py` (18 tests) embedding the revised proposed helpers as a fixture. The review-only branch left `proposals/helpers.sh` at `fa5cb86`, `agent-kit/environments.md`, `AGENTS.md`, and `agent-kit/` unchanged; the three proposed diffs are comment-only.
- First QA failed at `214746e` with F-6-1 (`clean-status` version overflow, C6, impact M): a 40-digit version was compared with bash `-lt`/`-gt`, reported `same`, and exited 0. Engineer fix `5a9ea1d` capped version digits at 18, reported oversized values as `unparseable`, and added a boundary/regression test; fix check returned `Findings: none`.
- QA re-check at `c65180d` posted `QA: PASS` (0 fail / 0 log, comment 8218879196; Verify PASS in full, 2787 tests, 0 failed, 1 skipped; 102 assertion lines added, 0 removed). The fresh Heavy second QA launch at `4d27c36` reviewed the full diff with the Code review checklist and posted `QA: PASS` (0 fail / 0 log, comment 8219072716). Assert clean passed after both launches (comments 8218888866 and 8219079375).
- The human's decision point answer was "Apply the three diffs after #6 merges": the revised `helpers.sh` diff, the `agent-kit/environments.md` diff, and the `AGENTS.md` Project gotchas diff stay comment-only in #6 and are for the human to apply from the clean clone after #6 merges.
- No findings log was needed (no unfixed findings). The branch is `issue-6` ahead of `origin/main` (`f01b3fe`).

**What I learned:** QA's boundary probe caught a version-overflow defect that the retained tests and a normal reading missed; capping version digits at 18 and adding a boundary test closed it.

## Reflection

`_docs/records/reflections/6.md`

## Launch usage

- pm #6 reconciliation: active time unknown, tool uses unknown
- engineer #6 implementation: active time unknown, tool uses unknown
- qa-engineer #6 first check: active time unknown, tool uses unknown
- engineer #6 fix round: active time unknown, tool uses unknown
- general #6 fix check: active time unknown, tool uses unknown
- qa-engineer #6 re-check: active time 15m 9s, tool uses unknown
- qa-engineer #6 second launch: active time 5m 49s, tool uses unknown

## Files created or modified

- `_docs/decisions/6-host-helpers.md` (new, commit `889def4`)
- `_docs/index.md` (new `## Canonical docs` row, commit `889def4`)
- `tests/test_host_helpers.py` (new, commit `b50e3c0`; fix commit `5a9ea1d`)
- `_docs/records/reflections/6.md` (appended reflections)
- this summary

## Decisions made by the human

- 2026-12-30: approved D-6-1 option A (review `proposals/helpers.sh` at `fa5cb86` now; #216 out of scope), Q1 option A (recommend retiring `dc-init` and narrowing or dropping `agent-clone`; keep `clean-hook`, `sandbox-check`, branch-aware `agent-review`, and the folded #7 status command), Q2 option A (`agent-review` requires `<branch>` and refuses `main`/the default branch), reconciliation option 1, the reconciled issue body, and its Heavy `## Decision record`.
- 2026-12-30, at the #6 decision point: "Apply the three diffs after #6 merges" — the revised `helpers.sh` diff, the `agent-kit/environments.md` diff, and the `AGENTS.md` Project gotchas diff are to be applied by the human from the clean clone after #6 merges, not committed in #6.

## Mismatches with the spec or design docs

none (no spec file)

## Commands to validate

**Verify:** `make verify`.
**Test (one file):** `make test-one T=tests/test_host_helpers.py`.

## Proposed AGENTS.md changes

- C9 Project gotchas diff in Engineer comment https://github.com/andrew-chung-au/agent-kit/issues/6#issuecomment-8212496415 adds `agent-kit/environments/local-sandbox/helpers.sh` under the same human-only rule as `pre-push`. Human approved applying it from the clean clone after #6 merges; not committed in #6.
- Related comment-only diffs: `agent-kit/environments.md` C8 diff in the same comment, and the revised `proposals/helpers.sh` diff in https://github.com/andrew-chung-au/agent-kit/issues/6#issuecomment-8213344732 (superseding the earlier helpers diff).

## Temporary changes

No system changes, processes, or large installs. `make clean-scratch` has not run (the user asked not to run it during this handoff); `.scratch/` still holds session drafts and the three diff files for the follow-up application.

## Interruptions

- The OpenCode orchestrator session hit its free-message limit after staging the fix-check reflection in `_docs/records/reflections/6.md`; the CodeBuddy orchestrator verified the tree and `make next`, committed that reflection (`c65180d`), and continued with the QA re-check and second QA. All launches completed; no other interruptions.

## Unrelated problems noticed but not fixed

none

## Follow-ups for the next session

- Human: push `issue-6` from the clean clone (the sandbox token is read-only), open the pull request with `Refs #6`, and merge it; then post the Close comment naming `QA PASS commit: 4d27c36` and the merge commit, and run `make issue-close N=6`.
- After #6 merges: human applies the three approved diffs from the clean clone — revised `proposals/helpers.sh` as `agent-kit/environments/local-sandbox/helpers.sh`, the `agent-kit/environments.md` diff, and the `AGENTS.md` Project gotchas diff.
- Follow-ups noted by the Engineer: update `agent-kit/environments/local-sandbox/pre-push` line 11 and `proposals/pre-push-v3` line 18 ("your clean-hook helper") once `helpers.sh` is applied; `agent-kit/install-and-upgrade.md` still has `sandbox/main` examples and inline hook copies.
- Earlier open items still waiting: #90 evidence items (comment 8177634464), #322 paused at `issue-322` `25641e8`, and the 17 sweep proposals in `_docs/records/2026-12-29T1242Z-measure-pm-sweep.md` awaiting ruling.
