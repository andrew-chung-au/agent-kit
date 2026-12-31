# Writing the kit's docs

The kit's rules for its own docs. Reader: the Engineer who changes a kit doc, and QA who checks that change; the PM lists the standard on such an issue. The kit's own repository registers it as the standard `_docs/standards/kit-docs.md`, in the layout of `templates/standard.md`.

## Priorities

When two rules of this standard conflict, the higher one wins. They rank this standard's rules only, never `AGENTS.md`, the process or the human.
1. **Reachable first:** a role finds every rule it applies, at the step it applies it, by a direct link. A missed rule costs more than any word count.
2. **No repeats** within a role's path.
3. **What a role loads beats file size:** the per-role load (Measured) is the real token cost; a file's word cap is only a proxy for it.
4. **Make links cheap, don't remove them:** when a link targets a large section, narrow the target (a smaller heading, a table row, or a split section). Don't drop the link or restate the rule.
5. **Word caps last:** a cap guards against unintended growth. It is raised with a reason at the decision point, not a hard limit.

## Placement

Each rule lives in the document read by exactly the readers who apply it, at the step where they apply it. As a guide to the usual homes: process steps, tiers and gates in `process.md`; role duties in `team/<role>.md`; fields scripts read in `procedures/formats.md`, with comment layouts in `procedures/orchestrator-comments.md`; grades and settings in `customizing.md`; asking the human in `procedures/asking-the-human.md`.

## Direct links

A step links to the rule's own section: file and section, as `` `file.md`, Section ``, when the rule is in a different file, and the section alone within the same file. It never links through a page that links on. A section is a heading, a bold run-in label, or `Lifecycle step <n>` of `process.md`. A step that needs one row of a table links the row, as `` `file.md`, `NAME` ``, where `NAME` is the backticked first cell of exactly one row in that file.

End the section name with punctuation or the end of the line, so the check reads where it stops.

## No repeats within a path

No role loads the same rule twice on its path. A repeat across paths is allowed, and so is a one-line reminder at the point of action that points to the source, but each is recorded in the duplication register (`procedures/duplication-register.md`) with its readers and reason.

## Measured

Per role, what a launch loads: its role file, its step sections and what they link to. A link to a heading or bold label counts that whole section; a row link counts the row and its table's header line, not the section around the table. Anything inside a unit already counted is not counted again. The repeat check (Checks and grading) reads the same units, so a row link narrows it too. `make doc-words ROLE=<pm|engineer|qa>` (`scripts/doc-words.py`) prints it, counted by section. #289 reviewed the register with this measure; #267 reviews them again.

## Naming

Each file has one reader and moment, and its name says which.

## Layered loading

`AGENTS.md` holds triggers only: situations that point to a file and section. Each role file opens with a short **Reads** list, at most 80 words, of the sections that role applies, each as `` `file.md`, Section ``.

## Doc and script name each other

A doc rule that a script enforces names the script, and the script carries a `Doc:` comment line naming the doc section. Both change in the same commit.

## Writing limits

Plain words. Each kit doc file has a word cap in the cap table below, and a doc-changing issue reports its word-count delta from `make doc-words BASE=<commit>` (`scripts/doc-words.py`). Caps come last (Priorities): a cap guards against unintended growth and is not a hard limit. A file over its cap fails `make test`, and an issue whose change needs more raises the cap in its diff, with the reason, at its decision point. Every `.md` file under the kit has a row; a new file joins the table in the change that adds it, at its size rounded up to the next 100 words.

**Cap reset.** An issue that changes a kit doc has a `Cap reset:` line in its Constraints, with one grade and a one-line reason:
- `none`: no section moves into or out of a file, no file is split, merged or renamed, and no file's word count changes by 20% or more. Caps rise only with a reason, as above.
- `files: <file>, ...`: the files that gain or lose a whole section, are split or merged, change reader or moment (Naming), or change by 20% or more of their words.
- `all`: the issue moves or renames files across the kit's folders.

At the end of the issue, each row the grade names is set to its file's size then, rounded up to the next 100 words. QA reads the cap table's diff against the line; a row lowered, or raised without a reason, in a file the line doesn't name is a finding. No script checks it.

