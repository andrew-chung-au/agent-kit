# Decision: a branch per issue, the agent's push of its own branch, and records in the work's pull request

One file per choice that may be revisited. When it becomes stable, link to this file instead of copying it.

- **Decision:** Every profile works one branch per issue (`issue-<n>[-<slug>]`, or cloud's `claude/...`). The orchestrator pushes it and opens a draft pull request. Only the human merges into `main`. Records land in that pull request, and `make issue-close` refuses while anything is outside it. The push opt-in becomes `AGENT_KIT_PUSH=1` plus an environment marker. Every tool layer gets the push: through the shared guard in Claude Code, CodeBuddy and Antigravity, and through a per-push ask in OpenCode and Kiro. A sandbox that should push gets a fine-grained token without Workflows permission and the kit's rulesets with no bypass actors. Where the agent can't push, the human pushes the branch from the clean clone (`environments.md`).
- **Reason:** The human, in session on 2026-12-03, and the human's answers to D-257-1 (q1=A, q2=A, q3=A, q4=A, q5=B; "I agree but q3 should be all"). Two flows doubled the agents' text, and records written after a merge became orphans (PR #253). #242 and #258 need work off the default branch everywhere.
- **Alternatives:**
  - Keep committing to `main` in the sandbox, which leaves #242's continue rules out there.
  - A GitHub App token for the sandbox (D-257-1 q1 B).
  - Keep the sandbox read-only and make the fallback its normal flow (q1 C).
  - Claude Code only, with the other layers on the fallback until a follow-up (q3 B).
  - A new OpenCode plugin that runs the guard. This is not taken: the kit's OpenCode plugin may import only `node:fs` and `node:path` (`tests/test_permission_log.py`), so running the Python guard would need `node:child_process`.
- **Trade-offs:**
  - Giving the sandbox a write token widens what a compromised sandbox can do: it can push `issue-` branches, open pull requests and, through the API, merge its own pull request. Only the habit guard and the human's review stop that last one.
  - The rulesets bind the human too (tags, other branches).
  - A squash or rebase merge fails the close check.
  - In OpenCode and Kiro the human answers a prompt for every push, and a yes in the "Local, no sandbox" profile would push with the human's own login.
  - Antigravity's rules live in a global file on the human's machine, so its change is a documented human step, not a file in the repository.
- **Evidence:** issue #257 (its `## Decision record`, approved by the human in session on 2026-12-03, "D-257 record approved"); the ledger `_docs/records/decisions/257.jsonl` (D-257-1, D-257-2); PR #253; PR #259 (#223).
