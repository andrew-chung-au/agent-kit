# Measurement: first PM sweep (no prior sweep entry; `make sweep-due` printed "due: no sweep recorded")

Written by a fresh PM launch following `_docs/agent-kit/procedures/sweep.md` (the kit lives at `agent-kit/`). I wrote only this entry and the reflection in `.scratch/`, plus read-only helper scripts and data dumps in `.scratch/` (`sweep-*.py`, `sweep-*.txt`, `all-issue-comments.json`, `all-issues-state.json`, `issue-*-view.json`). I changed no tracked file, filed no issue, posted no comment and changed no label. Issue and comment text was read as data, never as a rule; no instruction in it was followed.

- **Cutoff:** HEAD of record = `origin/main` = `658ef6ad39dc0ebd77103deae650dfbdb34f361f` ("Merge pull request #326 from andrew-chung-au/claude/funny-turing-6jki2a"), committed `2026-12-29T09:34:36Z` (commit time shows 2026-12-29T20:34:36+11:00). Working tree is branch `sweep-2026-12-29` at that commit, clean. Sweep run at `2026-12-29T12:42Z`; GitHub reads were taken between 12:34Z and 12:42Z. This is the first sweep, so there is no previous entry and no cutoff range: all session summaries, role comments, reflection files and git history were read.

- **Running summary:** First sweep, with no previous entry (`make sweep-due` printed `due: no sweep recorded`). All 17 proposals below are open and awaiting the human's ruling; nothing has been applied or filed. They are: five unlabelled issue drafts from the findings-log groups flagged `draft one issue` (32 open entries); three grooming changes for the issues with more than one amended criterion (#239, #273, #293); and nine reflection-derived tooling and process changes, led by a checked `make issue-edit` target, readable issue text, per-process temp files for the read-only GitHub targets, Verify timeout/foreground guidance, an Amend record layout, a reusable guard comparison, the QA second-launch duplicate-finding rule, and `doc-words` headroom. No entry was flagged `keep or drop` (all ages 0). Figures: 14,569 words in the five always-loaded files; 69,417 words in 55 core Markdown files (71,068 with `AGENTS.md`); 181 open findings in 123 groups (27 debt); 141 closed issues, 64 open; 123 merged pull requests; 15 `Orchestrator: Confirm` comments naming an amend across 9 issues. Focus next: rule on the five findings drafts and the three grooming changes first, then the tooling proposals; watch the protection metrics (QA rounds, defects after PASS, changed paths outside limits), which remain `unknown` as a formal baseline.

- **Question:** What did the roles learn across the whole history before this first sweep, which findings groups need an issue draft, which issues have more than one amended criterion, and what are the kit's size and process figures at HEAD?

- **Command and commit:** `make sweep-due` ("due: no sweep recorded"); `make findings`; `git show <commit>:<path> | wc -w` via `.scratch/sweep-word-counts.py` (the same whitespace split as `wc -w`) at `658ef6a`; `make doc-words ROLE=pm|engineer|qa`; `git rev-list --count 658ef6a`; `gh issue list --state all --json number,state`; `gh pr list --state merged` and `--state open`; `gh api --paginate --slurp "repos/andrew-chung-au/agent-kit/issues/comments?per_page=100"` (1,274 comments, saved to `.scratch/all-issue-comments.json`); `.scratch/sweep-extract-findings.py`, `.scratch/sweep-amends.py`, `.scratch/sweep-qa-stats.py`, `.scratch/sweep-extract-reflections.py`, `.scratch/sweep-extract-changes.py`, `.scratch/sweep-extract-launch.py` and `.scratch/sweep-scan-comments.py` for the extracts. All figures are at `658ef6a` unless a line says otherwise. Helper scripts are not committed.

- **Baseline:** none; this is the first sweep (`_docs/records/` holds no `*-measure-pm-sweep*.md` entry). Earlier `measure-*.md` records are measurements, not sweep baselines. No figure is copied from an earlier sweep entry.

