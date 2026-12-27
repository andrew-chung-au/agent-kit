# Decision: a decision point stops only when a revert on the issue's branch can't undo it, and every stop opens with a review of the points continued since the last one

Issue #242 (Heavy). The human approved this record with the issue body (the `approved` label and the session's confirmation), copied here from the issue body.

- **Decision:** A decision point stops only when a revert on the issue's branch doesn't undo its effect. Four kinds continue: `choice`, `docs`, `files`, and `body` at Impact `L`. Every stop opens with a review of the open continued points, and silence approves them along with the stop. The budget default is 5. The enforcement of doc paths is split into the guard issue (#258).
- **Reason:** The human's design in session (2026-11-23, restated 2026-12-03), and the ledgers: four of seven stops were wholly revertable.
- **Alternatives:**
  - Keep `protected` as a stop for every protected path, which means a round trip per doc commit.
  - Continue every protected path, which lets live scripts and hooks run unreviewed.
  - Keep Confirm for every body edit after approval, which means a round trip per wording fix.
  - Build the guard in this issue, which would be one Effort E change across docs, scripts and hooks.
- **Trade-offs:**
  - Silence approves, so a review line the human didn't read counts as approved.
  - Until the review closes a `body` point, the recorded hash does not prove human approval.
  - Until #258 lands, a `docs` commit still waits for the human's approval, so the doc-commit half of the saving comes only then.
- **Evidence:** `_docs/records/decisions/204.jsonl`, `206.jsonl` and `239.jsonl` (the seven stops); the human's answers to D-242-1 (2026-12-03) and D-242-2 (`_docs/records/decisions/242.jsonl`).
