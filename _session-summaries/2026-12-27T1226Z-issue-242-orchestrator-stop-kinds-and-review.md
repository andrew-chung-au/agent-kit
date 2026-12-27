# Issue #242: Stop only where git can't roll it back, and review continued points at every stop

**Date:** 2026-12-27T12:26Z (UTC)
**Spec version:** none

## What changed and why

- #286 was merged first (#318) and closed with `make issue-close`.
- 0ec406c (C1 to C16): a decision point stops only when a revert on the issue's branch can't undo it. `choice`, `docs`, `files` and an Impact L `body` point continue. Every stop opens with a review of the continued points, where silence approves. `DECISION_BUDGET` goes from 3 to 5. `make decisions`, `make check-format` and `make next` follow the new rules.
- The first QA launch failed it on F-242-1 (8117956324): `team/pm.md` told the PM to record a rejected body edit as clean. 6b61754 names both answers.
- Heavy tier: the fix check found nothing, the QA re-check passed (8119870472), and a fresh second launch passed (8120272349). Assert clean: 8119290196, 8119879527, and one after the second launch.
- Until #258 lands, a commit of any protected path still waits for the human (D-242-2).

**What I learned:** `make next` reads the Confirm comment's hash only from a `Body sha256:` line; one that said `New hash:` had to be posted again (8109149069).

## Reflection

`_docs/records/reflections/242.md`

## Launch usage

- PM re-check at 727bd42: 43 tool uses in total with the earlier re-check's follow-up; the active time is unknown, because the figure includes a long wait for a permission prompt
- Engineer, build: 224 tool uses; cut once by a usage limit and resumed; active time unknown for the same reason
- QA first launch: tool uses unknown, about 20 minutes
- Engineer, fix round: 50 tool uses, about 11 minutes
- Fix check: 23 tool uses, under 1 minute
- QA re-check: 53 tool uses, about 20 minutes
- QA second launch: 82 tool uses, about 21 minutes

## Files created or modified

agent-kit/process.md, customizing.md, CHANGELOG.md; agent-kit/procedures/: asking-the-human.md, formats.md, orchestrator-comments.md, writing-kit-docs.md (three cap rows); agent-kit/team/: pm.md, software-engineer.md; agent-kit/scripts/: decisions.py, check-format.py, next.py, settings.py; agent-kit/templates/: Makefile.mk, agent-kit.conf.template; Makefile; six files in tests/; _docs/decisions/242-stop-kinds.md, _docs/index.md; records: decisions/242.jsonl, findings/242.json, reflections/242.md.

## Decisions made by the human

- Approved commit 0ec406c with three cap raises: `process.md` 8100, `procedures/formats.md` 2300, `CHANGELOG.md` 11500.
- Approved the commit of the F-242-1 fix, and then the second QA launch and the pull request, once the re-check passed.
- Asked for a handover to Kiro, then dropped it: the work stays here for now, and they may switch later.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=727bd42`: PASS WITH WARNINGS, 2558 tests, 0 failures, 1 skipped; 22 rewritten assertions that pinned the old rules. **Test (one file):** `make test-one T=tests/test_decisions.py`, and the same for test_check_format.py and test_next.py.

## Proposed AGENTS.md changes

- **Branching** still says "commit directly to `main`" (F-242-10). Read literally, that switches the `docs` and `files` kinds off in this repository. Proposed: the template's line, one branch per issue or the session's `claude/...` branch. #242's C14 keeps `AGENTS.md` out of this issue, so it goes to #258, which changes `AGENTS.md` anyway.

## Temporary changes

none

## Interruptions

- A usage limit stopped the Engineer early in the build. The tree was checked first, and the same agent was resumed.
- The container restarted after the first QA launch; its report had already arrived.

## Unrelated problems noticed but not fixed

- Every push runs the full tests in its hook, and QA then runs them again on the same commit; three of the reflections name it. The human declined an issue about test time on 2026-12-26, so none is proposed.
- F-242-7: the `RECHECK=changed` wording in `qa-engineer.md` contradicts itself.
- For the next sweep: this issue carries F-204-2, F-204-5 and F-204-8. `make sweep-due` says a sweep is due: none is recorded.

## Follow-ups for the next session

- Close #242 after the pull request merges, and mark F-204-8 carried in the Close comment.
- Then #258: a PM re-check first. Propose adding F-242-2, F-242-3, F-242-4 and F-242-10 to it; the human confirms the text.
- After it: #269, #316, #317. The last two wait for the human's `approved` label.
- From the merge on, #242's rules apply: open every message at a stop with the review block, copied from `make decisions`.
