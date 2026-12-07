# Issue #264: refuse git and gh commands behind shell keywords, wrappers, ANSI-C quoting or a path in the shared git guard

**Date:** 2026-12-07T02:25Z (UTC)
**Spec version:** none

## What changed and why

The shared git guard (`agent-kit/claude-code/hooks/guard_git.py`) now finds git and gh commands behind shell keywords, wrappers, ANSI-C and locale quoting, glued and leading redirections, command substitution and a path, and its raw scan matches a path before git or gh and `git commit -n` in one command. Heavy tier: seven fix rounds after the first QA chain.
- Fixes 1 to 5 closed the comment-drop bypass class (F-264-1, -5, -7, -10, -11, -12's plain forms): openers that make bash read `#` as text, a reading that drops no comments (D-264-9 B), and a whole-text raw scan after a quote in a kept comment (D-264-10 B, D-264-11 A).
- Fixes 6 and 7 made the raw scan and the parsed checks linear, so crafted large commands can't push the hook toward a timeout (the human's choices B and A), with equivalence proved old against new.
- Both QA launches passed at 21622ad: the full re-check (QA 6) and the fresh Heavy second launch with code review.

**What I learned:** a guard that pairs quotes or drops comments differently from bash keeps leaking through one more form per round; the structural fixes (read it every way, fail closed) ended the series where targeted ones didn't.

## Reflection

`_docs/records/reflections/264.md`

## Launch usage

This summary covers the whole #264 run; launches before the session's context compaction aren't in this session's notifications and read `unknown`.
- Engineer, #264 fixes 1 to 4, QA 1 to 5, first second QA: unknown (before compaction)
- Engineer, #264 fix 5: 9512 s active, 77 tool uses
- Engineer, #264 fix 6: 1752 s active, 74 tool uses
- Engineer, #264 fix 7: 1722 s active, 81 tool uses (stopped on the usage limit), then 46 s, 1 tool use on resume
- QA, #264 full re-check of fixes 5 to 7: unknown
- QA, #264 Heavy second launch: 1434 s active, 48 tool uses
- PM, file #277 (README update): 3358 s active, 24 tool uses
- PM, draft the reviewer's map for #244: 200 s active, 36 tool uses
- PM, split the reviewer's map into #278: 611 s active, 43 tool uses
- PM, draft #267's context-management section: unknown before the usage-limit stop, then 231 s active, 27 tool uses

## Files created or modified

- `agent-kit/claude-code/hooks/guard_git.py`, `tests/test_guard_git.py`, `agent-kit/CHANGELOG.md` (the #264 change, commits through 21622ad)
- `_docs/records/decisions/264.jsonl`, `_docs/records/reflections/264.md`, `_docs/records/findings/264.json`
- `_docs/planning/kit-1.11/issues/filed.md` (#276, #277, #278 placed; #273, #245 and #267 rows updated)

## Decisions made by the human

- D-264-8 A (C11 amended for `true&>x gh pr merge 5`); option A for F-264-7 (fix 3).
- D-264-9 B (fix 4: a no-drop reading; C11 amended so a comment naming a forbidden command is a documented over-refusal).
- D-264-10 B (fix 5 for F-264-12); D-264-11 A (whole-text raw scan only when the no-drop reading parses), and fix 5's new over-refusals accepted.
- Fix 6 (B: bound the raw scan's cost before QA) and fix 7 (A: share the per-command analysis); fix 7's two remaining cost findings logged, not fixed.
- Every protected commit approved after review of the exact staged diff.
- Outside #264: a quick top-level README update (#277) next after #264; the reviewer's map split out of #244 into #278 (D-244-2 b); #267 gains a context-management review (D-267-1 a).

## Mismatches with the spec or design docs

none

## Commands to validate

- **Test (all):** `make test`
- **Verify:** `make verify BASE=90bcbf7` (fails only on the pre-existing F-196-1 and F-198-3)
- **Assert clean:** `make assert-clean`

## Proposed AGENTS.md changes

none

## Temporary changes

none. Every probe ran in throwaway folders under `.scratch/` that the scripts removed; no background process is left running.

## Interruptions

- The fix 7 Engineer and the #267 PM stopped on the human's usage limit. Both were resumed from their saved transcripts after the reset; the fix 7 staged diff was checked byte for byte against the Engineer's patch before the human approved it.
- One protected commit (fix 5) was first refused by Claude Code's auto-mode check; the human approved again in words and it then ran.
- Rule slips reported by roles: the re-check QA called the Artifact tool once (refused, nothing published); the second QA ran one inline `python3 -c` and one `ls` outside the folder, both read-only.

## Unrelated problems noticed but not fixed

- F-264-18 (git under another name or a command-line alias skips the hooks) and F-264-19 (`git config core.hooksPath <x> --get` is read as a read-only call): plain one-command bypasses older than #264, logged at impact M.

## Follow-ups for the next session

- The human to decide whether the PM files follow-up issues for F-264-18 (with F-264-17, -20, -21) and F-264-19, and one cost issue for F-264-14, -15, -16 and -22.
- Add F-264-9 and F-264-12's quoted-word forms to #273's scope.
- #269 grooming edits (drop C17; add C18, C19, C20); the PM edits #264's C11 body text per D-264-9 if the human wants it.
- After the human merges #274: close #264 and stop watching the PR. Then #277 (needs approval), #273 and onward.
