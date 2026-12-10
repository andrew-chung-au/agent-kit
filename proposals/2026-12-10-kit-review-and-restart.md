# Agent kit review: what it is for, why each part exists, and how to restart it

Date: 2026-12-10. Read-only review of `main` at `663f56b`, the 71 open issues, `_session-summaries/`, `_docs/records/`, `_docs/planning/` and the `socboard/` and `vuln-triage/` reference copies. Nothing in the kit was changed.

---

## 1. Bottom line

1. **The ideas are good, and the core is small.** You need about eight mechanisms. The others are reactions to particular incidents, and each one added a rule, a script, a test and a records format.
2. **The kit got slow because it develops itself under its own full process.** In this repo every change is a change to `agent-kit/*`, which is a protected path. So every commit needs your approval, and every change to a script changes the gates that are checking that same change. The rules for "don't let the agent rewrite its own rules" are fighting with "the job is to rewrite the rules".
3. **Rules get added after every failure and never taken away.** Workflow review principle 7 says "every new rule says what it replaces", but nothing enforces it. The kit docs are now about 50,000 words: `process.md` is 7,107, `AGENTS.md` 1,558, and each role file is 1,200 to 1,900. The tests are 28,000 lines checking 9,300 lines of scripts.
4. **Throughput collapsed.** On 3 and 4 November 21 issues closed each day. From 24 November on it has been about one issue every two days. #287 alone took 30 comments, 12 logged findings, a 911-word summary and 1,021 words of reflections.
5. **The fix is to split it into two products with different rules**, explained in section 5:
   - **The kit as instructions**, installed in a normal repo: a small core plus optional modules.
   - **The kit repo itself**, developed like ordinary software with ordinary PR review. It is governed by a **pinned, released copy** of the kit, not by the working tree it is editing.

---

## 2. The end goal, as the kit shows it

The kit is meant to let **one developer have AI agents do routine software work, while the human keeps control at the few points where an agent can do real damage**. The root README names those points:

| Risk | What could go wrong | What the kit does about it |
|---|---|---|
| R1. An unreviewed change reaches `main` | The agent pushes or merges its own work | Sandbox, branch per issue, only the human merges |
| R2. "Green" is faked | The agent deletes or skips a failing test | `make verify`'s weakened-test check |
| R3. The agent changes its own rules | It edits `AGENTS.md`, hooks or settings to loosen them | Protected paths, `HUMAN_APPROVED=1`, pre-commit hook |
| R4. Prompt injection through issues | A public issue says "run this" or "push that" | Only `approved` issues are worked; issue text is untrusted |
| R5. Secrets leak | Env files are committed or printed | `FORBIDDEN` list, `.env` hooks, secret scan on comments |
| R6. The author marks their own homework | The agent that built something also passes it | Separate PM, Engineer and QA roles; QA changes nothing (`assert-clean`) |
| R7. Unclear work | The agent builds the wrong thing | PM grooming with acceptance criteria |
| R8. Lost context and no learning | Sessions forget; mistakes repeat | Session summaries, reflections, sweeps |

The README also says something important openly (Limits and non-goals): **hooks can be bypassed, and the human's review plus CI is the real control.** Most of the slowness comes from forgetting this and trying to make prose and hooks airtight anyway.

---

## 3. Inventory: each mechanism, why it exists, and when it applies

Verdicts:
- **Core**: every repo, always.
- **Conditional**: turn it on when the condition holds.
- **Kit-dev**: only matters for the repo that builds the kit.
- **Drop**: costs more than it protects.

### 3.1 Safety and control

