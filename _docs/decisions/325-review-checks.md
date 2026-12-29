# Decision: the review block and a `Continued:` hash record are checked against the ledger and the approved record, and a `Continued:` record never lowers the tier

Issue #325 (Heavy). The human approved this record with the issue body (the `approved` label, groom-first path, PM re-check at 658ef6a), copied here from the issue body.

- **Decision:** `make check-format KIND=message N=<n>` compares each review line with the ledger, the commits aside. `make next` offers a launch on a body recorded with `Continued:` only when a Confirm names its hash or the ledger has the `body` point, open or approved. A rejected point sends the body back to the PM first. The shared tier reader never goes below the approved record's tier on such a body.
- **Reason:** D-258-1 q1=A and "File with third gap" (the human, 2026-12-27). Silence approves what the review shows, so what it shows must be what the ledger holds.
- **Alternatives:**
  - Say in the docs that `N` compares ids only, and leave the rest to reading.
  - Compare the commits too: refuses a correct message after one more commit.
  - Refuse in `make issue-hash` or `make issue-close`: the first would no longer be a plain comparison, and the second runs after the merge.
  - Read only the `Continued:` line, as F-242-3 proposes: a record without that line would still skip the Confirm check.
  - Refuse a `Continued:` record whose tier line differs: the first tier line for a hash counts, so a corrected record couldn't clear the refusal.
- **Trade-offs:**
  - A wrong commit list in a review line still passes.
  - The checks compare with the ledger, which the agent writes. They show that the point was logged, not that it was logged honestly; the human's diff review covers that.
  - An issue whose approved record can't be found counts as Heavy, which can cost a second QA launch the issue didn't need. A tier label settles it.
  - `make next` is an advisor. The orchestrator's reading at Lifecycle steps 3 and 4 stays the gate.
- **Evidence:** `_docs/records/findings/242.json` (F-242-2, F-242-3); `_docs/decisions/242-stop-kinds.md`; `_docs/decisions/294-next-step-advisor.md`; the issue https://github.com/andrew-chung-au/agent-kit/issues/325.

Implementation (the Engineer's choices the record leaves open): the review line is built by `review_line` in `agent-kit/scripts/decisions.py`, and `review_frame` gives check-format.py the text around the commits part. The hash records, `Continued:` lines and the approved record are read by `hash_records`, `continued_values` and `approved_record` in `agent-kit/scripts/issue_record.py`, which `effective_tier` and next.py's `body_held` share.