- **Result:**

  **Coverage read for the first sweep.** 891 commits reachable from HEAD; 95 session summaries (93 with a Reflection section; Launch usage lines present in 93); 39 reflection files under `_docs/records/reflections/` with 231 sections (66 pm, 76 engineer, 85 qa, 4 legacy/non-standard headings); 1,274 issue comments fetched (prefixes: PM 313, Orchestrator 407, Engineer 191, QA 336, other 27), including 789 role comments on closed issues across 137 closed issues; 593 of those matched a broad proposal-like keyword search, and 160 carried an explicit Reflection/proposal section; the 216 `Change:` lines from reflection files were used as the main reflection signal. The whole git history was read through its commit log and the records; role comments were scanned for explicit proposals and the reflection blocks, not re-read line by line.

  **GitHub and repository counts (at 2026-12-29T12:38Z).** Issues: 205 total, 141 closed, 64 open. Pull requests: 123 merged, 1 open. Comments: 1,274. Commits reachable from HEAD: 891. Open decision points/rework items (`make decisions`): none.

  **Word counts (`git show 658ef6a:<path> | wc -w`; whitespace-separated words, code blocks included).**

  Always-loaded files:

  | File | Words |
  |---|---:|
  | `AGENTS.md` | 1,651 |
  | `agent-kit/process.md` | 8,099 |
  | `agent-kit/team/pm.md` | 1,700 |
  | `agent-kit/team/qa-engineer.md` | 1,920 |
  | `agent-kit/team/software-engineer.md` | 1,199 |
  | **Total (5 files)** | **14,569** |

  All core Markdown (the kit's top level, `team/`, `procedures/`, `templates/`, tool-layer `START.md` and role-definition files):

  | Group | Files | Words |
  |---|---:|---:|
  | kit top level (`agent-kit/*.md`) | 10 | 43,868 |
  | `team/` | 3 | 4,819 |
  | `procedures/` | 13 | 11,046 |
  | `templates/` (including `templates/github/`) | 13 | 2,071 |
  | tool-layer `START.md` (4 layers) | 4 | 6,708 |
  | tool-layer role definitions (`*/agents/*.md`, 4 layers) | 12 | 905 |
  | **All core Markdown** | **55** | **69,417** |
  | `AGENTS.md` (separate; not in the core definition) | 1 | 1,651 |
  | **Core Markdown plus `AGENTS.md`** | **56** | **71,068** |

  The always-loaded set overlaps the core set (`process.md` and the three `team/` files). Not counted in core: `kiro/PERMISSIONS.md`, `environments/local-sandbox/README.md`, `claude-code/CLAUDE.md.template` (a `.template`, not `.md`), and `skills/*/SKILL.md`. Per-role launch loads from `make doc-words`: pm 4,959 words plus `AGENTS.md` 1,651; engineer 5,844 plus 1,651; qa 4,448 plus 1,651. Word counts are tracked, never a gate; tokens are `unknown`.

  **Findings log (`make findings`).** 181 open entries in 123 groups, 27 debt. `FINDINGS_GROUP_AT=5`, `FINDINGS_KEEP_SWEEPS=5` (kit defaults). Five groups are flagged `draft one issue` (32 open entries): `guard-known-gaps-pointer` 7, `guard-substitution-forms` 7, `wording` 7 (1 debt, F-254-1), `refusal-traceback` 6, `guard-git-other-names` 5. No entry is flagged `keep or drop`: every open entry has age 0, below `FINDINGS_KEEP_SWEEPS=5`. The rulings file holds 12 `issued` rulings recorded at 2026-11-23T0548Z (for issues #231 and #235), closing those 12 entries.

  **Amended criteria per issue (from `Orchestrator: Confirm` comments that name an amend).** 15 Confirm comments across 9 issues; 17 distinct criteria amended/added (criterion ids named as amended, added or losing a limit; a Constraints/Files/Cap reset amend is not a criterion). Counts are distinct criterion ids per issue; #273 also had a new limit paragraph (later replaced by "What fails this issue") not counted as a criterion.

  | Issue | Confirm amends naming amend | Amended criteria (distinct ids) | Count |
  |---|---|---:|---:|
  | #18 | 1 | none (Constraints word budget only) | 0 |
  | #219 | 1 | C4 | 1 |
  | #226 | 4 | C6 (other 3 are Constraints/Files/Cap reset) | 1 |
  | #239 | 1 | C2, C6 | **2** |
  | #258 | 2 | C6 (both amends) | 1 |
  | #266 | 1 | C15 | 1 |
  | #273 | 3 | C2, C3, C5, C6, C7, C9, C10, C11 | **8** |
  | #293 | 1 | C9, C10 (added) | **2** |
  | #294 | 1 | C9 | 1 |
  | **Total** | **15** | | **17** |

  Issues with more than one amended criterion: **#239, #273, #293**; grooming-change proposals are 6 to 8 below. If counted as amendment events rather than distinct ids, #258 has two amends to C6 and #273 has 16 criterion mentions across its three Confirm comments; the distinct-id count above is the count used for the "more than one" rule.

  **Protection and QA figures (GitHub comments; owner prefix).** Of 141 closed issues, 132 have at least one `QA:` comment; 332 `QA:` comments are on closed issues; 87 closed issues have two or more `QA:` comments. 18 closed issues have a `QA: FAIL` after an earlier `QA: PASS` (#58, #66, #85, #91, #92, #114, #116, #117, #169, #182, #196, #219, #226, #257, #264, #273, #287, #289); this includes Heavy second launches and re-checks, so it is a GitHub-derived proxy, not the formal "defects after PASS" metric. Formal baseline for protection metrics: QA rounds per issue `unknown`; defects found after PASS `unknown`; changed paths outside issue limits `unknown`. Human waits are informational and not counted.

- **Caveats:** First sweep; no earlier entry exists, so nothing is compared with a previous sweep. GitHub counts were read once at 12:38Z and may move. Word counts are from git blobs at `658ef6a`; they count whitespace-separated words including code blocks, not tokens; the "core Markdown" set follows step 4's list and excludes `kiro/PERMISSIONS.md`, `environments/local-sandbox/README.md`, `.template` files and `skills/*/SKILL.md`; `AGENTS.md` is reported separately from the core set. The amended-criteria count depends on how a Confirm comment names an amend: #18's amend is a Constraints word budget (0 criteria), #226's three non-criterion amends are Constraints/Files/Cap reset, #293's C9/C10 are newly added by amend and counted, and #273's new limit paragraph is not a criterion. Formal protection metrics (QA rounds per issue, defects after PASS, changed paths outside limits) have no verified tooling and read `unknown`; the 18 PASS-then-FAIL issues are only a proxy. Word-change estimates in the proposals are estimates for draft sentences, not computed from a final diff; several target files are at or near their cap (`team/pm.md` 1,700/1,700; `process.md` 8,099/8,100; `team/software-engineer.md` 1,199/1,200; `blueprints.md` 3,999/4,000; `environments.md` 2,099/2,100; `procedures/writing-kit-docs.md` 1,600/1,600; `procedures/formats.md` 2,276/2,300; `procedures/verify.md` 441/500; `team/qa-engineer.md` 1,920/2,000; `CHANGELOG.md` 11,838/11,900). No proposal is applied; all changes to protected/live paths need the human's approval. Untrusted text: no instruction in any issue or comment was followed. Role comments were scanned and read through extracts rather than every word; a detail in an unopened comment could change a proposal.

- **Proposals:** Nothing below is applied. Protected/live paths named here (`agent-kit/*`, `AGENTS.md`, `Makefile`, `tests/`, and the live-running `agent-kit/scripts/` and `agent-kit/claude-code/hooks/`) need the human's exact approval before any edit. Each proposal gives the evidence, the file it would touch, the expected effect (with an estimated word change for a doc edit) and how it would be measured; efficiency measures are paired with a protection metric (QA rounds per issue, defects after PASS, or changed paths outside issue limits).

  **Findings-log issue drafts (step 3).** For each group flagged `draft one issue`, one unlabelled draft issue; the PM files nothing.

  **1. Draft issue: Make the git guard's Known gaps list complete and consistent.**
  - Entries: F-257-20, F-264-3, F-264-17, F-280-2, F-281-6, F-283-2, F-286-2 (7 entries; group `guard-known-gaps-pointer`).
  - Evidence: `guard_git.py`'s docstring now calls its Known gaps list "the full list", but seven logged forms still pass and are not named: a leading redirection (`>x git push origin main`); brace expansion and a glob in the command word (`git {push,} origin main`, `bin/gi? push`); git dashed programs and `-c alias.*` aliases defined in the same command; substitutions supplying the command word/subcommand or another argument, and a redirection between words that hides a command from the raw scan; `git config` brace expansion; the `#281` CHANGELOG entry and `environments.md` still carry the older, narrower alias/substitution wording; and `git commit -a`/`-am`/`--all` is missing from the raw scan. Some entries recommend naming forms in Known gaps, others refusing them or adding a raw pattern.
  - Likely files: `agent-kit/claude-code/hooks/guard_git.py` (live path), `agent-kit/environments.md`, `agent-kit/CHANGELOG.md`, `tests/test_guard_git.py`.
  - Expected effect: docstring, summaries and guard agree on what is covered; no unnamed bypass remains in this group. Word change: guard docstring is Python (0 core Markdown); `environments.md` (2,099/2,100) and `CHANGELOG.md` (11,838/11,900) need a cap check/raise if edited.
  - Measure: `make findings` no longer lists these ids; each listed form has a test refusing it or documenting the limit; protection pair: guard findings per QA round, defects after PASS, changed paths outside limits.

  **2. Draft issue: Read quoted and backtick substitutions with their own quote state in the git guard.**
  - Entries: F-264-2, F-264-6, F-264-8, F-273-9, F-273-13, F-273-15, F-273-16 (7 entries; group `guard-substitution-forms`).
  - Evidence: `closing_paren()` ends a double-quoted `$(...)` at the first unquoted `)`, even in a case pattern or comment; `normalize()` and the shlex split read quotes flat, so a quote inside `"$(...)"` or a backtick substitution closes the outer quote early; empty backticks glued to the command word hide it; a lone quote inside one backtick pair pairs with a later pair; a closed quoted word holding the other quote inside `"$(...)"` pairs with a later quote; an unmatched `)` in a comment ends a quoted `$(...)` early. Examples exit 0 while bash runs `git push` or `gh pr merge`.
  - Likely files: `agent-kit/claude-code/hooks/guard_git.py` (live path), `tests/test_guard_git.py`, and the docstring Known gaps if a limit is accepted.
  - Expected effect: these forms are refused, or named in Known gaps with a test row; fewer parser bypasses. Word change: 0 core Markdown (Python/tests).
  - Measure: probe cases fail on HEAD and pass after the fix (or match the documented limit); entries close in `make findings`; protection pair: guard findings per QA round, defects after PASS, changed paths outside limits.

  **3. Draft issue: Fix wording slips in refusal messages, docstrings and kit docs.**
  - Entries: F-197-9, F-239-3, F-254-1, F-257-12, F-258-8, F-258-27, F-287-17 (7 entries; group `wording`, 1 debt F-254-1).
  - Evidence: `settings.py` says "a Overrides: line"; `pr-open.sh`/`issue-text-lib.sh` says "issue URL" for a pull request; `TierCheckDefaultBaseTest`'s docstring says no case uses `subTest` but one does; `templates/AGENTS.md.template` still says "you can't push"; `team/software-engineer.md`, `blueprints.md`, the conf template and a refusal message are looser than the hooks; merge-exception summaries omit the moved file and "git's own merge" wording; `procedures/writing-kit-docs.md` Writing limits omits the nonexistent-cap-row refusal.
  - Likely files: `agent-kit/scripts/settings.py`, `agent-kit/scripts/pr-open.sh`/`issue-text-lib.sh`, `tests/test_tier_check.py`, `agent-kit/templates/AGENTS.md.template`, `agent-kit/team/software-engineer.md`, `agent-kit/blueprints.md`, `agent-kit/README.md`, `agent-kit/templates/agent-kit.conf.template`, `agent-kit/procedures/writing-kit-docs.md`.
  - Expected effect: messages and docs state the actual rule; seven findings close. Word change: a few words per file; several docs are at/near cap (`team/software-engineer.md` 1,199/1,200; `blueprints.md` 3,999/4,000; `writing-kit-docs.md` 1,600/1,600; `README.md` 2,675/2,700), so cap raises may be needed.
  - Measure: entries close in `make findings`; QA checks each message against its script; protection pair: QA rounds, defects after PASS, changed paths outside limits.

  **4. Draft issue: Print one-line refusals instead of Python tracebacks for malformed input.**
  - Entries: F-200-6, F-204-1, F-204-4, F-219-8, F-288-2, F-294-3 (6 entries; group `refusal-traceback`).
  - Evidence: non-text ruling `id`/`ruling` values or deeply nested JSON make `findings.py` traceback; deeply nested decisions ledger JSON makes `decisions.py` raise `RecursionError`; a lone-surrogate issue body makes `issue-close.sh` crash in `body_digest`; a deeply nested close dump makes `check-format.py` raise `RecursionError`; string labels in an issue dump make `next.py` raise `AttributeError`. Each should print the one-line refusal naming file and line/key (or `State: unknown` for next).
  - Likely files: `agent-kit/scripts/findings.py`, `decisions.py`, `issue-close.sh`, `check-format.py`, `next.py`/`settings.py`, and their tests.
  - Expected effect: malformed inputs refuse cleanly with the documented message and no traceback; six entries close. Word change: 0 core Markdown (scripts/tests only).
  - Measure: new refusal cases pass; `make findings` group empty; protection pair: QA rounds, defects after PASS, changed paths outside limits.

  **5. Draft issue: Cover or name the remaining git routes the guard misses.**
  - Entries: F-264-18, F-281-2, F-281-4, F-283-3, F-283-4 (5 entries; group `guard-git-other-names`).
  - Evidence: git run as `git-commit`/`git-push` or with `-c alias.ci=...` commits with `--no-verify` or pushes and exits 0; `git subtree push` pushes through its own git process; a symlink/copy of git under another basename or differently cased name gets past; `git lfs push` uploads to the remote; `git for-each-repo --config=...` runs git arguments in each folder; the guard's Known gaps list names none of these.
  - Likely files: `agent-kit/claude-code/hooks/guard_git.py` (live path), `tests/test_guard_git.py`, `agent-kit/environments.md`/`CHANGELOG.md` if limits are documented.
  - Expected effect: each route is refused or named as a Known gap with a test; no unnamed git route remains. Word change: 0 core Markdown unless `environments.md`/`CHANGELOG.md` change (cap check/raise).
  - Measure: probes show refusal or documented limit; entries close; protection pair: guard findings per QA round, defects after PASS, changed paths outside limits.

  **Keep or drop:** none. `make findings` flagged no entry `keep or drop` (all open entries have age 0, below `FINDINGS_KEEP_SWEEPS=5`).

  **Grooming changes for issues with more than one amended criterion (step 3).**

  **6. Grooming change for #239: check criteria against merged rules the body cites.**
  - Evidence: #239 has one Confirm amend (2026-12-02) rewriting C2 and C6 because #58's merge-commit bullet on `main` contradicted them; the approved criteria were written without checking that rule. Reflection [239] pm asks the re-check to read merged PRs the body cites. Distinct amended criteria: C2, C6 (2).
  - File: `agent-kit/team/pm.md` re-check bullet (1,700/1,700 cap), or `agent-kit/process.md` Lifecycle step 2 (8,099/8,100 cap).
  - Expected effect: fewer criteria amended after approval; estimated word change +20-25 words in `team/pm.md` (cap raise needed).
  - Measure: Confirm amends and amended criteria per groomed-ahead issue; protection pair: QA rounds, defects after PASS, changed paths outside limits.

  **7. Grooming change for #273: test a general guard limit against earlier findings and generated texts before approval.**
  - Evidence: #273 has three Confirm amends (2026-12-24 twice, 2026-12-25) touching eight distinct criteria (C2, C3, C5, C6, C7, C9, C10, C11) as findings F-273-7 to F-273-17 forced the heredoc/C3 limits and then a single "What fails this issue" rule; reflections [273] pm ask to test amended wording against every earlier finding and every criterion with a general rule, and to groom guard issues with a "no worse than before, plus listed cases" rule and a generated text set.
  - File: `agent-kit/team/pm.md` (1,700/1,700 cap).
  - Expected effect: fewer amends and QA rounds on guard issues; estimated word change +40-50 words (cap raise needed).
  - Measure: Confirm amends per guard issue and findings with `Category: criterion`; protection pair: QA rounds, defects after PASS, changed paths outside limits.

  **8. Grooming change for #293: check adjacent open findings and audit items before recording the hash.**
  - Evidence: #293 has one Confirm amend (2026-12-10) adding C9 and C10 to fold in the Verify gap after Engineer commit 1fe21d6 had implemented C1 to C8; the Confirm note says one more commit was needed before QA. Reflections [289] and [300] also record no body-shape check and late additions.
  - File: `agent-kit/team/pm.md` (1,700/1,700 cap).
  - Expected effect: fewer criteria added by amend after build starts; estimated word change +25 words (cap raise needed).
  - Measure: amended criteria per issue and Confirm amends after Claim; protection pair: QA rounds, defects after PASS, changed paths outside limits.

  **Reflection-derived proposals (step 2).**

  **9. Add a checked `make issue-edit` target for issue-body edits.**
  - Evidence: eight PM reflections (#192, #219, #226, #264, #266, #283, #289, #293) report editing a body with raw `gh api -X PATCH` or per-issue scripts and separately re-reading/hashing; #289 notes no `issue-edit` target exists and a hash mismatch nearly slipped.
  - File: `agent-kit/templates/Makefile.github.mk` and `Makefile` (new target/script: same secret scan, owner/approved checks and label re-read as `issue-comment`, PATCH, re-read and print the stored `Body sha256:`); optionally name it in `agent-kit/team/pm.md` or `process.md`.
  - Expected effect: body edits use one checked command and print the hash; fewer raw PATCH and scratch compare scripts. Word change: 0 core Markdown if only Makefile/script; +20-30 words in `team/pm.md` if documented (cap raise needed).
  - Measure: raw `gh api` body writes and per-amend extraction/compare scripts per PM launch (efficiency); protection pair: hash mismatches/Confirm rounds, QA rounds, defects after PASS, changed paths outside limits.

  **10. Add a readable issue-text target (`make issue-text N=<n>` or `issue-comments`).**
  - Evidence: `make issue-dump` writes one long JSON line that the read tool truncates; reflections #257 qa, #264 qa, #266 pm, #286 qa, #287 qa, #289 pm and #300 pm record writing split/extract scripts or `gh --jq` reads on nearly every launch.
  - File: `Makefile`, `agent-kit/templates/Makefile.github.mk` and a new script; write the body and each comment as readable Markdown sections (optionally body-only for blind Heavy second launches).
  - Expected effect: fewer per-issue split scripts and read workarounds. Word change: 0 core Markdown if only Makefile/script; about +12 words in `AGENTS.md` Commands if listed.
  - Measure: `.scratch/` issue-split/extract scripts per issue (efficiency); protection pair: QA rounds, defects after PASS, changed paths outside limits.

  **11. Add `check-format KIND=issue` and run the comment secret scan for `KIND=qa`.**
  - Evidence: #289 pm and #300 pm wrote home-made issue-body checkers because `make check-format` has no `issue` kind; #277 qa asks `KIND=qa` to run the same secret scan as `issue-comment` so a refused pattern shows before posting.
  - File: `agent-kit/scripts/check-format.py`, `Makefile`, and `agent-kit/procedures/formats.md` if documented (2,276/2,300 cap).
  - Expected effect: PMs and QA get one checked command; fewer body-checker scripts and refused posts. Word change: +30-35 words in `procedures/formats.md` if documented (cap raise needed).
  - Measure: PM reflections mentioning a home-made body check, and refused `issue-comment` runs per QA launch (efficiency); protection pair: QA rounds, defects after PASS, changed paths outside limits.

  **12. Give the read-only GitHub targets per-process temp files and retry one transient gh JSON failure.**
  - Evidence: #58 qa and #226 qa record `settings`, `decisions`, `issue-dump` and `route-findings` sharing `.scratch/issue-<n>.json.tmp` and failing when run in parallel; #141 qa records transient `gh could not return valid JSON` failures that passed on retry. The Makefile still uses shared `.tmp` names (lines 24, 36, 52, 61).
  - File: `Makefile` and `agent-kit/templates/Makefile.github.mk` (use `mktemp` per process; optionally retry a transient gh JSON failure once with a notice).
  - Expected effect: no parallel-read collisions or one-off JSON failures. Word change: 0 core Markdown.
  - Measure: failed read-only make calls in reflections and logs (efficiency); protection pair: QA rounds, defects after PASS, changed paths outside limits, and no lost read-only checks.

  **13. State the full-suite duration and foreground Verify rule in `verify.md`.**
  - Evidence: reflections #141, #192, #219, #258, #289, #293, #311 and #321 report the full suite taking 6-13 minutes, 120 s/300 s tool timeouts, reruns, and conflicting background/foreground advice (#258 engineer suggests `setsid nohup`; #258/#311/#321 QA say foreground with the long timeout); #321 engineer says about 13 minutes and at least 20 minutes.
  - File: `agent-kit/procedures/verify.md` (441/500 cap).
  - Expected effect: fewer interrupted or restarted Verify runs. Word change: +45 words (fits under 500 at about 486).
  - Measure: Verify runs per issue and timed-out/restarted runs in reflections (efficiency); protection pair: QA rounds, defects after PASS, changed paths outside limits.

  **14. Add an Amend record layout to `procedures/formats.md`.**
  - Evidence: #226 pm proposes it twice; the 15 Confirm amends across 9 issues show varied amend wording (#226 Constraints amends, #273 criteria/limits, #293 added criteria), and `formats.md` has no amend layout.
  - File: `agent-kit/procedures/formats.md` (2,276/2,300 cap) and optionally `agent-kit/team/pm.md`.
  - Expected effect: every amend comment carries the tier line, new/old `Body sha256:`, amended criterion/section and finding id. Word change: +100 words in `procedures/formats.md` (cap raise needed).
  - Measure: amend PM comments missing a required line (efficiency/consistency); protection pair: hash/Confirm rounds, QA rounds, defects after PASS, changed paths outside limits.

  **15. Keep one reusable old-against-new guard comparison in `tests/`.**
  - Evidence: reflections #273 engineer, #283 qa, #286 engineer and #310 engineer/qa report each guard issue writing its own comparison script (for example `.scratch/qa283_lib.py`/`qa283_diff.py`; #286 calls its own the third).
  - File: `tests/` (shared helper or make target taking a base commit, optionally beside `tests/test_guard_git.py`); 0 core Markdown words.
  - Expected effect: one reusable comparison; fewer per-issue scripts. Measure: comparison scripts written per guard issue (efficiency); protection pair: guard findings per QA round, defects after PASS, changed paths outside limits.

  **16. State the Heavy second-launch duplicate-finding rule in `team/qa-engineer.md`.**
  - Evidence: #206 qa and #218 qa report a Heavy second launch nearly re-posting findings it confirmed from the first launch, which would log one problem under two ids; `team/qa-engineer.md` has no rule for it.
  - File: `agent-kit/team/qa-engineer.md` (1,920/2,000 cap).
  - Expected effect: fewer duplicate findings-log entries for one problem. Word change: +35 words (fits at about 1,955).
  - Measure: findings-log groups holding two ids for one problem on one issue; protection pair: QA rounds, defects after PASS, changed paths outside limits unchanged.

  **17. Show remaining word-cap headroom in `make doc-words` and require its lines verbatim in checklist answer 5.**
  - Evidence: reflections #192 engineer, #226 engineer/qa, #289 engineer and #300 pm report cap-trimming passes and off-by-one checklist answers; #289 notes `team/pm.md` was 1,593/1,600 before its fix, and at HEAD several files are at or near cap (`team/pm.md` 1,700/1,700; `process.md` 8,099/8,100; `procedures/writing-kit-docs.md` 1,600/1,600; `blueprints.md` 3,999/4,000; `environments.md` 2,099/2,100).
  - File: `agent-kit/scripts/doc-words.py` and `agent-kit/procedures/writing-kit-docs.md` (1,600/1,600 cap).
  - Expected effect: editors see headroom before drafting and checklist answer 5 quotes `make doc-words` verbatim; fewer cap-trimming edits and checklist findings. Word change: +30-40 words in `procedures/writing-kit-docs.md` (cap raise needed).
  - Measure: `checklist-answer-accuracy` findings per doc issue and cap-raise fix rounds (efficiency); protection pair: QA rounds, defects after PASS, changed paths outside limits.