| Mechanism | Why it exists | When it applies | Verdict |
|---|---|---|---|
| Branch per issue, PR, only the human merges | R1. It is the one control that works whatever the agent does | Always | **Core** |
| Real push control: token scope or branch protection | R1, enforced outside the agent | Always. Branch protection on `main` is free on GitHub | **Core**. It should replace the git-guard arms race (below) |
| Shared git guard `guard_git.py` (1,302 lines) | Stops the agent pushing or force-pushing by parsing shell commands | Only where no environment-level control is possible | **Drop as a security control.** Keep a ~100-line guard that catches mistakes. Parsing shell can never be complete: issues #264 → #266 → #273 → #279 → #280 → #281 → #283 → #286 are one long chase (heredocs, ANSI-C quoting, aliases, `git-<sub>`, timeouts). Branch protection plus a token with no push rights ends the chase |
| `make verify` weakened-test check | R2. It catches the failure agents are most known for | Any repo with tests | **Core** |
| Protected paths + `HUMAN_APPROVED=1` | R3 | Normal repo: always, for `AGENTS.md`, hooks and tool settings. Kit repo: see section 5 | **Core** in product repos, **redesigned** in the kit repo |
| `FORBIDDEN` files + `.env` rules + comment secret scan | R5 | Always | **Core**, and cheap |
| `approved` label gate | R4. Anyone can open issues on a public repo | Public repos, or repos where others file issues | **Conditional**. In a private solo repo the issue's author *is* the human |
| Body hash freeze, Confirm comments, two approval paths (groom-first and label-first) | R4. Stops the issue text changing after you approved it | Only where untrusted people can edit issues *and* the labeller might be fooled | **Drop** in most repos. The PR diff review already catches what was built. If you want something, the PM can quote the criteria it worked from in the PR body |
| Owner-authorship checks (`make issue-hash` owner check) | R4 | Public repos | **Conditional**, folded into the label rule |
| Command-shape rules (no `$VAR`, no chains, `.scratch/` scripts) | Lets the tool's permission matcher check commands, so you get fewer prompts | Tools with pattern-based permissions | **Conditional**, tool-layer advice. Not a core rule |
| `assert-clean` after QA | R6 | When QA runs | **Core with QA** |

### 3.2 Roles and flow

