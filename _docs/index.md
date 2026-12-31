# Docs index

No front matter; metadata lives here.

| Detail | Goes in |
|---|---|
| Session narrative and what was learned | a log entry |
| A choice that may be revisited, with reasons and alternatives | a decision record |
| Exact commands, numbers, full tables and caveats | a measurement |
| One headline result plus its limitation | README, linking to the measurement |
| Anything stable and long-lived | a canonical doc |

Write once, link elsewhere: log entries link to stable decisions. README: one headline result and its limitation, no run tables.

## Entry types

By folder: "no doc without an index entry" can't work for hundreds of entries. Names: `agent-kit/procedures/session-summary.md`.

| Type | Folder | Template | Filename pattern |
|---|---|---|---|
| Record: what was measured, found or read, with method and caveats (flat; the filename kind, such as `measure` or `source`, tells them apart; a sweep entry is `measure-pm-sweep`) | `_docs/records/` | `agent-kit/templates/measurement.md` (plus the sections in `agent-kit/procedures/sweep.md` for a sweep), `agent-kit/templates/source.md` | `<timestamp>-<kind>-<slug>.md`; a sweep entry is `<timestamp>-measure-pm-sweep.md` |
| Plan: what we intend to do and in what order, such as the current status (rewritten in place, its Date line says how fresh it is) | `_docs/planning/` | none | `current-status.md`, or `<slug>.md` |
| Decision | `_docs/decisions/` | `agent-kit/templates/adr.md` | `<issue>-<slug>.md` |
| Human task | `_human-tasks/` | `agent-kit/templates/human-task.md` | `<timestamp>-human-task-<id>-<role>-<slug>.md` |
| Standard (one rule a matching issue names on its `Standards:` line; `kit-docs.md` is the kit's writing standard, #287) | `_docs/standards/` | `agent-kit/templates/standard.md` | `<slug>.md` |

## Canonical docs

By file. Add project manifests here.

| Path | Canonical for | Status |
|---|---|---|
| `_docs/decisions/058-merge-commit-gate.md` | Decision to gate merge commits with a `pre-merge-commit` hook running the protected-path check, and document fast-forward, cherry-pick and rebase as ungated (#58) | Approved 2026-11-30 |
| `_docs/decisions/066-make-option-rules.md` | Decision to add a six-pattern `ask` set for make's own options in every tool, add Kiro's permission artifact and protect `.kiro/*`, and leave the shared guard unchanged with two follow-ups (#66) | Approved 2026-11-25 |
| `_docs/decisions/091-installed-file-map.md` | Decision for an installed-file map in the kit folder, read by one shared parser, with joint import and a feedback bundle, and the two `vuln-triage/` copies kept until the comparison (#91) | Approved 2026-11-03 |
| `_docs/decisions/119-issue-close.md` | Decision to add `make issue-close` (#119) | Approved |
| `_docs/decisions/156-planning-gate.md` | Decision to add `procedures/planning.md` and a spec definition of ready (#156) | Approved |
| `_docs/decisions/159-planning-guidance.md` | Decision to add a testable example, a plan-review checklist and a one-intent rule to the planning guidance (#159) | Approved |
| `_docs/decisions/160-design-section.md` | Decision to add an optional Design section to the issue template (#160) | Approved |
| `_docs/decisions/161-spec-note-layout.md` | Decision to add a fixed layout for spec notes (#161) | Approved |
| `_docs/decisions/169-kit-baseline.md` | Decision to find a no-manifest kit's baseline with `kit-baseline.py` and make its manifest by hand (#169) | Approved |
| `_docs/decisions/182-doc-structure.md` | Decision to split the kit docs by purpose with one home per fact, and test the intended copies (#182) | Approved |
| `_docs/decisions/172-github-repo-source.md` | Decision that the GitHub wrappers take the repository from `GITHUB_REPO` in `agent-kit.conf` and use `gh api` (#172) | Approved |
| `_docs/decisions/196-kit-settings.md` | Decision that kit settings live in `agent-kit.conf`, read as text by one reader in the kit's scripts, with profiles; and that acceptance criteria are numbered `C<n>` with a `Check:` line (#196) | Approved 2026-11-20 |
| `_docs/decisions/197-issue-overrides-and-rulings.md` | Decision that issue overrides and session rulings are two more levels of `read_settings`, read from the issue dump, inside bounds no level can cross, with waivers recorded in the same layout (#197) | Approved 2026-11-20 |
| `_docs/decisions/198-report-formats.md` | Decision that role returns, findings, QA comments and messages to the human are line-based `<Label>: <value>` fields, with finding labels mapped to the findings-log JSON keys, checked for shape by `check-format.py` through `make check-format` (#198) | Approved 2026-11-22 |
| `_docs/decisions/199-qa-routing.md` | Decision that QA's verdict follows from its findings' impact and scope under the settings, checked by `check-format KIND=qa`, and that failing findings are routed by points computed from the issue's QA comments by `route-findings.py` (#199) | Approved 2026-11-22 |
| `_docs/decisions/200-findings-log.md` | Decision that unfixed findings are logged by group in write-once per-issue files, with the sweep's rulings in one append-only file and ages counted in sweep entries, read by `findings.py` (#200) | Approved 2026-11-22 |
| `_docs/decisions/201-criteria-checklist.md` | Decision that the Engineer's issue comment lists every criterion in four fixed forms defined once in `formats.md`, checked by a doc test and by QA's reading, with no script (#201) | Approved 2026-11-22 |
| `_docs/decisions/202-standards-register.md` | Decision that standards are short files in `_docs/standards/`, named on a column-1 `Standards:` line and checked by a named `make` target or a reading, with no script (#202) | Approved 2026-11-23 |
| `_docs/decisions/203-groom-ahead.md` | Decision that the PM grooms up to `GROOM_AHEAD` issues ahead in an order kept in the roadmap file, with the `[groomed]` prefix set by the orchestrator and never counted, and a `Groomed at:` diff re-check before the Claim, with no script (#203) | Approved 2026-11-23 |
| `_docs/decisions/204-decision-points.md` | Decision that a decision point carries the existing Impact and Effort grades, that a `choice` is continued past within `DECISION_BUDGET` points counted over every issue while thirteen stop kinds always wait, and that points live in an append-only ledger per issue read by `decisions.py`, answered per point (#204) | Approved 2026-11-23 |
| `_docs/decisions/206-reflection-files.md` | Decision that every PM, Engineer and QA launch ends by writing a reflection file the orchestrator appends unchanged to an append-only `_docs/records/reflections/<issue>.md`, that the sweep reads those files, and that the post-PASS reflection launch is removed (#206) | Approved 2026-11-23 |
| `_docs/decisions/223-verify-default-base.md` | Decision that `make verify` defaults to the merge base with the main branch (`origin/main`, the branch named by `refs/remotes/origin/HEAD`, then local `main`), falls back loudly to the upstream then `HEAD`, keeps the explicit `BASE` override, and adds no setting (#223) | Approved 2026-12-02 |
| `_docs/decisions/226-role-edit-permissions.md` | Decision that every tool layer carries one class list of prompt-free and keep-asking edit classes, stated with the per-layer inventory on `agent-kit/permissions.md` (#226) | Approved 2026-12-16 |
| `_docs/decisions/219-close-unproven-tier.md` | Decision that `make issue-close` reads the effective tier from the labels and the first owner `PM:` proposal for the current body's hash, with Standard as the floor, and that the project-only `CLOSE_UNPROVEN_TIER` setting decides an unmatched body (#219) | Approved 2026-12-04 |
| `_docs/decisions/218-qa-gate-waivers.md` | Decision that the human may waive the Heavy second QA launch or the QA re-check for one issue, and that `make issue-close` accepts the recorded waiver only when the Close comment names it, while every other gate stays unwaivable (#218) | Approved 2026-12-07 |
| `_docs/decisions/239-pull-request-flow.md` | Decision that opening the session branch's draft pull request through `make pr-open`, and readying it when fixed conditions hold, are mechanical steps never asked or logged, while merges, labels, waivers, closing and pushes to `main` stay `gate` stops (#239) | Approved 2026-11-24 |
| `_docs/decisions/242-stop-kinds.md` | Decision that a decision point stops only when a revert on the issue's branch can't undo its effect, that `choice`, `docs`, `files` and Impact `L` `body` points continue, and that every stop opens with a review of them, which silence approves with the stop, within a `DECISION_BUDGET` of 5 (#242) | Approved 2026-12-26 |
| `_docs/decisions/257-branch-per-issue.md` | Decision that every profile works one branch per issue, the orchestrator pushes it under `AGENT_KIT_PUSH=1` and an environment marker and opens the draft pull request, only the human merges, records land in that pull request and `make issue-close` refuses while anything is outside it; a pushing sandbox gets a token without Workflows permission and the kit's rulesets (#257) | Approved 2026-12-03 |
| `_docs/decisions/258-continue-guard.md` | Decision that a `commit-msg` hook passes a doc-only protected commit on an issue branch whose `Decision:` trailer names an open `docs` or `files` point, and a merge of the default branch whose protected files are git's own merge or one side after a conflict, while whatever it can't check needs `HUMAN_APPROVED=1` (#258, D-242-1 q1=A, q4=B) | Approved 2026-12-27 |
| `_docs/decisions/264-guard-finds-the-command.md` | Decision that the shared git guard checks from every `git` or `gh` word in a simple command rather than an allowlist of wrappers, failing closed with its over-refusals listed in the docstring, and keeps reading heredoc bodies as commands (#264, D-264-1 B, D-264-5 A); the heredoc part (D-264-5 A) is superseded by `_docs/decisions/273-guard-heredoc-messages.md` | Approved 2026-12-05; heredoc part superseded 2026-12-22 |
| `_docs/decisions/273-guard-heredoc-messages.md` | Decision that the shared git guard reads a heredoc body as data only where `git commit` reads it as its message (`-F -`, or `-m "$(cat <<...)"`), checks an unquoted message's substitutions, reads every other body as commands and as its own text, and keeps the old reading where it isn't sure (#273, D-273-1 A, D-273-2 A, D-273-3 A) | Approved 2026-12-22 |
| `_docs/decisions/281-guard-git-other-names.md` | Decision that the shared git guard reads a `git-<sub>` word as `git <sub>`, reads git 2.43's value-taking global options (`--attr-source`, `--config-env`) when finding the subcommand, refuses any git alias defined in the command with a new message, and refuses `git send-pack` and `git http-push` as pushes (#281, D-281-1 option 1, D-281-2 option 1) | Approved 2026-12-07 |
| `_docs/decisions/283-guard-pushes-names-core-section.md` | Decision that the shared git guard refuses `git subtree push`, remote helpers run directly, git and gh in another case or with `.exe`, and `git config` renaming or removing the `core` section, and names links, copies and `git config --edit` as known gaps (#283, D-283-1 A, D-283-2 A, F-280-1) | Approved 2026-12-22 |
| `_docs/decisions/286-guard-raw-scan-quoted-words.md` | Decision that the shared git guard's raw scan also searches the text with quoted and escaped single words unwrapped, while a quoted phrase keeps its quotes, and that the docstring lines of F-283-2, F-283-5 and F-310-1 are written with it (#286, D-286-1 A, D-286-2 A) | Approved 2026-12-26 |
| `_docs/decisions/287-kit-docs-standard.md` | Decision that the kit has a writing standard for its own docs, with each rule placed where its readers apply it, linked directly, loaded once per role path with deliberate repeats registered, measured per role, and paired with the script that enforces it, checked by `make test` (#287) | Approved 2026-12-08 |
| `_docs/decisions/294-next-step-advisor.md` | Decision to add `make next`, a read-only advisor that prints an issue's next allowed step, what is missing and the human's judgment points, reading comments with the module `make issue-close` uses and a one-line owner Assert clean record after each QA launch (#294) | Approved 2026-12-18 |
| `_docs/decisions/310-guard-for-each-repo-autocorrect.md` | Decision that the shared git guard refuses `git for-each-repo` outright and `help.autocorrect` set in the command whatever its value, each with its own message, and names `git lfs push`, `help.autocorrect` set outside the command and commands given to git as a string as known gaps (#310, D-310-1 A, D-310-2 A, D-310-3 A) | Approved 2026-12-22 |
| `_docs/decisions/325-review-checks.md` | Decision that `make check-format KIND=message N=<n>` compares each review line with the ledger, the commits aside, that `make next` offers no launch on a `Continued:` body record the ledger or a Confirm doesn't back and sends a rejected body point back to the PM, and that a `Continued:` record never lowers the tier (#325) | Approved 2026-12-29 |
| `_docs/decisions/269-ci-before-qa.md` | Decision that the orchestrator reads CI before each QA launch and a new CI failure goes to the Engineer, that `make verify` fails under its own name on a `BASE` that names no commit, and that the Claude Code role files deny the three Artifact tools (#269) | Approved 2026-12-29 |
| `_docs/records/2026-12-29T2200Z-measure-next-issue-choice.md` | Research report: how the next issue is chosen today, a trace of the 22 closes from 2026-12-12, five options compared, a recommended rule with its settings, trials on seven past closes, and the cost of building it (#316) | Proposed 2026-12-29; awaiting the human's choice |
| `_docs/records/2026-12-30T0650Z-measure-judgement-calls.md` | Research report: the judgement calls worth recording (next issue, fix chosen, grades, when to ask), what today's records hold tried on eight closed issues, five options compared, four proposed fields, five measures worked out on past data, the guard run as the example, and a recommendation (#317) | Proposed 2026-12-30; awaiting the human's choice |
| `_docs/records/decisions/` | The decision ledger: one append-only `<issue>.jsonl` per issue, with the events `open`, `answer` and `reworked`, in the format of `agent-kit/procedures/formats.md` (Decision ledger); `make decisions` lists the open points, rework items and budget; absent until the first point is logged | Appended while an issue runs |
| `_docs/records/findings/` | The findings log: one `<issue>.json` per issue, written once in Lifecycle step 8 and committed on the issue branch before the pull request is readied, in the format of `agent-kit/procedures/formats.md` (Findings log); `make findings` lists the open entries | Written in each issue's Lifecycle step 8 |
| `_docs/records/reflections/` | Reflections: one append-only `<issue>.md` per issue, a section per role launch from `agent-kit/templates/reflection.md`, appended unchanged by the orchestrator, in the format of `agent-kit/procedures/formats.md` (Reflection); the sweep reads them; absent until the first reflection is appended | Appended after each role launch |
| `_docs/records/findings-rulings.jsonl` | The sweep's rulings on findings log entries (`issued`, `dropped`, `kept`, `regroup`), append-only; absent until the first sweep rules | Appended at each sweep |
