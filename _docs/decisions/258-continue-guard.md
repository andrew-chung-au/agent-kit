# Decision: a logged doc commit, and a merge of the default branch that adds nothing live, pass the commit guard on an issue branch

Issue #258 (Heavy). The human approved this record with the issue body (the `approved` label and the session's confirmation of body sha256 `14248414d349d340198c07c44b28d9cd16b9e0fb583353a4f6c35ca2d36cbf04`), copied here from the issue body. On 2026-12-28 the human amended C6 and the Decision sentence for F-258-2 (D-258-4: a live file the branch doesn't have must equal the default branch's version). The same day the human amended C6 again for F-258-23 and the Out of scope list for F-258-22 and F-258-28 (D-258-7): a conflict on a file that a side renamed, settled by removing it under every name, counts as the agent's own deletion, and tampering inside git's own folder is not promised against. The body's sha256 is now `d6b4650a06da7ccbf98991b729e0093945099855dbf3cfc5b00d9657312dc4dc`. It narrows `_docs/decisions/058-merge-commit-gate.md`, which stays as it is.

- **Decision:** A `commit-msg` hook passes a doc-only protected commit on an issue branch that carries a `Decision:` trailer naming an open continued point. The doc paths are one fixed rule, with no setting. A merge of the default branch into an issue branch passes when every protected file is git's own merge or, after a conflict, equals one side, and every live file the branch doesn't have equals the default branch's version; otherwise it needs a doc trailer or `HUMAN_APPROVED=1`. Whatever the guard can't check needs `HUMAN_APPROVED=1`, as before.
- **Reason:** D-242-1 q1=A and q4=B, and "fix C5" (the human, 2026-12-03). Without this, #242's continued doc commits still wait every time.
- **Alternatives:**
  - Guard unchanged, so every protected commit keeps waiting (q1 B).
  - No trailer, so nothing ties the commit to the ledger (q1 C).
  - Keep the merge of `main` as a `gate` stop (q4 A).
  - A `CONTINUE_PATHS` setting with a fixed list of live paths over it, as the issue first had it. A path that both forget passes, and a wide pattern in the setting would let `AGENTS.md`, `Makefile` or the tool settings through. A project that wants every doc commit to stop sets `DECISION_BUDGET=0`.
  - Trust every file without a conflict in a merge. An edit slipped into such a file before the commit would pass.
- **Trade-offs:**
  - The agent writes the entry its trailer cites, and a changed role file acts on the next launch before the human has read it (D-242-1 q2=B).
  - The guard runs from the working tree, as today, and needs `make hooks` in every clone where agents commit. Until then doc commits wait as before.
  - With git older than 2.38, a merge that brings a protected file waits as before.
  - A hook is bypassable by anyone who can write `.githooks/` or set `HUMAN_APPROVED=1`, and cherry-pick and rebase skip it. The human's review of the pull request stays the real control (`agent-kit/blueprints.md`, Git hooks).
- **Evidence:** the human's answers to D-242-1 in the #242 comments; `_docs/records/decisions/239.jsonl` (D-239-5) and `242.jsonl` (D-242-2); `_docs/records/findings/242.json` (F-242-4, F-242-8, F-242-10); `tests/test_gate_commit_msg.py`.
