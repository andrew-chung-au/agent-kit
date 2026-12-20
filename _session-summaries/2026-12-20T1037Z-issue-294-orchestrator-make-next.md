# Issue #294: make next, a read-only advisor for an issue's next allowed step

**Date:** 2026-12-20T10:37Z (UTC)
**Spec version:** none

## What changed and why

- Groomed-ahead re-check: four Files-list paths had changed since grooming at 8709cd9. The PM revised C4, C9, the Files list and added a `Cap reset:` line; the human approved and confirmed (37dd6160...).
- D-294-3 (Engineer stop before building): q1=A raise tests/test_orchestrator_comments.py WORD_CAP; q2=A one test_issue_close.py test reads the shared module; q3=A amend C9 to drop installed-files.txt. The PM amended C9; the human approved and confirmed (8a5f2b35...).
- D-294-5 (stop): q1=A two more tests read issue_record.py; q2=A test_issue_wrappers.py expects `next`. D-294-4 (continue): q1=A, the hash check gates states up to the Close comment.
- e2c1d52: scripts/next.py, the shared scripts/issue_record.py (issue-close.sh imports it), the `next` target, the Assert clean record layout, process.md pointers, blueprints.md rows, the Decision record `_docs/decisions/294-next-step-advisor.md`, tests.
- First QA FAIL on F-294-1 (a discarded verdict still counted after its re-run); fix ae88f47 with the `discarded-verdict-counted` state; QA re-check PASS (7883838035); fresh second launch PASS (7884226293). Assert clean records posted after each launch.
- e458327: CHANGELOG 1.11 entry, README scripts line (F-294-5), CHANGELOG cap 10100 -> 10300.

**What I learned:** GitHub normalises an issue body on PATCH (a trailing newline, once an extra blank line), so record the hash `make issue-hash` reads after the edit, not a precomputed one. Tests that read a script's own source pin its layout; a refactor needs them named in Files.

## Reflection

`_docs/records/reflections/294.md`

## Launch usage

- PM re-check, two amends and three hash records: about 50 tool uses
- Engineer: build (two stops), fix round (one usage-limit stop): about 140 tool uses
- QA first launch: 51; QA re-check: 15; QA second launch: 48

## Files created or modified

agent-kit/scripts/next.py, issue_record.py, issue-close.sh; agent-kit/templates/Makefile.github.mk; Makefile; agent-kit/process.md, blueprints.md, README.md, CHANGELOG.md; agent-kit/procedures/orchestrator-comments.md, writing-kit-docs.md; tests/test_next.py, test_issue_close.py, test_orchestrator_comments.py, test_kit_docs.py, test_check_format.py, test_issue_wrappers.py; _docs/decisions/294-next-step-advisor.md, _docs/index.md; records: decisions/294.jsonl, findings/294.json, reflections/294.md. The #294 issue body (two approved edits).

## Decisions made by the human

- Start #294 after #219; approved and confirmed both body revisions.
- D-294-3 q1=A q2=A q3=A; D-294-5 q1=A q2=A; D-294-4 q1=A.
- Approved commits e2c1d52, ae88f47 and e458327 (CHANGELOG with the README fix for F-294-5).

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=d18ccae` (fails only on the pre-existing F-196-1 and F-198-3). **Test (one file):** `make test-one T=tests/test_next.py`. **Advisor:** `make next N=294`.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

The weekly usage limit stopped the Engineer during the fix round (resumed after the reset). One worker restart earlier in the session.

## Unrelated problems noticed but not fixed

- The second QA launch's reflection file was named `-qa-2nd`; `make next` recognises only `-qa`, so name every QA launch's reflection `reflection-<issue>-qa.md` (QA's reflection proposal).
- The protected-paths draft (`.scratch/protected-draft.md`) is still waiting for the human's decision.
- F-219-7 (Impact M) and the refusal-traceback group (5 open, `make findings` says draft one issue) are follow-up candidates.

## Follow-ups for the next session

- Close #294 after the pull request merges; then #288; #300 waits for its label.
