# Issue #300: Dev container recipes take the host's time zone, with UTC as the fallback

**Date:** 2026-12-22T04:57Z (UTC)
**Spec version:** none

## What changed and why

- The issue was filed groomed on 2026-12-16 with no recorded hash. The PM checked it at 078d5e0 and found that C4's README note and the CHANGELOG entry didn't fit under two word caps. The human approved and confirmed an edit to two Constraints lines (body 99a0f33d...).
- fcd9cc6 (C1 to C5): both recipes set `"TZ": "${localEnv:TZ:UTC}"` in `containerEnv`; the sandbox README says how it works, including macOS and a project's own fallback; the recipe test pins the value; the README's cap goes from 1700 to 1800.
- QA PASS with no findings (7936869406), one launch at Standard tier. Assert clean record posted (7936880395).
- 2142295: CHANGELOG 1.11 entry in a new **Environments** group; CHANGELOG cap 10300 -> 10400.

**What I learned:** checking word caps against the text a criterion requires, before the build, avoided a stop in the middle of the issue like D-298-1 and D-294-3.

## Reflection

`_docs/records/reflections/300.md`

## Launch usage

- PM check and hash record: 39 tool uses
- Engineer: 50 tool uses
- QA: 47 tool uses

## Files created or modified

agent-kit/environments/local-sandbox/devcontainer.json, compose/devcontainer.json, README.md; agent-kit/procedures/writing-kit-docs.md (two cap rows); agent-kit/CHANGELOG.md; tests/test_reference_recipe.py; records: reflections/300.md. The #300 issue body (one approved edit).

## Decisions made by the human

- Approved #300, then approved and confirmed the word cap edit.
- Approved commits fcd9cc6 and 2142295.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=078d5e0` (fails only on the pre-existing F-196-1 and F-198-3). **Test (one file):** `make test-one T=tests/test_reference_recipe.py`. Not verified: that the host's `TZ` reaches a running container; the human's next rebuild shows it.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

One worker restart between the CHANGELOG entry and its cap row; the tree was checked and the edit finished.

## Unrelated problems noticed but not fixed

- F-219-7 (Impact M) and the refusal-traceback and wording groups are follow-up candidates.
- The protected-paths draft (`.scratch/protected-draft.md`) is still waiting for the human's decision; #226 covers a similar question.

## Follow-ups for the next session

- Close #300 after the pull request merges.
- The human adds the same `TZ` line, with their own fallback, to this repo's `.devcontainer/devcontainer.json` from the clean clone.
- Next in the 1.11 order: #280 (on hold), then #283 (waits for its label), then #273.
