# Issue #66: Apply the make safeguard to every supported tool

**Date:** 2026-11-30T00:29Z (UTC)
**Spec version:** none

## What changed and why

Issue #66 asked for the make safeguard wherever a tool can express it, not only in Claude Code and OpenCode. The kit now asks before make can be turned into a command runner in Claude Code, OpenCode, CodeBuddy, Antigravity and Kiro: the four text-rule tools get the cross-tool pattern set (`make -*`, `make * -*`, the option and `$` forms), and Kiro gets a new permission artifact (`agent-kit/kiro/permissions.yaml`, `agent-kit/kiro/PERMISSIONS.md`, `.kiro/agents/kit.json`), with #212 keeping Kiro's steering and setup. The documented make calls stay prompt-free; the forms that ask are the leading and post-target options, `SHELL=`, `.SHELLFLAGS=`, `MAKEFILES=` and a `$` in a command-line variable. Where a matcher cannot express a form, the gap is named in the tool's START file or Kiro's PERMISSIONS.md, and #248 (CodeBuddy post-target option) and #249 (Antigravity post-target option) are filed as the guard follow-ups. `agent-kit/scripts/check-claims.py` gained a one-line fix so `.SHELLFLAGS=` is read as GNU Make's special variable, and `agent-kit.conf` now protects `.kiro/*`.

