# Planning: handover from the Claude Code orchestrator to Kiro, in the middle of #258

**Date:** 2026-12-28T15:20Z (UTC)
**Spec version:** none

Read this, then `AGENTS.md`, `agent-kit/process.md` and `agent-kit/team/`. The kit lives at `agent-kit/`, not `_docs/agent-kit/`. Nothing is running. All work is on branch `claude/funny-turing-6jki2a`; keep using it for #258. `main` is at bf7f62e and the branch holds all of it. There is no pull request yet.

## What changed and why

#286 and #242 are merged and closed. **#258** (logged doc commits and merges of `main` pass the commit guard on an issue branch) is `approved`, Heavy, and in its second fix round:

- Built in db5807c. QA failed it at f28f6be; fix round 1 is 32bfa7b, and the installed hooks are c42d8b7 (`pre-commit` version 6, `commit-msg` version 2).
- The QA re-check at 2da7baa is FAIL: https://github.com/andrew-chung-au/agent-kit/issues/258#issuecomment-8154216420. All nine earlier findings are gone. Verify: PASS WITH WARNINGS (2670 tests, 1 skipped). Assert clean is posted.
- Four findings to fix, all in scope: F-258-22, F-258-23, F-258-24, F-258-26. The Engineer has **not** been started on them.

**The text change the human approved is not applied yet.** GitHub still has the old body (`Body sha256` 45938c754ac575c46fcd1ad424673bdb1e8611e5aca71f769c50691b7928b948). The change is the three replacements below. With them, and no newline at the end, the new body's sha256 is `d6b4650a06da7ccbf98991b729e0093945099855dbf3cfc5b00d9657312dc4dc`; if it differs, something else changed.

1. C6, second bullet. Replace `Absent equals absent.` with:

   ```
   Absent equals absent, with one exception: when a side renamed the file, neither side deleted it, and the commit holds it under neither its old nor its new name, that is the agent's own deletion (F-258-23).
   ```

2. C6, Check, the "refused, naming the file" line. After `(the same move without a branch edit is accepted);` add, with one space before it:

   ```
   a conflict on a live file that one side renamed, resolved by removing the file under both names;
   ```

3. Out of scope. Add this line directly before the one that starts `- F-242-5, F-242-6`:

   ```
   - Tampering inside git's own folder. The guard trusts the files there, so it doesn't promise to stop a script that rewrites them, or that changes the staged files while the hooks run (F-258-22, F-258-28). A missing record of the files `pre-commit` checked is still refused, and so is a merge that a planted commit-graph file changed (F-258-24). `agent-kit/blueprints.md`, Git hooks, states this limit. The human's review of the pull request's diff is what catches the rest, and a follow-up issue takes it.
   ```

## Reflection

`_docs/records/reflections/258.md` (up to date, the re-check included) and `_docs/records/reflections/325.md`.

## Launch usage

- Engineer, #258 fix round 1: active time unknown (the notification gave 17492 s elapsed), 101 tool uses.
- QA, #258 re-check: 1618 s elapsed, 88 tool uses.
- Earlier launches of this session: unknown here.

## Files created or modified

- This summary, `_docs/records/reflections/325.md`, and the row for #325 in `_docs/planning/kit-1.11/issues/filed.md`. The #258 changes are in the commits since bf7f62e.

## Decisions made by the human

