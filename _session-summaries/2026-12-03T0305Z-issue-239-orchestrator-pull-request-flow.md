# Issue #239: open a draft pull request at the first push and ready it when the close conditions hold

**Date:** 2026-12-03T03:05Z (UTC)
**Spec version:** none

## What changed and why

A new `make pr-open N=<n> FILE=.scratch/<name>.md` (`agent-kit/scripts/pr-open.sh`, in this repo's `Makefile` and the kit's GitHub module) opens one draft pull request from the pushed session branch over REST. It takes the title from FILE's `Title:` line (D-239-3 q1). It refuses closing keywords, a missing `Refs #<N>`, secrets, the default branch, a detached HEAD, an unpushed branch, and a second open pull request for the branch (D-239-3 q2). `process.md` makes opening and readying the session branch's pull request mechanical steps, says who pushes and when under the cloud push opt-in, and lists the readying conditions and the records-only case; `gate` still covers merges into `main`, labels, waivers and every other push. The Heavy decision record is `_docs/decisions/239-pull-request-flow.md`. PR #247 was itself opened with `make pr-open` and merged by the human at `bd78ced`.

`main` moved while #239 was in review (PR #250, #58's merge-commit gate), so the branch merged `main` in with the human's approval (D-239-5) and recounted the changelog figures. The merged #58 bullet lets an agent make a merge commit after approval, which contradicted #239's "only the human ... merges" and "Refused to every agent: merging" (F-239-5). The human amended C2 and C6 (D-239-6 A) and approved the fix commit (D-239-7), limiting both sentences to merging a pull request into `main`.

**What I learned:** when `main` moves under a branch, the merge itself is not the risk; a new rule on `main` next to the issue's own wording is. QA only found it by reading `main`'s new lines beside the issue's changed sections.

## Reflection

`_docs/records/reflections/239.md`

## Launch usage

- pm: groom with #206, groomed-ahead re-check and revised body (D-239-2), active time unknown, tool uses unknown
- engineer: build #239 (D-239-3, D-239-4) and commit, active time unknown, tool uses unknown
- qa: first launch (PASS at c8e3f2b), active time unknown, tool uses unknown
- engineer: merge `main` (D-239-5) and recount, active time unknown, tool uses unknown
- qa: re-check after the merge (PASS at 36cde6b, F-239-5 logged), about 51 minutes, 45 tool uses
- pm: re-record the hash after the D-239-6 amend, about 2 minutes, 12 tool uses
- engineer: F-239-5 fix (D-239-7), about 82 minutes, 42 tool uses
- qa: re-check after the fix (PASS at 6e98a8b), about 70 minutes, 25 tool uses
- qa: Heavy second launch, two attempts stopped by the human before any output
- qa: Heavy second launch with a checkpoint (PASS at acfeffb), cut off by the usage limit after its four review items and resumed after the reset, 8 tool uses after the resume

## Files created or modified

- `agent-kit/scripts/pr-open.sh` (new), `Makefile`, `agent-kit/templates/Makefile.github.mk`
- `agent-kit/process.md`, `agent-kit/blueprints.md`, `agent-kit/README.md`, `agent-kit/CHANGELOG.md`
- `tests/test_pr_open.py` (new), `tests/test_pull_request_flow.py` (new), `tests/test_issue_wrappers.py`, `tests/fake_gh_rest.py`
- `_docs/decisions/239-pull-request-flow.md` (new), `_docs/index.md`
- `_docs/records/decisions/239.jsonl`, `_docs/records/reflections/239.md`, `_docs/records/findings/239.json` (new)
- `_docs/planning/kit-1.11/issues/filed.md` (#251 and #252 added to the unplaced line)
- This summary

## Decisions made by the human

- D-239-2 q1=A, q2=A: confirmed the revised body after #206 landed.
- D-239-3 (continued choice): title from FILE's `Title:` line; only an open pull request counts as existing.
- D-239-4: approved the off-Files test edits and the protected commit `a7694fd`.
- D-239-5 q1=A: merge `main` into the branch with `HUMAN_APPROVED=1` and recount.
- D-239-6 A: amend C2 and C6 for #58's merge-commit rule (Confirm comment; the PM re-recorded the hash).
- D-239-7 A: approved the fix commit `2c9b583`.
- Merged PR #247 and asked for the unrequested QA artifact to be deleted (done).
- Asked for #251 (label check through a make target) and #252 (resumable launches with a checkpoint file) to be filed; both are unlabelled and unplaced.
- Wants the core 1.11 issues finished before re-evaluating what else goes in.

## Mismatches with the spec or design docs

- No spec file exists (`_docs/specs.md` absent).
- F-239-7: C3 says "a pull request for the branch already exists", while D-239-3 q2 counts only an open one; the human chose the narrower reading.

## Commands to validate

**Verify:** `make verify BASE=origin/main` at `6e98a8b`: FAIL on the pre-existing F-196-1 and F-198-3 only (2020 tests); whitespace PASS; the only weakened-test warning is the approved four-target list in `tests/test_issue_wrappers.py` (D-239-4 q1). CI passed on `acfeffb`. **Assert clean:** passed at `acfeffb`.

## Proposed AGENTS.md changes

None in this issue. The Engineer's reflection proposes naming a REST label check; filed as #251.

## Temporary changes

None. QA's probes and clean copies wrote only under `.scratch/`. `make clean-scratch` runs at the end of the issue.

## Interruptions

- Several launches stopped at the usage limit and were resumed or relaunched.
- The human stopped two Heavy second launches before they produced anything. The third used a checkpoint file (`.scratch/qa-239-heavy-checkpoint.md`), was cut off by the usage limit after all four review items, and finished after the reset with only the comment left. The checkpoint cost about five short writes (about 4 KB).
- That launch edited its checkpoint through the artifact tool, which published its notes as a private artifact nobody asked for; the human had it deleted. Checkpoint briefs now say to use the write tool only.

## Unrelated problems noticed but not fixed

- `gh issue view` (the label check AGENTS.md names) is refused in cloud sessions (GraphQL 403); roles use `gh api` instead (#251).
- QA used `sed -i`, a heredoc and an inline `python3 -c` on `.scratch/` files in two launches, which Command shape forbids; recorded in their reflections.

## Follow-ups for the next session

- Groom #242 (stop kinds), next in the core order; the human labels it.
- Logged Low findings F-239-1 to F-239-4 and F-239-6 to F-239-8 are in `_docs/records/findings/239.json` for the sweep.
- The sweep is due (`make sweep-due`); the human chose to run it after the 1.11 cut.
- Place #251 and #252 at the reevaluation after the core list.
