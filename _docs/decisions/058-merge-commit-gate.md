# Decision: gate merge commits with a pre-merge-commit hook

Issue #58 (Heavy). The human approved this record with the groomed body: the `approved` label covers body sha256 `19e7c1f0e4e0d177cfc0a80b4af9340018d707c7c511bb7554be4bd84ab8807e`. Copied here from the issue body's `## Decision record`.

- **Decision:** Add a `pre-merge-commit` hook that runs the same protected-paths check as `pre-commit` on a merge's staged result. Fast-forward merges, cherry-pick and rebase stay ungated and are documented as such.
- **Reason:** The human's merge of `origin/issue-013-issue-dump` landed `Makefile`, `AGENTS.md` and `agent-kit/*` without the `HUMAN_APPROVED=1` prompt, because git does not run `pre-commit` for a clean merge. The gate exists for an agent merging a branch into `main` in the sandbox.
- **Alternatives:** (2) document the `--no-commit` then `git commit` habit only; (3) also deny `git merge`, `git cherry-pick` and `git rebase` for agents in the guards; (4) gate fast-forwards with a `post-merge` check that cannot refuse (rejected: it runs after the fact).
- **Trade-offs:** A hook is bypassable by anyone with write access to `.githooks/` or `core.hooksPath` and by anyone who sets `HUMAN_APPROVED=1`; it makes an unreviewed merge visible and costs one approval prompt, not a hard stop. Cherry-pick and rebase remain a known gap; the human's review of the push is the control for all of them. A refused merge leaves a merge in progress that the agent must abort or the human must approve.
- **Evidence:** https://github.com/andrew-chung-au/agent-kit/issues/58; the merge of `origin/issue-013-issue-dump` recorded in `_session-summaries/2026-11-02T1425Z-issue-013-orchestrator-issue-dump-and-make-variable-rule.md`; `tests/test_gate_pre_merge_commit.py`.
