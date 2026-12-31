# Decision: the orchestrator reads CI before each QA launch and a CI failure goes to the Engineer, an unresolvable `BASE` fails, and role agents are denied the Artifact tools

Issue #269 (Heavy). The human approved this record with the issue body (the `approved` label, label-first path, Confirm comment 8193626280), copied here from the issue body.

- **Decision:** Before each QA launch the orchestrator reads the CI result for the head commit. A new CI failure goes to the Engineer as a fix round and QA is not launched on that head; a run still in progress doesn't delay QA, and its result is read again when QA returns and before readying. `make verify` with a `BASE` that names no commit stops first with `BASE <value> is not a commit in this clone.` and `VERIFY: FAIL`. The Claude Code role files deny `Artifact`, `ArtifactComments` and `ArtifactData`. `procedures/verify.md` states the suite's run time, the foreground rule and `make test-one`.
- **Reason:** #257's CI failed on every push and nobody read it until step 8. A bad `BASE` was reported as a whitespace failure (F-266-2). Two role agents published stray Artifacts during #257. The human answered D1 to D5 of the grooming in the Confirm comment (2026-12-29).
- **Alternatives:**
  - D1: unprotect all kit docs, or all but `team/` and `process.md`.
  - D2: leave CI failures with the human; make QA wait for CI.
  - D3: build `make verify-clean`, or only the reflection append of `make records`.
  - D4: fall back to the default base with a note.
  - D5: a separate Light issue; also deny the docs connector tools; a `tools:` allowlist for Claude Code roles.
- **Trade-offs:**
  - A CI failure no longer reaches the human first; the human is told in the next message either way.
  - Without a clean-checkout verify, a fresh-clone failure shows only after a push, in CI.
  - The `disallowedTools` lines are pinned by a test of the definitions. No test can launch a subagent, so the runtime refusal rests on Claude Code.
  - The CI read is a rule for the orchestrator, with no script: the orchestrator's reading and the human's review enforce it.
- **Evidence:** the issue https://github.com/andrew-chung-au/agent-kit/issues/269 and its Confirm comment https://github.com/andrew-chung-au/agent-kit/issues/269#issuecomment-8193626280; #257 and its pull request #268; F-266-2 in #266's QA PASS comment https://github.com/andrew-chung-au/agent-kit/issues/266#issuecomment-7429401516; `_docs/decisions/239-pull-request-flow.md`.
