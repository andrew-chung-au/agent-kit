# Kit 1.11 issues: filed numbers

Filed on 2026-11-20, unlabelled, in the index order (`00-index.md`). Each waits for the human's `approved` label; grooming is one issue at a time until 04c (issue #203) lands.

The filed bodies name other 1.11 issues by draft id (01a, 02, ...). Read each id as the issue number in this table.

| Order | Draft id | Issue | Title |
|---|---|---|---|
| 1 | 01a | issue #196 | Add kit settings, profiles, the grade vocabulary and numbered criteria, documented in customizing.md |
| 2 | 01b | issue #197 | Add per-issue overrides with the overrides label, the bounds no level can cross, and session rulings |
| 3 | 02 | issue #198 | Give role returns, findings, QA comments and messages to the human fixed fields, checked by a script, with a recommendation required |
| 4 | 03a | issue #199 | Route failing QA findings by impact and points, with a fix check, a patchwork guard, RECHECK and STEP_UP |
| 5 | 03b | issue #200 | Log unfixed findings by group, list them with make findings, and sweep them |
| 6 | 04a | issue #201 | Make the numbered criteria the Engineer's and QA's shared checklist |
| 7 | 04b | issue #202 | Add a standards register and a Standards: line to issues |
| 8 | 04c | issue #203 | Groom up to GROOM_AHEAD issues ahead with a [groomed] prefix, each placed in the order |
| 9 | 05 | issue #204 | Weight decision points, keep a ledger of the ones the agent continued past, and answer them per point |
| 10 | 06 | issue #205 | Give human tasks a header, a make human-tasks list, rendered steps and an archive for done one-off tasks |
| 11 | 07a | issue #206 | Write reflections to files and have the sweep read them |
| 12 | 07b | issue #207 | Replace the session summary with make status (including the spec version) and the Close comment |
| 13 | 08a | issue #208 | Add a consult stage and environment map before planning |
| 14 | 08b | issue #209 | Give each planned issue grades, Debt, Runs in and criterion-level Needs lines |
| 15 | 08c | issue #210 | Add reasoning variants of role files and let STEP_UP=auto use them (Claude Code only) |
| 16 | 09a | issue #211 | Ship one short core-rules file loaded by Claude Code and OpenCode in every session |
| 17 | 09b | issue #212 | Add the kit's Kiro layer: the core rules as always-loaded steering |
| 18 | 10 | issue #213 | Make Verify quiet by default, printing the test output only on failure or with V=1 |
| 19 | 11a | issue #214 | Add an optional delivery-lead role for parallel lanes, with the Claude Code channel |
| 20 | 11b | issue #215 | Let the delivery lead and workers talk through Lead: and Status: issue comments (Kiro and cloud) |
| 21 | 12 | issue #216 | Move this repo's docs into one _docs/ tree following socboard's layout, with an index row for each file |

## Follow-ups placed in the order

Issues filed after the 21 above, each placed by the human (`process.md`, Backlog). The repo has no roadmap file yet, so this list carries their place.

| Issue | Place | Trigger | Placed |
|---|---|---|---|
| issue #239 | After #204 (order 9) | #204 merged | The human, 2026-11-23 |
| issue #256 (`make verify` with an unborn HEAD) | Immediately after #223, before #228 and #213 | #223 landed | PM recommendation, 2026-12-03 |
| issue #255 (stop hook skips verify after a push) | After #256, before #228 and #213 | #223 landed | PM recommendation, 2026-12-03 |
| issue #254 (`tier-check` base after a push) | After #255, before #228 and #213 | #223 landed | PM recommendation, 2026-12-03 |
| issue #192 (install-guide wording slips and the pin on the `make kit-check` report words) | Before #211 (core-list order 16, 09a) | #211 edits `agent-kit/install-and-upgrade.md` and `README.md`, the same two files, so #192 is the small one that must land first | The human, 2026-12-12 ("do it before the 1.11 agent reaches #211") |

