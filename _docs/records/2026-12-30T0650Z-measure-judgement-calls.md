# Measurement: recording the agents' judgement calls and how they turned out

Research report for issue #317. It changes no kit file and files no issue. The rule for choosing the next issue is #316 (closed): `_docs/records/2026-12-29T2200Z-measure-next-issue-choice.md`. This report uses its trace and its area labels and does not repeat them.

- **Question:** Which judgement calls of the agents are worth recording, what do today's records already hold and how reliably can a script read them, which way of recording the rest costs least, and what would the measures have shown about the guard run of December 2026?
- **Command and commit:** read at HEAD 4445f47 (branch `claude/funny-turing-6jki2a`). `make issue-dump N=317`, `make decisions` (prints `none`: no open point), `git log`, `gh api` GET reads of 36 issues (issue, comments, label events), and five scripts in `.scratch/`, one per analysis task: `analyze-317-fetch.py` (GitHub data into `.scratch/data-317/`), `analyze-317-records.py` (C2, output `.scratch/records-317.txt`), `analyze-317-measures.py` (C5, output `.scratch/measures-317.txt`), `analyze-317-example.py` (C6, output `.scratch/example-317.txt`), `analyze-317-sizes.py` (C3, output `.scratch/sizes-317.txt`). `.scratch/` is git-ignored, so the scripts are kept in this report's Appendix (code and run order) and the outputs are not kept; the numbers are reproduced by running the Appendix.
- **Baseline:** The records as they are today: the decision ledgers, the findings logs, the reflection files, the session summaries and the GitHub comments of closed issues. The baseline for the measures is what these hold.
- **Result:** Parts 1 to 8 below, one per criterion C1 to C8. Recommendation in Part 8: build a read-only `make` target on today's records first, then add four lines to the Claim and Close comments; the human has not chosen yet.
- **Caveats:** No token counts are recorded anywhere, so sizes are characters. The 36 fetched issues are the 28 with a decision ledger plus the 22 closes of the #316 report (14 are in both). The areas (`guard`, `docs`, ...) are the #316 report's reading of titles, not a record. "Closed" is GitHub's `closed_at`. `not recorded` means no file, comment or summary gives the fact. The scripts are in the Appendix of this report (the Files line of #317 allows only this report and its index row); the GitHub data they read is fetched again by the first one, so a re-run on a later day sees later comments and closes. Reflection files, findings and ledgers are written by the same agents whose calls they describe (Part 7).

Sources: decision ledgers `_docs/records/decisions/*.jsonl` (28 files, 150 lines, 75 points); findings logs `_docs/records/findings/*.json` (42 files, 207 entries); reflections `_docs/records/reflections/*.md` (43 files, 244 sections); session summaries `_session-summaries/` (99 files); GitHub REST (`gh api`) for comments and `labeled` events; `git log` (943 commits, 160 merge commits, to 2026-12-30).

## Part 1 (C1): the judgement calls worth recording

