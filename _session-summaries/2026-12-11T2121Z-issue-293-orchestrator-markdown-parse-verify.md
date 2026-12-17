# Issue #293: Markdown-parse fixes for the kit-docs checks, and Verify's untracked-file and HEAD-base gaps

**Date:** 2026-12-11T21:21Z (UTC)
**Spec version:** none

## What changed and why

- C1 to C8 (1fe21d6): `check-claims.py` and `doc-words.py` refuse a malformed Reads list line, a second `**Reads**` label and a bad script `Doc:` line; the cap check reads escapes and GFM tables as rendered; repo-only `make test-one`.
- C9, C10 (2e91eec; folded into the body by the #18 session, confirmed by the human): `verify.sh` checks untracked, non-ignored files, and a HEAD base warns (at best PASS WITH WARNINGS). The new gate found that round 1's Verify had passed only because `tests/test_make_test_one.py` was still untracked; its skip guard was removed.
- QA FAIL on F-293-1 (verify.md out of date); the human added verify.md to Files (D-293-3); fixed in afd46e2; QA re-check PASS.
- Decision point (f020359): AGENTS.md Test (one file) line, the CHANGELOG 1.11 entry, and the CHANGELOG cap raised 9300 -> 9500 (#293 plus #18's entry passed 9300).
- Merged main (#296) into the branch with no conflicts; PR #297 merged as 4dea29e.

**What I learned:** a gate that skips untracked files lets a fix pass its own Verify; C9 caught this on its first run.

## Reflection

`_docs/records/reflections/293.md`

## Launch usage

- Engineer round 1 (C1 to C8): unknown (before this summary's context)
- Engineer round 2 (C9, C10): 61m, 61 tool uses
- QA first launch: 1038m (includes a usage-limit stop and resume), 62 tool uses
- Engineer fix round 1 (F-293-1): 399m, 35 tool uses
- QA re-check: 299m, 53 tool uses
- PM, fold F-293-2 into #289: 240m, 37 tool uses

## Files created or modified

agent-kit/scripts/check-claims.py, doc-words.py, verify.sh, lib.sh; agent-kit/procedures/writing-kit-docs.md, verify.md; agent-kit/CHANGELOG.md; AGENTS.md; Makefile; tests/test_claims.py, test_kit_docs.py, test_gate_verify.py, test_make_test_one.py; records: _docs/records/decisions/293.jsonl, findings/293.json, reflections/293.md, reflections/289.md.

## Decisions made by the human

- D-293-1 refuse, D-293-2 keep C5 and C8 (grooming).
- C9 and C10 folded in by the #18 session: confirmed.
- D-293-3: add verify.md to Files and fix F-293-1 in this issue.
- AGENTS.md test-one line: approved. CHANGELOG entry: add. F-293-5: log. F-293-2 (Critical, pre-existing): fold into #289 (now C9 there, body hash 2475f3e8…).

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify` (fails only on the pre-existing F-196-1 and F-198-3). **Test (one file):** `make test-one T=tests/test_gate_verify.py`.

## Proposed AGENTS.md changes

none beyond the approved Test (one file) line.

## Temporary changes

none

## Interruptions

The first QA launch stopped at the usage limit before writing anything; it was resumed with SendMessage and ran once in full. Several worker restarts; each time the staged set was re-checked before continuing.

## Unrelated problems noticed but not fixed

- `procedures/permission-review.md` (525 words, from #18) has no cap-table row; noted in F-293-5's recommendation.
- `make check-format` has no kind for a PM hash-record comment.

## Follow-ups for the next session

- Human confirms #289's new C9 before #289 starts; order stays #293, #289, #294.
- Protected-paths draft (`.scratch/protected-draft.md`): awaiting the human's decision, including whether `team/` stays protected.
- D-287-7 answer on #219 not yet posted; #283 and #273 await labels; #280 held.