Not in the order: issue #238 (V2: evaluate adapting T3 Code with the agent kit), a long-term idea parked until 1.11 has landed. The human, 2026-11-23.

### Order from #239 on (the human, 2026-11-23)

This list replaces the filing order from #239 onward. The end-of-issue issues go first and are groomed together. #205 moves after them, since nothing depends on it.

| Next | Issue | Trigger |
|---|---|---|
| 1 | issue #239 | #204 merged; merged in #247 |
| 1a | issue #255 and issue #254 (the stop hook's and `tier-check`'s base after a push) | before #257, whose standard push would otherwise skip the Engineer's Verify on every fix round (D-257-1 q5=B, the human, 2026-12-03) |
| 1a | issue #257 (a branch per issue in every environment, records in the work's pull request) | after #239, #255 and #254; before #242, whose continue rules apply only off the default branch (placed by the human, 2026-12-03) |
| 1a | issue #266 (join backslash-newline continuations before the shared git guard splits a command) | after #257, which last changed `guard_git.py`; before #264, which rebases onto it (follow-up of F-257-17; approved 2026-12-04, Standard; placed by the human) |
| 1a | issue #264 (refuse git and gh commands behind shell keywords, wrappers, ANSI-C quoting or a path in the shared git guard) | after #266; before #262 and #260, so their checks start from a guard with these gaps closed (follow-up of F-257-14, with F-257-16, -19 and -23 added; C5 drops at grooming as F-257-13 is fixed in #257; placed by the human, 2026-12-04). Grooming, the human's direction (2026-12-04): the guard's docstring is the single source of its Known gaps; `environments.md` and the CodeBuddy and Antigravity START.md files agree with it or point to it; the docstring tests check that gaps are listed, not their exact sentences |
| 1a | issue #277 (interim refresh of the top-level README: correct its stale and wrong statements in place, with headings and order unchanged: release tag, branch-per-issue landing flow, every tool layer, Not verified entries per layer, Where things live, the Light tier, the "refuses secrets" wording; `agent-kit/README.md` only for the linked guard-limits sentence; structure and explanation wait for #244) | directly after #264, whose guard docstring its linked limits sentence points to; before #281 and #273 (filed at the human's request, 2026-12-06; reframed as an interim refresh at the human's request, 2026-12-07; waiting for approval) |
| 1a | issue #281 (refuse git run under another name or alias in the shared git guard: `git-<sub>` programs, `git -c alias.*`, `--attr-source`; Known gaps completed) | directly after #277, before #280 and #273: plain one-command bypasses that predate #264 (follow-up of F-264-18, with F-264-17, -20 and -21; the human approved filing, 2026-12-07; waiting for approval) |
| 0 | issue #287 (make the workflow docs state the rules the closing scripts enforce: grading tests and reasons, the Heavy two-PASS re-check, the exact tier line, the Close comment's rules, records after the merge; point-of-use links with a reference check; the kit-docs writing standard as its core, D-287-10) | first, at the human's top-priority request (2026-12-08), ahead of #280 and the guard follow-ups; its Engineer starts after #218 merges (D-287-6 A); before #219's close (D-287-7), #232 (D-287-8), #283's close (tier line) and #207 (filed and groomed at the human's request, 2026-12-08; answers recorded; body revised 2026-12-08; waiting for approval) |
| 0a | issue #293 (refuse, not skip, the Markdown that check-claims.py and doc-words.py don't recognise: Reads lists, `Doc:` lines and cap-table cells; optional `make test-one`) | after #287 (closed 2026-12-10); before #289, which also changes doc-words.py and whose audit relies on check 4 reading every Reads entry (follow-up of F-287-22, Ruling 3, with F-287-16, F-287-20 and F-287-4; F-287-25 goes to #289; the human, 2026-12-10: refuse unrecognised Reads lines, keep C5 and C8; placed by the human, 2026-12-10; waiting for approval) |
| 0b | issue #289 (audit the kit docs already written against #287's kit-docs writing standard) | after #287 and #293; the human may fold it into #267 (audit issue for the standard #287 adds, team/pm.md, with F-287-25; filed 2026-12-08; re-check against the merged #287 asked 2026-12-10; waiting for approval) |
| 0b2 | issue #298 (finish #289's audit items: links pinned by phrase tests, check-staged.sh's Doc: line, F-287-11's reference forms, register rows for opening text and comma names, the Second QA launch link; C7 folds in F-289-2 and checks Doc: lines against prose only) | after #289 closes; before #234, #216 and #244 (D-289-1 q1=A, the human, 2026-12-12; labelled, and C7 confirmed by the human, 2026-12-15) |
| 0b3 | issue #300 (kit dev container recipes take the host's TZ, UTC fallback) | after #289's pull request merges, so it isn't in that PR (requested by the human, 2026-12-16; waiting for approval) |
| 0c | issue #294 (`make next N=<issue>`: a read-only advisor that prints an issue's next allowed step from owner comments, git and agent-kit.conf, starting with the QA launch order; shares issue-close.sh's comment parsing) | after #219, which changes how issue-close.sh reads the tier, and after #293 and #289, so the live scripts change one issue at a time; before #288 and before the D-287-11 restructure trims sequence prose from process.md (workflow as code, option 2, the human, 2026-12-09; the human, 2026-12-10: Assert clean recorded as an owner `Orchestrator:` comment, one issue with the shared parser; placed by the human, 2026-12-10; waiting for approval) |
| 0d | issue #288 (make check-format KIND=close checks the Close comment before posting) | after #287, #218 and #294, whose shared parsing module it reads the Close lines through; no longer waits for #207, which updates this check's tests when it rewrites the Close comment (D-288-1 option 1, the human, 2026-12-10) (follow-up of D-287-3 q1=A, the human, 2026-12-08; groomed ahead at the human's request and label confirmed, 2026-12-10) |
| 1a | issue #280 (treat `--get` as a read in the guard's core.hooksPath rule only in option position, so `git config core.hooksPath /x --get` is refused) | after #281, before #273: a plain one-command bypass that predates #264 (follow-up of F-264-19; the human approved filing, 2026-12-07; waiting for approval) |
| 1a | issue #283 (refuse or name in Known gaps the pushes and git names the shared git guard still misses: `git subtree push`, remote helpers, git under another basename or case; F-280-1 folded in 2026-12-22: `git config` renaming or removing the `core` section) | after #280, before #273: plain one-command bypasses like #281 and #280, and it builds on #281's 7fbc2ae (follow-up of F-281-2 and F-281-4, D-281-3 q1=A, q3=A, the human, 2026-12-08; placed by the human, 2026-12-08, after #280 and before #273; waiting for approval) |
| 1a | issue #311 (make the two tests that fail in the cloud container pass there, on Python 3.12 and 3.13) | before the pull request of #273, which can't be pushed from the container until `make verify` is green; on its own branch from `main` (fixes F-196-1 and F-198-3, both faults in the tests; #141 keeps the wider audit; filed and placed by the human, 2026-12-23; approved 2026-12-23, Standard) |
| 1a | issue #273 (read heredoc bodies as data in the shared git guard, except when a shell runs them) | after #264, whose guard rewrite and D-264-5 A it builds on, and after #277, #281, #280 and #283 (the human put the README update first, 2026-12-06, then the two plain-bypass follow-ups, 2026-12-07); before #262 and #260 (follow-up of #264 D-264-5; placed by the human, 2026-12-05, "heredoc follow-up after #264") |
| 1a | issue #310 (refuse `git for-each-repo` and an in-command `help.autocorrect` in the shared git guard, and name `git lfs push` in Known gaps) | after #273, which changes `guard_git.py` first, and before #286: a plain one-command push the guard allows (follow-up of F-283-4, with F-283-3; drafted, answered as D-310-1 to -3 and filed at the human's request, 2026-12-22; re-check once #273 merges; waiting for approval) |
| 1a | issue #286 (refuse the quoted-word forms of F-264-12 in the shared git guard's raw scan: "git" push, git $'push', gh pr "merge", --no-v''erify, git add "-A" after a quote that pairs with a real comment's) | after #273, which changes how the raw scan's texts are built; before #262 and #260 (follow-up of F-264-12, D-273-2 q1=A, the human, 2026-12-08; waiting for approval) |
| 1a | issue #272 (read attached option values in the guard's parsed commit check, so -mnote, -uno and -Fnotes.txt aren't read as -n) | after #273, so the guard_git.py changes land one after another; before #262 and #260 (follow-up of #264 D-264-2; PM placement, 2026-12-05, for the human to confirm) |
| 1a | issue #279 (bound the shared git guard's run time on crafted large commands, verdicts unchanged, and document how each tool treats a guard timeout) | after #273 and #272, so the guard_git.py changes land one after another; before #262 and #260 (follow-up of F-264-14, -15, -16 and -22; the human approved filing, 2026-12-07; waiting for approval) |
| 1a | issue #262 (agent-run harness checks: a fixed checklist per tool, results dated in the kit) | after #257; before #260, whose spike runs on it (D-260-1, the human, 2026-12-03) |
| 1a | issue #260 (a pre-tool guard in OpenCode and Kiro that checks #257's push marker) | after #257 and #262, which adds the marker and the per-push ask this replaces (filed at the human's request, 2026-12-03) |
| 1a | issue #263 (the PM's hash record carries the old body's hash, so a Confirm needs no edit history) | after #260, whose Confirm showed the gap (follow-up filed at the human's request; approved 2026-12-04, D-263-1: Standard, trim to the word cap) |
| 1b | issue #242 | after #257; decides how much #206 and #207 ask (placed by the human, 2026-11-23). Split at grooming (D-242-1 q6, the human, 2026-12-03): #242 keeps the review half, and the guard half is filed as its own issue right after it |
| 1c | issue #258 (the guard half of #242: continued kit-doc commits and merges of `main` pass the commit guard on an issue branch) | after #257 and #242 (the human approved the text, 2026-12-03) |
| 1d | issue #276 (kit design decision record: each micro design choice with its alternatives, trade-off and where it bends the design philosophy; seeded from recorded choices; raw material for the READMEs) | after the core issues (#257, #266, #264, #262, #260, #263, #242, #258); before #270, whose approved principles its philosophy field links to once they exist (filed at the human's request, 2026-12-06; waiting for approval) |
| 1d | issue #270 (design philosophy review: derive the kit's principles from its decisions, the human approves them, then check each decision against them and trace the competing principles of those that don't align, for a second human review; a report and proposed follow-ups, no kit doc changes) | after the core issues (#257, #266, #264, #262, #260, #263, #242, #258); before #267 and #269, which use its approved principles as criteria, and the rest of the list; #234's trim pass may test its cuts against them (filed at the human's request, 2026-12-05) |
| 1d | issue #267 (kit efficiency review: placement, repetition, token use and context management; a report and proposed follow-ups, no kit doc changes) | after the core issues (#257, #266, #264, #262, #260, #263, #242, #258); before #207, #236, #235, #205, #208 to #216, #244 and #234, whose trim pass carries out what the review decides (filed and placed by the human, 2026-12-04) |
| 1e | issue #269 (workflow efficiency: CI in the loop, clean-checkout verify, batched fix rounds, records automation) | after #267, its docs sibling; before #207, #236, #235, #205, #208 to #216, #244 and #234, whose trim pass comes after both (filed at the human's request, 2026-12-04; #267 owns the launch-brief template) |
| 2 | issue #206 | groomed with #239 (the human, 2026-11-23); built first at the human's request, merged in #243 |
| 3 | issue #207 | after #206 |
| 4 | issue #236 | #207 settles the Close comment |
| 5 | issue #235 | after #236 |
| 6 | issue #205 | after #235 |
| 7 on | issue #208 to issue #216, in filing order | unchanged |
| then | issue #244 (READMEs: why the kit exists, guardrails, routing) | after #207, #210, #211, #214, #216 and #232 have merged; just before #278, then #234 (the PM's placement; D-244-1 accepted by the human, 2026-11-24; #278 split out and placed between them, D-244-2 b, 2026-12-06) |
| then | issue #278 (reviewer's map: are the docs enough to review the kit, and can one page summarise it) | directly after #244, whose threat model and guardrails table it links; before #234 (split from #244 at the human's request, D-244-2 b, 2026-12-06; waiting for approval) |

