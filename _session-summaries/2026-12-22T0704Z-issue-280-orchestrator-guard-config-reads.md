# Issue #280: The git guard reads git config options as git does

**Date:** 2026-12-22T07:04Z (UTC)
**Spec version:** none

## What changed and why

- Groomed-ahead re-check at a604f41: the bypass still existed, and the PM found two more forms the approved text missed (`--get` turned off by `--no-get`, and git's dashed program `git-config`). The human approved and confirmed the revision, which adds C9 and C10 and lets the CHANGELOG cap rise (body a2d1f865...). The new hash also replaced a tier line the scripts refuse.
- 58df2ca (C1 to C10): a `git config` command naming core.hooksPath gets through only where git reads its options as a read. Options the guard can't place fail closed, so a few harmless reads are refused too; putting `--get` first avoids it. The CHANGELOG 1.11 entry and its cap row (10400 -> 10500) are in the same commit.
- QA PASS (7940137377), one launch at Standard tier: nothing the old guard refused is allowed now, and every option row that made real git write is refused. Assert clean record posted (7940650251).
- F-280-1 (M) and F-280-2 (L) logged; both were there before #280. The human asked to add F-280-1 to #283.

**What I learned:** re-checking an old issue against the code found two more ways through the same rule before the build. An issue groomed before the exact tier line rule needs a new body hash, because the scripts read the first record for a hash.

## Reflection

`_docs/records/reflections/280.md`

## Launch usage

- PM re-check: 51 tool uses
- Engineer: 70 tool uses
- QA: finished during a container restart, usage not reported

## Files created or modified

agent-kit/claude-code/hooks/guard_git.py; tests/test_guard_git.py; agent-kit/CHANGELOG.md; agent-kit/procedures/writing-kit-docs.md (one cap row); records: findings/280.json, reflections/280.md. The #280 issue body (one approved edit).

## Decisions made by the human

- Took #280 off hold; approved and confirmed the body revision.
- Approved commit 58df2ca.
- F-280-1 goes into #283.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=a604f41` (fails only on the pre-existing F-196-1 and F-198-3). **Test (one file):** `make test-one T=tests/test_guard_git.py`. Blocked forms are tested as text only, never run.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

A container restart after QA finished; its posted comment and draft were read, and Assert clean passed with HEAD unmoved.

## Unrelated problems noticed but not fixed

- F-264-19, which #280 fixes, is still in `_docs/records/findings/264.json`; the next sweep can drop it.
- F-219-7 (Impact M) and the refusal-traceback and wording groups are follow-up candidates.
- The protected-paths draft (`.scratch/protected-draft.md`) is still waiting for the human's decision; #226 covers a similar question.

## Follow-ups for the next session

- Close #280 after the pull request merges.
- #283 next: the human reads the revised text and labels it. Then #273.