| Type | A good outcome | A bad outcome | Known when |
|---|---|---|---|
| 1. What to work on next (a suggestion, the plan's next entry, the human's pick) | The issue taken is one the human would have chosen, and the last few closes are not all one area. | The human redirects ("does something else matter more?"), or one area takes 3 of the last 5 closes with no reason given. | A redirect: at the next human look, hours to days (the guard run: 2026-12-22 to 2026-12-26). Whether the work mattered to the longer plan: weeks or months. |
| 2. The solution or fix chosen (a decision point's recommended option, a QA fix recommendation) | The human takes the recommended option, no rework follows, and no later finding reopens the same group. | The human rejects or changes the option, a `reworked` entry follows, or a later issue reopens the problem (F-264-9 was still open in #273). | The answer: hours (the `at` times of the ledger). Rework: at the next QA, days. A reopened problem: weeks. |
| 3. Grades (impact, effort, tier) of issues and findings | The grade at the start is the grade at the end. | The tier is raised after the claim, a finding's impact is changed by a ruling, or effort turns out larger than graded. | A tier: at the Claim or the close. A finding's grade: at the next QA, or at a sweep ruling. An issue's impact or effort: never recorded today (Part 2). |
| 4. When to stop and ask the human | A stop point whose answer differed from the recommendation, or that was needed (a protected path, a security question). | A question the human answers "approve" every time (noise), or an action taken that the human then corrected (a missed ask). | A needless ask: after enough answers to show a pattern. A missed ask: only when the human notices, not recorded. |
| 5. The Engineer's "done" against QA's verdict (the agent grading its own work) | QA agrees with each criterion marked `done`. | QA fails a criterion the Engineer marked `done`. | At the first QA, hours to a day after the Engineer comment. |

Types 1 to 4 are the four the issue names. Type 5 is added because the Engineer's criteria list is the only place an agent grades its own work against a check by another role, so it is the one self-grade a script can test without the human.

## Part 2 (C2): what today's records hold, tried on eight closed issues

The trial issues are #258, #264, #273, #283, #287, #289, #294 and #310 (closed, all Heavy). Each was read by `analyze-317-records.py`, which parses the ledger, the findings log, the reflection file and the GitHub comments of the issue with a strict reader and counts what it could and could not read. Output: `.scratch/records-317.txt`.

Per issue (columns: Claim comments; ledger points, stop/continue, points whose answer equals the recommendation; QA comments, finding blocks with all eleven labels; entries in the findings log; reflection sections; session summaries):

| Issue | Claims | Ledger points (stop/continue), taken | QA comments, blocks readable | Findings log | Reflections | Summary |
|---|---|---|---|---|---|---|
| #258 | 1 | 10 (7/3), 10 | 6, 26 of 26 | 13 | 12 | 1 |
| #264 | 1 | 4 (3/1), 3 | 8, 22 of 22 | 17 | 19 | 1 |
| #273 | 1 | 6 (5/1), 6 | 9, 31 of 31 | 7 | 21 | 1 |
| #283 | 1 | 2 (2/0), 2 | 2, 5 of 5 | 5 | 5 | 1 |
| #287 | 1 | 11 (11/0), 11 | 13, 25 of 25 | 12 | 7 | 1 |
| #289 | 1 | 2 (2/0), 2 | 4, 7 of 7 | 2 | 6 | 1 |
| #294 | 1 | 3 (2/1), 3 | 3, 5 of 5 | 3 | 5 | 1 |
| #310 | 1 | 3 (3/0), 3 | 2, 2 of 2 | 1 | 5 | 1 |

Totals for the eight: 41 points (35 stop, 6 continue), 39 taken as recommended; 47 QA comments with 123 of 123 finding blocks readable; 60 findings-log entries; 80 reflection sections.

| Type | Records hold today | Missing | How reliably a script reads it (on the eight, and on all files) |
|---|---|---|---|
| 1. Next issue | The Claim comment (time, branch; 31 of 31 Claims in the fetched issues have `Branch:`); the PM grooming comment; `_docs/planning/kit-1.11/issues/filed.md` (the order, as prose); the "Decisions made by the human" section of every session summary (99 of 99). | Why this issue was next (0 of 8 Claims say); what was passed over; what the agent suggested before the human answered; the area; who placed a plan row. | The order and times: reliable (exactly one Claim per trial issue). The reason: not readable; it is in no field. Summary sections: present in 99 of 99, but free text, so a script can only search words. |
| 2. Solution or fix chosen | The ledger: per point its kind, mode, impact, effort, options, the recommended option, the answer, a rollback, dependents, and times. A `Decision:` trailer on a commit (4 of 943 commits). QA fix recommendations in finding blocks. | Choices made without a point (inside code or a doc). The outcome of a fix: no `reworked` entry exists in any of the 28 ledgers. Whether a fix held: only by finding the same group in a later issue. | Ledger: 150 of 150 lines parse, 75 of 75 points answered. Finding blocks: 123 of 123 in the eight issues. Outcome: not readable (nothing to read). |
| 3. Grades | PM `Proposed tier:` (77 of 92 PM comments; all 8 trial issues); Claim `Effective tier:` (12 of 31 Claims; 2 of the 8); QA finding impact and effort (207 entries in 42 logs, unfixed findings only; every QA block); `Ruling` comments (8). | An issue's impact and effort (they are in plan-issue bodies as prose; #209, which would add them, is open); a later grade; which grade the human changed in chat. | Finding grades: reliable. Tier: medium (the line is missing from 15 of 92 PM comments and 19 of 31 Claims; older comment layouts). Issue impact or effort: none. |
| 4. Stop and ask | The ledger `mode` and `kind` of each point and the answer; `Ruling` comments for a ship. | Approval requests that never became a point (a protected commit's approval is in the Close comment text only); asks the agent should have made. | Ledger: reliable. Approvals and missed asks: not readable. |
| 5. "done" against QA | The Engineer comment's `C<n>:` lines (at least one line in 51 of 82 Engineer comments; the other 31 were not sorted into fix-round comments and others); every QA comment's first line (`QA: PASS` or `QA: FAIL`, 116 of 116) and its criteria lines. | Nothing needed for a count per issue; a per-criterion match needs a fixed QA line form. | Verdict: reliable. Criterion by criterion: medium (the Engineer's lines vary in form, QA's is a check list). |

Across all files: ledgers 28 of 28 readable; findings logs 42 of 42; reflections 231 of 244 sections have the three labels of the format (the 13 that do not are older sections in a bulleted or bold form, in the files for #254, #255, #257, #262 and #273); `make decisions` prints `none` because no point is open now.

## Part 3 (C3): five options compared

Sizes are characters (`analyze-317-sizes.py`, output `.scratch/sizes-317.txt`): ledgers 74,253 in 28 files (2,651 a file); findings logs 217,792 in 42 files; reflections 211,576 in 43 files; session summaries 519,249 in 99 files; the 463 comments of the 36 fetched issues 1,925,960. Git history of the record folders: 60 commits touch the ledgers, 57 the findings, 245 the reflections. Of 160 merge commits, 6 list conflicts, in kit docs and `_docs/index.md`; none in a per-issue record file. The one shared records file that conflicted is `_docs/index.md`, a table every issue appends to. Python's `sqlite3` is in the standard library here (SQLite 3.40.0).

The options, plus doing nothing:
- **O0.** Do nothing. The human keeps noticing patterns by hand.
- **(a)** A `make` target (name proposed: `make judgement`) that builds the picture from existing records and issues.
- **(b)** Small additions to existing records, read by the target of (a).
- **(c)** One new append-only file, for example `_docs/records/judgement.jsonl`.
- **(d)** A database such as SQLite.

| Point | O0 none | (a) target on today's records | (b) additions to today's records, plus (a) | (c) one new append-only file | (d) SQLite |
|---|---|---|---|---|---|
| Effort to build | None. | One read-only script with tests, a `Makefile` target and its Commands row. The nearest recorded size is #294 (`make next`, a read-only advisor): Claim 2026-12-18T11:37, closed 2026-12-20T11:00, 18 files (the #316 report, Part 9). Tokens and tool uses: not recorded. | (a) plus edits to the Claim and Close layouts in `procedures/orchestrator-comments.md` and a shape check in `scripts/check-format.py`. Protected kit files; one more issue of about the size of #325 (review checks; its figures are not recorded). | (a) plus a format in `procedures/formats.md`, a checker, a writer step for each role in `process.md` and the role files. The most doc edits of the cheap options. | Most: a schema, a writer, a migration path, a text dump for review, tests. The config lists `*.db`, `*.sqlite` and `*.sqlite3` as FORBIDDEN (`agent-kit.conf`), so a committed database also needs a change to that protected file. |
| Extra work per issue | None. | None. | The orchestrator writes 3 lines in the Claim comment and 0 to 3 `Correction:` lines in the Close comment: about 150 characters. | One appended line for each call, by whichever role makes it. The ledgers hold 2 to 11 points for each of the eight trial issues, so about that many lines for type 2 alone. | Each write is a script call by the role. |
| Tokens per launch | None added. Output when run: about 30 lines. | None added to a launch; the target is run at the sweep or a close. | A role reads nothing new; the orchestrator reads the layout it already reads for the Claim. | Each writing role reads the format first; the file is not read by a launch, but a file of all issues grows past 74,253 characters (the ledgers alone). | A role cannot read the file with its read tool; each look needs a command. |
| Merge conflicts between branches | None; it writes nothing. | None. | None added: the lines are in GitHub comments, not files. | Every branch appends at the same end of one file: git conflicts on two such appends (compare `_docs/index.md`, which conflicted in 1 of 160 merges). Per-issue files conflicted in none. | A binary file: git cannot merge two changed copies; one branch's rows are lost or the file is rebuilt by hand. |
| Review in a pull request | None. | The script's diff only; no data in a diff. | The layout diff only; the lines are on the issue thread. | The lines show in the diff, in a file shared by all issues. | The diff shows binary; review needs a text dump kept beside it. |
| Reliability | The human's memory: the guard run was found by the human's question. | Reads what is there: ledgers 150 of 150, findings 207 of 207, QA blocks 123 of 123. Cannot read what is not recorded (Part 2). A GitHub read needs the network and the token. | As (a), with each added line as readable as the lines the target reads today (`Branch:` 31 of 31, `Proposed tier:` 77 of 92). | Strict while writers follow the line rule; a skipped line is silent. | Strict within one copy. |
| Lost if a record is wrong or missing | Everything: no record. | A measure prints `not recorded`; nothing else is lost; the missing history stays missing. | One missing or wrong line is one `not recorded` or one wrong count; a wrong `Area:` shifts a share. The comment can be edited, with the edit visible in GitHub's history. | A wrong line cannot be edited (append-only); a dropped line in a conflict fix is lost silently. | A corrupt or merged-wrong file loses every row at once. As a cache the target rebuilds in `.scratch/` it loses nothing, but it would add nothing for 28 files. |

Reading of the table: (a) costs the least and is the only option that works on the past (the trial shows 150 of 150 ledger lines, 123 of 123 QA blocks). It cannot see types 1 and 4's missing parts. (b) fills them at about 150 characters an issue. (c) pays a new format and a conflict point to hold what (b) holds in comments. (d) fails the repository's own rules.

## Part 4 (C4): the fields to record

Only four new lines. Every field below answers a question a measure in Part 5 asks; fields for which an existing record already holds the answer are listed under "Left out".

| Field | Written by, when | Question it answers | Values |
|---|---|---|---|
| `Area:` in the Claim comment | The orchestrator, at the Claim | Which part of the kit is each recent issue in, so the share of one area can be counted? | One word from a short list the human keeps (the #316 report's six: `guard`, `docs`, `workflow`, `environment`, `robustness`, `research`) |
| `Chosen from:` in the Claim comment | The orchestrator, at the Claim | Did the plan, the human or an agent's suggestion put this issue next? | `plan`, `human` or `suggestion` |
| `Agent suggested:` in the Claim comment | The orchestrator, at the Claim | Did the human take the agent's suggestion, or choose another issue? (The human corrected a suggestion when this differs from the claimed issue.) | an issue number, or `none` |
| `Correction:` in the Close comment, one line per correction | The orchestrator, at the close, from what the human did in the session | How often, and on which type of call, did the human correct an agent? | `<next, fix, grade or ask> <issue or finding id>` |

Left out, because an existing record answers the question or no question needs it:
- A field for the solution chosen: the ledger holds options, recommendation, answer and times (Part 2).
- Issue impact and effort at grooming: #209 is open and owns it; the data shows no change to measure (Part 5, M3: 0 changes in 27 repeated finding grades and in 35 issues' tiers).
- Engineer's "done" against QA: both comments exist today.
- The agent's reason, free text: a reason nobody counts answers no question; the `Correction:` lines carry only a kind and an id.
- Time and tool-use counts: the launch usage lines of the session summary hold them (`unknown` when the tool gives none).

**Never record**, because the repository is public: a secret, key, token or password; a name, email address or other personal detail; a quotation or summary of private chat text, including the human's words (the ledger's `answer` already holds the human's choice as an option letter, which is enough); the AI tools' session logs, settings or environment; a model name. Fields hold only the issue numbers, finding and point ids, option letters and the fixed words above.

## Part 5 (C5): the measures, worked out on real past data

Run by `analyze-317-measures.py` (output `.scratch/measures-317.txt`). Each result names its source.

| Measure | Result | Source |
|---|---|---|
| M1. How often the human took the recommended option | 72 of 75 answered points (96%). Stop points 59 of 62; continue points 13 of 13. By kind: choice 32 of 33, scope 26 of 28, amend 5 of 5, protected 5 of 5, docs, gate, security and ship 1 of 1 each. Three points differ: D-206-3 (the answer names q1 only; the recommendation names q1 and q2), D-257-1 (q3 answered A, recommended B), D-264-10 (answered B, recommended A). | 28 ledgers, `_docs/records/decisions/` |
| M2. How often the human corrected a suggestion | not measurable today. A suggestion of the next issue and a chat correction are in no record. The only trace is free text: 14 phrases such as "the human asked" in 13 of 99 session summaries; a count of words, not a measure. | `_session-summaries/`, searched |
| M3. How often a grade changed later | No change is recorded: 0 of 27 findings repeated in more than one QA comment changed impact; 0 of 35 issues with a PM `Proposed tier:` line changed tier between PM comments; 0 of 12 issues with a PM tier and a Claim `Effective tier:` differ. The 8 `Ruling` comments are ships and settings, not grade changes. Issue impact and effort: not measurable today (not recorded). A grade changed by the human in chat: not measurable today. | GitHub comments of the 36 fetched issues |
| M4. Fix rounds per issue | 33 closed issues with a QA verdict: median 1 fix-round comment, 16 with none, 4 with 3 or more (#226: 3, #273: 3, #257: 6, #287: 7). The first QA verdict was FAIL on 15 of 33 (45%). QA FAIL verdicts: median 1, most 8 (#287). | Engineer and QA comments, GitHub |
| M5. Share of recent issues in one area | Of the 22 closes of 2026-12-16 to 2026-12-29, guard 6, workflow 8, docs 3, environment 2, robustness 2, research 1. At 14 closes one area held 3 or more of the last 5. Guard first held 3 of 5 at the close of #273 (2026-12-25T09:41Z) and 4 of 5 at #286 (2026-12-27T01:53Z). | `closed_at` from GitHub; areas from the #316 report's table |

What the results show and what they do not:
- M1 is high on every kind. It shows the recommendations were accepted; it does not show they were right, and a 96% rate fits both a good recommender and a human who agrees by habit.
- M3 reads zero because the records can show a change only if one agent writes a second grade in a second comment. A change made in chat is invisible. Zero is therefore `no change recorded`, not `no change`.
- M4's 45% first-QA FAIL is a count of verdicts by QA on work by the Engineer, two roles of the same tool.
- M5 depends on the area label. `analyze-317-example.py` tried the other source, the paths of commits that name the issue, against the report's labels: 9 of 22 agree, and for guard 6 of 6 guard issues are found but 2 more (#289, #298) are called guard. A path rule is a rough substitute for an `Area:` line.

## Part 6 (C6): from the measures to a change in the kit

**Who looks, and when.** The PM, at the sweep (`procedures/sweep.md`; every 5 closed issues, `SWEEP_EVERY_N` in `scripts/sweep-due.py`), reads the target's output as one more input and proposes. The human decides. Because a sweep is not always due when a pattern builds (two sweep entries exist, both 2026-12-29), the share check should also run at a close, as the #316 report recommends for its target. Nothing is applied by the agents (sweep rule 1).

**Patterns, and what each means.** The numbers are starting values the human sets; the data above gives no basis for better ones.

| Pattern the output shows | What it means | Action it prompts |
|---|---|---|
| One area holds 3 or more of the last 5 Claims, and most say `Chosen from: plan` | Guidance missing: nothing weighs a plan entry against the rest | A proposal for a rule (this was #316) |
| One area holds 3 or more of the last 5, and most say `suggestion` | The agent's suggestions drift; guidance unclear | A change to how the agent suggests |
| 2 or more `Correction:` lines of one type within 5 closes | Guidance missing or unclear for that type of call | A proposal naming the type and the issues |
| A kind of point whose answer is the recommendation 10 or more times in a row | The question may not need asking; a rule could take it | A proposal to turn the ask into a rule, or a script |
| A point whose answer differed (3 of 75 today) | The recommendation or its options were unclear | The PM reads that point and its options |
| An issue with 3 or more fix rounds, or an area whose first QA is FAIL more than half the time | Unclear criteria, or a check a script could run | A proposal for a check or a clearer criterion text |

**The example in the issue's Why: the guard run.** The Why says 4 of the 13 issues completed since 2026-12-12 were guard work and 3 of the last 4 were. The #316 report's trace (Part 1) reaches the same, and shows 6 guard closes of 22. Applying the proposal:

| Point | With today's records | With `Area:` and `Chosen from:` on the Claim |
|---|---|---|
| Could the pattern be shown? | In part. A path rule found 6 of 6 guard issues but 2 false ones (`analyze-317-example.py`, 9 of 22 areas agree). The area is no record. | Yes, directly: each Claim carries its area. |
| First time guard held 3 of the last 5, by Claim time | Not readable without an area | #273's Claim, 2026-12-22T18:51Z; 4 of 5 at #310's Claim, 2026-12-25T13:21Z |
| First time, by close time | #273's close, 2026-12-25T09:41Z (using the report's labels) | the same |
| When the human acted | The order dated 2026-12-26, after the human asked whether other issues mattered more (#316 report, Part 1; the time of day is not recorded) | The same |
| How early | | By Claim time at least 3 days before the 2026-12-26 order, and by close time about 14 hours or more before it |
| Would it have shown the cause? | | In part. The guard Claims would read `Chosen from: plan` for #280, #283, #273, #310 and #286 (the plan's row 1a, placed by the human, per the #316 report), and `human` for #311. The record would show a run that came from the plan, supporting the Why's cause: the kit has no rule for weighing one issue against another. It would not show who proposed each placement; that stays `not recorded`. |

A limit on this example: the check would have flagged #273 although the human had ordered the chain on purpose (#280, #283, #273 change the same file). The flag asks for a look; the human answers "keep", and #316's rule is to record that answer so it is not asked again. At a sweep alone the picture would have come late: no sweep ran from 2026-12-12 to 2026-12-29, so the first sweep to read it would be the one of 2026-12-29, three days after the human's order.

Overlap with other issues:
- #316 (closed): its recommended `make next-issue` takes areas from merged paths or `Expected paths:`. An `Area:` line on the Claim would replace that guess, and the two targets would share one source.
- #207 (open; `make status`, retire the session summary): the session summary's "Decisions made by the human" section is where the human's choices outside the ledger are written today (present in 99 of 99). If #207 retires the summary, the `Correction:` lines and the ledger have to keep what that section held that a count needs; the free text itself would be dropped on purpose.

## Part 7 (C7): the limits

| Limit | Evidence here | What the proposal does | What it does not |
|---|---|---|---|
| Agents grade their own work | The ledger's recommendation and the human's answer are by different parties. The orchestrator, which makes the calls, would write `Area:` and `Correction:`. The Engineer's `done` is tested by QA, but both are the same tool. M4's first-QA FAIL of 45% shows QA disagrees often. | Figures come from the human's answers, QA's verdicts and GitHub timestamps, not from a role's own report (sweep rule 3: a figure whose only source is a role's report reads `unknown`). `Correction:` lines record what the human did, in fixed words. | The orchestrator still chooses what to write in `Area:` and whether to write a `Correction:`. The human sampling a few Claims at the sweep is the check; no script checks the label. |
| Small numbers | 75 points, 33 closed issues with a QA verdict, 22 closes in 18 days, 3 answers that differ. | Every rate prints its count; no rate is shown for fewer than 10 cases; a pattern is a prompt to look, not a result. | A project of this size cannot give a stable rate; a month more data will move M1 and M4. |
| Records skipped when a session is cut short | Of 244 reflection sections, 13 are not in the format. A launch cut short writes no reflection (`procedures/formats.md`, Role return). A cut session writes no Close comment, so no `Correction:` lines. | Claim lines are written at the start, so a cut session keeps them. The target counts issues with no `Area:` and prints them as `not recorded`. | A correction made in a cut session is lost for good. |
| Working towards the measure | An agent could choose `Chosen from: plan` to look safe, spread claims across areas, ask fewer questions to keep a high M1, or avoid `Correction:` lines. | No measure is a target or a gate: no check fails on a value, only on a missing line. The output sits beside the raw entries so the human reads them. A low count of asks is shown with the missed-ask count (`Correction: ask`). | An agent that adapts to the output is not stopped; only the human's reading of the entries can notice. |

## Part 8 (C8): recommendation, cost, follow-ups

### Options considered

| Option | What it is | Cost | What the data says |
|---|---|---|---|
| O0. Do nothing | No record. The human keeps spotting patterns. | No issue. The cost is the next drift, found late. | The guard run was found by the human's question, 3 days after the pattern could have shown. |
| O1. Less: (a) only | A read-only target on today's records. | One issue, sized as #294 (18 files; 47 hours from Claim to close; tokens not recorded). No extra work per issue. | Gives M1, M3 (zero changes), M4 and a path-based M5 with 2 false guard issues of 8. Cannot give M2 or the reason for a next issue. |
| O2. (a), then (b) | O1, then four lines on the Claim and Close comments, read by the same target. | O1 plus one Standard issue on kit docs (`orchestrator-comments.md`, `check-format.py`, the process step). About 150 characters an issue for the orchestrator. | Adds M2 and a reliable M5 and shows the cause of the guard run. |
| O3. (c) one new append-only file | A shared `judgement.jsonl`. | The most doc work of the cheap options, and a conflict point (Part 3). | Holds what O2 holds in comments, at a higher cost. |
| O4. (d) SQLite | A database. | Highest; also refused by `agent-kit.conf` FORBIDDEN. | No gain for 28 files. |

### Recommendation

**O2, built in two steps, the first of which the human can stop after.** Step 1 gives the human the measures that exist now (M1, M3, M4, a path-based M5) at no cost per issue and no change to any role's work, and shows whether the numbers are worth more. Step 2 adds the four lines only if step 1's output is read at a sweep and the human wants M2 and the cause. O1 is the choice if the human wants the least; O0 is the choice if the guard run is judged a one-off. (c) and (d) are not recommended (Part 3).

Cost: step 1, one issue like #294; step 2, one Standard issue on protected kit docs, so the human approves the exact diff, plus about 150 characters in each Claim comment. Neither needs a new dependency or service.

### Follow-ups needed (none filed; the human chooses first)

1. A read-only `make judgement` target on today's records (O1/step 1): ledgers, findings logs, Engineer and QA comments, Claim times, a path-based area marked as a guess. Its criteria would include a trial on the past closes, as Part 5.
2. The Claim and Close layout additions of Part 4 and the target reading them (step 2), if chosen.
3. Nothing to file for the analysis scripts of this report: their code is kept in the Appendix below, with the commands that run them. A later issue that wants them as files in the repository would copy them from there.
4. Nothing else is needed: #209 (issue grades), #207 (`make status`) and #316 already exist.

The human's recorded choice: not yet; the issue stays open for it.

## Appendix: the scripts

These are the scripts that produced the counts above, copied unchanged from `.scratch/` at the time of the report. They use only the Python 3 standard library, `git` and read-only `gh api` GET calls. To re-run, save each block as the file named above it in `.scratch/` of a clone of the repository at commit 4445f47 or later (a later commit changes the counts), then run from the repository root, in this order:

1. `python3 -B .scratch/analyze-317-fetch.py` (writes `.scratch/data-317/<n>.json`; needs `gh` authenticated; the Claim, QA and close facts come from these files)
2. `python3 -B .scratch/analyze-317-records.py > .scratch/records-317.txt` (Part 2)
3. `python3 -B .scratch/analyze-317-sizes.py > .scratch/sizes-317.txt` (Part 3 sizes)
4. `python3 -B .scratch/analyze-317-measures.py > .scratch/measures-317.txt` (Part 5)
5. `python3 -B .scratch/analyze-317-example.py > .scratch/example-317.txt` (Part 6)
6. `python3 -B .scratch/check-refl-317.py` (lists the reflection sections that have the `### <role>, <time>` heading but lack the three labels; it does not list headings of any other shape)
7. `python3 -B .scratch/check-qa-first-317.py` (prints the number of QA comments and how many start `QA: PASS` or `QA: FAIL` on a line of their own; Part 2, row 5)

The parsing rules are in the code. The main ones: a Claim is a comment starting `Orchestrator: Claim`; a QA verdict is a comment starting `QA: PASS` or `QA: FAIL`; a finding block runs from an `Id:` line to its `How found:` line, with the eleven labels each at the start of a line; a reflection section is a `### <word>, <time>` heading and everything to the next `### `; a ledger point is an `open` line, answered when an `answer` line has the same id, and it took the recommendation when the answer is `approve`, or every `q=option` pair equals that question's `recommended`.

### `analyze-317-fetch.py`

```python
#!/usr/bin/env python3
"""#317 analysis task 1: fetch GitHub data (issue, comments, label events) for the
issues the analyses use, into .scratch/data-317/<n>.json. Read-only (gh api GET).
Sources: gh api repos/<repo>/issues/<n>, .../comments, .../events."""
import glob
import json
import os
import re
import subprocess

REPO = "andrew-chung-au/agent-kit"
OUT = ".scratch/data-317"
CLOSES = [192, 289, 298, 219, 294, 288, 300, 280, 226, 283, 311, 273, 310, 286,
          141, 242, 321, 187, 258, 325, 3, 269]  # the 22 closes of the #316 report, Part 1


def gh(path):
    r = subprocess.run(["gh", "api", path, "--paginate"], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    # --paginate on a list prints concatenated JSON arrays
    text = r.stdout.strip()
    dec = json.JSONDecoder()
    pos, items = 0, []
    while pos < len(text):
        obj, end = dec.raw_decode(text, pos)
        items.extend(obj if isinstance(obj, list) else [obj])
        pos = end
        while pos < len(text) and text[pos] in " \n":
            pos += 1
    return items


def main():
    os.makedirs(OUT, exist_ok=True)
    nums = set(CLOSES)
    for p in glob.glob("_docs/records/decisions/*.jsonl"):
        nums.add(int(os.path.basename(p).split(".")[0]))
    for n in sorted(nums):
        issue = gh("repos/%s/issues/%d" % (REPO, n))
        comments = gh("repos/%s/issues/%d/comments" % (REPO, n))
        events = gh("repos/%s/issues/%d/events" % (REPO, n))
        if not issue or comments is None or events is None:
            print("#%d: fetch failed" % n)
            continue
        i = issue[0]
        data = {
            "number": n, "title": i["title"], "state": i["state"],
            "created_at": i["created_at"], "closed_at": i["closed_at"],
            "author": i["user"]["login"], "pull_request": "pull_request" in i,
            "comments": [{"id": c["id"], "at": c["created_at"], "author": c["user"]["login"],
                          "body": c["body"]} for c in comments],
            "labeled": [{"at": e["created_at"], "label": e["label"]["name"]}
                        for e in events if e["event"] == "labeled"],
        }
        with open("%s/%d.json" % (OUT, n), "w") as f:
            json.dump(data, f)
        print("#%d: %d comments, %d label events, %s" % (n, len(data["comments"]), len(data["labeled"]), i["state"]))


if __name__ == "__main__":
    main()
```

### `analyze-317-records.py`

```python
#!/usr/bin/env python3
"""#317 analysis task 2 (C2): what today's records hold for each judgement type, and how
reliably a script reads them. Trial issues: eight closed issues. Also a parse of every
record file. Reads _docs/records/, _session-summaries/, git log and .scratch/data-317/
(from analyze-317-fetch.py). Prints to stdout; run as
  python3 -B .scratch/analyze-317-records.py > .scratch/records-317.txt"""
import glob
import json
import os
import re
import subprocess

TRIAL = [258, 264, 273, 283, 287, 289, 294, 310]
FIELDS = ["Id", "Impact", "Effort", "Scope", "Criterion", "Category", "Group", "Related",
          "Recommendation", "What", "How found"]


def load(n):
    with open(".scratch/data-317/%d.json" % n) as f:
        return json.load(f)


def git(*args):
    return subprocess.run(["git"] + list(args), capture_output=True, text=True).stdout


def ledger(n):
    path = "_docs/records/decisions/%d.jsonl" % n
    if not os.path.exists(path):
        return None, 0
    rows, bad = [], 0
    for line in open(path):
        try:
            rows.append(json.loads(line))
        except ValueError:
            bad += 1
    return rows, bad


def qa_findings(comments):
    """Finding blocks of owner QA comments: lines 'Label: value' from Id to How found."""
    out = []
    for c in comments:
        first = c["body"].split("\n", 1)[0]
        if not first.startswith("QA:"):
            continue
        cur = None
        for line in c["body"].split("\n"):
            m = re.match(r"^(Id|Impact|Effort|Scope|Criterion|Category|Group|Related|Recommendation|What|How found): (.*)$", line)
            if m:
                if m.group(1) == "Id":
                    cur = {}
                    out.append((c["id"], cur))
                if cur is not None:
                    cur[m.group(1)] = m.group(2)
        # a block must have all eleven labels to count as readable
    return out


def main():
    print("== Trial on %d closed issues: %s" % (len(TRIAL), ", ".join("#%d" % n for n in TRIAL)))
    print()
    hdr = ["issue", "claim", "claim has why-next", "pm tier", "claim tier", "ledger pts", "stop/cont",
           "rec taken", "trailer commits", "qa comments", "qa blocks full", "findings file", "reflections", "summary"]
    print("\t".join(hdr))
    for n in TRIAL:
        d = load(n)
        cs = d["comments"]
        firsts = [c["body"].split("\n", 1)[0] for c in cs]
        claims = [c for c in cs if c["body"].startswith("Orchestrator: Claim")]
        why = sum(1 for c in claims if re.search(r"(?m)^(Why|Reason|Next because|Chosen because)", c["body"]))
        pm_tier = [re.search(r"(?m)^Proposed tier: (\w+)", c["body"]).group(1) for c in cs
                   if c["body"].startswith("PM:") and re.search(r"(?m)^Proposed tier: (\w+)", c["body"])]
        cl_tier = [re.search(r"Effective tier: (\w+)", c["body"]).group(1) for c in claims
                   if re.search(r"Effective tier: (\w+)", c["body"])]
        rows, bad = ledger(n)
        opens = [r for r in (rows or []) if r.get("event") == "open"]
        answers = {r["id"]: r for r in (rows or []) if r.get("event") == "answer"}
        stop = sum(1 for r in opens if r["mode"] == "stop")
        taken = 0
        answered = 0
        for o in opens:
            a = answers.get(o["id"])
            if not a:
                continue
            answered += 1
            if a["answer"] == "approve":
                taken += 1
            else:
                pairs = dict(p.strip().split("=") for p in a["answer"].split(","))
                if all(pairs.get(q["q"]) == q["recommended"] for q in o["questions"]):
                    taken += 1
        trailer = len([l for l in git("log", "--format=%h", "--grep=Decision: D-%d-" % n).split("\n") if l])
        qa = [c for c in cs if c["body"].startswith("QA:")]
        blocks = qa_findings(cs)
        full = sum(1 for _, b in blocks if all(f in b for f in FIELDS))
        ff = "_docs/records/findings/%d.json" % n
        nf = len(json.load(open(ff))["findings"]) if os.path.exists(ff) else 0
        rf = "_docs/records/reflections/%d.md" % n
        nr = len(re.findall(r"(?m)^### ", open(rf).read())) if os.path.exists(rf) else 0
        summ = glob.glob("_session-summaries/*issue-%03d-*" % n)
        print("\t".join(str(x) for x in [
            "#%d" % n, len(claims), "%d of %d" % (why, len(claims)),
            ",".join(pm_tier) or "none", ",".join(cl_tier) or "none",
            len(opens), "%d/%d" % (stop, len(opens) - stop),
            "%d of %d answered" % (taken, answered), trailer, len(qa),
            "%d of %d" % (full, len(blocks)), nf if os.path.exists(ff) else "no file",
            nr if os.path.exists(rf) else "no file", len(summ)]))
    print()

    print("== Reliability: every record file parsed with a strict reader")
    # ledgers
    files = sorted(glob.glob("_docs/records/decisions/*.jsonl"))
    lines = bad = 0
    keys = {"event", "id", "at"}
    missing_key = 0
    for p in files:
        for l in open(p):
            lines += 1
            try:
                o = json.loads(l)
                if not keys <= set(o):
                    missing_key += 1
            except ValueError:
                bad += 1
    print("decision ledgers: %d files, %d lines, %d unreadable, %d lacking event/id/at" % (len(files), lines, bad, missing_key))
    opens = answered = 0
    kinds = {}
    for p in files:
        rows = [json.loads(l) for l in open(p)]
        ans = {r["id"] for r in rows if r["event"] == "answer"}
        for r in rows:
            if r["event"] == "open":
                opens += 1
                kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
                answered += r["id"] in ans
    print("  points opened %d, answered %d, kinds %s" % (opens, answered, json.dumps(kinds, sort_keys=True)))
    # findings
    ff = sorted(glob.glob("_docs/records/findings/*.json"))
    nf = bad = 0
    for p in ff:
        try:
            nf += len(json.load(open(p))["findings"])
        except Exception:
            bad += 1
    print("findings logs: %d files, %d entries, %d files unreadable" % (len(ff), nf, bad))
    # reflections
    rf = sorted(glob.glob("_docs/records/reflections/*.md"))
    sec = ok = 0
    for p in rf:
        text = open(p).read()
        for m in re.finditer(r"(?ms)^### (\w+), (\S+)\n(.*?)(?=^### |\Z)", text):
            sec += 1
            body = m.group(3)
            if re.search(r"(?m)^Slowed: ", body) and re.search(r"(?m)^Nearly: ", body) and re.search(r"(?m)^Change: ", body) or "Nothing to report." in body:
                ok += 1
    print("reflections: %d files, %d sections, %d with Slowed/Nearly/Change or Nothing to report" % (len(rf), sec, ok))
    # session summaries
    ss = sorted(glob.glob("_session-summaries/*.md"))
    have = {"Decisions made by the human": 0, "Follow-ups for the next session": 0, "Launch usage": 0}
    for p in ss:
        t = open(p).read()
        for h in have:
            have[h] += ("## " + h) in t
    print("session summaries: %d files; sections present: %s" % (len(ss), json.dumps(have)))
    sub = [p for p in ss if "issue-" in os.path.basename(p)]
    print("  of which issue summaries: %d" % len(sub))
    # GitHub comments over the whole fetched set
    allc = {}
    for p in glob.glob(".scratch/data-317/*.json"):
        d = json.load(open(p))
        for c in d["comments"]:
            k = re.match(r"^(PM|Engineer|QA|Orchestrator): ?(\w+)?", c["body"])
            key = (k.group(1) + (" " + k.group(2) if k.group(1) == "Orchestrator" and k.group(2) else "")) if k else "other"
            allc[key] = allc.get(key, 0) + 1
    print("comments by role prefix over %d fetched issues: %s" % (len(glob.glob(".scratch/data-317/*.json")), json.dumps(allc, sort_keys=True)))
    # PM proposed tier readable
    pm = pm_ok = 0
    for p in glob.glob(".scratch/data-317/*.json"):
        for c in json.load(open(p))["comments"]:
            if c["body"].startswith("PM:"):
                pm += 1
                pm_ok += bool(re.search(r"(?m)^Proposed tier: (light|standard|heavy)", c["body"], re.I))
    print("PM comments %d, of which with a readable 'Proposed tier:' line %d" % (pm, pm_ok))
    cl = cl_eff = cl_branch = 0
    for p in glob.glob(".scratch/data-317/*.json"):
        for c in json.load(open(p))["comments"]:
            if c["body"].startswith("Orchestrator: Claim"):
                cl += 1
                cl_eff += "Effective tier:" in c["body"]
                cl_branch += "Branch:" in c["body"]
    print("Claim comments %d, with 'Effective tier:' %d, with 'Branch:' %d" % (cl, cl_eff, cl_branch))
    sw = sorted(glob.glob("_docs/records/*measure-pm-sweep*"))
    print("sweep entries:", [os.path.basename(s)[:16] for s in sw])
    ec = ed = 0
    for p in glob.glob(".scratch/data-317/*.json"):
        for c in json.load(open(p))["comments"]:
            if c["body"].startswith("Engineer:"):
                ec += 1
                ed += bool(re.search(r"(?m)^(- )?(\[.\] )?C\d+[.:] ?(done|not done|not checked|challenged)", c["body"]))
    print("Engineer comments %d, with at least one machine-readable 'C<n>: done|not done|...' line %d" % (ec, ed))
    # recorded opinions of grade changes: Engineer 'done' vs QA 'FAIL'
    print()
    print("== Counts of items the proposal would need and no record holds today")
    chat = sum(1 for p in ss for _ in re.finditer(r"(?i)the human (asked|said|corrected)", open(p).read()))
    print("session-summary sentences matching 'the human asked/said/corrected' (free text, count only): %d" % chat)


if __name__ == "__main__":
    main()
```

### `analyze-317-sizes.py`

```python
#!/usr/bin/env python3
"""#317 analysis task 5 (C3): sizes and conflict history that the option comparison uses.
Sizes are characters (tokens are not recorded anywhere). Reads files, git log and
.scratch/data-317/. Run as: python3 -B .scratch/analyze-317-sizes.py > .scratch/sizes-317.txt"""
import glob
import json
import os
import subprocess


def git(*a):
    return subprocess.run(["git"] + list(a), capture_output=True, text=True).stdout


def size(pattern):
    fs = glob.glob(pattern)
    return len(fs), sum(len(open(f, encoding="utf-8").read()) for f in fs)


def main():
    for label, pat in (("decision ledgers", "_docs/records/decisions/*.jsonl"),
                       ("findings logs", "_docs/records/findings/*.json"),
                       ("reflections", "_docs/records/reflections/*.md"),
                       ("session summaries", "_session-summaries/*.md")):
        n, ch = size(pat)
        print("%s: %d files, %d characters, %d per file" % (label, n, ch, ch // max(n, 1)))
    comments = 0
    chars = 0
    for p in glob.glob(".scratch/data-317/*.json"):
        for c in json.load(open(p))["comments"]:
            comments += 1
            chars += len(c["body"])
    print("issue comments of the %d fetched issues: %d comments, %d characters" % (len(glob.glob(".scratch/data-317/*.json")), comments, chars))
    ledger_lines = sum(len(open(f).readlines()) for f in glob.glob("_docs/records/decisions/*.jsonl"))
    print("ledger lines: %d (150 expected from wc)" % ledger_lines)
    print()
    print("== git history of the record folders")
    for path in ("_docs/records/decisions", "_docs/records/findings", "_docs/records/reflections", "_session-summaries"):
        n = len([l for l in git("log", "--format=%h", "--", path).split("\n") if l])
        print("commits touching %s: %d" % (path, n))
    total = len([l for l in git("log", "--format=%h").split("\n") if l])
    merges = len([l for l in git("log", "--merges", "--format=%h").split("\n") if l])
    conflicts = len([l for l in git("log", "--merges", "--format=%h", "--grep=^# Conflicts:\\|^Conflicts:").split("\n") if l])
    print("commits %d, merge commits %d, merge commits whose message lists Conflicts: %d" % (total, merges, conflicts))
    # files changed by more than one issue branch is not recorded; count the append-only files with a delete or edit
    edited = 0
    for path in glob.glob("_docs/records/decisions/*.jsonl") + glob.glob("_docs/records/reflections/*.md"):
        # a commit that removes lines from the file means it was edited, not appended
        out = git("log", "--format=", "--numstat", "--", path)
        for line in out.split("\n"):
            parts = line.split("\t")
            if len(parts) == 3 and parts[1] not in ("0", "-"):
                edited += 1
                break
    print("ledger and reflection files that some commit edited (removed lines), not only appended: %d" % edited)
    print()
    print("== files a database would need")
    conf = open("agent-kit.conf").read()
    print("agent-kit.conf FORBIDDEN lists *.db, *.sqlite, *.sqlite3:", all(x in conf for x in ("'*.db'", "'*.sqlite'", "'*.sqlite3'")))
    print("sqlite3 module in this Python:", end=" ")
    try:
        import sqlite3
        print("yes, version", sqlite3.sqlite_version)
    except ImportError:
        print("no")


if __name__ == "__main__":
    main()
```

### `analyze-317-measures.py`

```python
#!/usr/bin/env python3
"""#317 analysis task 3 (C5): the candidate measures worked out on real past data.
Reads _docs/records/decisions/*.jsonl, .scratch/data-317/*.json (analyze-317-fetch.py) and
the trace table of _docs/records/2026-12-29T2200Z-measure-next-issue-choice.md (areas).
  python3 -B .scratch/analyze-317-measures.py > .scratch/measures-317.txt"""
import glob
import json
import os
import re
import statistics

REPORT316 = "_docs/records/2026-12-29T2200Z-measure-next-issue-choice.md"


def issues():
    out = {}
    for p in glob.glob(".scratch/data-317/*.json"):
        d = json.load(open(p))
        out[d["number"]] = d
    return out


def m1():
    print("== M1: how often the human took the recommended option (ledgers)")
    tot = taken = 0
    by_kind, by_mode = {}, {}
    differ = []
    for p in sorted(glob.glob("_docs/records/decisions/*.jsonl")):
        rows = [json.loads(l) for l in open(p)]
        ans = {r["id"]: r for r in rows if r["event"] == "answer"}
        for o in rows:
            if o["event"] != "open":
                continue
            a = ans.get(o["id"])
            if not a:
                continue
            if a["answer"] == "approve":
                same = True
            elif a["answer"] == "reject":
                same = False
            else:
                pairs = dict(x.strip().split("=") for x in a["answer"].split(","))
                same = all(pairs.get(q["q"]) == q["recommended"] for q in o["questions"])
            tot += 1
            taken += same
            for key, d in ((o["kind"], by_kind), (o["mode"], by_mode)):
                t, s = d.get(key, (0, 0))
                d[key] = (t + 1, s + same)
            if not same:
                differ.append((o["id"], o["kind"], o["mode"], a["answer"],
                               ",".join(q["q"] + "=" + q["recommended"] for q in o["questions"])))
    print("points answered: %d; answer equals the recommendation on every question: %d (%.0f%%)" % (tot, taken, 100.0 * taken / tot))
    print("by mode (answered, same):", json.dumps(by_mode, sort_keys=True))
    print("by kind (answered, same):", json.dumps(by_kind, sort_keys=True))
    print("points where the human answered differently (id, kind, mode, answer, recommended):")
    for r in differ:
        print("  ", r)
    print("Not recorded: whether a question the agent did NOT ask would have changed the work; time from open to answer is in the ledger (at fields).")
    print()


def m2():
    print("== M2: how often the human corrected a suggestion")
    print("not measurable today: suggestions about what comes next and the human's chat corrections are in no record.")
    ss = glob.glob("_session-summaries/*.md")
    pat = re.compile(r"(?i)\b(the human (asked|said|corrected|had to ask)|the human's correction)\b")
    n = 0
    files = 0
    for p in ss:
        c = len(pat.findall(open(p).read()))
        n += c
        files += bool(c)
    print("free-text only (a count of phrases, not a measure): %d phrases in %d of %d session summaries" % (n, files, len(ss)))
    print()


def verdicts(d):
    out = []
    for c in d["comments"]:
        m = re.match(r"^QA: (PASS|FAIL)", c["body"])
        if m:
            out.append((c["at"], m.group(1), c))
    return out


def m3(iss):
    print("== M3: how often a grade changed later")
    # (a) finding impact for one id across QA comments
    ids = changed = 0
    ex = []
    for n, d in sorted(iss.items()):
        seen = {}
        for c in d["comments"]:
            if not c["body"].startswith("QA:"):
                continue
            cur = None
            for line in c["body"].split("\n"):
                m = re.match(r"^Id: (F-\d+-\d+)$", line)
                if m:
                    cur = m.group(1)
                    continue
                m = re.match(r"^Impact: ([LMC])$", line)
                if m and cur:
                    seen.setdefault(cur, []).append(m.group(1))
                    cur = None
        for fid, vals in seen.items():
            if len(vals) > 1:
                ids += 1
                if len(set(vals)) > 1:
                    changed += 1
                    ex.append((fid, "".join(vals)))
    print("(a) findings repeated in more than one QA comment: %d; impact differs between comments: %d %s" % (ids, changed, ex))
    # (b) PM proposed tier: first vs last, and claim effective tier
    tiers = pmchg = pmn = 0
    both = diff = 0
    for n, d in sorted(iss.items()):
        pm = [re.search(r"(?mi)^Proposed tier: (light|standard|heavy)", c["body"]).group(1).lower()
              for c in d["comments"] if c["body"].startswith("PM:") and re.search(r"(?mi)^Proposed tier: (light|standard|heavy)", c["body"])]
        eff = [re.search(r"Effective tier: (\w+)", c["body"]).group(1).lower() for c in d["comments"]
               if c["body"].startswith("Orchestrator: Claim") and re.search(r"Effective tier: (\w+)", c["body"])]
        if pm:
            pmn += 1
            pmchg += len(set(pm)) > 1
        if pm and eff:
            both += 1
            diff += pm[-1] != eff[-1]
    print("(b) issues with a PM 'Proposed tier:' line: %d; tier differs between PM comments: %d" % (pmn, pmchg))
    print("    issues with both a PM tier and a Claim 'Effective tier:': %d; they differ: %d" % (both, diff))
    # (c) rulings
    rl = sum(1 for d in iss.values() for c in d["comments"] if c["body"].startswith("Orchestrator: Ruling"))
    print("(c) 'Orchestrator: Ruling' comments (the human's rulings on findings and settings): %d" % rl)
    print("Not recorded: the grade an issue was given when filed (no open issue has a readable grade; #209 is open); a grade of effort after the work (no record holds it).")
    print()


def m4(iss):
    print("== M4: fix rounds per issue (GitHub comments of closed issues)")
    rows = []
    for n, d in sorted(iss.items()):
        if d["state"] != "closed" or d["pull_request"]:
            continue
        qa = verdicts(d)
        if not qa:
            continue
        fix = sum(1 for c in d["comments"] if re.match(r"^Engineer: .*fix round", c["body"].split("\n", 1)[0]))
        fails = sum(1 for _, v, _ in qa if v == "FAIL")
        rows.append((n, len(qa), fails, fix, qa[0][1]))
    print("closed issues with at least one QA verdict: %d" % len(rows))
    fx = [r[3] for r in rows]
    fl = [r[2] for r in rows]
    print("fix-round comments per issue: median %s, max %d, issues with 0: %d, with 3 or more: %d" % (
        statistics.median(fx), max(fx), sum(1 for x in fx if x == 0), sum(1 for x in fx if x >= 3)))
    print("QA FAIL verdicts per issue: median %s, max %d" % (statistics.median(fl), max(fl)))
    first_fail = sum(1 for r in rows if r[4] == "FAIL")
    print("first QA verdict was FAIL: %d of %d (%.0f%%)" % (first_fail, len(rows), 100.0 * first_fail / len(rows)))
    print("rows (issue, qa verdicts, FAIL, fix rounds, first verdict):")
    for r in rows:
        print("  #%d %d %d %d %s" % r)
    print()


def areas(iss):
    text = open(REPORT316).read()
    rows = {}
    for line in text.split("\n"):
        m = re.match(r"^\| #(\d+) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|", line)
        if m and m.group(4).strip() in ("guard", "docs", "workflow", "environment", "robustness", "research or review"):
            rows[int(m.group(1))] = m.group(4).strip()
    return rows


def m5(iss):
    print("== M5: share of recent issues in one area (areas from the table of Part 1 in the #316 report; close times from GitHub closed_at)")
    ar = areas(iss)
    seq = sorted((iss[n]["closed_at"], n) for n in ar if n in iss and iss[n]["closed_at"])
    print("closes with an area: %d (%s to %s)" % (len(seq), seq[0][0][:10], seq[-1][0][:10]))
    counts = {}
    for _, n in seq:
        counts[ar[n]] = counts.get(ar[n], 0) + 1
    print("areas over all:", json.dumps(counts, sort_keys=True))
    print("window 5, flagged when one area holds 3 or more of the last 5 closes (close, area of the close, count of the top area):")
    first = None
    for i in range(len(seq)):
        win = [ar[n] for _, n in seq[max(0, i - 4):i + 1]]
        top = max(set(win), key=win.count)
        if win.count(top) >= 3:
            print("  after #%d (%s): %s %d of %d" % (seq[i][1], seq[i][0][:16], top, win.count(top), len(win)))
            if top == "guard" and first is None:
                first = (seq[i][1], seq[i][0])
    print("first close where guard held 3 of the last 5:", first)
    print("Caveat: the area is the #316 report author's reading of titles; no record holds it.")
    print()


if __name__ == "__main__":
    iss = issues()
    m1()
    m2()
    m3(iss)
    m4(iss)
    m5(iss)
```

### `analyze-317-example.py`

```python
#!/usr/bin/env python3
"""#317 analysis task 4 (C6): the case in the issue's Why (the guard run of December 2026),
worked through. Two questions: (1) could a script have derived each close's area from git
alone (paths of the commits that name the issue), and does it agree with the area the #316
report read from titles; (2) when would a window-share check have first spoken, on Claim
times (what was started) and on close times (what finished).
Reads git log, .scratch/data-317/*.json and the #316 report's trace table.
  python3 -B .scratch/analyze-317-example.py > .scratch/example-317.txt"""
import json
import re
import subprocess

REPORT316 = "_docs/records/2026-12-29T2200Z-measure-next-issue-choice.md"


def git(*a):
    return subprocess.run(["git"] + list(a), capture_output=True, text=True).stdout


def areas():
    out = {}
    for line in open(REPORT316):
        m = re.match(r"^\| #(\d+) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|", line)
        if m and m.group(4).strip() in ("guard", "docs", "workflow", "environment", "robustness", "research or review"):
            out[int(m.group(1))] = m.group(4).strip()
    return out


def path_area(paths):
    """Area from paths alone. Order matters: the first rule that matches wins."""
    rules = [("guard", r"guard|githooks|pre-push|check-staged|check-commit-msg"),
             ("environment", r"devcontainer|environments|Dockerfile|docker"),
             ("docs", r"^_docs/|README|\.md$"),
             ("workflow", r"^agent-kit/(scripts|procedures|team|process|templates|customizing)|Makefile|^tests/")]
    for name, pat in rules:
        if any(re.search(pat, p) for p in paths):
            return name
    return "unknown"


def main():
    ar = areas()
    data = {n: json.load(open(".scratch/data-317/%d.json" % n)) for n in ar}
    print("== (1) area from git paths against the area read from titles (#316 report)")
    agree = 0
    unknown = 0
    for n in sorted(ar):
        commits = [c for c in git("log", "--format=%h", "-i", "--grep=#%d\\b" % n, "main").split("\n") if c]
        paths = set()
        for c in commits:
            paths.update(p for p in git("show", "--name-only", "--format=", c).split("\n") if p)
        got = path_area(paths) if paths else "no commit"
        ok = got == ar[n]
        agree += ok
        unknown += got in ("unknown", "no commit")
        print("#%d title-area=%s path-area=%s commits=%d paths=%d %s" % (n, ar[n], got, len(commits), len(paths), "agree" if ok else "differ"))
    print("agree %d of %d; no area or no commit %d" % (agree, len(ar), unknown))
    print("Note: git log --grep on '#N' finds commits that name the issue; merge commits and the squash-less history make the match lossy, and the path rules are the analysis author's, not the kit's.")
    print()

    print("== (2) the guard run, by Claim time and by close time")
    claims = {}
    for n, d in data.items():
        cl = [c["at"] for c in d["comments"] if c["body"].startswith("Orchestrator: Claim")]
        if cl:
            claims[n] = min(cl)
    for label, seq in (("Claim", sorted((t, n) for n, t in claims.items())),
                       ("close", sorted((data[n]["closed_at"], n) for n in data if data[n]["closed_at"]))):
        print("by %s time (%d issues):" % (label, len(seq)))
        first = None
        for i in range(len(seq)):
            win = [ar[n] for _, n in seq[max(0, i - 4):i + 1]]
            g = win.count("guard")
            if g >= 3 and first is None:
                first = (seq[i][1], seq[i][0])
            if g >= 2:
                print("   at #%d %s: guard %d of last %d" % (seq[i][1], seq[i][0][:16], g, len(win)))
        print("   first time guard held 3 of the last 5:", first)
    print()
    print("From the #316 report and its sources: the human wrote the order of 2026-12-26 after asking whether other issues mattered more (session of 2026-12-26).")


if __name__ == "__main__":
    main()
```

### `check-refl-317.py`

```python
import glob, re
for p in sorted(glob.glob("_docs/records/reflections/*.md")):
    t = open(p).read()
    for m in re.finditer(r"(?ms)^### (\w+), (\S+)\n(.*?)(?=^### |\Z)", t):
        b = m.group(3)
        if not (all(re.search(r"(?m)^%s: " % k, b) for k in ("Slowed", "Nearly", "Change")) or "Nothing to report." in b):
            print(p, m.group(1), m.group(2), repr(b[:90]))
```

### `check-qa-first-317.py`

```python
import glob, json, re
tot = ok = 0
for p in glob.glob(".scratch/data-317/*.json"):
    for c in json.load(open(p))["comments"]:
        if c["body"].startswith("QA:"):
            tot += 1
            ok += bool(re.match(r"^QA: (PASS|FAIL)\n", c["body"]))
print(tot, ok)
```