### Order after #286 (the human, 2026-12-26)

This comes before what is left of the table above.

| Next | Issue | Trigger |
|---|---|---|
| 1 | issue #242 | #286 closed; no longer waits for #262, #260 and #263 |
| 2 | issue #258 | after #242 |
| 3 | issue #325 (check the review block and a `Continued:` hash record) | #258 merged (D-258-1 q1=A; filed 2026-12-27; waiting for approval) |
| 4 | issue #269 | after #325; no longer waits for #270 and #267 |
| 5 | issue #316 (research: a clear way to choose what to work on next) | after #269 (proposed by the human, filed 2026-12-26; waiting for approval) |
| 6 | issue #317 (research: record the agents' judgement calls and how they turned out) | after #316, without needing its result (proposed by the human, filed 2026-12-26; waiting for approval) |
| 7 | issue #327 (make the commit guard read what protects a commit from the parent commit and the git folder, not the working tree: F-258-10, F-258-21, F-258-28, with the F-258-22 limit as background) | #258 merged; after #317, as the guard issues don't come next by default; one of two out-of-scope Critical drafts of #258, so before #328 (D-258-8 q1=A; filed 2026-12-28; waiting for approval) |
| 8 | issue #328 (judge the merges the rule for the default branch leaves out: a newly protected file, F-258-20, and a merge of another branch, F-258-25) | #258 merged; after #327, which changes the same hooks (D-258-8 q1=A; filed 2026-12-28; waiting for approval) |
| 9 | issue #338 (close three old commit-guard gaps from #327's QA: the guard's scripts run from the working tree, F-327-4; an unborn HEAD in a repository with history, F-327-9; a newline in a project folder name, F-327-10) | #328 merged; guard issues come last (D-327-1 q1=A; filed 2026-12-30; waiting for approval) |

