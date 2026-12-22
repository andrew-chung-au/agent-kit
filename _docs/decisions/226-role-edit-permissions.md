# Decision: one edit class list for every tool layer

Issue #226 (Heavy). The human approved this record with the `approved` label on #226 (seen 2026-12-16, body sha256 31d24833d23dc78614b735d12844033eb83fc74cb7e394ff87e1fe1f7bc347b8), copied here from the issue body's `## Decision record`.

- **Decision:** Adopt one class list for every tool layer, stated on a new `agent-kit/permissions.md` page and fixed by this record. A class runs without a prompt when an edit in it changes neither what a launch is told in the same issue nor the code or configuration a gate runs before the human reviews the diff; the tests a gate runs are the one exception, allowed because their only effect is the Verify result QA and the human read and the weakened-tests check names a rewritten assertion. So the prompt-free classes are the disposable work area (`.scratch/**`), the work's own records (`_docs/records/**`, `_session-summaries/**`), the tests the gate runs (`tests/**` and the globs `TEST_FILES` names), and the kit's human-facing release prose (`agent-kit/README.md`, `agent-kit/CHANGELOG.md`, `agent-kit/releasing.md`). Every other edit class stays `ask`: `AGENTS.md`, `CLAUDE.md`, `agent-kit.conf`, `_docs/specs.md`, `Makefile`, every tool settings file (`.claude/**`, `opencode.json`, `.opencode/**`, `.codebuddy/**`, `.kiro/**`, `.agents/**`, `.githooks/**`, `.github/**`), and everything a launch reads or a gate runs under the kit folder (`agent-kit/**` with the three prose files excepted: role files, `process.md`, `procedures/**`, `templates/**`, `scripts/**`, hooks, `githooks/**`, `guard_adapter.py`, `environments.md`, `blueprints.md`, `customizing.md`, `install-and-upgrade.md`, `setup.md`, each layer's `START.md`). The `deny` rows do not change. `.scratch/**` is the only whole tree this record adds.
- **Reason:** the prompts are concentrated where an edit reaches a gate before the human sees it. In the OpenCode log the single largest class is `agent-kit/scripts/issue-close.sh` (23 of 109 edit asks), all approved, and the next are `agent-kit/githooks/pre-merge-commit` (9) and the docs a role reads; allowing those would move the human's look from before the code runs to the commit approval, one step later and after Verify has run the changed code. The classes this record allows are the ones a launch does not read and a commit gate does not run: scratch files, records and release prose, plus the tests, whose edit changes what the gate proves rather than the gate itself and whose effect is the Verify result QA and the human both read. They are also where the trial's `Write` prompts landed, because Claude Code prompts on every `Write` and ships no `Write` allow. It keeps every prompt that stands between an edit and a gate.
- **Alternatives:**
  - Allow the whole `agent-kit/` tree: removes the 23 `issue-close.sh` prompts, but the kit's scripts run live, and the pre-commit check that gates protected commits is one of them, so a prompt-free edit could weaken the gate before the human sees it (rejected).
  - Keep every rule as it is: each prompt is one human look before an edit runs, the strongest reading of the `ask` rules, but the stall is the documented cost and the layers disagree meanwhile (rejected).
  - Move the gate from prompts to a post-edit check (prompt-free edits, plus a hook that refuses a commit when a protected file changed after the last approval): closes the gap in code, but it is a new guard with its own bypasses and a larger change (deferred; a future issue may propose it).
  - Keep `tests/**` on `ask`: one step safer, but most kit issues edit tests, OpenCode already allows them, and the layers would disagree on the very class this issue aligns (rejected; QA's Code review and the weakened-tests check are the control).
  - Put the table in `environments.md` or `customizing.md`: no new file, but #208 rewrites `environments.md` and `customizing.md` is about settings (rejected).
  - Make the class list a kit setting: it would let `agent-kit.conf` widen a security control, and a setting needs evidence of projects wanting different values first (rejected).
- **Trade-offs:** a prompt-free test edit can weaken a test and commit without a prompt; QA's Code review and the weakened-tests check are the control, and both run after the edit. `.scratch/` scripts still run, but OpenCode already allows writes there, so this is parity, not a new capability. Claude Code's log records asks with no outcome and its last logged ask is 2026-11-19, so its classes rest on the analysis, not on evidence, and a class allowed today may still prompt in a mode that ignores the file. Antigravity's rules live outside the repository and its documented block has no edit-path rules at all, so its behaviour is recorded, not changed. The table must be kept in step with five layers' files, which is what C1's test is for, and one more kit doc joins the cap table.
- **Evidence:** #226; `make permission-report` run 2026-12-16 (35 day files, 2026-11-03 to 2026-12-16: 109 OpenCode edit asks over 15 sessions, 1974 OpenCode shell asks over 95 sessions, 90 Claude Code asks with no outcome); `agent-kit/procedures/permission-log.md` (Claude Code writes asks only); `_docs/decisions/066-make-option-rules.md` (the make asks stay as they are); `agent-kit/customizing.md` (When to add a setting); #208 (it edits `environments.md`); `tests/test_permissions.py`.

## Evidence for the class list (C2)

Command: `make permission-report SINCE=2026-11-03`, run 2026-12-16.

Header:

```
Permission report from 2026-11-03 (35 log files, 2026-11-03 to 2026-12-16)
```

Summary lines:

```
Outcomes not recorded for: claude-code ("-"). Asked counts only; the tool's hook events carry no reply.
Skipped lines (not JSON objects): 0
Unknown or unrecognised records: 0
```

Asks per tool and class (edit rows; OpenCode rows have DENIED 0, while Claude Code rows show `-` in each reply column because its hook events carry no reply):

- **OpenCode:** 109 asks over 34 rows, DENIED 0 everywhere. Kit 97 asks over 28 rows (`agent-kit/scripts/issue-close.sh` 23, `agent-kit/githooks/pre-merge-commit` 9, `agent-kit/procedures/permission-log.md` 8, `agent-kit/CHANGELOG.md` 6, `agent-kit/customizing.md` 6, and the rest of the kit); release prose 7 asks over 2 rows (CHANGELOG 6, README 1); settings 4 asks over 3 rows (`.githooks/pre-merge-commit` 2, `.claude/settings.json` 1, `opencode.json` 1); config 1 ask over 1 row (`agent-kit.conf`). Scratch, records and tests: no asks in the window.
- **Claude Code:** 11 asks over 2 rows, outcome `-` (no reply recorded for the class): kit 2 asks over 1 row (`agent-kit/scripts/kit-feedback.py`), release prose 9 asks over 1 row (`agent-kit/README.md`).
- **CodeBuddy, Kiro, Antigravity:** no logs.

**Rule applied:** a class may be allowed only where the report shows no denied reply for it in the window, and where the tool records no reply for the class, the record says so and allows it on the C3 analysis instead, never on the report alone. No allowed class has a denied reply: every OpenCode edit row has DENIED 0, the prompt-free classes show no edit rows in the window, and Claude Code's rows show the recorded `-` for no reply with the `Outcomes not recorded for` line beside the decision below. For the prompt-free classes the report proves only that nothing was denied; their allowance rests on C3's analysis.

## Five classes (C3)

1. **Files a launch reads in the same issue** (`agent-kit/team/*.md`, `agent-kit/process.md`, `agent-kit/procedures/*.md`, `agent-kit/templates/*.md`, `agent-kit/environments.md`): **ask.** Editing one changes the rules or instructions a role loads in the same issue, before the human reviews; an Engineer could rewrite QA's rules for its own work. Mitigation: none is allowed (C4), and the inventory shows every one of these on `ask` in every layer.
2. **Code that runs live from the working tree** (`agent-kit/scripts/*`, `agent-kit/claude-code/hooks/*`, `agent-kit/githooks/*`, `agent-kit/antigravity/guard_adapter.py`): **ask.** An edit changes the gate or guard that runs before the commit review, and the log shows it is the largest prompt class (23 asks for `issue-close.sh`, 9 for `pre-merge-commit`). Mitigation: every edit asks; the guarded `HUMAN_APPROVED=1` commit check and the human's review of the diff stay the review.
3. **Tests the gate runs** (`tests/**`, `e2e/**` and the `TEST_FILES` globs): **allow.** An edit changes what the gate proves, not the gate itself, and the Verify result is what QA and the human read. Mitigation: QA's Code review and the weakened-tests check (`verify.sh`) name a weakened assertion, and the edit is still in the commit diff the human approves; a prompt-free test edit cannot weaken a test unnoticed.
4. **Settings files themselves** (`.claude/settings.json`, `opencode.json`, `.opencode/**`, `.codebuddy/**`, `.kiro/**`, `.agents/**`, `.githooks/**`, `.github/**`): **ask.** Editing one changes the permission rules or hooks that decide what prompts or runs, so an allow would let the guard widen itself. Mitigation: every layer keeps them on `ask`, `deny` beats `ask`, and the commit approval covers the change.
5. **The audit trail, the guard and the `HUMAN_APPROVED=1` commit check, as the only review of a whole diff:** **allow for the audit trail** (`_docs/records/**`, `_session-summaries/**`) and **ask for the guard and the commit check**. The records are the work's own audit trail: no launch reads them in the same issue and no gate runs them, so allowing them does not remove the review of the diff. The guard (`agent-kit/claude-code/hooks/guard_git.py`, `agent-kit/scripts/check-staged.sh`, the pre-commit hook) and the `HUMAN_APPROVED=1` check are code that runs live, so they stay on `ask` under class 2: an edit there must be visible to the human before it runs. Mitigation: the commit check and the human's review still gate the commit; allow rules never bypass `HUMAN_APPROVED=1`.

## No launch-read file is allowed (C4)

No file a launch reads in the same issue is allowed. The record says so, and the C1 table in `agent-kit/permissions.md` shows each one on `ask` in every layer: the role files, `process.md`, `procedures/**`, `templates/**` and `environments.md` are `ask` in Claude Code, CodeBuddy, OpenCode and Kiro, and Antigravity has no allow rule that matches the kit folder (it asks by default). The self-grading case does not arise, so no mitigation is chosen or tested.
