# Issue #277: interim refresh of the top-level README

**Date:** 2026-12-07T15:36Z (UTC)
**Spec version:** none

## What changed and why

The top-level README's stale and wrong statements are corrected in place, with headings and order unchanged (C10). Standard tier.
- 86ce8b6: the branch-per-issue landing flow (the orchestrator pushes and opens the pull request, the human merges), every tool layer linked, every tracked top-level folder listed, Light defined as process.md does, the release-tag sentence, Not verified entries for CodeBuddy, Antigravity and Kiro, the OpenCode plugin's real-session check, and the hooks described as matching `FORBIDDEN` file names instead of refusing secrets (C11). In `agent-kit/README.md`, only the guard-limits sentence (C8).
- 7f3c705 (fix 1, F-277-1, D-277-2 q1=A): the push sentence now says the git guard refuses other pushes, and in OpenCode and Kiro, which run no guard, the rules refuse force and default-branch pushes and the human refuses the rest at the prompt.
- QA PASS (comment 7485049351), then re-check PASS after fix 1 (comment 7487188138).

**What I learned:** a sentence summarising several tool layers is easy to make true for the layer you know best and false for the rest; checking it against each layer's settings file, as QA did, is the only reliable test.

## Reflection

`_docs/records/reflections/277.md`

## Launch usage

- Engineer, #277: 10166 s active, 107 tool uses, 200133 tokens
- QA, #277: 1838 s active, 81 tool uses, 173846 tokens
- Engineer, #277 fix 1: 1028 s active, 28 tool uses, 99376 tokens
- QA, #277 re-check: 3090 s active, 50 tool uses, 130818 tokens
- PM, open questions on #207 (outside #277): 27 s active, 10 tool uses, 75624 tokens
- PM, naming question on #244 (outside #277): 24 s active, 10 tool uses, 72877 tokens
- PM, grooming #281 and #280 ahead: still running at the time of writing; their figures belong to those issues

## Files created or modified

- `README.md`, `agent-kit/README.md` (86ce8b6, 7f3c705)
- `_docs/records/decisions/277.jsonl`, `_docs/records/reflections/277.md`, `_docs/records/findings/277.json`
- `_docs/planning/kit-1.11/issues/filed.md` (#277 row reworded as an interim refresh; #281, #280 and #279 placed, before this issue's work began)

## Decisions made by the human

- #277 reframed as an interim refresh; the documentation issues map moved to #244; D-277-1 option 2 (C11: drop the "refuses secrets" claim).
- D-277-2: q1=A fix F-277-1 now in README.md only (`agent-kit/environments.md` left to #244); q2=A log F-277-2 only.
- Both protected commits approved after review of the exact staged diff.
- Outside #277: open questions added to #207 (roadmap progress in `make status`, per-issue process metrics in the Close comment, where they belong) and to #244 (the project's name and capitalisation); #281 and #280 groomed ahead.

## Mismatches with the spec or design docs

none

## Commands to validate

- **Test (all):** `make test`
- **Verify:** `make verify BASE=7c1c1b6` (fails only on the pre-existing F-196-1 and F-198-3)
- **Assert clean:** `make assert-clean`

## Proposed AGENTS.md changes

none

## Temporary changes

none. No background process is left running by this issue's work.

## Interruptions

- Two Engineer launches were refused by Claude Code's auto-mode check with no verdict; the third ran after the human said "go".
- Rule slips reported by roles: the first QA called the Artifact tool once (refused, nothing published). The launch brief and the Engineer's comment swapped the ids of the two pre-existing failures (F-196-1 is the symlink-loop test, F-198-3 is test_gh_missing); QA used the right pairing.

## Unrelated problems noticed but not fixed

- `agent-kit/environments.md` line 27 carries the push overstatement F-277-1 fixed in the README (left to #244 by D-277-2), and F-277-3: both README and environments.md list only force and default-branch pushes among those OpenCode and Kiro deny.
- `agent-kit/README.md` line 39 still says pre-commit refuses secrets (#244 C8 owns it).
- The root README's Limits bullet says "nothing technical prevents" skipping hooks, though the guard blocks `--no-verify` as a habit guard.

## Follow-ups for the next session

- After the human merges the pull request: post the Close comment and run `make issue-close N=277`.
- #281 and #280: bring the PM's grooming and any decision points to the human for the label.
- Add F-264-9 and F-264-12's quoted-word forms to #273's scope; #269 grooming edits; #192 point 3 drop.
