# Measurement: how the next issue is chosen, and a rule that weighs the whole plan

Research report for issue #316. It changes no kit file and files no issue.

- **Question:** How is the next issue chosen today, what did that choice produce over the last 22 closes, and which rule would let the human choose from a costed recommendation, start from the longer-term plan, answer the same way each time where it can, and be adjusted per project?
- **Command and commit:** `make issue-dump N=316`, `make findings`, `git log`, `git show f01b3fe:_docs/planning/kit-1.11/issues/filed.md`, `gh api` reads of issues, comments and issue events, and six scripts in `.scratch/`: `analyze-316-fetch.py`, `analyze-316-claims.py`, `analyze-316-labels.py`, `analyze-316-trials.py`, `analyze-316-plan-findings.py`, `analyze-316-sizes.py` (output of the trials in `.scratch/trials-316.txt`). Read at HEAD 7329be1; the plan file and the backlog are as of f01b3fe.
- **Baseline:** Today's rule (Part 1). The baseline for the trials is what was done: the issue whose Claim comment came next after each close.
- **Result:** Parts 1 to 9 below, one per criterion C1 to C9. Recommendation in Part 9: one rule with a read-only `make` target, built in one follow-up issue; the human has not chosen yet.
- **Caveats:** Token counts are not recorded anywhere; sizes below are characters. Areas are the report author's reading of the issue titles (the table in Part 1), not a field in any issue. "Closed" is GitHub's `closed_at`, which can lag the work by days (see #187 and #141 in Part 1). `Not recorded` means the session summaries, issue comments and plan file give no reason. A rule that reads the plan file can't do it from the file as it is (Part 5).

Sources: GitHub REST via `gh api` for issue titles, labels, `created_at`, `closed_at`, comments and `labeled` events (205 issues, 61 open at the time of reading); `_session-summaries/2026-12-1*` and `2026-12-2*` (`## Decisions made by the human`, `What I learned`); `_docs/planning/kit-1.11/issues/filed.md` (32,332 characters); `git log --merges --first-parent`; `make findings` (total: 166 open, 123 groups, 29 debt).

## Part 1 (C1): how the next issue is chosen today, and the last 22 closes

### Today's rule

- `agent-kit/process.md`, Lifecycle step 1: "Pick the next open issue in the agreed order. If there are none, build the backlog."
- Backlog: the agreed order is the ordered list of the planning roadmap file the docs index names (`agent-kit/templates/roadmap.md`, "Issues or tasks, in order", each entry with its trigger). Every filed issue, follow-ups included, joins it in the session it is filed, and the human is told where. An issue outside the list is never groomed. Nothing says how to place a new entry against the others, or when to look at the order again.
- `GROOM_AHEAD=2` lets the PM groom up to two issues ahead, in that order (`customizing.md`).
- `make next N=<n>` (#294) names the next step inside one issue, not the next issue.
- Open issues carry no grade a script can read (#209 is open). Findings do: `make findings` lists impact and age.

The project's order does not follow the roadmap template. `_docs/planning/kit-1.11/issues/filed.md` holds it as three tables and prose: the filing order (21 rows), "Order from #239 on (the human, 2026-11-23)" and "Order after #286 (the human, 2026-12-26)". Of the 22 issues closed since 2026-12-12, 16 have their own row there and 6 have none: #219, #226, #141, #321, #187 and #3 (`analyze-316-plan-findings.py`, at f01b3fe).

### The trace

22 closes from 2026-12-12 to 2026-12-29 (the 13 the issue names, #192 to #310 with #226, plus the 9 that followed). "Claim" is the first `Orchestrator: Claim` comment; where it is `none`, the issue has no Claim in the data. Dates are UTC.

| Issue | Claim, closed | Source | Area | Why it was next |
|---|---|---|---|---|
| #192 | 12-15, 12-16 | follow-up of QA's out-of-scope notes on #181 and #182 (issue body) | docs | The human placed it before #211 on 2026-12-12 (summary #192; `filed.md`, follow-ups table). |
| #289 | 12-12, 12-17 | follow-up of #287 (filed 12-08) | docs | Plan row 0b: after #287 and #293. |
| #298 | 12-17, 12-18 | follow-up of #289, D-289-1 q1=A | docs | Plan row 0b2: after #289; the human answered D-289-1 on 12-12. |
| #219 | 12-18, 12-18 | created 11-20; source not recorded, no plan row | workflow | The human: "Start #219 before #294 and #288" (summary #219). |
| #294 | 12-18, 12-20 | follow-up found while running #287 (issue body) | workflow | Plan row 0c: after #219; the human: "Start #294 after #219". |
| #288 | 12-21, 12-22 | follow-up of #287, D-287-3 q1=A | workflow | Plan row 0d: after #294; the human: "Start #288 after #294". |
| #300 | 12-22, 12-22 | the human's request in session, 12-16 (issue body) | environment | The human approved it on 12-22 ("#300 is approved"). Plan row 0b3. |
| #280 | 12-22, 12-22 | follow-up of F-264-19 | guard | Plan row 1a: after #281, before #273. On hold until the human took it off hold on 12-22. |
| #226 | 12-16, 12-22 | created 11-22; source not recorded, no plan row | workflow | Not recorded. It ran from 12-16 beside #294, #288 and #300. |
| #283 | 12-22, 12-22 | follow-up of F-281-2 and F-281-4 | guard | Plan row 1a: after #280, before #273. The human folded F-280-1 into it and labelled it on 12-22. |
| #311 | 12-23, 12-24 | filed by the human 12-23 (fixes F-196-1, F-198-3) | environment | It blocked every push from the container, #273's included (plan row 1a: "before the pull request of #273"). |
| #273 | 12-22, 12-25 | follow-up of #264, D-264-5 | guard | Plan row 1a: placed by the human on 12-05 after #264; after #277, #281, #280 and #283. |
| #310 | 12-25, 12-26 | follow-up of F-283-4 and F-283-3 | guard | Plan row 1a: after #273. Filed and answered at the human's request on 12-22. |
| #286 | 12-26, 12-27 | follow-up of F-264-12, D-273-2 | guard | Plan row 1a: after #273. |
| #141 | none, 12-27 | finding follow-up from #114's QA (created 11-04) | robustness | The Engineer worked it on 12-24, beside #273. Why it was picked then: not recorded. The human confirmed its regroomed body on 12-22. |
| #242 | 12-27, 12-27 | filed 11-23; parent not recorded | workflow | Plan row 1b, and first in "Order after #286" (the human, 12-26). |
| #321 | 12-27, 12-29 | follow-up of #141's audit, proposal 1 | robustness | The human approved filing proposals 1, 2, 4 and 10 on 12-27 and allowed grooming past the `GROOM_AHEAD` quota for this track. No plan row. |
| #187 | none, 12-29 | follow-up from a project's QA, 2026-11-10 | workflow | Built and QA'd on 2026-11-22 under the old flow; closed 12-29 by an orchestrator Close comment. The close date is not the work date. |
| #258 | 12-27, 12-29 | the guard half of #242, split on 12-03 | guard | Plan row 1c; second in "Order after #286". |
| #325 | 12-29, 12-29 | follow-up of #258, D-258-1 q1=A | workflow | Third in "Order after #286". |
| #3 | 12-29, 12-29 | backlog item created 2026-10-12 (push check v3 review) | research or review | Groomed label-first and approved 12-29. Why it was next: not recorded. No plan row. |
| #269 | 12-29, 12-29 | the human's request, filed 12-04 | workflow | Fourth in "Order after #286"; the 12-29 summary names #316 and #317 next. |

Areas were read from titles: `guard` is the shared git guard and the other tools' push guards; `docs` the kit-docs standard, audits and READMEs; `workflow` the lifecycle scripts, targets and rules; `robustness` filesystem and exit-code handling; `environment` containers and the cloud test environment. Counts for the 22: workflow 8, guard 6, docs 3, environment 2, robustness 2, research or review 1.

What the trace shows:
- The issue's claim holds. Of the 13 closes from 12-12 to 12-26, four are guard issues (#280, #283, #273, #310) and three of the last four (#283, #273, #310), and the fourth, #311, was needed to push #273.
- 16 of the 22 were filed as follow-ups or finding follow-ups. Three came from the human's request (#300, #311, #269). Three are older backlog items (#219, #226, #3), and the source of #219 and #226 is not recorded. None of the 21 issues of the original 1.11 plan (#196 to #216) closed in this stretch. Eleven of them are still open at f01b3fe: #205 and #207 to #216.
- The guard run is 12-22 to 12-27: #280, #283, #273, #310, #286. After it the human wrote the order of 12-26 and the sentence: "After these, guard issues don't come next by default. When it isn't clear what matters most, look over the open issues' titles first, and read a body only where the title doesn't settle it."

### Where the order changed, and who changed it

| Date | Change | By |
|---|---|---|
| 2026-12-12 | #192 placed before #211 | the human |
| 2026-12-12 | #298 filed as one follow-up of #289's audit (D-289-1 q1=A) | the human |
| 2026-12-18 | #219 started before #294 and #288 | the human |
| 2026-12-22 | #280 taken off hold; #283 revised to absorb F-280-1 and labelled; #300 approved ahead of both | the human |
| 2026-12-23 | #311 filed and placed before #273's pull request | the human |
| 2026-12-26 | "Order after #286": #242, #258, #325, #269, then #316 and #317; guard issues not next by default | the human |
| 2026-12-27 | #321 groomed past the quota on "the alternative track" | the human |
| 2026-12-29 | #3 groomed and approved, outside the plan file | the human (label); the reason for choosing it: not recorded |

Each guard row in `filed.md` says "placed by the human". Whether the human or the orchestrator proposed each placement is not recorded, except in the summary of #286: "the orchestrator kept taking guard follow-ups next ... the human had to ask whether that was what mattered. When asked, it then read far more issue bodies than the choice needed."

How much the earlier drift was a repeat: the issue says the human reports it has happened before. Git and GitHub record no earlier instance; `not recorded`.

## Part 2 (C2): when the order should be looked at again

The share check below uses the window of the last 5 closes and an area count of 3 (Part 6 gives the reasons). `analyze-316-trials.py` ran each option over the 22 closes.

| When | Cost | What it would have caught in the trace |
|---|---|---|
| At every close | One read-only target run per close: 22 runs in 17.9 days (about 1.2 a day, 2026-12-12 to the close of #269). One line of output when quiet. No judgement unless it speaks. | Everything the other options catch, because the others are conditions on it. Used alone, with no condition, it speaks 22 times. |
| After a set number of issues (every 5th close) | 4 runs: at #294, #283, #141, #325. | Nothing in the guard run. At #283 (guard 2 of 5) nothing is visible; the next look, at #141, comes after the run ended. The looks at #141 and #325 pass the refined check (next issue #258, guard 3 of 5; #269, workflow 3 of 5), but the human's order of 12-26 had settled both. |
| When a follow-up is filed | 14 issues created since 12-12, so 14 runs. Each needs a place in the plan. | Late for the guard run: #310 was filed on 12-22 when the window held 2 guard closes (#280, #283), no flag. It would have caught #327 and #328 (filed 12-28, guard 3 of 5, and the 12-26 order already put them last). It sees one issue, not the run. |
| When one area passes a share | Same run as "at every close", with a condition. Raw (any area with 3 of last 5): speaks at 16 of 22 closes. Refined (the next issue's own area has 3 of last 5): speaks at 6 of 22: #289, #273, #310, #141, #242, #325. | The refined form speaks at #273 and #310, the two closes where a guard issue was next and 3 of the last 5 were guard. Raw speaks at #280 too, which is wrong (Part 7). |

Three of the six refined hits (#141, #242, #325) concern an issue the human had already placed in the order of 2026-12-26, dated after the guard share first reached 3 (at #273, 12-25). A rule that reads that order stays quiet there. That leaves #289, #273 and #310: three messages in 22 closes.

Recommended: run at every close, speak under the refined share condition, and also speak when a follow-up that is filed would sit next in the plan in the over-share area (option e's test, Part 3). The "after N" schedule adds nothing the condition lacks.

## Part 3 (C3): the five options, alone and combined

The effort column counts what the agent does at a close. Tokens are not recorded; the size of what is read is given in characters. Open issues at the time of reading: 61, with titles totalling 6,223 characters and bodies 367,204 characters (`analyze-316-sizes.py`). The 23 open approved issues have bodies of 149,930 characters.

| Option | Effort | Tokens (what is read) | Repeatable | How it goes wrong |
|---|---|---|---|---|
| (a) Check the longer-term plan first; continue it unless something outranks it | Low: read the plan's next entry. | `filed.md` is 32,332 characters, in three tables and prose; a script prints only the next row. | Only where the plan has one ordered list. It has not: 6 of the last 22 closed issues have no row, and the order is in three places. | The plan drifts with it. In the trace the plan rows for #280, #283, #273, #310 and #286 are all numbered 1a and follow one another by trigger, so (a) alone continues the guard run. "Unless something outranks it" has no test. |
| (b) Grade open issues, rank by a fixed rule | High at first: grade 61 open issues (PM work; time not recorded). Then low. | Grades are one short line per issue. | High, once grades exist. | No open issue has a grade today; #209 is open. Grades go stale. A rank sees no "after #X" dependency, so it can place #310 before #273. Inflated grades. |
| (c) When the next issue is low impact, the PM looks over the open titles | A PM launch: 43 to 51 tool uses in the recorded cases (summaries of #242 and #280). | 6,223 characters for all titles. | Low: it depends on the PM's reading. | "Low impact" needs a grade (b). Without it, the PM opens bodies: on 12-26 the first answer read most of the 61. |
| (d) Keep a balance of areas or types over the last few issues | Low: count 5 closes. | One line. | High, if each issue has an area. The area is a reading of the title today; it can come from the paths a merged change touched. | Areas are coarse: `workflow` is 8 of 22, so the raw check speaks at 16 of 22 closes. It breaks a chain placed on purpose: #280, #283 and #273 all change `guard_git.py`, and the plan ordered them so the changes land one after another (row 1a for #273). |
| (e) New follow-ups go to the end by default, unless they block something or carry a high grade | None per close; a decision when filing. | None. | High. | 16 of 22 closes were follow-ups. Of the 14 issues created since 12-12, 6 were claimed by 12-29 (#298, #300, #310, #311, #321, #325); four of those are follow-ups that block nothing in their plan text (#298, #310, #321, #325) and would have gone behind older items. It would also have delayed #310, a guard that allowed `git for-each-repo` pushes (F-283-4). "Blocks something" is prose in the plan's trigger column, not a field. |

Combined:
- **(a) + (d), speaking only when the next issue extends the over-share area** (recommended): the plan stays the default; the check is cheap and repeatable; a run like the guard run is named at its third issue. It fires at 3 of 22 closes once the human's dated orders are read.
- **(a) + (d) + (c)** (recommended, as the second step): when the check speaks, the agent reads the titles (one call, 6,223 characters), and a body only where a title doesn't settle it, at most 3 (Part 4).
- **(a) + (e):** removes a run at filing time but not a run already in the plan; it would not have moved #273 or #286 (both filed earlier).
- **(b) + (c):** the most repeatable once graded; it waits for #209 and has no value before it.
- **(a) + (b) + (c) + (d) + (e):** every cost above, and the settings of five rules; not advised for one human and one plan.

## Part 4 (C4): how much to read, in steps

1. **The script's output** (Part 5): the plan's next entry, the window's areas, who placed the entry and when, and the flag. Always read.
2. **Titles, labels and grades**, only when the flag is set: one list of the open issues that are approved, whose trigger is met, and whose area is not the over-share area. For the 61 open issues all titles come to 6,223 characters; the approved ones are fewer (23). Grades join this list once #209 exists.
3. **A body**, only when those fields don't settle the choice, and at most `NEXT_BODY_LIMIT` bodies (default 3). The median open body is 4,250 characters and the largest 21,037, so three median bodies (12,750 characters) are about twice the size of all titles together. Choose the three from the list in step 2 by the plan's order, not by interest.
4. **Past the limit**, stop and ask the human which to read. Never read all bodies by default: 367,204 characters for all open issues, 149,930 for the approved ones, 59 times the titles.

## Part 5 (C5): what a script works out, and what needs judgement

| A script can work out (read-only) | Needs judgement |
|---|---|
| The last `NEXT_WINDOW` closes with their closing times (GitHub), and for each an area from the paths of its merged change or its `Expected paths:` line | Whether an area count is fair when the issues form one chain placed on purpose (#280, #283, #273) |
| The plan's next entry whose trigger issues are closed, when the plan follows `templates/roadmap.md` (a numbered list, one trigger each), and the date and name of whoever placed it, from the entry's text | Whether something outranks the plan's next entry |
| Open, approved (`labeled` events), groomed (`[groomed]` prefix, PM hash), tier, age | Whether the next entry matters to the longer-term plan (the 11 open original 1.11 issues) |
| Blocked, only if the roadmap entry has a `Waits for:` field; today the trigger is prose, so the target prints the trigger text and does not decide | Whether a follow-up closes a hole the project cannot leave (a guard bypass, a blocked push) |
| Findings by group with impact: 166 open, 123 groups, 29 debt; 12 groups start with `guard-` and hold 24 of the findings | Which of two candidates the human prefers; whether the human has already settled the question |
| The date of the human's latest dated order in the plan, to stay quiet (Part 8) | What to write in the one-sentence reason |
| Grades of open issues: none today (#209) | |

Sketch of `make next-issue` (name proposed; it does not exist; the data is from the trial at #273's close, 2026-12-25T09:41Z, built by hand from `trials-316.txt`):

```
next-issue: window of 5 closes: #280 guard, #226 workflow, #283 guard, #311 environment, #273 guard
next-issue: plan's next entry: #310 (guard), placed by the human 2026-12-22, trigger "after #273": met
next-issue: area share: guard 3 of 5 and the next entry is guard: LOOK AT THE TITLES
next-issue: human's latest dated order: none after 2026-12-22
next-issue: candidates (approved, trigger met, not guard), in plan order:
  #242 workflow  approved 2026-12-03  plan row 1b, trigger "after #257": closed 2026-12-04
  #141 robustness approved 2026-11-19 no plan row
  #187 workflow  approved 2026-11-19 no plan row
  ... 18 more; 21 in all (titles: next-issue TITLES=1)
next-issue: bodies read allowed: 3
```

An agent then adds one reason, up to two alternatives, and reads a body only if two titles are too close.

## Part 6 (C6): settings

Fitted to `agent-kit/customizing.md`, "Standalone settings" (one default, in no profile; the usage plan does not change them). Each is one line in `agent-kit.conf` and has no effect until the follow-up wires it (`customizing.md`: "until that issue lands, a value you write has no effect"; `scripts/settings.py` refuses unknown names).

| Setting | Default | Allowed values | What it does | Why this default |
|---|---|---|---|---|
| `NEXT_WINDOW` | `5` | whole number 1 to 99 | How many of the latest closes the target counts | 22 closes in 17.9 days (1.2 a day) put 5 closes at about 4 days. The guard run (#280 to #286) was 5 closes over 5 days. |
| `NEXT_AREA_SHARE` | `3` | whole number 1 to 99 | How many of the window's closes must be in the next issue's area before the target flags it | At 3 the refined rule speaks at 6 of 22 closes and at #273 and #310, the 3rd and 4th guard close. At 4 it would speak only at #289 and miss the guard run entirely (the window held 3 guard closes at #273 and #310). |
| `NEXT_BODY_LIMIT` | `3` | whole number 0 to 99 | Bodies an agent may read after the titles; 0 means titles only | Three median bodies are about twice the size of all titles together (Part 4). |

Note on `NEXT_AREA_SHARE`: a value above `NEXT_WINDOW` could never flag, so the settings reader should refuse it, as it refuses other out-of-range values, rather than let a typo silence the check. No value switches the check off; the human can choose not to run the target.

Left out, because no use is clear yet:
- A grade that triggers a look at the titles: no open issue has a grade until #209 lands. Add it with that issue.
- A switch for option (e), follow-ups to the end: only useful if the human chooses (e).
- How long an answer of "keep" lasts: it reuses `NEXT_WINDOW`.
- A cap on the number of titles shown: the 61 titles are 6,223 characters.

## Part 7 (C7): the recommended rule tried on past closes

The rule tried: at a close, take the window of the last 5 closes. If the issue claimed next (the plan's next entry) has an area that holds 3 or more of those 5, look at the titles of the issues that are approved, unblocked and not in that area, and suggest the first by plan order. Otherwise continue the plan. The backlog at each close is rebuilt from `created_at`, `closed_at` and the first `approved` label event. "What was done" is the issue whose Claim came next after the close. Seven closes, four of them in the guard run.

| Close | Window areas (last 5 closes) | Rule suggests | What was done | Better? |
|---|---|---|---|---|
| #298, 12-18T02:52 | docs 4, workflow 1 | Continue the plan (next issue is workflow, 1 of 5) | #219, claimed 12-18T03:16 | Same. The raw share check (docs 4 of 5) would have spoken for no reason. |
| #294, 12-20T11:00 | docs 3, workflow 2 | Continue the plan | #288, claimed 12-21T16:57 | Same. |
| #280, 12-22T07:14 (guard run) | workflow 3, environment 1, guard 1 | Continue the plan: #283 (guard 1 of 5) | #283, claimed 07:16 | Same. The raw check (workflow 3 of 5) would have redirected away from #283, which the human had just folded #280's finding into: worse. |
| #283, 12-22T18:02 (guard run) | workflow 2, guard 2, environment 1 | Continue the plan: #273 (guard 2 of 5) | #273, claimed 18:51 | Same. The run had not reached 3. |
| #273, 12-25T09:41 (guard run) | guard 3, workflow 1, environment 1 | Look at the titles. Suggest #242 (workflow; approved 2026-12-03; trigger #257 closed 2026-12-04; plan row 1b). Alternatives: #310 (the plan's next entry; it was labelled `approved` at 13:20, 3 h 39 min after this close, so it could be offered only as the plan's entry) and #141 (approved 2026-11-19). 21 approved, open issues were not in guard; only #242's trigger was checked. | #310, claimed 12-25T13:21 | Probably better. The human's order of 12-26 put #242 first and said guard issues are not next by default. Not proven: #310 closed a known `git for-each-repo` push bypass, and #242 took 10 h 53 min from Claim to close (12-27T02:19 to 13:12). |
| #310, 12-26T09:16 (guard run) | guard 3, workflow 1, environment 1 | Look at the titles. Suggest #242 again. #286 (the plan's next entry) was labelled `approved` at 12-26T10:01, 45 minutes after this close, so the rule's list could not offer it as an approved issue. | #286, claimed 12-26T10:01 | Probably better, for the reason at #273. This is where the question repeats unless the human's earlier answer is read. |
| #286, 12-27T01:53 (guard run) | guard 4, environment 1 | Continue the plan: next entry #242, as the human's 12-26 order says (guard 0 of 5 for #242) | #242, claimed 02:19 | Same. The rule gives the human's answer two closes earlier than the human gave it. |

Cases where the rule does worse:
- **Raw share, no next-issue condition.** At #280, #294 and #298 it speaks and points away from the plan; at #280 the plan was right. Hence the refined condition.
- **Repeating a settled question.** At #141, #242 and #325 the refined rule speaks about #258 and #269, which the human had placed in the order of 12-26. The target must read that dated order and stay quiet. If the plan keeps no dated order line, the human gets asked again. This is the failure the human told the orchestrator to avoid (summary of 2026-12-28, "don't raise settled questions again").
- **Close date, not work date.** #187 (built 11-22) and #141 (built 12-24) closed on 12-29 and 12-27 and counted as recent workflow and robustness work. At #325 and #269 this raised workflow to 3 of 5. The window should use the Claim time where there is one; #187 and #141 have none.
- **Parallel issues.** #226 was claimed 12-16 and closed 12-22. "The Claim after the close" is a poor stand-in for what was chosen at that close, and the human's actual reasoning for #226 and #141 is not recorded.
- **A chain on purpose.** (d) alone breaks the order of #280, #283 and #273. Only the plan's own trigger text says they must land one after another.
- **Area from titles.** The trial's areas are the report author's reading. A script would use merged paths or `Expected paths:` and the trial does not show how close the two are. Not tested.

## Part 8 (C8): how the choice reaches the human

One suggestion, its reason, at most two alternatives, in plain words (the human reads "short, plain, non-technical messages best: what happened, a recommendation, one clear question", handover summary of 2026-12-28). The message is sent only when the target flags; otherwise the orchestrator continues the plan and says which issue it takes.

Example, from the trial at #273's close (the human was not asked then):

> The last five closes were three guard issues, and the plan's next entry, #310, is a guard issue too. I suggest #242 (stop only where git can't roll it back): you approved it on 3 December and nothing blocks it. Other choices: #310, which you placed after #273 on 22 December, or #141 (the filesystem audit, approved since 19 November). Which one?

Rules:
- The human's word wins. A number, or "keep" (stay on the plan), settles it.
- A settled question isn't raised again. The answer is a dated line in the plan's order section, the same place today's orders sit ("Order after #286 (the human, 2026-12-26)"). The target stays quiet for the issues that line names, and for the area it answered, for the next `NEXT_WINDOW` closes. If the human's latest dated order is later than the day the share first reached the count, the target does not speak.
- The message carries no grade, setting name or issue body text.

## Part 9 (C9): recommendation, cost, follow-ups

### Options

| Option | What it is | Cost | What the trial says |
|---|---|---|---|
| O0. Keep today's rule | Nothing new. The sentence in `filed.md` ("When it isn't clear what matters most, look over the open issues' titles first") stays in the plan file only. | No issue. The cost is the next drift: a rule in one planning file does not stop an agent that doesn't read it. | The guard run happened under this rule, and the human had to ask. |
| O1. Rule text only | A rule in `process.md`, Backlog: the refined share check, titles first, at most 3 bodies, a dated order line to settle a question. No script. | One kit-doc issue (Standard, `process.md` is protected so a Decision trailer or the human's approval applies). Small. | Repeatability is low: each agent counts areas by reading, and the area is a judgement. |
| O2. Rule text plus a read-only target and three settings | O1, plus `make next-issue`, `NEXT_WINDOW`, `NEXT_AREA_SHARE`, `NEXT_BODY_LIMIT` and an order that follows `templates/roadmap.md`. | One kit issue: Regular to Extended, Reasoning Normal. The scripts under `agent-kit/scripts/` run live, so its own checks change while it is built. The closest recorded size is #294 (`make next`, a read-only advisor): Claim 2026-12-18T11:37, closed 12-20T11:00, with 18 files changed or added (its session summary). Tokens and tool uses of its launches: not recorded. | The refined rule, with the human's dated orders read, speaks at 3 of 22 closes. At the two guard-run closes where it speaks (#273, #310) its suggestion, #242, is what the human put first on 12-26. |
| O3. Grades first (b) | Wait for #209, rank by grade. | Larger, and already an open issue (#209). | Nothing to try: no issue has a grade. |

### Recommendation

**O2, built as one issue.** The window count, the area and the dated order are what make the answer the same each time, and a text-only rule (O1) leaves each of them to the agent's reading. O0 is the cheapest, and the human may prefer it if the guard run was a one-off. The evidence is one run: seven closes tried, of which the rule would have changed two (#273 and #310), left four unchanged, and agreed at #286 with an order the human wrote. Whether the two changes were better is not proven.

Cost of O2: one new issue, Standard tier. It changes `agent-kit/process.md` (Backlog and Lifecycle step 1), `customizing.md` (three settings), `scripts/settings.py` and `templates/agent-kit.conf.template`, one new script with tests, a `Makefile` target and its blueprint row, and the CHANGELOG. All of these are protected paths, so the human approves the exact diff.

### Follow-ups needed (none filed; the human chooses)

1. **One issue for O2** (if the human chooses it). Its criteria would be the rule text, the target, the three settings, the order format of `templates/roadmap.md`, and a trial of the target on the seven closes of Part 7.
2. Nothing else is needed. These already exist: #209 (grades; the grade trigger waits for it) and #317 (recording suggestions and how they turned out; out of scope here, as the issue says). Two possible small issues are left out on purpose: converting `filed.md` to the roadmap layout (part of 1) and using Claim time for the window (part of 1).

If the human picks O1, a docs-only issue replaces 1. If the human picks O0, no issue is filed and this report is the record.

**The human's recorded choice:** not recorded. The human has not chosen. The orchestrator records the choice in an `Orchestrator:` comment on #316 and files follow-ups only after it.
