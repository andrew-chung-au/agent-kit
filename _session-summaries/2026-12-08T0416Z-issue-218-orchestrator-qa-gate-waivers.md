# Issue #218: let make issue-close accept a recorded waiver of the Heavy second QA launch or the QA re-check

**Date:** 2026-12-08T04:16Z (UTC)
**Spec version:** none

## What changed and why

`make issue-close` now accepts a QA gate waiver the human has recorded: an owner `Orchestrator: Ruling` comment with a `Waiver: <gate> - <reason>` line (#197), read only for the gates the project's `WAIVABLE_GATES` lists, and only when the Close comment names it with `Waived: <gate>`. The Heavy second-QA gate follows the effective tier #219 resolves (label or approved proposal). At least one owner QA PASS is always required, and the labels, hash, tier resolution and #257 close checks are never waivable.
- Work commit `63f7673` (9 files): `agent-kit/scripts/issue-close.sh`, its tests, `process.md`, `customizing.md`, `orchestrator-comments.md`, the decision record and index row, the 1.11 CHANGELOG entry.
- Both Heavy QA launches passed: the full check at `63f7673` (0 fail / 2 log) and the fresh second launch, Code review only, at `d464afa` (0 fail / 0 log). Records follow in `d464afa` and `b10d991`.
- Two Low findings are logged in `_docs/records/findings/218.json` and not fixed on this branch: F-218-2 (a CRLF `Waived:` line keeps its carriage return) and F-218-1 (the Definition of done sentence still says "for Heavy, both launches").

**What I learned:** the waiver only needed a reader, not a new parser: reusing #197's `read_rulings` for the Ruling comment and #219's conditional settings import kept the script one code path, and the only new work was the bridge from `Waived:` back to the gate it excuses.

## Reflection

`_docs/records/reflections/218.md`

## Launch usage

The completion notifications in this session give no active-time or tool-use figure, so each reads `unknown`.
- PM, re-groom of #218: unknown
- PM, re-check after 33 main commits: unknown
- Engineer, implement C1-C7: unknown
- Engineer, commit and posting the Engineer comment: unknown
- QA, first launch at `63f7673`: unknown
- QA, Heavy second launch (first attempt stopped on the free usage limit, rerun fresh after the reset): unknown

## Files created or modified

- `agent-kit/scripts/issue-close.sh`, `tests/test_issue_close.py` (commit `63f7673`)
- `agent-kit/process.md`, `agent-kit/customizing.md`, `agent-kit/procedures/orchestrator-comments.md`, `agent-kit/CHANGELOG.md`, `tests/test_orchestrator_comments.py` (`WORD_CAP` 450 to 480) (`63f7673`)
- `_docs/decisions/218-qa-gate-waivers.md`, `_docs/index.md` (`63f7673`)
- `_docs/records/reflections/218.md` (`d464afa`, `b10d991`)
- `_docs/records/findings/218.json` (step 8, on the branch before the pull request is readied)

## Decisions made by the human

- Re-groomed body confirmed, `Body sha256: c9b78ba4cf946487df3c5fd911f665bd9627832645f3cf930ae5d1efcd8d1d20`; effective tier Heavy from the PM proposal.
- `CLOSE_UNPROVEN_TIER=refuse`; `WAIVABLE_GATES=heavy-second-qa,qa-recheck`; #257's close checks stay unwaivable.
- The protected work commit approved after review of the exact staged diff; `WORD_CAP` from 450 to 480 approved with it.
- Both findings logged and closed with #218: the fixes (F-218-2, and F-218-1 with `tests/test_heavy_gates.py`) go under a different branch, not this one.
- The sweep waits until after #218 closes.

## Mismatches with the spec or design docs

none

## Commands to validate

- **Test (all):** `make test`
- **Verify:** `make verify`
- **Assert clean:** `make assert-clean`

## Proposed AGENTS.md changes

none

## Temporary changes

none. QA's probe harness and CRLF re-probe live in `.scratch/` (git-ignored), and its throwaway repositories removed themselves; nothing is left running.

## Interruptions

- The Heavy second QA launch and a PM launch before it stopped on the free usage limit. The second launch was rerun as a fresh launch, never a resume, after the limit reset, and passed at `d464afa`; the PM re-check was rerun the same way.
- The clean-clone merge needed `--no-ff` (the branch carries three commits over a newer `origin/main`), so the sandbox branch was merged, never rebased or cherry-picked, to keep the commits the QA PASS comments name.

## Unrelated problems noticed but not fixed

none beyond the two logged findings. F-218-1's pinning test `tests/test_heavy_gates.py` sits outside this issue's Files list, which is why the sentence was left for a follow-up.

## Follow-ups for the next session

- Fix F-218-2 on a new branch: strip a trailing carriage return in `waived_gates`, add a mixed-ending Close-comment case, then QA.
- Fix F-218-1 with F-218-2 or after it: update the Definition of done sentence and its assertion in `tests/test_heavy_gates.py`.
- Run the sweep after #218 closes; `make findings` lists F-218-1 under `definition-of-done-waiver` and F-218-2 under `waived-line-crlf`.
- Decide whether the PM files those two follow-ups as issues (unlabelled until approved).
