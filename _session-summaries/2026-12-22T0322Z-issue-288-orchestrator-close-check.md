# Issue #288: Check the Close comment before posting with make check-format KIND=close

**Date:** 2026-12-22T03:22Z (UTC)
**Spec version:** none

## What changed and why

- Groomed-ahead re-check: six Files-list paths had changed since grooming at 663f56b. The PM named #294's real module functions, fixed the import constraint and added `Cap reset: none`; the human approved and confirmed (stored hash 72d7235d...).
- 5725465 (C1 to C7): `make check-format KIND=close N=<n> FILE=<file>` names each bad line of a Close draft, then applies `make issue-close`'s comment rules through `scripts/issue_record.py`, which is unchanged. D-288-3 q1=A, q2=A.
- QA FAILED on F-288-1 (C4): the kind printed `ok` for a CRLF draft the close gate refuses as posted. F-288-2 (L) logged.
- 6f18005 (fix round 1): the draft is checked as its exact text, and a Close line holding a carriage return is refused.
- QA re-check PASS (7935033055). Assert clean records posted after both launches.
- 8c89c11: CHANGELOG 1.11 entry, inside the 10300 cap.
- 65914dc also removes F-294-5 from #294's findings log: it was fixed in e458327 and logged as open by mistake.

**What I learned:** a checker must read the exact text that gets posted; normalising line endings first made it pass drafts the gate refuses. The findings log holds unfixed findings only, so drop one when its fix lands in the same issue.

## Reflection

`_docs/records/reflections/288.md`

## Launch usage

- PM re-check and hash record: 22 tool uses for the re-check
- Engineer build: 69 tool uses; fix round: stopped before its hand-back, usage not reported
- QA first launch: 64; QA re-check: 50

## Files created or modified

agent-kit/scripts/check-format.py; agent-kit/templates/Makefile.mk; Makefile; agent-kit/procedures/formats.md, orchestrator-comments.md; agent-kit/CHANGELOG.md; tests/test_check_format.py; records: decisions/288.jsonl, findings/288.json, findings/294.json, reflections/288.md. The #288 issue body (one approved edit).

## Decisions made by the human

- Start #288 after #294; approved and confirmed the body revision.
- D-288-3 q1=A, q2=A.
- Approved commits 5725465, 6f18005 and 8c89c11.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=3a615d5` (fails only on the pre-existing F-196-1 and F-198-3). **Test (one file):** `make test-one T=tests/test_check_format.py`.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

The human stopped the Engineer during the fix round, before its hand-back. The orchestrator read the staged diff and ran the two covering test files; the human approved the commit, and the QA re-check ran full Verify. Several container or worker restarts.

## Unrelated problems noticed but not fixed

- `make test` runs one file at a time. All 88 files also pass when run three at a time (apart from the two known failures), which could shorten Verify.
- `make findings` suggests drafting one issue for refusal-traceback (6 open) and one for wording (5 open).
- F-219-7 (Impact M) is a follow-up candidate.
- The protected-paths draft (`.scratch/protected-draft.md`) is still waiting for the human's decision.

## Follow-ups for the next session

- Close #288 after the pull request merges. #300 waits for its label.
