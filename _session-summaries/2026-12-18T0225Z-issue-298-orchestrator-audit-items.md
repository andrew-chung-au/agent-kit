# Issue #298: Finish #289's audit items: section links, checks 4 and 5, register forms

**Date:** 2026-12-18T02:25Z (UTC)
**Spec version:** none

## What changed and why

- C1 to C7 (96b1cca): nine pinned links name their sections, with their tests; check 4 resolves or refuses the F-287-11 forms (two spaces, wrapped references, `step <n>` under a `Steps` heading, prose-word names that begin a heading); check 5 reads only prose outside fenced code; check-staged.sh and assert-clean.sh carry Doc: lines that check 5 resolves through prose; register cells take `(opening)` and section names with commas or colons, with three `(opening)` rows for the role files' opening sentence; duplication-register cap 400 -> 500 under the issue's Cap reset line.
- QA FAILED on F-298-1 (C5): the Second QA launch pointer was plain text that check 4 did not check.
- Fix round 1 (bbd6c83): the launch limit moved to `procedures/orchestrator-comments.md`, Second QA launch message, linked from Heavy gates by a checked reference; tests/test_orchestrator_comments.py WORD_CAP 638 -> 700 (D-298-1 q1=A); a test that a broken pointer fails. C5 adds 33 words per role.
- QA re-check PASS (7827734176). F-298-2 and F-298-3 logged (L).
- CHANGELOG 1.11 entry and CHANGELOG cap 9900 -> 10100 (f8d2a4a).

**What I learned:** a pointer written in prose looks like a link but is not checked; QA's probe of breaking the target was the test that showed it, and the Engineer's "a link can't fit" claim held only for a link straight to the long target.

## Reflection

`_docs/records/reflections/298.md`

## Launch usage

- Engineer C1 to C7: stopped once at the usage limit and resumed; 114 tool uses in all
- QA first launch (FAIL): 46 tool uses
- Engineer fix round 1: stopped at D-298-1, then at the usage limit, and resumed; about 25 tool uses
- QA re-check: 19 tool uses

## Files created or modified

agent-kit/scripts/check-claims.py, doc-words.py, check-staged.sh and assert-clean.sh (comment lines only); agent-kit/process.md, CHANGELOG.md; agent-kit/procedures/duplication-register.md, orchestrator-comments.md, writing-kit-docs.md; agent-kit/team/pm.md, qa-engineer.md, software-engineer.md; the four tool START.md files; tests/test_claims.py, test_kit_docs.py, test_check_format.py, test_role_definitions.py, test_pull_request_flow.py, test_spec_note_layout.py, test_task_template.py, test_orchestrator_comments.py; records: decisions/298.jsonl, findings/298.json, reflections/298.md.

## Decisions made by the human

- Approved commits 96b1cca, bbd6c83 and f8d2a4a.
- D-298-1 q1=A: raise the test WORD_CAP to 700, adding tests/test_orchestrator_comments.py to scope.
- CHANGELOG entry under 1.11, with the CHANGELOG cap at 10100.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=40c3a56` (fails only on the pre-existing F-196-1 and F-198-3). **Test (one file):** `make test-one T=tests/test_claims.py`.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

The usage limit stopped the Engineer twice (resumed each time). The QA reflection file was replaced by the re-check, so only the re-check's reflection is in the record.

## Unrelated problems noticed but not fixed

- `team/software-engineer.md`:62 (Fix check) still links the role return without its section; outside C1's nine lines.
- The protected-paths draft (`.scratch/protected-draft.md`) is still waiting for the human's decision.

## Follow-ups for the next session

- Close #298 after the pull request merges; then #294 and #288; #300 waits for its label.
