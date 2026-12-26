# Issue #310: The git guard refuses `git for-each-repo` and an in-command `help.autocorrect`

**Date:** 2026-12-26T04:13Z (UTC)
**Spec version:** none

## What changed and why

- #273 was merged first (#314) and its Close record posted (comment 8062582208). GitHub had already closed the issue at the merge, because the message of 622e1a5 starts with "Fix #273", a closing keyword. `make issue-close` therefore never ran; its conditions were checked by hand and all held.
- #310 was re-checked at 7de9f93. The human approved the revised text (body e849bb43...), which corrects two claims in C1, takes over #273's rule on what fails the issue, and adds C8 (nothing refused today is allowed).
- 2a718e6 (C1 to C8): the guard refuses `git for-each-repo` outright and `help.autocorrect` set with `-c` or `--config-env`, each with its own message, in the parsed check and the raw scan. Known gaps names a command given to git as one string, `help.autocorrect` set outside the command, and `git lfs push`. The decision record is `_docs/decisions/310-guard-for-each-repo-autocorrect.md`.
- Heavy tier: the first QA launch passed (8083925167), and a fresh second launch passed (8084277365). Assert clean: 8083929354 and 8084280923. No fix round.

**What I learned:** with #273's rule on what fails the issue in the text from the start, both QA launches passed first time.

## Reflection

`_docs/records/reflections/310.md`

## Launch usage

- PM re-check: 48 tool uses, about 6 minutes
- PM hash record: 8 tool uses
- Engineer: 80 tool uses
- QA first launch: 59 tool uses
- QA second launch: 60 tool uses, about 20 minutes

Active time for the other launches: unknown. The tool's figure includes waits.

## Files created or modified

agent-kit/claude-code/hooks/guard_git.py; tests/test_guard_git.py; agent-kit/CHANGELOG.md; agent-kit/procedures/writing-kit-docs.md (one cap row); _docs/decisions/310-guard-for-each-repo-autocorrect.md, _docs/index.md; records: findings/310.json, reflections/310.md. On GitHub: the body of #310 (approved edit).

## Decisions made by the human

- D-310-1 to D-310-3 (2026-12-22): refuse `for-each-repo` outright; refuse an in-command `help.autocorrect`; name `git lfs push` as a known gap.
- Approved the re-checked text and labelled the issue.
- Approved commit 2a718e6, with the CHANGELOG cap at 11000.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=7de9f93`: PASS, 2523 tests, 0 failures, 1 skipped. **Test (one file):** `make test-one T=tests/test_guard_git.py`. Blocked forms are tested as text only, never run as commands.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

Worker restarts between steps; the state was checked again before going on.

## Unrelated problems noticed but not fixed

- Commit messages aren't checked for closing keywords, though `make pr-open` checks the pull request's text. A commit message with "Fix #N" closes the issue at the merge, before the Close record and `make issue-close`. A small kit issue to propose.
- `make next` doesn't read ship rulings or amends (from #273), another small kit issue to propose.
- The QA reflections propose breaking each changed branch in a comparison in turn, and one shared old-against-new guard comparison instead of one written per issue.
- The first QA launch used `sed -i` once on its own scratch file, which AGENTS.md forbids. No tracked file was touched.
- `make sweep-due` says a sweep is due: none is recorded.

## Follow-ups for the next session

- Close #310 after the pull request merges.
- #286 is next in the 1.11 order. It is still a stub, so the PM grooms it first; F-310-1 (Low) asks for one docstring line there. Then #272 and #279.