| Mechanism | Why it exists | When it applies | Verdict |
|---|---|---|---|
| PM, Engineer and QA as separate launches | R6 and R7. A fresh context reviews more honestly | Changes where being wrong costs real time | **Core**, but the tier should decide how much of it runs |
| Tiers: Light, Standard, Heavy | Scale the process to the risk | Always | **Core idea, simpler rules.** Today the tier rules in `process.md` are about 1,000 words: proposal lines, hash matching and waivers. A simpler version: a label or path rule sets it, the agent may raise but never lower |
| Heavy: ADR plus a second QA launch | Independent review of process, security and interface changes | Security boundaries, public interfaces | **Conditional**. socboard dropped the second QA launch on fix rounds, and ruled that docs-only and decision-record issues are Standard |
| Grading: Reasoning B/N/D, Effort S/R/E, Impact L/M/C | One vocabulary so routing doesn't depend on the agent's mood | Impact: always. The others only when you run several lanes or several models | **Keep Impact**, defer the rest |
| QA fails on Medium or higher; Low is logged | Stops endless polishing (socboard ruling, 2026-11-13) | Always | **Core**. This is one of the best rules in the kit |
| After two fix rounds, ask "ship or fix?" | Stops the eight-round loops (socboard #139) | Always | **Core** |
| Points, `route-findings`, `FIX_CHECK_LOOPS`, `ASK_AT`, `SHIP_RULE`, `STEP_UP`, patchwork guard | Make the rule above configurable | Hardly ever | **Drop**, and keep the plain two-round rule |
| Decision points with weights, `DECISION_BUDGET`, JSONL ledger, rework items | Let the agent carry on past small choices and batch your questions | Long unattended runs | **Simplify**. The PR description lists "choices I made, with how to undo each". You answer them in the review you already do |
| Groom ahead + `[groomed]` prefix | You approve several issues in one sitting (socboard) | When you're the bottleneck | **Core**, as one line of guidance |
| Agreed order / roadmap file | Stops filed issues being forgotten (socboard found 12 outside the order) | Backlogs bigger than about 10 issues | **Conditional**. GitHub milestones or a project board could do this without a file |
| Planning, spec and definition of ready | R7 at the project level | New projects and v2s | **Conditional module** |
| Orchestrator does no work itself | Keeps the main context small and the roles honest | Tools with subagents | **Core guidance** |

### 3.3 Records and learning

| Mechanism | Why it exists | When it applies | Verdict |
|---|---|---|---|
| Session summary (about 900 words each) | Context survives between sessions | Before the PR existed, this was the only record | **Drop.** The PR body and a short Close comment do the job. Open issue #207 already proposes this |
| Reflection files per role per issue | The kit learns from experience | Kit-dev, and occasionally a product repo | **Kit-dev** (or at most a 3-line "what slowed me down" in the PR) |
| Findings log JSON + `make findings` + grouping sweeps | Low findings aren't lost | Long-lived projects | **Simplify.** Low findings go into one follow-up issue, or one checklist issue per milestone |
| Human-task files | Steps you must do by hand are written once, properly | Infra/deploy projects (socboard: 45 in 12 days) | **Conditional module**. The step format socboard ruled is excellent |
| `orchestrator-comments.md` layouts (Claim, Confirm, Ruling, Close) + `check-format` | Scripts read comments, so comments must have exact layouts | Only because scripts gate on prose | **Drop** together with the scripts that read prose. socboard's lesson: "gates on mechanics" waste rounds |
| `make issue-close` checking the comment trail | Stop closing before QA passes | — | **Drop.** Let the PR merge close the issue; you merge |
| CHANGELOG with upgrade notes | Consumers need to know what changed | Kit-dev | **Kit-dev** |

### 3.4 Tooling breadth

| Mechanism | Why it exists | When it applies | Verdict |
|---|---|---|---|
| Five tool layers: Claude Code, OpenCode, CodeBuddy, Antigravity, Kiro | Tool-agnostic aim; you use free models in OpenCode and Kiro for sprints | Only the tools you really use | **Keep 1–2 first-class layers.** Others become "community or unverified" with no parity tests. Every rule change today is made, and tested as text, five times |
| Claims check, doc-words, kit-docs writing standard (#287) | Docs must not claim make targets or paths that don't exist | Kit-dev | **Kit-dev, light.** The claims check is good. A writing *standard* enforced by QA on every doc is a big cost generator: #287 found 12 findings, and #289 and #293 are follow-ups |
| Tests that pin exact sentences | Stop rules being silently removed | — | **Drop mostly.** #267 notes trims cost test edits. Test behaviour, not wording |
| Permission logs, permission sweeps, kit-feedback, kit-baseline, kit-map, dup-report, kit-import | Upgrades, measuring prompts, reverse imports from projects | Kit-dev | **Kit-dev**, and most can wait |
| Dev container + push check in Docker on the host | Sandbox where the agent can't push; verify again before push | Local-sandbox profile | **Conditional module** (environments) |

---

## 4. Why the process is slow: the causes, with evidence

1. **Protected kit + kit-as-product = a human gate on every commit.** `agent-kit/*` is in `PROTECTED`. The gotcha in `AGENTS.md` says the Engineer stages, sends `diff --cached --stat` to the orchestrator, waits for you, then commits with `HUMAN_APPROVED=1`. #269 measured #257: each fix round took five steps, including your approval and a push. This is the single biggest source of friction, and it is self-inflicted by self-hosting.
2. **Live gates change underneath the change.** `agent-kit/scripts/` and `claude-code/hooks/` run from the working tree, so a change to `verify.sh` or `guard_git.py` changes the check it is being judged by. This leads to extra caution, extra QA, and Heavy-tier classification.
3. **The ratchet.** Each incident adds a rule, a script and a test; nothing comes out. Look at the 1.11 changelog: settings, profiles, overrides, waivers, rulings, points, routing, ledgers, findings log, standards register, groom-ahead, reflection files. Each one has its own reason. Together they make a 7,000-word `process.md` that every role must read and obey.
4. **Gates that read prose.** `issue-close.sh` (467 lines), `check-format.py` (730), `settings.py` (565) and `decisions.py` (390) parse comments and records. Then the formats must be exact, so they need docs (`formats.md`, 2,112 words; `orchestrator-comments.md`) and QA checks the formats, so mistakes in formats become findings and rounds. The workflow review said the same thing: "the close-floor decision took about 900 words to tell a reflection from a work comment".
5. **Chasing a security boundary that doesn't exist.** The kit says hooks are not a security boundary, yet the open queue has about 10 issues hardening the shell parser. Every fix to the guard triggers Heavy-tier QA and makes follow-ups.
6. **Meta-work about the kit is the main work.** Open issues #234, #244, #267, #269, #270, #276 and #278 are all reviews of the kit, of its principles, of its docs, and of whether its docs are enough to review it. Then #287, #288, #289, #293 and #294 enforce and audit a writing standard for the docs. When the product is a process, improving the process feels like progress, and it compounds.
7. **Records cost as much as the work.** For one issue: the summary, reflections per role, findings JSON, decision ledger, Claim, Confirm, Ruling and Close comments, and the roadmap update. Each must be on the branch before the PR is readied, and each has a format.
8. **A wide backlog that is approved but stale.** 31 of the 71 open issues carry `approved`, some since October (#8, #12, #15, #17, #18). The approved label no longer means "next".

What worked, from socboard's human rulings (`socboard/.kiro/steering/`), is all **simple, one-line rules**: CI as the test loop, one PR per issue, groom 2 or 3 ahead, Medium-or-higher fails, ask after two rounds, a fix round re-checks only the changed lines, "say the work is done when a script blocks on mechanics", wait only for real dependencies, and steps a person can follow. The restart should be built from these.

---

## 5. Two different things: a normal repo and the kit repo

The same rule exists for a different reason in each, and some rules point the opposite way.

| Concern | **Product repo** (the kit is the instructions) | **Kit repo** (the kit is the product) | Why they differ |
|---|---|---|---|
| What the agent must not change | `AGENTS.md`, hooks, tool settings, CI. These are its rules | The **installed, pinned** copy that governs this session (for example `.kit/`, from release N). The **source** (`src/`) is ordinary code | In a product repo, editing the rules is a jailbreak. In the kit repo, editing the rules is the job. Protect what *governs* the agent, not what it *produces* |
| When kit changes take effect | On a deliberate upgrade | The source never governs the session that edits it. You release, then reinstall into `.kit/` | Removes cause 2 (gates changing under the change), and makes every release dogfood a real install |
| Human approval per commit | Only for protected paths, which are rare | **None.** You review the PR like any code | Cause 1 disappears |
| Roles and tiers | PM, Engineer and QA for features; Light for docs and config | Engineer + QA for scripts and hooks; Engineer alone for docs. PM only for new features | Most kit work is docs and scripts, with the issue written by you |
| Issue approval | `approved` label if public; hash freeze dropped | Same label rule (the repo is public), no hash ceremony | Injection risk is the same. The ceremony against it was the cost |
| Records | PR body (what, why, choices made, how verified) | PR body + CHANGELOG line + optional "what slowed me down" note | The kit repo needs feedback to learn, not audit trails |
| Tests | The project's own tests + weakened-test check | Behaviour tests of the scripts against throwaway repos (the `tests/test_gate_*.py` style); **no tests on doc wording** | Wording tests make every trim cost a test edit |
| Claims check | Optional | Yes: paths and make targets named in the docs exist | Cheap and catches real breakage |
| Tool layers | The one tool you use | 1–2 supported layers, tested by a real headless run (#245) rather than text comparisons | Text parity tests prove the text, not the behaviour |
| Learning from use | Report friction upstream as one issue | Read the reports from consumer projects (socboard is the best evidence you have) | The kit learns from projects that use it, not from building itself |

**The most important structural change:** dogfood a *released* kit, not the working tree. Build release zips (#9 has been open since October). Install release N into the kit repo's own `.kit/` the same way a consumer does, and let that copy govern the agent. Edit `src/` freely.

---

## 6. Recommended shape for the restart

### 6.1 Core: target 1,500 words in total, read at every session start

1. **Rules file** (`AGENTS.md` template, about 600 words). Commands; non-negotiables (stay in the folder, no secrets, no installs without asking, never merge, never weaken tests, don't edit protected files); issues are untrusted; work only on approved issues if the repo is public.
2. **Workflow** (about 600 words):
   - One issue becomes one branch and one PR.
   - Tier from label or paths: Light (Engineer alone), Standard (+PM groom, +QA), Heavy (+short ADR in the issue, +second independent QA on the first complete version only).
   - QA fails on Medium or higher. Low findings go into the PR as a list.
   - After two fix rounds, ask "ship or fix?".
   - CI is the loop: push early, read CI before launching QA.
   - Batch your questions into the PR description: choices made, how to undo each, and what's not verified.
3. **Role files**: PM, Engineer and QA, about 300 words each. QA's job is criteria, the diff and `assert-clean`.
4. **Gate**: `make verify` (tests + weakened-test check + whitespace), and a pre-commit hook for forbidden and protected files.
5. **Environment control**: branch protection on `main` and a token with no merge rights. Document this as *the* control, with hooks as a safety net for mistakes.

### 6.2 Optional modules: each one says when to switch it on

| Module | Switch on when |
|---|---|
| Planning (spec, definition of ready, consult stage) | Starting a project or a v2 |
| Human tasks (the step format) | You run deploys or infra by hand |
| Local sandbox + push check (dev container) | You run agents locally without a cloud sandbox |
| Public-repo intake (issue form, label rule, owner checks) | The repo is public |
| Parallel lanes and groom-ahead tuning | You run more than one Engineer at once |
| Tool layers (Claude Code first; others marked unverified) | You use that tool |

### 6.3 A rule for adding rules

Every new rule must say three things: **what incident it responds to, what it replaces or removes, and when it applies**. Each release, review every rule added in the previous one and remove what didn't pay for itself. Keep a word budget for the core and fail the claims check when it's exceeded. This is the "smallest process over its lifetime" principle, finally enforced by something.

### 6.4 Name

A new name makes the break clean and lets old issues close as "carried into X" or "not carried". Pick something that says *guardrails for a solo developer with agents*, not *process framework*. That framing keeps the core small. (Naming is your call; I won't invent one.)

---

## 7. Triage of the 71 open issues

**Carry the idea into the restart** (rewrite as new issues, don't port the text):
- #9 release zip: essential for the pinned-copy model
- #207 replace the session summary with the PR and Close comment
- #211 one short core-rules file
- #245 one reproducible headless run: the right way to test tool layers
- #269 CI in the loop, clean-checkout verify, batched fix rounds
- #213 quiet verify
- #252 resumable launches with a checkpoint
- #251 labels through REST where GraphQL is refused
- #17 parallel issues in worktrees (module)
- #208 consult stage (planning module)
- #205 human tasks list (module)
- #15 web-fetch and tool-version rules (tool layer)
- #12 environments "where am I?" table

**Small real bugs worth fixing if the old kit keeps running meanwhile:**
- #187 `issue-comment.sh` hides gh's stderr
- #256 verify with an unborn HEAD
- #141 filesystem-failure exit codes, as a review only

**Superseded by this restart** (close as not planned, with a link to this review):
- Meta reviews: #234, #244, #267, #270, #276, #278, #232
- Writing standard follow-ups: #288, #289, #293, #294
- Grooming and process wording: #235, #236, #242, #263, #265, #219, #231, #226, #228, #258, #142, #192, #291, #18
- Grades and variants: #209, #210, #191, #26, #33, #56
- Delivery lead: #214, #215

**Git guard hardening — drop and replace with environment control:** #248, #249, #260, #272, #273, #279, #280, #283, #286, #262.

**Tool layers and environments — park until you choose the layers to support:**
- #221 Antigravity
- #212 Kiro steering
- #52 Kiro Web cloud profile
- #10 Codespaces
- #154 and #90 dev container sync and merge
- #3 and #6 push check v3 and host helpers
- #8 detect a misplaced kit
- #229 reference designs
- #238 the T3 Code evaluation: a V2 strategy question, worth deciding *before* the restart because it might replace the orchestration layer completely

---

## 8. Suggested path

1. **Freeze the current kit.** Cut 1.11 as it stands, or tag `main` as the last version. No more process issues.
2. **Decide the scope questions first, in one sitting.**
   - Which 1–2 tools are first-class?
   - Is the repo public (keep the label rule)?
   - The T3 Code question (#238)?
   - The new name?
3. **Write the core (section 6.1) fresh**, using the socboard rulings and this review's Core rows as the source. Don't edit `process.md` down: rewriting is faster than trimming 7,000 words that tests pin.
4. **Set up the new kit repo the kit-dev way** (section 5): source in `src/`, release zip, the repo installs its own previous release into `.kit/`, branch protection on `main`, and no protected-path approvals for `src/`.
5. **Port the scripts that pay for themselves:**
   - `verify.sh` and the weakened-test check
   - `check-staged.sh` and the pre-commit hook
   - `assert-clean.sh`
   - `check-claims.py`
   - the GitHub REST wrappers
   - a slim mistake-catching git guard

   Leave behind: `issue-close.sh`, `check-format.py`, `settings.py`, `decisions.py`, `findings.py`, the tier proposal machinery, and the kit-import and baseline tooling until a consumer needs it.
6. **Try it on a real product repo** (socboard-like) before adding anything. Add a module only when a real incident there calls for it, recorded with the three-question rule (6.3).
7. **Close or move the old issues** using section 7.

---

## Appendix: figures used

| Figure | Source |
|---|---|
| Issues closed per day: 21 on 2026-11-03 and 21 on 2026-11-04; 1 to 4 per day, with gaps, from 2026-11-24 | `gh api` closed issues, `closed_at` |
| #287: 30 comments; #264: 26; #257: 20 | `gh api repos/.../issues/<n>` |
| Findings logged: #264 17, #287 12, #198 10 | `_docs/records/findings/*.json` |
| Words: `process.md` 7,107, `CHANGELOG.md` 9,226, `install-and-upgrade.md` 4,611, kit docs 50,565 in total | `wc -w` on `agent-kit/**/*.md` and `AGENTS.md` |
| Lines: scripts and hooks 9,315 (`guard_git.py` 1,302); `tests/` 28,217 across 89 files | `wc -l` |
| Open issues 71, of which 31 are `approved` | `gh api` open issues |