After these, guard issues don't come next by default. When it isn't clear what matters most, look over the open issues' titles first, and read a body only where the title doesn't settle it.

Unplaced: #232 and #234, meant for after the core 1.11 issues, and #251 (label check through a make target) and #252 (resumable role launches with a checkpoint file), filed at the human's request on 2026-12-03. They are placed once the list above is done, when the human re-evaluates what else goes into 1.11.

Parked, not in the 1.11 run: issue #245 (one reproducible headless run), after #244 and #278 once #52 is merged and the human approves the model API cost. Issue #313 (refuse a plain git or gh command the shared git guard misses beside a substitution or in an unescaped heredoc body), after 1.11 and after #273 and #286 (follow-up of F-273-9 and D-273-6 q2; own issue and parked, the human, 2026-12-24; re-check once #273 merges).

## How they were filed

`make issue-create` could not post from the cloud session (its `gh api` write failed; the script discards gh's error, issue #187). With the human's approval, the orchestrator filed them through the GitHub connector as the owner's account, title and body only, after the PM's pre-filing scan (secret patterns, title line, criteria with `Check:` lines) passed on every file. A read-back compared each filed title and body with its source file: all 21 match, none has a label.

## Notes from the split (for grooming)

1. 03a C1's Check pointed at the parent's C8; it now reads "03b's C1".
2. Drafts 03, 08, 09 and 11 had one Files list for the whole draft; the PM split each list by criterion. Grooming confirms the split.
3. 11a: the split list gave no tier or Needs line; the index values were used (heavy; 01a, 02, 05, 06, 07b, 08b). The shared-machine `.scratch/status/<lane>` channel went to 11a.
4. 09a and 09b: the Kiro parts of the parent's C2 and C6 moved to 09b.
5. One-line reasons for the parts' grades were written by the PM where the draft gave reasons only for the parent.
6. 08b also relies on 01a (the vocabulary); its Needs line says so.

## Grooming notes from the human (2026-11-20)

The PM folds these into the issues named when it grooms each one. Each change still goes through grooming and the human's label.

### A. Amend a criterion: a third answer to "ship or fix?"

A criterion can look right at grooming and prove too strict once the Engineer and QA meet it. Today the only answers are fix (the loop) or ship (accept it as not done). Add **amend**: the criterion is wrong, not the code.

- **The three answers:** fix (the code is wrong; the Engineer fixes it), ship (the criterion is right but not worth finishing now; it is marked not done and a follow-up issue is filed), amend (the criterion is rewritten, re-approved and re-checked).
- **Where amend is offered:**
  1. The patchwork guard's approach review (a finding's second failure): "the criterion is the problem" is one conclusion the Engineer may reach, besides "change approach".
  2. QA's findings: a finding marked `category: criterion` ("stricter than the goal needs") goes to the human, not back to the Engineer for another round.
  3. Before building: if the Engineer sees a criterion can't be met as written, it raises that at once instead of failing through the loop.
