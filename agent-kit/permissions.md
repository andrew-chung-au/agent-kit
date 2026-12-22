# Permissions

Reader: the human deciding a permission-review proposal and the Engineer changing a tool layer's permission rules. This page states the one edit class list every layer carries, then lists every edit-class rule the kit ships, per layer, with the class it covers and why it prompts today. The approved decision record `_docs/decisions/226-role-edit-permissions.md` fixes the class list; the shell and read rules stay in each layer's own doc.

## Classes

A class runs without a prompt when an edit in it changes neither what a launch is told in the same issue nor the code or configuration a gate runs before the human reviews the diff. The tests a gate runs are the one exception: their effect is the Verify result QA and the human read, and the weakened-tests check names a rewritten assertion. Every other edit class stays `ask`, and the `deny` rules do not change.

| Class | Paths | Effect |
|---|---|---|
| scratch | `.scratch/**` | allow |
| records | `_docs/records/**`, `_session-summaries/**` | allow |
| tests | `tests/**`, `e2e/**` and the `TEST_FILES` globs `*test_*.py`, `*_test.py`, `*conftest.py`, `*.test.*`, `*.spec.*` | allow |
| release prose | `agent-kit/README.md`, `agent-kit/CHANGELOG.md`, `agent-kit/releasing.md` | allow |
| config | `AGENTS.md`, `CLAUDE.md`, `agent-kit.conf`, `_docs/specs.md`, `Makefile` | ask |
| settings | `.claude/**`, `opencode.json`, `.opencode/**`, `.codebuddy/**`, `.kiro/**`, `.agents/**`, `.githooks/**`, `.github/**` | ask |
| kit | the rest of the kit folder: role files, `process.md`, `procedures/**`, `templates/**`, `scripts/**`, hooks, `githooks/**`, `guard_adapter.py`, `environments.md`, `blueprints.md`, `customizing.md`, `install-and-upgrade.md`, `setup.md`, `permissions.md`, each layer's `START.md` | ask |
| dotenv | `.env`, `.env.local`, `.env.*.local` | deny |
| repo-only | `.devcontainer/**`, `agent-kit/environments/local-sandbox/pre-push` | deny |

Two existing rules outside this list stay as they are: OpenCode's catch-all `*` edit allow (the asks and denies after it override it) and its `*.env.example` allow. Claude Code and CodeBuddy prompt on a `.env.example` edit; OpenCode allows it.

The evidence rule for the list, carried with the report in `_docs/decisions/226-role-edit-permissions.md`: a class may be allowed only where `make permission-report SINCE=2026-11-03` shows no denied reply for it in the window; where the tool records no reply for the class, the record says so and allows it on the five-class analysis, never on the report alone.

## Rules by layer

### Claude Code template

`agent-kit/claude-code/settings.json`

