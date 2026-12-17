# Writing the kit's docs

The kit's rules for its own docs. Reader: the Engineer who changes a kit doc, and QA who checks that change; the PM lists the standard on such an issue. The kit's own repository registers it as the standard `_docs/standards/kit-docs.md`, in the layout of `templates/standard.md`.

## Placement

Each rule lives in the document read by exactly the readers who apply it, at the step where they apply it. As a guide to the usual homes: process steps, tiers and gates in `process.md`; role duties in `team/<role>.md`; fields scripts read in `procedures/formats.md`, with comment layouts in `procedures/orchestrator-comments.md`; grades and settings in `customizing.md`; asking the human in `procedures/asking-the-human.md`.

## Direct links

A step links to the rule's own section: file and section, as `` `file.md`, Section ``, when the rule is in a different file, and the section alone within the same file. It never links through a page that links on. A section is a heading, a bold run-in label, or `Lifecycle step <n>` of `process.md`.

End the section name with punctuation or the end of the line, so the check reads where it stops.

## No repeats within a path

No role loads the same rule twice on its path. A repeat across paths is allowed, and so is a one-line reminder at the point of action that points to the source, but each is recorded in the duplication register (`procedures/duplication-register.md`) with its readers and reason.

## Measured

Per role, what a launch loads: its role file, its step sections and the sections they link to. `make doc-words ROLE=<pm|engineer|qa>` (`scripts/doc-words.py`) prints it, counted by section. The register and the measure are reviewed together by #289 and #267.

## Naming

Each file has one reader and moment, and its name says which.

## Layered loading

`AGENTS.md` holds triggers only: situations that point to a file and section. Each role file opens with a short **Reads** list, at most 80 words, of the sections that role applies, each as `` `file.md`, Section ``.

## Doc and script name each other

A doc rule that a script enforces names the script, and the script carries a `Doc:` comment line naming the doc section. Both change in the same commit.

## Writing limits

Plain words. Each kit doc file has a word cap in the cap table below, and a doc-changing issue reports its word-count delta from `make doc-words BASE=<commit>` (`scripts/doc-words.py`). A cap is a guard against unintended growth, not a hard limit: a file over its cap fails `make test`, and an issue whose change needs more raises the cap in its diff, with the reason, at its decision point. A file joins the table, at its size rounded up to the next 100 words, when an issue first changes it under this standard.

| File | Cap |
|---|---|
| `CHANGELOG.md` | 9900 |
| `README.md` | 2700 |
| `blueprints.md` | 3900 |
| `install-and-upgrade.md` | 4700 |
| `permissions.md` | 4600 |
| `process.md` | 7200 |
| `procedures/asking-the-human.md` | 1800 |
| `procedures/duplication-register.md` | 200 |
| `procedures/formats.md` | 2200 |
| `procedures/orchestrator-comments.md` | 700 |
| `procedures/permission-review.md` | 600 |
| `procedures/writing-kit-docs.md` | 1000 |
| `team/pm.md` | 1600 |
| `team/qa-engineer.md` | 2000 |
| `team/software-engineer.md` | 1200 |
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
- Direct links: `scripts/check-claims.py`, check 4, resolves every `` `file.md`, Section `` reference, and refuses one that names its own file, a Reads entry with no section, and a Reads list line that is not a one-line `- ` entry, naming the file and line.
- Doc and script: `scripts/check-claims.py`, check 5, resolves each script's `Doc:` line, refuses one that is not exactly `` Doc: `file.md`, Section ``, and refuses a section that names neither the script nor its `make` target.
- Writing limits: `tests/test_kit_docs.py` fails a file over its cap in the table above, and refuses a missing or second `| File | Cap |` header, an empty table, a line in the table that is not a cap row, and, outside the table, a line with a `|` outside inline code that names a `.md` file or has a cell with the word cap.
- No repeats: `tests/test_kit_docs.py` checks the register's rows, and refuses a sentence of 12 or more words, normalised as `scripts/dup-report.py` normalises it, that appears twice in one role's load set (as `make doc-words ROLE=` counts it), unless the register lists that pair as a `reminder` for that role. `make dup-report` stays a report.

Judged at review, not checked: Placement, Naming, whether a link goes through a page that links on (question 2), and the checklist answers. #289 assesses Placement and Naming for the kit already written. A breach is a finding with `Category: standard`, graded like any other by `customizing.md`, Grades.