- **Safeguards:**
  - Only the human chooses amend; an agent proposes new wording but never rewrites an approved criterion. It is a stop decision point.
  - It uses the existing approved-text steps: the PM drafts the new criterion, the human confirms, the orchestrator posts a Confirm comment naming the new hash, the PM records it, and QA re-checks only the amended criterion.
  - It can't cross the bounds no level can cross (#197): an amend that would drop QA, lower a tier or weaken a security rule is refused, as an override would be.
  - Every amend is logged, and the sweep counts amended criteria per issue as a signal that grooming writes criteria too strict.
- **Issues:** #199 (03a): a new criterion with the three answers and the three places amend is offered (most of the change). #204 (05): "amend an approved criterion" in the stop-point list. #201 (04a): a fourth checklist form, `C<n>: challenged (<reason>)`. #200 (03b): the ship path files its follow-up issue, and the sweep counts amends.

### B. A label added before grooming means "go ahead and groom"

On issue #196 the human added `approved` before grooming, so the groomed body needed a second confirmation (Approved text). That is friction: the label is meant to be the one approval.

- **Proposal (the human's design):** every grooming records where its authority came from, and the approval is whichever human act comes after the groomed body. Two paths:
  1. **Label first.** The orchestrator sees `approved` on an issue that isn't groomed (no `PM:` comment records a hash that matches the body). The label means "you may groom", so the PM grooms without asking. The `PM:` grooming comment records `Grooming authorised by: approved label (seen <date>)`. The orchestrator then asks the human to review the groomed body. The human's reply in the session is noted in the orchestrator's Confirm comment, with the new hash, and that confirmation is the approval. The label stays; nothing else is asked.
  2. **Groom first.** There is no label. Grooming starts because the human asked (directly, or by asking "what's next?"), or because the orchestrator asked "groom the next issue?" and the human said yes. The `PM:` comment records that source, for example `Grooming authorised by: human in session, <date>, "<the request>"`. When the human later adds `approved`, the label is the approval of the groomed body, as today.
- **The approval's source is recorded on the issue too,** so the issue shows both who authorised grooming and who approved the result:
  - Path 1: the orchestrator's Confirm comment carries `Approved by: human confirmation in session, <date>`, with the confirmed body hash.
  - Path 2: when the orchestrator first sees the label on a groomed issue, it posts an `Orchestrator:` comment with `Approved by: approved label, seen <date>`, naming the body hash the label covers (the hash the PM recorded).
- **What doesn't change:** the hash rule. The Engineer starts only on a body whose hash the PM recorded and the approval covers; a later edit needs a new confirmation. "Groomed" is checked mechanically: a recorded hash that matches the current body.
- **Why it's safe:** the confirmation in path 1 comes from the human in the session, never from comment text. The sandbox token can add labels (`environments/local-sandbox/README.md`), so a label alone never approves a body that it was added before.
- **Meanwhile:** until #203 lands, the PM grooms first and the human labels after (path 2), so each issue needs one approval.
- **Issue:** #203 (04c), which already rewrites Lifecycle step 2 and the Approved text.

### C. Other tool layers: check each issue's per-tool files (2026-11-22)

The kit stays tool-agnostic: any tool that reads `AGENTS.md` can run the core. The confirmed, supported tools are Claude Code, OpenCode, CodeBuddy, Kiro and Antigravity (the human, 2026-11-22). New tool layers are joining 1.11 alongside the core changes: CodeBuddy (`agent-kit/codebuddy/`) and Antigravity (`agent-kit/antigravity/`, #221), both on main and built in other sessions. Kiro has no kit layer until #212.

Rules reach every layer through `AGENTS.md`: OpenCode, CodeBuddy and Antigravity read it directly (Antigravity walks up to the repository root), and Claude Code reads it through `CLAUDE.md`. So a rule an issue puts in `AGENTS.md` or the core kit docs needs no per-tool work. Only a layer's own files need a line: role prompts (`<tool>/agents/*.md`), skills, settings and hooks. Kiro is the exception: it loads steering files, not `AGENTS.md`, so once #212 lands an always-loaded rule also needs its Kiro steering copy. When grooming, the PM lists every layer whose own files change, or says why one is left out.

- **#200 (03b), #206 (07a):** the sweep skill copies: Claude Code, OpenCode and CodeBuddy. Antigravity has no sweep skill on purpose (its skills are model-invocable; `antigravity/START.md`), so it runs the sweep by hand.
- **#199 (03a), #210 (08c):** `STEP_UP` and reasoning variants stay Claude Code only; CodeBuddy and Antigravity have no model swapping.
- **#211 (09a), #212 (09b):** the core rules: `AGENTS.md` covers OpenCode, CodeBuddy and Antigravity with no pointer file (CodeBuddy gets no `CODEBUDDY.md`; comments on #211 and #212); Kiro needs the steering copy #212 adds. The hand load check (a fresh session quotes the first core rule without reading any file) covers every supported tool: Claude Code and OpenCode in #211, CodeBuddy and Antigravity too (their 2026-11-21 spikes showed `AGENTS.md` loads, not that the core rules are followed from it), and Kiro in #212.
- **Role prompts in step (see also note D):** from #198, `tests/test_role_definitions.py` checks that every layer with role prompts points each role at the same `team/` file. An issue that adds or changes a role prompt (for example #214's delivery-lead agent) adds it to every such layer, and adds Kiro once its layer has role definitions.
- **#214 (11a), #215 (11b):** a delivery-lead agent per tool with role prompts (Claude Code, OpenCode, CodeBuddy, Antigravity) and the channel each one can use.
- **#198 (02):** groomed before CodeBuddy and Antigravity landed; session rulings (2026-11-22) give `codebuddy/agents/*.md` and `antigravity/agents/*.md` the same change as the Claude Code and OpenCode role prompts. Nothing changes for Kiro.

### D. Grades, model level and splitting (2026-11-22)

Every groomed issue carries Effort, Reasoning and Impact, but in prose and as one grade for the whole issue. Nothing says how the parts combine, which level each role runs at, or how the grades choose a model.

- **Two meanings of "effort".** The kit's Effort (S/R/E) is the size of the work in agent minutes; it feeds points routing and lane planning. A model's effort setting (low, medium, high) follows the kit's Reasoning grade (B/N/D), not its Effort. Docs must not read `Effort: E` as "run the model at high effort".
- **How parts combine.** Issue Reasoning is the hardest criterion's level, not the average: a D criterion run at N fails however easy the rest is. Issue Effort is the total of the parts (time). A criterion carries its own `Reasoning:` only where it differs from the issue's.
- **Level per launch, not per issue.** The model and its effort setting are chosen at each launch from that task's Reasoning and the role: the fix check runs basic (#199 C10); a QA re-check of a small fix may run at or below the issue level; the Engineer and the Heavy second QA launch run at the issue level, or the criterion's where graded.
- **What the kit sets up per tool** (the human, 2026-11-22; the tool situation in general, as the human described it, not researched fact, and likely to change with plans): the grades are useful with any tool and stay tool-neutral. Today only Claude Code is set up to choose a subagent's model level per task. Elsewhere the kit doesn't select levels: OpenCode, Antigravity and CodeBuddy run on free models with little or no stronger choice (CodeBuddy's effort setting can be set), and Kiro can switch models but its auto selection is much cheaper. So in Claude Code an issue can stay whole with subagents at different levels; elsewhere the issue runs at one level, set by its hardest part, or the PM splits it at grooming. A tool's own option may be used where the human chooses to.
- **Splitting.** The PM proposes a split at grooming when one criterion is D and the rest are B and the project's tools can't mix levels. The delivery lead (#214) assigns issues, or separately graded criteria in Claude Code; it never splits an issue itself.
- **Issues:** #209 (08b): the `Effort:`/`Reasoning:` lines become template fields, the max/total rule, optional criterion grades and the Effort-is-size note. #210 (08c): level chosen per launch from task and role, set up for Claude Code only; the other tools are documented as not selecting levels, without fixed claims about their models. Which tools select levels is a project setting, not kit text (the human, 2026-11-22): a new setting in #196's table (working name `LEVEL_SELECT_TOOLS`), a comma-separated list of tool layers or `none`, default `claude-code`, project line only. The models each level maps to stay in the role definitions (#210 C1). `STEP_UP` then acts for exactly the tools in that setting, replacing #199's "Claude Code only" wording, so a plan change is one `agent-kit.conf` line. #214 (11a): the lead assigns issues or graded criteria; splitting stays with the PM.

### E. Logged findings in messages to the human: grade heading, then a short explainer each (2026-11-23)

When the orchestrator reports findings that were logged (below `QA_FAIL_AT`, or out of scope), restating the routing rule wastes words and a bare one-line label doesn't say what the problem is. The human asked for this layout instead:

- A heading naming the grade and the outcome, for example `Findings (Low: logged)` or `Findings (Medium, out of scope: logged)`. The kit user knows the rules; the heading is enough.
- Under it, one bullet per finding: the id, then one or two plain sentences on what happens and when it matters (the effect, not the code location). No restating of why it didn't fail.
- Findings that fail or come to the human keep the ship-or-fix block (#198, #199); this layout is only for logged ones.

Example (from #199):

    Findings (Low: logged)
    - F-199-3: a ship rule that doesn't name impact: (for example SHIP_RULE=rounds:0) ships even a Critical finding automatically; customizing.md doesn't warn about it.

- **Issue:** #200 (03b), which owns the findings log and `make findings`: add the layout to `procedures/asking-the-human.md` (message to the human) and, if it fits, to `make findings` output. Check whether `check-format KIND=message` should accept or check the heading form.
