# Duplication register

Every deliberate repeat of a rule in the kit's docs, as allowed by `procedures/writing-kit-docs.md`, No repeats within a path. Reader: the Engineer who adds or removes a repeat, and QA who checks it. #289 fills it for the docs written before #287.

One row per repeat:
- Source is the rule's own section, and Repeated at the section where the repeat stands, each as `` `file.md`, Section ``.
- Readers lists the roles whose paths load the repeat: `pm`, `engineer`, `qa`, `orchestrator` or `human`, comma-separated.
- Reason is `across paths: ` or `reminder: `, then one line.

`tests/test_kit_docs.py` refuses a row with a missing column, a reference that doesn't resolve, an unknown reader, another reason, or two sections that are one or nest. A `reminder` row for a role lets that role's load set hold the sentence twice.

| Source | Repeated at | Readers | Reason |
|---|---|---|---|
| `procedures/orchestrator-comments.md`, Close | `process.md`, Records-only pull requests | orchestrator | reminder: the records pull request's step says which merge commit the Close comment names, and points to Close |