Commits: `1956233` (21 paths, 626 insertions, 27 deletions) and the fix round `344396a` (2 paths, 65 insertions, 29 deletions), both approved by the human and made with `HUMAN_APPROVED=1`; nothing is pushed. QA failed at `1956233` on F-66-1 (the C10 human task's step order and gap treatment) and logged F-66-2 (CodeBuddy wording); the fix cleared both, QA re-checked PASS at `344396a` (`0 fail / 0 log`). The Heavy second, fresh QA launch was waived by the human after the free-usage limit blocked it twice, and the orchestrator ran the Code review checklist in this session instead, logging F-66-3 (quoted make options bypass the asks in all four text-rule tools) and F-66-4 (CodeBuddy allows a tab-separated leading option). C10 itself stays unverified until the human runs `_human-tasks/2026-11-25T1634Z-human-task-066-engineer-make-permission-checks.md` in a real session of each tool.

**What I learned:** a permission rule set is only as good as the matcher's text model: the quoted option and the tab separator are the two shapes the shared patterns cannot see, and both are now named rather than assumed away.

## Reflection

### PM

**What slowed you down (evidence):** the regroom needed six factual corrections after the first draft — Antigravity's `$` fallback, its unverified leading forms, Kiro's workspace trust, OpenCode's redundant by-name asks, `.kiro/*` missing from `PROTECTED`, and wording — each found by reading `agent-kit/antigravity/START.md`, `_docs/planning/antigravity-cli.md` and `agent-kit.conf`, not by trusting the first model of the tool.
**What nearly went wrong or was blocked:** the body was applied twice because the three decisions were settled after the first apply, and this sandbox's read-only GitHub token made the `PM:` comment and both follow-up creates fail with an empty JSON response; nothing was double-posted because the issue list was checked first each time.
**One proposed change (file, expected effect, measure):** in `agent-kit/team/pm.md`, add a three-item pre-body check for multi-tool permission issues — read each tool's own docs for a fallback that already covers a case, read the repo's live settings and `agent-kit.conf` for what is already protected, and settle open decisions before the body's first apply. Expected effect: fewer post-grooming corrections and one apply instead of two. Measure: for the next three multi-tool permission issues, count orchestrator correction rounds and body applies; target zero corrections and one apply.

### Engineer

**What slowed you down (evidence):** the free-usage limit interrupted the fix round after both edits were on disk, so I re-read them, then re-ran `make test` and `make verify` from scratch (about 11 minutes of the round).
**What nearly went wrong or was blocked:** QA failed F-66-1 because the C10 task measured Antigravity's leading asks before installing them and ran Kiro before the fragment merge, and the record table could have logged CodeBuddy's documented `$` gap as a rule failure; F-66-2 logged the CodeBuddy line overstating #248.
**One proposed change (file, expected effect, measure):** in `agent-kit/templates/human-task.md`, add one sentence to the Steps intro saying a step that measures a rule comes after the step that installs or merges it, and a documented gap gets `gap (<finding>)` in the record table with a note that it is not a failure. Expected effect: task authors order setup first and reviewers stop reading documented gaps as failures, so fewer QA findings like F-66-1. Measure: `tests/test_human_task.py` checks each task's install or merge step precedes its measure step and each `gap (` cell has the note; count findings in group `human-task-c10-coverage` over the next three tasks.

### QA

**What slowed you down (evidence):** The re-check still needed a full read of the 156-line human task and a 285 s `make verify` (1884 tests) for a 2-file, 94-line fix, so `RECHECK=changed` saved little, and F-66-1's order and gap defects meant re-checking every step against C10 and C11 rather than only the diff.
**What nearly went wrong or was blocked:** The Heavy second launch was waived because the free-usage limit blocked a fresh independent agent; the orchestrator ran the Code review in the same session, so no independent reviewer checked the fix (recorded in the `Orchestrator: Ruling` comment).
**One proposed change (file, expected effect, measure):** `agent-kit/procedures/orchestrator-comments.md` - require a `Waiver: heavy-second-qa` line to add `Covered:` and `Gap:` lines naming what the substitute review covered and what it could not, so a waived second launch is visible and bounded; measure by `make settings N=<n>` refusing a waiver without both lines once #218 wires waivers into `make issue-close`, or by a manual 5/5 count on the next five waivers.

## Launch usage

- PM (regroom): active time unknown, tool uses unknown
- Engineer (build): active time unknown, tool uses unknown
- QA (first pass): active time unknown, tool uses unknown
- Engineer (fix): active time unknown, tool uses unknown
- Fix check (fresh subagent): active time unknown, tool uses unknown
- QA (re-check): active time unknown, tool uses unknown
- Heavy second QA launch: blocked twice by the free-usage limit, no work done; the human waived it and the orchestrator ran the Code review in this session
- Engineer, QA and PM (reflections): active time unknown, tool uses unknown

## Files created or modified

Commit `1956233` (21 paths, 626 insertions, 27 deletions):
- `.claude/settings.json`, `opencode.json`, `agent-kit/claude-code/settings.json`, `agent-kit/opencode/opencode.json`, `agent-kit/codebuddy/settings.json`: the make asks.
- `agent-kit/claude-code/START.md`, `agent-kit/opencode/START.md`, `agent-kit/codebuddy/START.md`, `agent-kit/antigravity/START.md`: what the rules allow and which forms ask.
- `agent-kit/kiro/permissions.yaml`, `agent-kit/kiro/PERMISSIONS.md`, `.kiro/agents/kit.json`: the new Kiro artifact and its limits.
- `agent-kit/blueprints.md`, `agent-kit/README.md`, `agent-kit.conf`: the layout line, the blueprint row, `.kiro/*` in `PROTECTED`.
- `_docs/decisions/066-make-option-rules.md`, `_docs/index.md`: the Heavy ADR and its row.
- `_human-tasks/2026-11-25T1634Z-human-task-066-engineer-make-permission-checks.md`: the C10 human task.
- `agent-kit/scripts/check-claims.py`, `tests/test_claims.py`, `tests/test_permissions.py`: the dotted-assignment fix and the CodeBuddy/Kiro models with the C1-C7 tests.

Commit `344396a` (2 paths, 65 insertions, 29 deletions): the C10 human task and the CodeBuddy gap wording.

Unprotected records: `_docs/records/findings/66.json` (F-66-3, F-66-4) and this summary.

## Decisions made by the human

- D-66-1: ask everywhere, never deny.
- D-66-2: add the Kiro permission artifact now; #212 keeps Kiro's steering and setup.
- D-66-3: document the post-target gaps and file two guard follow-ups; the shared guard is unchanged.
- Replace the #66 body with the all-tools Heavy draft (sha256 `8a98470b…`).
- Approve the main commit and the fix commit with `HUMAN_APPROVED=1`.
- On 2026-11-30, waive the fresh, independent Heavy second QA launch because the free-usage limit blocked it twice, and have the orchestrator run the Code review in this session so its notes carry over.

## Mismatches with the spec or design docs

none (the repo has no spec file)

## Commands to validate

- **Test (all):** `make test`: 1884 tests, OK, at `344396a`.
- **Verify:** `make verify`: PASS, 1884 tests, 0 failed; claims check OK; whitespace PASS; weakened tests: 52 assertion lines added, 0 removed.
- `make assert-clean` after QA and after the Code review: PASS; HEAD `344396a`.
- `make findings`: F-66-3 and F-66-4 listed under `quoted-make-option` and `codebuddy-tab-option`.
- `make issue-hash N=66`: body sha256 `8a98470bc13dee3f4cf968364e67031aa007fd4f05b857246043fe09a01f08b5`, owner-authored, matches the recorded hash.
- `make settings N=66`: `QA_FAIL_AT=M`, `QA_SCOPE_STRICT=yes`, `RECHECK=changed`, `HEAVY_SECOND_QA=on`.
- `make check-format KIND=qa N=66 FILE=.scratch/qa-66-codereview-comment.md`: `ok`.

## Proposed AGENTS.md changes

none

## Temporary changes

None to the system and no process started. `.scratch/` held the issue dump, the role drafts and the quoted/tab probe; `make clean-scratch` removed them.

## Interruptions

The free-usage limit interrupted the Engineer's fix round after both edits were on disk (re-read and re-checked, nothing lost) and blocked the fresh second QA launch twice (no work done). The human waived the fresh launch; the orchestrator ran the Code review in this session and posted it with the waiver ruling.

## Unrelated problems noticed but not fixed

- F-66-3 (L, in, C1): quoted make options (`make "-f" …`, `make help "--eval=x"`) bypass the asks in all four text-rule tools.
- F-66-4 (L, in, C2): CodeBuddy allows a tab-separated leading option (`make<TAB>-f …`).
- #248 and #249 are open and unlabelled, waiting for the human's approval.
- C10 is unverified: the human still needs to run the human task file in a real session of each tool.

## Follow-ups for the next session

- The human reviews and pushes the commits on `main`: `1956233`, `344396a`, the findings-log commit and this summary's commit.
- The human runs the C10 human task file and records the result.
- The human decides the kit version bump and the CHANGELOG lines (proposed at the decision point).
- #248 and #249 wait for approval; the next sweep covers F-66-3 and F-66-4.
