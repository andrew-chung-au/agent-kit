# Measurement: tier outcomes after #199 and #201

Report for issue #56. It changes no kit or protected file. The cohort is every non-pull-request issue closed strictly after #201 (`2026-11-23T01:50:50Z`) and before the measurement time.

- **Question:** From the issues closed since #201, what are the effective tiers and QA rounds, the Impact and Effort grades and points of failing findings, the always-loaded and total core Markdown word counts against `fac2271` and the 15% target, and the caveated aggregate permission-prompt count?
- **Command and commit:** Measured at `2027-01-02T03:58:17Z` (UTC) at commit `8b8337197ab3a5c98c8f62233229ed7db9565000` (branch `issue-56`; the report is committed after this measurement commit). Cohort cutoff: `2026-11-23T01:50:50Z` (#201's `closed_at`). Exact commands and scripts:
  - `python3 -B .scratch/measure-tier-outcomes.py --measured-at 2027-01-02T03:58:17Z` produced C2-C7 and wrote `.scratch/measure56/results.json` and `.scratch/measure56/issue-<n>.json`. It reads GitHub REST through `agent-kit/scripts/github_api.py` (`gh api repos/<repo>/issues?state=closed&per_page=100&page=<P>`, then `gh api repos/<repo>/issues/<n>` and its comment pages), and uses `agent-kit/scripts/issue_record.py` (`effective_tier`), `check-format.py` (`owner_qa_comments`, `read_qa`, `finding_fails`, `gradable`), `route-findings.py` (`chains_of`, `EFFORT_POINTS`) and `settings.py` (`read_settings` with each issue dump).
  - C6 word counts: `git show <rev>:<path> | wc -w` over the paths selected by `core_files()` in `.scratch/measure-tier-outcomes.py`; baseline `fac2271` and measurement commit `8b83371`. `git show -s --format=%P da33bd7` prints `fac22711304f377c1d1871385ddba391727221fc`, confirming `fac2271` is the parent of `da33bd7` (#22).
  - C7: `make permission-report SINCE=2026-11-23T01:50Z`; its output was captured to `.scratch/measure56/permission-report.txt` and summarised by the same script.
- **Baseline:** `fac2271` (parent of `da33bd7`, #22) for the word metric; the cohort cutoff `2026-11-23T01:50:50Z` from #201's `closed_at`; points and rounds from `agent-kit/customizing.md`, Points and `agent-kit/scripts/route-findings.py`; word file sets from `agent-kit/procedures/sweep.md` step 4; the 15% total-core growth target from the evolution-plan review adopted by #37.
- **Result:** Sections C2 to C7 below. All figures come from the script run and commands named above at `8b83371` and `2027-01-02T03:58:17Z`, except the permission figures from `make permission-report SINCE=2026-11-23T01:50Z` captured in the same run.
- **Caveats:** The cohort is selected by close time, so some work may predate #199 or #201. Tier is read at measurement time. Prompt counts are not attributable to issues or tiers. Every absent or unreadable figure is listed as `unknown`: the effective tier of #58, #254, #255, #257 and #277 (see C3). No other figure in Result is `unknown`. No figure is copied from an earlier report or estimated by hand. Permission caveats: logs are not linked to issues or tiers, so counts cover the whole range; OpenCode records replies (`once` = allowed, `always` = always, `reject` = denied) and Claude Code records asks only, with `-` outcomes; Claude Code's auto permission mode logs nothing; logs are gitignored and may start late or be absent. No hand count is used.

## C2: Cohort

Source: `.scratch/measure-tier-outcomes.py` (`cohort()`), GitHub REST read at measurement time; 288 closed items read, pull requests excluded, and #201 excluded by the strict `>` cutoff (`gh api repos/andrew-chung-au/agent-kit/issues/201 --jq .closed_at` prints `2026-11-23T01:50:50Z`). Spot-checked close times: #202 `2026-11-23T03:38:27Z`, #328 `2026-12-31T10:43:03Z`.

Cohort count: **49** issues, closed from `2026-11-23T03:38:27Z` to `2027-01-01T04:46:29Z`:

#3, #12, #18, #58, #66, #141, #171, #187, #192, #202, #203, #204, #206, #218, #219, #223, #226, #239, #242, #254, #255, #257, #258, #264, #266, #269, #273, #277, #280, #281, #283, #286, #287, #288, #289, #293, #294, #298, #300, #310, #311, #316, #317, #321, #322, #323, #325, #327, #328.

## C3: Effective tier and QA rounds per issue

Source: `.scratch/measure-tier-outcomes.py` (`rows` in `.scratch/measure56/results.json`), using `issue_record.effective_tier` for the effective tier and `check_format.owner_qa_comments` for QA rounds. QA rounds is the number of owner `QA:` comments (every launch, PASS or FAIL, re-check and Heavy second launch included); issues with no QA comments would show 0. No cohort issue has 0 owner `QA:` comments. Spot-checked owner `QA:` comment counts with `gh api`: #3 = 2, #287 = 13.

`unknown` tier rows are #58, #254, #255, #257 and #277: `issue_record.effective_tier` refused because the first owner `PM:` comment for the current body hash has a `Proposed tier:` value that is not exactly `light`, `standard` or `heavy` (reason text follows on the same line). They are recorded as `unknown`, not guessed.

| Issue | Closed at (UTC) | Effective tier | QA rounds |
|---|---|---|---|
| #3 | 2026-12-29T19:46:01Z | standard | 2 |
| #12 | 2027-01-01T04:46:29Z | standard | 2 |
| #18 | 2026-12-11T15:56:19Z | standard | 3 |
| #58 | 2026-12-01T12:04:41Z | unknown | 4 |
| #66 | 2026-11-30T00:37:18Z | heavy | 5 |
| #141 | 2026-12-27T12:42:34Z | standard | 1 |
| #171 | 2026-11-23T03:42:16Z | standard | 2 |
| #187 | 2026-12-29T01:45:34Z | standard | 2 |
| #192 | 2026-12-16T02:09:56Z | standard | 1 |
| #202 | 2026-11-23T03:38:27Z | heavy | 2 |
| #203 | 2026-11-23T05:48:45Z | heavy | 3 |
| #204 | 2026-11-23T20:44:17Z | heavy | 3 |
| #206 | 2026-11-24T06:49:08Z | heavy | 2 |
| #218 | 2026-12-08T05:57:12Z | heavy | 2 |
| #219 | 2026-12-18T11:28:53Z | heavy | 6 |
| #223 | 2026-12-03T04:18:49Z | heavy | 2 |
| #226 | 2026-12-22T08:11:48Z | heavy | 7 |
| #239 | 2026-12-03T03:00:14Z | standard | 4 |
| #242 | 2026-12-27T13:12:14Z | heavy | 3 |
| #254 | 2026-12-03T17:16:19Z | unknown | 1 |
| #255 | 2026-12-03T17:16:13Z | unknown | 1 |
| #257 | 2026-12-04T20:48:42Z | unknown | 9 |
| #258 | 2026-12-29T09:35:48Z | heavy | 6 |
| #264 | 2026-12-07T06:04:12Z | standard | 8 |
| #266 | 2026-12-05T05:30:14Z | standard | 2 |
| #269 | 2026-12-29T20:25:20Z | heavy | 2 |
| #273 | 2026-12-25T09:41:08Z | heavy | 9 |
| #277 | 2026-12-07T16:59:29Z | unknown | 2 |
| #280 | 2026-12-22T07:14:29Z | standard | 1 |
| #281 | 2026-12-08T03:22:28Z | heavy | 4 |
| #283 | 2026-12-22T18:02:52Z | heavy | 2 |
| #286 | 2026-12-27T01:53:53Z | heavy | 3 |
| #287 | 2026-12-10T01:21:52Z | heavy | 13 |
| #288 | 2026-12-22T03:50:34Z | standard | 2 |
| #289 | 2026-12-17T03:24:11Z | heavy | 4 |
| #293 | 2026-12-11T21:22:42Z | standard | 2 |
| #294 | 2026-12-20T11:00:02Z | heavy | 3 |
| #298 | 2026-12-18T02:52:37Z | standard | 2 |
| #300 | 2026-12-22T05:17:00Z | standard | 1 |
| #310 | 2026-12-26T09:16:57Z | heavy | 2 |
| #311 | 2026-12-24T00:23:27Z | standard | 1 |
| #316 | 2026-12-30T06:39:52Z | standard | 3 |
| #317 | 2026-12-30T08:55:35Z | standard | 2 |
| #321 | 2026-12-29T01:20:25Z | standard | 2 |
| #322 | 2026-12-31T06:52:03Z | standard | 1 |
| #323 | 2026-12-31T22:31:44Z | standard | 1 |
| #325 | 2026-12-29T16:40:08Z | heavy | 3 |
| #327 | 2026-12-31T03:16:55Z | heavy | 5 |
| #328 | 2026-12-31T10:43:03Z | heavy | 3 |

## C4: Failing findings, grades and points

Source: `.scratch/measure-tier-outcomes.py` (`rows[*].findings` and `summary` in `.scratch/measure56/results.json`), using each issue's settings (`settings.read_settings` with the issue dump) and `check_format.finding_fails`; points = Effort points (S = 1, R = 2, E = 3) plus the failed QA re-check rounds of the finding's `Related:` chain across the issue's owner `QA:` comments (`route-findings.chains_of`, `EFFORT_POINTS`). One row per failing finding id, with grades from its last posted failing block. Finding occurrences that fail in more than one owner `QA:` comment are counted once by id; no finding id repeated across comments in this cohort.

Note: F-187-1 appears in an owner `QA:` comment whose first line is `QA: PASS` and `Findings: 0 fail / 1 log`; under the issue's settings and `check-format.finding_fails` its Impact C and Scope in make it a failing finding, so C4 includes it.

| Issue | Finding | Impact | Effort | Rounds | Points |
|---|---|---|---|---|---|
| #3 | F-3-1 | M | S | 0 | 1 |
| #3 | F-3-2 | M | S | 0 | 1 |
| #3 | F-3-3 | M | S | 0 | 1 |
| #12 | F-12-1 | M | S | 0 | 1 |
| #18 | F-18-1 | M | R | 0 | 2 |
| #18 | F-18-4 | M | S | 0 | 1 |
| #58 | F-58-1 | M | S | 0 | 1 |
| #66 | F-66-1 | M | S | 0 | 1 |
| #66 | F-66-3 | M | S | 0 | 1 |
| #171 | F-171-1 | M | S | 0 | 1 |
| #187 | F-187-1 | C | S | 0 | 1 |
| #203 | F-203-1 | M | S | 0 | 1 |
| #219 | F-219-3 | M | S | 0 | 1 |
| #219 | F-219-5 | M | S | 0 | 1 |
| #226 | F-226-1 | M | S | 0 | 1 |
| #226 | F-226-3 | M | S | 0 | 1 |
| #226 | F-226-6 | M | S | 0 | 1 |
| #242 | F-242-1 | M | S | 0 | 1 |
| #257 | F-257-1 | M | S | 0 | 1 |
| #257 | F-257-9 | M | S | 0 | 1 |
| #258 | F-258-1 | C | S | 0 | 1 |
| #258 | F-258-2 | C | S | 1 | 2 |
| #258 | F-258-3 | M | S | 0 | 1 |
| #258 | F-258-4 | M | S | 0 | 1 |
| #258 | F-258-22 | C | R | 0 | 2 |
| #258 | F-258-23 | C | S | 0 | 1 |
| #258 | F-258-24 | C | S | 0 | 1 |
| #258 | F-258-26 | M | S | 1 | 2 |
| #264 | F-264-1 | M | S | 3 | 4 |
| #264 | F-264-5 | M | R | 3 | 5 |
| #264 | F-264-7 | M | R | 3 | 5 |
| #264 | F-264-10 | M | S | 3 | 4 |
| #273 | F-273-1 | M | S | 0 | 1 |
| #273 | F-273-2 | M | S | 0 | 1 |
| #273 | F-273-5 | M | S | 3 | 4 |
| #273 | F-273-6 | M | S | 3 | 4 |
| #273 | F-273-7 | M | S | 3 | 4 |
| #273 | F-273-10 | M | S | 3 | 4 |
| #273 | F-273-11 | M | S | 3 | 4 |
| #273 | F-273-14 | M | S | 3 | 4 |
| #273 | F-273-15 | M | S | 0 | 1 |
| #286 | F-286-1 | M | S | 0 | 1 |
| #287 | F-287-1 | C | R | 1 | 3 |
| #287 | F-287-2 | C | S | 2 | 3 |
| #287 | F-287-3 | M | S | 3 | 4 |
| #287 | F-287-8 | C | S | 1 | 2 |
| #287 | F-287-9 | C | S | 2 | 3 |
| #287 | F-287-10 | M | S | 3 | 4 |
| #287 | F-287-13 | C | S | 2 | 3 |
| #287 | F-287-14 | M | S | 3 | 4 |
| #287 | F-287-15 | M | S | 3 | 4 |
| #287 | F-287-18 | M | S | 0 | 1 |
| #287 | F-287-21 | M | S | 1 | 2 |
| #287 | F-287-22 | C | S | 0 | 1 |
| #287 | F-287-23 | M | S | 1 | 2 |
| #288 | F-288-1 | M | S | 0 | 1 |
| #289 | F-289-4 | M | S | 0 | 1 |
| #289 | F-289-5 | M | S | 0 | 1 |
| #293 | F-293-1 | M | S | 0 | 1 |
| #294 | F-294-1 | M | S | 0 | 1 |
| #298 | F-298-1 | M | S | 0 | 1 |
| #316 | F-316-4 | M | S | 0 | 1 |
| #317 | F-317-1 | M | R | 0 | 2 |
| #321 | F-321-1 | C | S | 0 | 1 |
| #325 | F-325-1 | M | S | 0 | 1 |
| #327 | F-327-1 | C | S | 0 | 1 |
| #327 | F-327-2 | M | S | 0 | 1 |
| #327 | F-327-7 | C | S | 0 | 1 |
| #328 | F-328-1 | C | S | 0 | 1 |
| #328 | F-328-2 | C | S | 0 | 1 |

Summary per observed Impact grade (70 findings, 130 total points):

| Impact | Findings | Total points | Max points |
|---|---|---|---|
| M | 53 | 102 | 5 |
| C | 17 | 28 | 3 |

Impact L was not observed (0 findings).

Summary per observed Effort grade (70 findings, 130 total points):

| Effort | Findings | Total points | Max points |
|---|---|---|---|
| S | 64 | 111 | 4 |
| R | 6 | 19 | 5 |

Effort E was not observed (0 findings).

## C5: QA rounds by effective tier

Source: `.scratch/measure-tier-outcomes.py` (`summary.tier_summary` in `.scratch/measure56/results.json`), grouped from the C3 rows.

| Effective tier | Issues | Total QA rounds | Min QA rounds | Max QA rounds |
|---|---|---|---|---|
| standard | 21 | 45 | 1 | 8 |
| heavy | 23 | 94 | 2 | 13 |
| unknown | 5 | 17 | 1 | 9 |

The per-tier issue counts sum to 49 (C2's cohort count), and the total QA rounds sum to 156 (C3's rows).

## C6: Always-loaded and total core Markdown words

Source: `.scratch/measure-tier-outcomes.py` (`word_metrics()`, `core_files()` in `.scratch/measure56/results.json`) using `git show <rev>:<path> | wc -w` at baseline `fac2271` and measurement commit `8b83371`.

Always-loaded files (`AGENTS.md`, `agent-kit/process.md`, the three `agent-kit/team/*.md` files):

| File | fac2271 | 8b83371 |
|---|---|---|
| AGENTS.md | 1548 | 1651 |
| agent-kit/process.md | 1493 | 8400 |
| agent-kit/team/pm.md | 576 | 1700 |
| agent-kit/team/qa-engineer.md | 505 | 1920 |
| agent-kit/team/software-engineer.md | 292 | 1199 |
| Total | 4414 | 14870 |

Total core Markdown file set, as in `agent-kit/procedures/sweep.md` step 4, selected by `.scratch/measure-tier-outcomes.py` `core_files()`:

- the kit's top-level `.md` files: `agent-kit/*.md`;
- all `.md` files under `agent-kit/team/`, `agent-kit/procedures/` and `agent-kit/templates/`;
- tool-layer `START.md` files: `agent-kit/*/START.md`;
- role-definition files under `agents/`: `agent-kit/*/agents/*.md`.

Excluded by those sets: `agent-kit/*/skills/**`, `agent-kit/environments/local-sandbox/README.md`, and `agent-kit/kiro/PERMISSIONS.md`.

- At `fac2271`: **21 files, 13,169 words** (`agent-kit/README.md`, `agent-kit/blueprints.md`, `agent-kit/claude-code/START.md`, `agent-kit/claude-code/agents/pm.md`, `agent-kit/claude-code/agents/qa-engineer.md`, `agent-kit/claude-code/agents/software-engineer.md`, `agent-kit/environments.md`, `agent-kit/opencode/START.md`, `agent-kit/opencode/agents/pm.md`, `agent-kit/opencode/agents/qa-engineer.md`, `agent-kit/opencode/agents/software-engineer.md`, `agent-kit/procedures/asking-the-human.md`, `agent-kit/procedures/session-summary.md`, `agent-kit/procedures/verify.md`, `agent-kit/process.md`, `agent-kit/setup.md`, `agent-kit/team/pm.md`, `agent-kit/team/qa-engineer.md`, `agent-kit/team/software-engineer.md`, `agent-kit/templates/session-summary.md`, `agent-kit/templates/task-template.md`).
- At `8b83371`: **56 files, 71,273 words** (`agent-kit/CHANGELOG.md`, `agent-kit/README.md`, `agent-kit/antigravity/START.md`, `agent-kit/antigravity/agents/pm.md`, `agent-kit/antigravity/agents/qa-engineer.md`, `agent-kit/antigravity/agents/software-engineer.md`, `agent-kit/blueprints.md`, `agent-kit/claude-code/START.md`, `agent-kit/claude-code/agents/pm.md`, `agent-kit/claude-code/agents/qa-engineer.md`, `agent-kit/claude-code/agents/software-engineer.md`, `agent-kit/codebuddy/START.md`, `agent-kit/codebuddy/agents/pm.md`, `agent-kit/codebuddy/agents/qa-engineer.md`, `agent-kit/codebuddy/agents/software-engineer.md`, `agent-kit/customizing.md`, `agent-kit/environments.md`, `agent-kit/install-and-upgrade.md`, `agent-kit/opencode/START.md`, `agent-kit/opencode/agents/pm.md`, `agent-kit/opencode/agents/qa-engineer.md`, `agent-kit/opencode/agents/software-engineer.md`, `agent-kit/permissions.md`, `agent-kit/procedures/asking-the-human.md`, `agent-kit/procedures/choosing-next-issue.md`, `agent-kit/procedures/duplication-register.md`, `agent-kit/procedures/formats.md`, `agent-kit/procedures/kit-import.md`, `agent-kit/procedures/orchestrator-comments.md`, `agent-kit/procedures/permission-log.md`, `agent-kit/procedures/permission-review.md`, `agent-kit/procedures/planning.md`, `agent-kit/procedures/processes.md`, `agent-kit/procedures/session-summary.md`, `agent-kit/procedures/sweep.md`, `agent-kit/procedures/verify.md`, `agent-kit/procedures/writing-kit-docs.md`, `agent-kit/process.md`, `agent-kit/releasing.md`, `agent-kit/setup.md`, `agent-kit/team/pm.md`, `agent-kit/team/qa-engineer.md`, `agent-kit/team/software-engineer.md`, `agent-kit/templates/adr.md`, `agent-kit/templates/docs-index.md`, `agent-kit/templates/github/pull_request_template.md`, `agent-kit/templates/human-task.md`, `agent-kit/templates/measurement.md`, `agent-kit/templates/reflection.md`, `agent-kit/templates/roadmap.md`, `agent-kit/templates/runbook.md`, `agent-kit/templates/session-summary.md`, `agent-kit/templates/source.md`, `agent-kit/templates/standard.md`, `agent-kit/templates/starter-docs.md`, `agent-kit/templates/task-template.md`).

Total core Markdown growth is **+58,104 words, or 441.22% of the `fac2271` total**. This is **above** the 15% target.

## C7: Permission prompts

Source: `make permission-report SINCE=2026-11-23T01:50Z` (captured at measurement time to `.scratch/measure56/permission-report.txt`; line count 2906, pattern-row count 2901). Command date range: `SINCE=2026-11-23T01:50Z`; the report header covers log files `2026-11-03` to `2027-01-01`.

Header and summary lines, as printed:

```
Permission report from 2026-11-23T01:50Z (49 log files, 2026-11-03 to 2027-01-01)
Outcomes not recorded for: claude-code ("-"). Asked counts only; the tool's hook events carry no reply.
Skipped lines (not JSON objects): 0
Unknown or unrecognised records: 0
```

The report's 2,901 pattern rows collapse to these 20 distinct combinations of TOOL, TYPE, ASKED, ALLOWED, ALWAYS and DENIED; `ROWS` is how many permission-report rows have that combination:

| TOOL | TYPE | ASKED | ALLOWED | ALWAYS | DENIED | ROWS |
|---|---|---|---|---|---|---|
| opencode | shell | 97 | 96 | 0 | 0 | 1 |
| opencode | edit | 23 | 23 | 0 | 0 | 1 |
| opencode | shell | 16 | 16 | 0 | 0 | 1 |
| opencode | edit | 12 | 12 | 0 | 0 | 1 |
| opencode | edit | 9 | 9 | 0 | 0 | 1 |
| opencode | shell | 8 | 8 | 0 | 0 | 1 |
| opencode | shell | 7 | 7 | 0 | 0 | 1 |
| opencode | edit | 6 | 6 | 0 | 0 | 4 |
| opencode | shell | 6 | 6 | 0 | 0 | 3 |
| opencode | edit | 5 | 5 | 0 | 0 | 1 |
| opencode | shell | 5 | 5 | 0 | 0 | 6 |
| opencode | edit | 4 | 4 | 0 | 0 | 6 |
| opencode | shell | 4 | 4 | 0 | 0 | 8 |
| opencode | edit | 3 | 3 | 0 | 0 | 8 |
| opencode | shell | 3 | 3 | 0 | 0 | 23 |
| opencode | edit | 2 | 2 | 0 | 0 | 10 |
| opencode | shell | 2 | 2 | 0 | 0 | 94 |
| claude-code | bash | 1 | - | - | - | 2 |
| opencode | edit | 1 | 1 | 0 | 0 | 9 |
| opencode | shell | 1 | 1 | 0 | 0 | 2720 |

Totals by TOOL and TYPE (from the same report rows; `-` is an outcome not recorded, not zero):

| TOOL | TYPE | ROWS | ASKED | ALLOWED | ALWAYS | DENIED |
|---|---|---|---|---|---|---|
| claude-code | bash | 2 | 2 | - | - | - |
| opencode | edit | 41 | 150 | 150 | 0 | 0 |
| opencode | shell | 2858 | 3185 | 3184 | 0 | 0 |

Total ASKED across all rows: 3,337.

## Gaps found

- #58, #254, #255, #257 and #277 have `Proposed tier:` lines with reason text on the same line, so `issue_record.effective_tier` refuses and their effective tier is `unknown`. Proposed follow-up (unlabelled, not filed here): tighten the PM tier line to exactly `light`, `standard` or `heavy` on its own line, or record the parsed tier separately.
- F-187-1 is recorded in an owner `QA: PASS` comment logged as `Findings: 0 fail / 1 log`, yet under current settings and `check-format.finding_fails` (Impact C, Scope in) it fails. It is counted per C4. Proposed follow-up (unlabelled, not filed here): review historical QA verdicts against the current verdict rule.
- Permission logs carry no issue or tier link, so prompt counts cannot be split by issue or tier. Not fixed here; a log-format change would be needed.

## Caveats

- Cohort membership is by GitHub `closed_at`, so some work in the cohort may predate #199 or #201.
- Effective tier is read at measurement time from labels and recorded `PM:` proposals; a later label or hash record could change it.
- Permission-prompt counts cover the whole `SINCE` range and are not attributable to issues or tiers.
- `unknown` figures: effective tier for #58, #254, #255, #257 and #277. No other Result figure is unknown.
- OpenCode records replies and Claude Code records asks only, with `-` outcomes; Claude Code's auto permission mode logs nothing; logs are gitignored and may start late or be absent.
- One `opencode` `shell` row has ASKED 97 and ALLOWED 96 (as printed by the report); the report's summary lines show no unmatched replies or skipped lines.
- No hand count is used; all figures come from the named script, `git show ... | wc -w`, GitHub REST reads, and `make permission-report`.
