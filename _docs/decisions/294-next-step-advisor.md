# Decision: a read-only advisor, `make next`, prints an issue's next allowed step, reading the record with the close gate's own parser and a one-line Assert clean record

Issue #294 (Heavy). The human approved this record with the issue body (the `approved` label, and the Confirm comments of 2026-12-18), copied here from the issue body.

- **Decision:** add a read-only advisor, `make next N=<issue>`. It derives one issue's workflow state from owner comments, git and `agent-kit.conf`, and prints the next allowed step, what is missing and the human's judgment points. The comment parsing moves out of `scripts/issue-close.sh` into one module both scripts import. **Assert clean** gets a one-line owner `Orchestrator:` comment after each QA launch, so the advisor can read the launch order.
- **Reason:** on #287, order slips (a parallel QA launch, reflections appended late) showed up only at the end, and two fix rounds came from prose restating a rule a script enforces (F-287-21, F-287-23). An advisor that reads the record catches the slip at the step, and a shared parser means it and the close gate read the record the same way.
- **Alternatives:**
  - more prose in `process.md` (option 1): the status quo that drifted;
  - a program that launches the agents (option 3): it takes the orchestrator's judgment and is far larger;
  - a hook that blocks out-of-order launches (option 4): staged for later, since a hook needs the advisor's state model first;
  - a separate parser for `make next`: simpler to land, but two readers of one record can disagree;
  - C7 split into its own Heavy refactor issue first: two smaller QA scopes, but two Heavy cycles, and the comparison test would wait for the second (not chosen, D-294-2);
  - **Assert clean** in a git-ignored `.scratch/` log, or checked by `make next` itself: no comment noise, but the record is lost at clean-up or never shows the order (not chosen, D-294-1).
- **Trade-offs:**
  - Extracting the parser touches `issue-close.sh`, the live close gate, so a slip there could refuse or allow a close wrongly. C7's fixture comparison and the unchanged `tests/test_issue_close.py` guard it.
  - The advisor can't enforce anything: an orchestrator that doesn't run it isn't stopped.
  - C3's record adds one short comment per QA launch.
- **Evidence:**
  - #287 Close comment https://github.com/andrew-chung-au/agent-kit/issues/287#issuecomment-7571589224;
  - the session summary `_session-summaries/2026-12-09T2354Z-issue-287-orchestrator-kit-docs-standard.md` (Interruptions; Decisions made by the human: workflow as code, option 2);
  - F-287-21 and F-287-23 in #287's QA comments;
  - D-294-1 and D-294-2, answered by the human at grooming (2026-12-10).

Implementation (the Engineer's choices the record leaves open, listed in `agent-kit/scripts/next.py`'s header): the shared module is `agent-kit/scripts/issue_record.py`; D-294-3 (the human, 2026-12-18) settled the test files and C9's map line.
