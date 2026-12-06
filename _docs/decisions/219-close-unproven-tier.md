# Decision: `make issue-close` reads the effective tier from the labels and the PM's proposal for the current body's hash, and a project setting decides what happens when no hash record matches

Issue #219 (Heavy). The human approved this record in the Confirm comment on #219 (2026-12-04), copied here from the issue body.

- **Decision:** with a tier label, the labels decide as today. With `approved` and no tier label, the checker computes the body's sha256 as `issue-hash.py` does and takes the `Proposed tier:` line in the first owner `PM:` comment that has one and names that hash; Standard is the floor, Light proposals do nothing, and a malformed value refuses the close. When no record matches, the project-level setting `CLOSE_UNPROVEN_TIER` decides: `refuse` (default) or `standard`; no issue can set it for itself.
- **Reason:** `process.md` (Tiers) already defines the effective tier; the closing gate was the one place that read only labels, so a Heavy-by-proposal issue could close after one PASS (#196).
- **Alternatives:**
  - Leave it to the orchestrator's reading: no change, but the script's gate is weaker than the process it enforces.
  - Ask the human to add `tier:heavy` to every Heavy issue: rejected, the process lets the approved proposal set the tier without a label.
  - Always treat an unmatched body as Standard: rejected as the default, it lowers the tier silently when the body was edited after approval; kept as the setting's `standard` value for a project that prefers it.
  - Always refuse, with no setting: rejected (the human, 2026-11-20), the choice is a project's policy and belongs in `agent-kit.conf`, not hard-coded.
  - Let an issue override or ruling set it: rejected, the issue whose tier is unproven would choose how it is closed.
- **Trade-offs:** with the default, an issue whose body was edited after its hash record can't close until the PM records the new hash or the human adds a tier label. The existing `issue-close` fixtures gain a `PM:` hash record. The digest is computed in two places; a test keeps them equal.
- **Evidence:** #196 (Heavy by proposal, `approved` only); `agent-kit/scripts/issue-close.sh` (tier from labels); `agent-kit/process.md` (Tiers); `agent-kit/scripts/issue-hash.py` (`body_digest`, `HASH_LINE`); #197's grooming comment (the human's answer 4, and the answer of 2026-11-20 that made the unmatched case a setting); `agent-kit/scripts/settings.py` and `agent-kit/customizing.md` (#196).
