# Issue #273: The git guard reads a commit message in a heredoc as data

**Date:** 2026-12-25T06:59Z (UTC)
**Spec version:** none

## What changed and why

- A commit message written as a heredoc may now name what the guard refuses, in two forms: `git commit -F - <<'EOF'` and `git commit -m "$(cat <<'EOF' ... )"`. Every other heredoc body is still read as commands, now also as its own text, so an apostrophe in it hides less than before.
- Code commits: 3513cf6 (build), cd79bbe (fix round 1: F-273-1, F-273-2), 622e1a5 and 2af4060 (round 2: F-273-4, F-273-5, D-273-6), 939ee69 (round 3: F-273-6, F-273-8, Known gaps). babddc6 merges main after #311.
- The criteria were amended three times after QA findings, each confirmed by the human: C3 and C7 (comment 8019405742), the heredoc limit (8048717471), and one simple rule in place of both limits (8051192188). A text the guard lets through now fails the issue only as a listed or tested case, or when the guard before #273 refused it.
- QA passed at 939ee69 (8028955416). The Heavy second launch failed on F-273-10 and F-273-11, then F-273-14, then F-273-15, all holes older than this issue, and passed at 6ed42ca (8059056842) with no new finding. Assert clean: 8059064231.
- #313 was filed for the leftover holes. It is unlabelled and parked until after 1.11.

**What I learned:** a criterion that promises more than the code ever did can't be passed by fixing findings one at a time. For a change to a guard, "no worse than before, plus the listed cases" can be tested; "always blocked" can't.

## Reflection

`_docs/records/reflections/273.md`

## Launch usage

Figures for launches before the last amend were not kept.

- PM groom, re-check, first two amends and #313: unknown
- Engineer build and three fix rounds: unknown
- QA launches before the last one: unknown
- PM, simple rule and #313 update: 53 tool uses, about 17 minutes
- PM, hash record: 12 tool uses, under a minute
- QA second launch, last run: 95 tool uses, about 2 h 25 min (most of it comparisons, the push's test run and Verify)

## Files created or modified

agent-kit/claude-code/hooks/guard_git.py; tests/test_guard_git.py; agent-kit/CHANGELOG.md; agent-kit/procedures/writing-kit-docs.md (one cap row); _docs/decisions/273-guard-heredoc-messages.md, _docs/index.md; _docs/planning/kit-1.11/issues/filed.md; records: decisions/273.jsonl, decisions/310.jsonl, findings/273.json, reflections/273.md, 310.md and 313.md. On GitHub: the bodies of #273 and #313, and one Out of scope line in #286.

## Decisions made by the human

- D-273-1 to D-273-6, recorded in `_docs/records/decisions/273.jsonl`.
- Shipped F-273-10 and F-273-11 (Ruling 8037563711), then F-273-14 (Ruling 8038387736), to #313.
- Approved the three amends. Before the second and third they were shown the kit's rule against an amend that weakens a security limit, and judged each within it.
- Approved each code commit's diff.

## Mismatches with the spec or design docs

The Decision record file still says "C3's limit". The issue's Design section says that now means the simple rule.

## Commands to validate

**Verify:** `make verify BASE=bf1fae2`: PASS WITH WARNINGS, 2519 tests, 0 failures; the warning is the three removed assertions C8 lists. **Test (one file):** `make test-one T=tests/test_guard_git.py`. Blocked forms are tested as text only, never run as commands.

## Proposed AGENTS.md changes

none

## Temporary changes

none left in place

## Interruptions

- Usage limits stopped an Engineer launch, which was resumed, and a second QA launch, which was started again fresh; its scratch files (`.scratch/qa3s_*`) were not used.
- Worker restarts: the state was checked again before going on.

## Unrelated problems noticed but not fixed

- `make next` doesn't read ship rulings or amends, so for this issue it reported order breaches and an open finding after the human had ruled. QA was launched on the human's ruling. A kit fix to propose.
- The installed `.githooks/pre-push` is older than `agent-kit/githooks/pre-push`; `make hooks` would update it, with the human's approval.
- F-196-1 and F-198-3 are fixed by #311 and wait for the next sweep to rule them closed.
- `make sweep-due` says a sweep is due: none is recorded.
- F-219-7 (Impact M) and the refusal-traceback and wording groups are still follow-up candidates.

## Follow-ups for the next session

- Close #273 after the pull request merges.
- #310 is next in the 1.11 order: re-check it against the merged guard, then the human labels it. Then #286, #272 and #279.
- #313: re-check after 1.11. Its Base line says it lands before #279, but the agreed order puts it after.