- D-258-1 to D-258-6 are answered (`_docs/records/decisions/258.jsonl`).
- 2026-12-28, after the re-check: approved both wording changes above and starting the Engineer on the four fixes. Then asked to wait, before anything was applied, and to switch to Kiro. This approval is not in the ledger yet.
- Order (2026-12-26, with #325 from D-258-1): #258, #325, #269, #316, #317. After these, guard issues don't come next by default. When it isn't clear what matters most, look over the open issues' titles first.
- The human reads short, plain, non-technical messages best: what happened, a recommendation, one clear question. Read their messages literally and don't raise settled questions again.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=bf7f62e` (about 10 minutes). `make next N=258` and `make route-findings N=258` show the state; neither reads an amend, so F-258-23 keeps showing `route human` after the text change.

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

The human switched tools between the approval and the text change. No role was left half done. `.scratch/` is not in git, so the trial scripts named in the QA and Engineer comments (`.scratch/qa258*`, `.scratch/fixcheck258*`) don't come along; the comments describe each case.

## Unrelated problems noticed but not fixed

- F-258-10 (Critical, out of scope): the guard reads `agent-kit.conf` from the working tree. The human was told a draft issue would come. F-258-21 and the rest of F-258-22 with F-258-28 belong with it.
- F-258-20 and F-258-25 (Critical, out of scope) also need a draft issue under `FINDINGS_TO_ISSUE_AT=C`. One issue or several is the human's choice; none is filed.
- F-258-9: the installed `pre-push` is older than the kit's though both say version 3. `pre-push` also mishandles a nested project in a linked worktree. Only the human changes that file.
- `make sweep-due` says due. For that sweep: #286 closes F-264-12, F-283-2, F-283-5 and F-310-1; #311 closes F-196-1 and F-198-3; #242 closes F-204-2, F-204-5 and F-204-8; #258 closes F-242-4, F-242-8 and F-242-10. Check F-257-20 and F-264-17.
- Open, not urgent, for the human: whether F-219-7 (Medium) gets a follow-up.

## Follow-ups for the next session

**#258, in this order:**
1. Check the label. Then update the body as above (`make issue-hash N=258` before and after). Post an `Orchestrator:` Confirm comment (`Approved by: human confirmation in session, <date>`, `Body sha256:`, previous hash, what changed) and a `PM:` hash record. The Confirm and hash record of the last amend, comments 8135382836 and 8135383501, are the models. Log the amend in the ledger the way D-258-4 is logged, as D-258-7.
2. Launch the Engineer for one fix round:
   - F-258-22: `commit-msg` refuses when the record `agent-kit-commit-tree` is missing; `blueprints.md`, Git hooks, states the limit.
   - F-258-23: the amended C6, with its test.
   - F-258-24: `core.commitGraph=false` in the empty folder's config and for the hook's own merge-base calls, with a test.
   - F-258-26: one sorted comparison in place of the nested loops in `judge_merge` and `add_dropped`. `make route-findings` prints `guard yes` for it, so the Engineer's comment opens with an approach review.
   - F-258-27 (Low, wording) is worth taking along if the human agrees.
   - The decision record `_docs/decisions/258-continue-guard.md` gets the new hash and amend.
3. The Engineer stages only. Every protected commit of #258 waits for the human, who sees the exact diff first; then `HUMAN_APPROVED=1 git commit`. After it, `make hooks` and a commit of `.githooks/` need approval too.
4. At most two fresh fix checks, then a fresh QA re-check (a full one, because of `guard yes`), assert clean, then a fresh second QA with the Code review.
5. On PASS: the findings log `_docs/records/findings/258.json` with every logged finding of #258, the last reflections, the session summary, then the pull request. The human merges; then the Close comment and `make issue-close N=258`.

**After #258:** the PM re-checks #325 (body hash ac23db2d02e01c8c2f82572976d33a90c5d68139de3b47fe21cadfd3b9ce4af1, no label, no hash record), and the human is asked for the label. Point them to its C6 (the tier floor): they approved the idea and haven't seen the wording. Then #269.

**For Kiro**
- Kiro has no role definitions and no command guard here. Run each role as a fresh subagent, or in a fresh session where that isn't possible (`process.md`, Roles). The Engineer and QA never share a context.
- Permissions: `agent-kit/kiro/PERMISSIONS.md`. Every push asks, and that prompt is the only check: allow only `git push -u origin claude/funny-turing-6jki2a`. If Kiro runs in the human's own checkout or can't push, the human pushes (`agent-kit/environments.md`, Fallback).
- Run `make hooks` once in a new checkout, so the commit checks are on. Never in the clean clone.
- Commit messages end with `AI assisted`, name no model, and never put a closing keyword (fix, close, resolve) before an issue number: that closed #273 by mistake.
- Bypass attempts go only in tests or `.scratch/` scripts in throwaway repositories, never as a live command.
