# Duplication register

Every deliberate repeat of a rule in the kit's docs, as allowed by `procedures/writing-kit-docs.md`, No repeats within a path. Reader: the Engineer who adds or removes a repeat, and QA who checks it. #289 filled it for the docs written before #287.

One row per repeat:
- Source is the rule's own section, and Repeated at the section where the repeat stands, each as `` `file.md`, Section ``. The whole cell is one reference, so the section is everything after `` `file.md`, `` and may hold commas and colons. `` `file.md`, (opening) `` names the file's text above its first heading or bold label.
- Readers lists the roles whose paths load the repeat: `pm`, `engineer`, `qa`, `orchestrator` or `human`, comma-separated.
- Reason is `across paths: ` or `reminder: `, then one line.

`tests/test_kit_docs.py` refuses a row with a missing column, a reference that doesn't resolve, an unknown reader, another reason, or two sections that are one or nest. A `reminder` row for a role lets that role's load set hold the sentence twice.

| Source | Repeated at | Readers | Reason |
|---|---|---|---|
| `procedures/orchestrator-comments.md`, Close | `process.md`, Records-only pull requests | orchestrator | reminder: the records pull request's step says which merge commit the Close comment names, and points to Close |
| `claude-code/START.md`, Claude Code layer | `antigravity/START.md`, Antigravity CLI layer | human | across paths: each tool layer opens by saying the core kit applies unchanged; a human installs one layer and reads only its file |
| `claude-code/START.md`, Claude Code layer | `codebuddy/START.md`, CodeBuddy layer | human | across paths: the same opening line, for the CodeBuddy layer |
| `codebuddy/START.md`, CodeBuddy layer | `antigravity/START.md`, Antigravity CLI layer | human | across paths: the opening line, the push dry-run check and the habit-guard boundary sentence, one copy per tool layer |
| `team/software-engineer.md`, Reads | `team/qa-engineer.md`, Reads | engineer, qa | across paths: the Reads label line and the checklist entry; each role loads only its own role file |
| `team/pm.md`, Reads | `team/software-engineer.md`, Reads | pm, engineer | across paths: the Reads label line, one per role file |
| `team/pm.md`, Reads | `team/qa-engineer.md`, Reads | pm, qa | across paths: the Reads label line, one per role file |
| `team/software-engineer.md`, (opening) | `team/qa-engineer.md`, (opening) | engineer, qa | across paths: the opening sentence that the Non-negotiables apply to a subagent too; each role loads only its own role file |
| `team/pm.md`, (opening) | `team/software-engineer.md`, (opening) | pm, engineer | across paths: the same opening sentence, one per role file |
| `team/pm.md`, (opening) | `team/qa-engineer.md`, (opening) | pm, qa | across paths: the same opening sentence, one per role file |