| File | Cap |
|---|---|
| `CHANGELOG.md` | 12800 |
| `README.md` | 2700 |
| `antigravity/START.md` | 1800 |
| `antigravity/agents/pm.md` | 100 |
| `antigravity/agents/qa-engineer.md` | 100 |
| `antigravity/agents/software-engineer.md` | 100 |
| `blueprints.md` | 4100 |
| `claude-code/START.md` | 1500 |
| `claude-code/agents/pm.md` | 100 |
| `claude-code/agents/qa-engineer.md` | 100 |
| `claude-code/agents/software-engineer.md` | 200 |
| `claude-code/skills/sweep/SKILL.md` | 100 |
| `codebuddy/START.md` | 1800 |
| `codebuddy/agents/pm.md` | 100 |
| `codebuddy/agents/qa-engineer.md` | 100 |
| `codebuddy/agents/software-engineer.md` | 100 |
| `codebuddy/skills/sweep/SKILL.md` | 100 |
| `customizing.md` | 3800 |
| `environments/local-sandbox/README.md` | 1800 |
| `environments.md` | 2100 |
| `install-and-upgrade.md` | 4700 |
| `kiro/PERMISSIONS.md` | 800 |
| `opencode/START.md` | 1800 |
| `opencode/agents/pm.md` | 100 |
| `opencode/agents/qa-engineer.md` | 100 |
| `opencode/agents/software-engineer.md` | 100 |
| `opencode/skills/sweep/SKILL.md` | 100 |
| `permissions.md` | 4600 |
| `process.md` | 8400 |
| `procedures/asking-the-human.md` | 1800 |
| `procedures/choosing-next-issue.md` | 400 |
| `procedures/duplication-register.md` | 500 |
| `procedures/formats.md` | 2300 |
| `procedures/kit-import.md` | 1000 |
| `procedures/orchestrator-comments.md` | 800 |
| `procedures/permission-log.md` | 400 |
| `procedures/permission-review.md` | 600 |
| `procedures/planning.md` | 500 |
| `procedures/processes.md` | 100 |
| `procedures/session-summary.md` | 600 |
| `procedures/sweep.md` | 800 |
| `procedures/verify.md` | 600 |
| `procedures/writing-kit-docs.md` | 1700 |
| `releasing.md` | 700 |
| `setup.md` | 1600 |
| `team/pm.md` | 1700 |
| `team/qa-engineer.md` | 2000 |
| `team/software-engineer.md` | 1200 |
| `templates/adr.md` | 100 |
| `templates/docs-index.md` | 500 |
| `templates/github/pull_request_template.md` | 100 |
| `templates/human-task.md` | 400 |
| `templates/measurement.md` | 100 |
| `templates/reflection.md` | 100 |
| `templates/roadmap.md` | 200 |
| `templates/runbook.md` | 100 |
| `templates/session-summary.md` | 200 |
| `templates/source.md` | 100 |
| `templates/standard.md` | 100 |
| `templates/starter-docs.md` | 200 |
| `templates/task-template.md` | 400 |

## The checklist

The Engineer answers five questions in the comment of every doc-changing issue, and QA checks them:
1. Where each rule lives, and who reads it there.
2. Is the rule linked directly, and does any role's path now load it twice? If so, is it in the register?
3. What enforces it, and do doc and script agree?
4. What moved, and were the references updated?
5. The word and load delta.

## Checks and grading

`make test` checks these parts:
- Direct links: `scripts/check-claims.py`, check 4, resolves every `` `file.md`, Section `` reference and row link (wrapped over two lines, or `step <n>` of a numbered list under `Steps`), and refuses, naming the file and line: one that names its own file, a backticked name that matches no row or section or more than one, a Reads entry with no section, a Reads list line that is not a one-line `- ` entry, and in a `team/` file any line holding `**Reads` that is not the Reads label, a line that starts at column 1 with `**Reads**`. It also refuses `team/pm.md`, `team/software-engineer.md` or `team/qa-engineer.md` with no label, naming the file.
- Doc and script: `scripts/check-claims.py`, check 5, resolves each script's `Doc:` line, refuses one that is not exactly `` Doc: `file.md`, Section ``, and refuses a section whose prose, outside fenced code, names neither the script nor its `make` target.
- Writing limits: `tests/test_kit_docs.py` fails a file over its cap in the table above, a kit `.md` file with no row, and a row naming a file that doesn't exist, and refuses a missing or second `| File | Cap |` header, an empty table, a line in the table that is not a cap row, and, outside the table, a line with a `|` outside inline code that names a `.md` file or has a cell with the word cap.
- No repeats: `tests/test_kit_docs.py` checks the register's rows, and refuses a sentence of 12 or more words, normalised as `scripts/dup-report.py` normalises it, that appears twice in one role's load set (as `make doc-words ROLE=` counts it), unless the register lists that pair as a `reminder` for that role. `make dup-report` stays a report.

Judged at review, not checked: Placement, Naming, whether a link goes through a page that links on (question 2), the cap table's diff against the `Cap reset:` line, and the checklist answers. #289 assesses Placement and Naming for the kit already written. A breach is a finding with `Category: standard`, graded like any other by `customizing.md`, Grades.