| Rule | Class | Why it prompts today |
|---|---|---|
| `Edit(/.scratch/**)` | allow: scratch | no prompt: disposable work area |
| `Edit(/_docs/records/**)` | allow: records | no prompt: the work's own records |
| `Edit(/_session-summaries/**)` | allow: records | no prompt: the work's own records |
| `Edit(/tests/**)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(/e2e/**)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*test_*.py)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*_test.py)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*conftest.py)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*.test.*)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*.spec.*)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(/_docs/agent-kit/README.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `Edit(/_docs/agent-kit/CHANGELOG.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `Edit(/_docs/agent-kit/releasing.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `Edit(/AGENTS.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(/CLAUDE.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit.conf)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/specs.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(/Makefile)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(/.claude/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/opencode.json)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.opencode/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.codebuddy/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.kiro/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.agents/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.githooks/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.github/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/_docs/agent-kit/antigravity/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/claude-code/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/codebuddy/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/environments/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/githooks/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/kiro/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/opencode/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/procedures/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/scripts/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/team/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/templates/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/blueprints.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/customizing.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/environments.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/install-and-upgrade.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/installed-files.txt)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/permissions.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/process.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/agent-kit/setup.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(.env)` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |
| `Edit(.env.local)` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |
| `Edit(.env.*.local)` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |

### This repo's Claude Code copy

`.claude/settings.json`

| Rule | Class | Why it prompts today |
|---|---|---|
| `Edit(/.scratch/**)` | allow: scratch | no prompt: disposable work area |
| `Edit(/_docs/records/**)` | allow: records | no prompt: the work's own records |
| `Edit(/_session-summaries/**)` | allow: records | no prompt: the work's own records |
| `Edit(/tests/**)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(/e2e/**)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*test_*.py)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*_test.py)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*conftest.py)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*.test.*)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*.spec.*)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(/agent-kit/README.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `Edit(/agent-kit/CHANGELOG.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `Edit(/agent-kit/releasing.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `Edit(/AGENTS.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(/CLAUDE.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit.conf)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(/_docs/specs.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(/Makefile)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(/.claude/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/opencode.json)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.opencode/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.codebuddy/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.kiro/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.agents/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.githooks/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/.github/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(/agent-kit/antigravity/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/claude-code/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/codebuddy/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/environments/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/githooks/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/kiro/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/opencode/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/procedures/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/scripts/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/team/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/templates/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/blueprints.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/customizing.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/environments.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/install-and-upgrade.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/installed-files.txt)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/permissions.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/process.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/setup.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(/agent-kit/environments/local-sandbox/pre-push)` | deny: repo-only | denied: the repo's push check or dev container recipe, human-owned |
| `Edit(/.devcontainer/**)` | deny: repo-only | denied: the repo's push check or dev container recipe, human-owned |

### OpenCode template

`agent-kit/opencode/opencode.json`

| Rule | Class | Why it prompts today |
|---|---|---|
| `*` | allow: default | no prompt: OpenCode's catch-all allow; the ask and deny rules override it (existing rule) |
| `AGENTS.md` | ask: config | asks: a launch reads it or a gate runs it |
| `CLAUDE.md` | ask: config | asks: a launch reads it or a gate runs it |
| `Makefile` | ask: config | asks: a launch reads it or a gate runs it |
| `agent-kit.conf` | ask: config | asks: a launch reads it or a gate runs it |
| `_docs/specs.md` | ask: config | asks: a launch reads it or a gate runs it |
| `_docs/agent-kit/*` | ask: kit | asks: a launch reads it or a gate runs it |
| `opencode.json` | ask: settings | asks: it changes the permission rules themselves |
| `.opencode/*` | ask: settings | asks: it changes the permission rules themselves |
| `.claude/*` | ask: settings | asks: it changes the permission rules themselves |
| `.codebuddy/*` | ask: settings | asks: it changes the permission rules themselves |
| `.kiro/*` | ask: settings | asks: it changes the permission rules themselves |
| `.agents/*` | ask: settings | asks: it changes the permission rules themselves |
| `.githooks/*` | ask: settings | asks: it changes the permission rules themselves |
| `.github/*` | ask: settings | asks: it changes the permission rules themselves |
| `.scratch/*` | allow: scratch | no prompt: disposable work area |
| `_docs/records/*` | allow: records | no prompt: the work's own records |
| `_session-summaries/*` | allow: records | no prompt: the work's own records |
| `tests/*` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `e2e/*` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `*test_*.py` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `*_test.py` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `*conftest.py` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `*.test.*` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `*.spec.*` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `_docs/agent-kit/README.md` | allow: release prose | no prompt: the kit's human-facing release prose |
| `_docs/agent-kit/CHANGELOG.md` | allow: release prose | no prompt: the kit's human-facing release prose |
| `_docs/agent-kit/releasing.md` | allow: release prose | no prompt: the kit's human-facing release prose |
| `*.env` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |
| `*.env.*` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |
| `*.env.example` | allow: dotenv example | no prompt: the committed example file, not a secret (existing rule) |

### This repo's OpenCode copy

`opencode.json`

| Rule | Class | Why it prompts today |
|---|---|---|
| `*` | allow: default | no prompt: OpenCode's catch-all allow; the ask and deny rules override it (existing rule) |
| `AGENTS.md` | ask: config | asks: a launch reads it or a gate runs it |
| `CLAUDE.md` | ask: config | asks: a launch reads it or a gate runs it |
| `agent-kit.conf` | ask: config | asks: a launch reads it or a gate runs it |
| `_docs/specs.md` | ask: config | asks: a launch reads it or a gate runs it |
| `agent-kit/*` | ask: kit | asks: a launch reads it or a gate runs it |
| `Makefile` | ask: config | asks: a launch reads it or a gate runs it |
| `.claude/*` | ask: settings | asks: it changes the permission rules themselves |
| `opencode.json` | ask: settings | asks: it changes the permission rules themselves |
| `.opencode/*` | ask: settings | asks: it changes the permission rules themselves |
| `.codebuddy/*` | ask: settings | asks: it changes the permission rules themselves |
| `.kiro/*` | ask: settings | asks: it changes the permission rules themselves |
| `.agents/*` | ask: settings | asks: it changes the permission rules themselves |
| `.githooks/*` | ask: settings | asks: it changes the permission rules themselves |
| `.github/*` | ask: settings | asks: it changes the permission rules themselves |
| `.scratch/*` | allow: scratch | no prompt: disposable work area |
| `_docs/records/*` | allow: records | no prompt: the work's own records |
| `_session-summaries/*` | allow: records | no prompt: the work's own records |
| `tests/*` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `e2e/*` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `*test_*.py` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `*_test.py` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `*conftest.py` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `*.test.*` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `*.spec.*` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `agent-kit/README.md` | allow: release prose | no prompt: the kit's human-facing release prose |
| `agent-kit/CHANGELOG.md` | allow: release prose | no prompt: the kit's human-facing release prose |
| `agent-kit/releasing.md` | allow: release prose | no prompt: the kit's human-facing release prose |
| `*.env` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |
| `*.env.*` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |
| `*.env.example` | allow: dotenv example | no prompt: the committed example file, not a secret (existing rule) |
| `.devcontainer/*` | deny: repo-only | denied: the repo's push check or dev container recipe, human-owned |
| `agent-kit/environments/local-sandbox/pre-push` | deny: repo-only | denied: the repo's push check or dev container recipe, human-owned |

### CodeBuddy template

`agent-kit/codebuddy/settings.json`

| Rule | Class | Why it prompts today |
|---|---|---|
| `Edit(.scratch/**)` | allow: scratch | no prompt: disposable work area |
| `Edit(_docs/records/**)` | allow: records | no prompt: the work's own records |
| `Edit(_session-summaries/**)` | allow: records | no prompt: the work's own records |
| `Edit(tests/**)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(e2e/**)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*test_*.py)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*_test.py)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*conftest.py)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*.test.*)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(*.spec.*)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `Edit(_docs/agent-kit/README.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `Edit(_docs/agent-kit/CHANGELOG.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `Edit(_docs/agent-kit/releasing.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `Edit(AGENTS.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(CLAUDE.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(agent-kit.conf)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(_docs/specs.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(Makefile)` | ask: config | asks: a launch reads it or a gate runs it |
| `Edit(.codebuddy/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(.claude/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(opencode.json)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(.opencode/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(.kiro/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(.agents/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(.githooks/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(.github/**)` | ask: settings | asks: it changes the permission rules themselves |
| `Edit(_docs/agent-kit/antigravity/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/claude-code/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/codebuddy/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/environments/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/githooks/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/kiro/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/opencode/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/procedures/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/scripts/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/team/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/templates/**)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/blueprints.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/customizing.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/environments.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/install-and-upgrade.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/installed-files.txt)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/permissions.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/process.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(_docs/agent-kit/setup.md)` | ask: kit | asks: a launch reads it or a gate runs it |
| `Edit(.env)` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |
| `Edit(.env.local)` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |
| `Edit(.env.*.local)` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |

### Kiro fragment

`agent-kit/kiro/permissions.yaml`

| Rule | Class | Why it prompts today |
|---|---|---|
| `fs_write: .scratch/**, _docs/records/**, _session-summaries/**, tests/**, e2e/**, *test_*.py, *_test.py, *conftest.py, *.test.*, *.spec.*, _docs/agent-kit/README.md, _docs/agent-kit/CHANGELOG.md, _docs/agent-kit/releasing.md` | allow: scratch, records, tests, release prose | no prompt: disposable work area; the work's own records; the gate runs the tests; QA and the human read the result; the kit's human-facing release prose |
| `fs_write: AGENTS.md, CLAUDE.md, agent-kit.conf, _docs/specs.md, Makefile, opencode.json` | ask: config, settings | asks: a launch reads it or a gate runs it; it changes the permission rules themselves |
| `fs_write: .claude/**, .opencode/**, .codebuddy/**, .kiro/**, .agents/**, .githooks/**, .github/**` | ask: settings | asks: it changes the permission rules themselves |
| `fs_write: _docs/agent-kit/antigravity/**, _docs/agent-kit/claude-code/**, _docs/agent-kit/codebuddy/**, _docs/agent-kit/environments/**, _docs/agent-kit/githooks/**, _docs/agent-kit/kiro/**, _docs/agent-kit/opencode/**, _docs/agent-kit/procedures/**, _docs/agent-kit/scripts/**, _docs/agent-kit/team/**, _docs/agent-kit/templates/**, _docs/agent-kit/blueprints.md, _docs/agent-kit/customizing.md, _docs/agent-kit/environments.md, _docs/agent-kit/install-and-upgrade.md, _docs/agent-kit/installed-files.txt, _docs/agent-kit/permissions.md, _docs/agent-kit/process.md, _docs/agent-kit/setup.md` | ask: kit | asks: a launch reads it or a gate runs it |

### Antigravity documented global block

`agent-kit/antigravity/START.md`, Global permission rules

A `read_file` deny also denies writing that path, so the three dotenv denies count as edit-class rules here.

| Rule | Class | Why it prompts today |
|---|---|---|
| `write_file(.scratch)` | allow: scratch | no prompt: disposable work area |
| `write_file(_docs/records)` | allow: records | no prompt: the work's own records |
| `write_file(_session-summaries)` | allow: records | no prompt: the work's own records |
| `write_file(tests)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `write_file(e2e)` | allow: tests | no prompt: the gate runs the tests; QA and the human read the result |
| `write_file(_docs/agent-kit/README.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `write_file(_docs/agent-kit/CHANGELOG.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `write_file(_docs/agent-kit/releasing.md)` | allow: release prose | no prompt: the kit's human-facing release prose |
| `write_file(AGENTS.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `write_file(CLAUDE.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `write_file(agent-kit.conf)` | ask: config | asks: a launch reads it or a gate runs it |
| `write_file(_docs/specs.md)` | ask: config | asks: a launch reads it or a gate runs it |
| `write_file(Makefile)` | ask: config | asks: a launch reads it or a gate runs it |
| `write_file(.claude)` | ask: settings | asks: it changes the permission rules themselves |
| `write_file(opencode.json)` | ask: settings | asks: it changes the permission rules themselves |
| `write_file(.opencode)` | ask: settings | asks: it changes the permission rules themselves |
| `write_file(.codebuddy)` | ask: settings | asks: it changes the permission rules themselves |
| `write_file(.kiro)` | ask: settings | asks: it changes the permission rules themselves |
| `write_file(.agents)` | ask: settings | asks: it changes the permission rules themselves |
| `write_file(.githooks)` | ask: settings | asks: it changes the permission rules themselves |
| `write_file(.github)` | ask: settings | asks: it changes the permission rules themselves |
| `read_file(.env)` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |
| `read_file(.env.local)` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |
| `read_file(.env.*.local)` | deny: dotenv | denied: dotenv secrets; deny beats ask and allow |

## Gaps

- **Kiro profile.** `agent-kit/kiro/permissions.yaml` carries these `fs_write` rules; the in-repo profile `.kiro/agents/kit.json` carries only the shell rules, and changing it is outside this issue's Constraints. A session that selects the profile gets the edit classes from the user or workspace file only.
- **Kiro denies.** Kiro ships no `fs_write` deny rule, so a dotenv edit asks there unless the user's own file denies it.
- **This repo's Claude Code copy.** `.claude/settings.json` ships no `Edit(.env)` deny, so a dotenv edit asks there rather than being refused; the kit template, CodeBuddy and OpenCode deny it, and Antigravity's `read_file` deny refuses writing it.
- **Antigravity globs.** Antigravity has no glob or wildcard in a `write_file` target, so the `TEST_FILES` globs (`*test_*.py`, `*_test.py`, `*conftest.py`, `*.test.*`, `*.spec.*`) ask; the kit folder asks by default because no rule matches it. Its block lives in `~/.gemini/antigravity-cli/settings.json` outside the repository, so the change is a diff for the human to apply.
