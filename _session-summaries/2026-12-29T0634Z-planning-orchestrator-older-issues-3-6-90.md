# Planning: older-issue candidates #3, #6 and #90

**Date:** 2026-12-29T06:34Z (UTC)
**Spec version:** none

## What changed and why

- Reviewed the three older-issue candidates the human chose ("ok do those") and recorded what each needs, without editing the issues, labels or kit files. No issue comments, labels or branches were changed for them.
- **#3 (Review push check v3, unlabelled):** review-only task; the human must add `approved` before PM grooming or Engineer launch. `proposals/pre-push-v3` is already in the repo, so the "waiting for the human" line no longer blocks. Criteria: diff v2 to v3; test unusual `agent-kit.conf` layouts, merge commits, renames into/out of protected and forbidden paths, and no-terminal runs (must fail closed); recommend changes as a diff; keep `# agent-kit-push-check` marker with a version; tests stay in `tests/` and run without Docker; `make verify` passes. Keep the proposed `environments.md` wording in the Engineer comment rather than editing the file, because #208 touches it; `proposals/` placement is tracked by #216. Never edit `agent-kit/environments/local-sandbox/pre-push` or promote the proposal.
- **#6 (Review host helper commands, unlabelled):** no longer fits as written and needs PM re-groom/narrowing before Engineer work. `agent-clone`, `clean-hook` and `dc-init` duplicate or predate `bootstrap-project.sh` (#150) and the branch-per-issue flow (#257); `dc-init` references the merged `devcontainer-test` repo. Also held `approved` is missing, and `proposals/` placement depends on #216. The folded #7 status command criteria (6-8) are still part of the issue. Review-only: no `agent-kit/environments/local-sandbox/helpers.sh` edits; proposed files as diffs; add `.envrc` and `.gitmodules` to `agent-review`; propose `environments.md` section and `AGENTS.md` gotcha.
- **#90 (dev container repo merge checklist, `approved` + `tier:light`):** tracking checklist, changes no files. Open lines: human check of what `devcontainer-test` holds before archiving and archive outcome comment; PM reconciliation comment for #4, #5, #10, #11, #89, #7, #77 and #9; Engineer line to apply #4/#5 to reference copies (partly evidenced by #95, per-folder container name unconfirmed); drift test tracked by #154 (`tests/test_reference_recipe.py` covers only the reference); `agent-kit/environments.md` "The guide that sets this up lives outside the kit." sentence; VulnTriage feedback-bundle comparison under `.scratch/`; Compose variant via #11 human task (results table empty). Version contract line is recorded as not needed. Closes only when every box is ticked or marked "moved to #N" by its owner, or as not planned with human approval.

## Reflection

none

## Launch usage

none

## Files created or modified

- `_session-summaries/2026-12-29T0634Z-planning-orchestrator-older-issues-3-6-90.md`

## Decisions made by the human

- 2026-12-29: chose older candidates #3, #6 and #90 ("ok do those") and asked for this note.
- Earlier: no sweep; #322 stays paused.

## Mismatches with the spec or design docs

none (no spec)

## Commands to validate

**Assert clean:** `make assert-clean` after commit.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

none

## Unrelated problems noticed but not fixed

- #3 and #6 are still unlabelled; only the human adds `approved`. Never edit labels from this session.

## Follow-ups for the next session

- Ask the human to add `approved` to #3 and #6; then PM-groom #3 (confirm review-only scope) and PM re-groom #6 against #150 and #257 before any Engineer launch.
- For #90, get the human's `devcontainer-test` archive answer and owner comments ticking or moving each remaining line; do not close without the human's approval.
- Keep handover work local on `issue-322`; never push from the sandbox. Do not touch v1.11 files (#150, #154, #208, #216, #257).
- #322 remains paused; offer the still-due sweep at the next decision point.
