# Measurement: recording the agents' judgement calls and how they turned out

Research report for issue #317. It changes no kit file and files no issue. The rule for choosing the next issue is #316 (closed): `_docs/records/2026-12-29T2200Z-measure-next-issue-choice.md`. This report uses its trace and its area labels and does not repeat them.

- **Question:** Which judgement calls of the agents are worth recording, what do today's records already hold and how reliably can a script read them, which way of recording the rest costs least, and what would the measures have shown about the guard run of December 2026?
- **Command and commit:** read at HEAD 4445f47 (branch `claude/funny-turing-6jki2a`). `make issue-dump N=317`, `make decisions` (prints `none`: no open point), `git log`, `gh api` GET reads of 36 issues (issue, comments, label events), and five scripts in `.scratch/`, one per analysis task: `analyze-317-fetch.py` (GitHub data into `.scratch/data-317/`), `analyze-317-records.py` (C2, output `.scratch/records-317.txt`), `analyze-317-measures.py` (C5, output `.scratch/measures-317.txt`), `analyze-317-example.py` (C6, output `.scratch/example-317.txt`), `analyze-317-sizes.py` (C3, output `.scratch/sizes-317.txt`). `.scratch/` is git-ignored, so the scripts and outputs are not in the commit; see Caveats.
- **Baseline:** The records as they are today: the decision ledgers, the findings logs, the reflection files, the session summaries and the GitHub comments of closed issues. The baseline for the measures is what these hold.
- **Result:** Parts 1 to 8 below, one per criterion C1 to C8. Recommendation in Part 8: build a read-only `make` target on today's records first, then add four lines to the Claim and Close comments; the human has not chosen yet.
- **Caveats:** No token counts are recorded anywhere, so sizes are characters. The 36 fetched issues are the 28 with a decision ledger plus the 22 closes of the #316 report (14 are in both). The areas (`guard`, `docs`, ...) are the #316 report's reading of titles, not a record. "Closed" is GitHub's `closed_at`. `not recorded` means no file, comment or summary gives the fact. The scripts are in `.scratch/`; the Files line of #317 allows only this report and its index row, so keeping the scripts in the repository needs the human's decision (Part 8). Reflection files, findings and ledgers are written by the same agents whose calls they describe (Part 7).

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
3. Optionally, a place in the repository for the analysis scripts of this report, if the human wants them kept (they are git-ignored in `.scratch/`; the Files line of #317 does not allow them).
4. Nothing else is needed: #209 (issue grades), #207 (`make status`) and #316 already exist.

The human's recorded choice: not yet; the issue stays open for it.
