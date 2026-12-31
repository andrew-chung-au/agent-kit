# Environments

The kit's rules are the same wherever agents run. What changes is:
- where the agent works;
- where the kit's git hooks are active;
- where you review and push;
- what checks a push before it reaches GitHub.

There are two separate choices:
- **Which agent tool:** the core kit works with any tool that reads `AGENTS.md`. A tool layer adds that tool's own enforcement: `claude-code/`, `opencode/`, `codebuddy/` or `antigravity/`. CodeBuddy reads `AGENTS.md` when no `CODEBUDDY.md` exists, and Antigravity reads it directly and walks ancestor folders, so neither needs a pointer file. The `codebuddy/` layer adds its permission rules, role definitions, manual sweep skill and the shared guard; the `antigravity/` layer adds its role definitions, the shared git guard hook adapter, and documented global permission settings.
- **Where it runs:** one of the three profiles below. Record it in the **Environment** setting in `AGENTS.md`, so agents know what's available to them.

| | Codespaces | Local sandbox | Local, no sandbox |
|---|---|---|---|
| Agent works in | The codespace | A dev container, in the `<repo>-sandbox` folder | Your own checkout |
| You review and merge from | The pull request on GitHub | The pull request on GitHub; the fallback push runs from a separate clean clone, `<repo>` | The pull request on GitHub |
| Kit's git hooks (`make hooks`) | In the codespace | In the container only | In the checkout |
| What checks a push | The kit's pre-push hook, then CI | The kit's pre-push hook in the container, then CI; the fallback push runs your push check (`environments/local-sandbox/pre-push`) in a throwaway container | The kit's pre-push hook, then CI |
| Can the agent push? | Its issue branch only, under `AGENT_KIT_PUSH=1`: the codespace's token can push, and the rulesets below are recommended | Its issue branch only, after the push setup below; without it the token is read-only and the human pushes the branch (Fallback, below) | No: a push would use your login, so the guard refuses it and you refuse the push prompt (Fallback, below) |
| Docker | Available | Not available | Available |
| Best for | Projects that need Docker (Compose stacks, databases) | Everything else | Quick experiments only |

## Codespaces

This is the kit as the README describes it. Run `make hooks` once per codespace. The kit's pre-push hook runs `make verify` before you push, and the optional CI workflow runs it again on GitHub.

The codespace's own token can push to the repo. The orchestrator pushes its issue branch under `AGENT_KIT_PUSH=1` (Codespaces sets `CODESPACES=true`, the guard's environment marker), and the git guard and each tool layer's rules refuse every other push. Nothing technical stops a push past them, so apply the kit's rulesets (Agent push setup, below) here too. Your review before merging is the real control. Codespaces stop after a period of inactivity, even while an agent is working.

## Local sandbox

The agent works in a dev container in its own clone, one branch per issue. After the push setup below, its token can push that branch and open a pull request, and you review and merge on GitHub. Without it, you push the branch from a second, clean clone never opened in the container (Fallback, below). The guide that sets this up lives outside the kit.

Set-up steps and reference (recipe files and pins, sandbox token, push-check image, Compose variant, WSL 2 mount fix, human-only push-check comparison) are in `environments/local-sandbox/README.md`. To install or upgrade, follow `install-and-upgrade.md`.

**Copy these files only from a clean clone, never from a sandbox.** An agent can change anything in its sandbox, including the kit.

### Where am I?

| | Ubuntu host | Dev container |
|---|---|---|
| Signs | Your own user name; a `sandbox` remote in `git remote -v`; no dev container named in VS Code's status bar | User `vscode` (kit recipe); a path under `/workspaces/`; no `sandbox` remote |
| Folder | `<repo>`, clean clone | `<repo>-sandbox` |
| Allowed | `git fetch sandbox`, reading the diff and the Fallback push; never `make`, never opening the folder in a container | Agents, `make`, `make hooks`, commits |

### Rules for the local sandbox

- **Never run `make` in a clean clone.** That includes `make hooks`, `make verify` and `make test`: the Makefile is repo code an agent may have changed, and in a clean clone it runs on your machine with your login. `make hooks` refuses in a clean clone (it spots the `sandbox` remote or the push check), but by then `make` has already run.
- **Never open a clean clone in a container.** A container gets write access to the folder it opens, including its `.git/hooks/pre-push`, which is your push check. Its `setup.sh` and `make hooks` would also run against the clean clone, so repo code runs against the clean clone. Open only the `<repo>-sandbox` folder in the container.
- **Run `make hooks` in the container only.** `setup.sh` does it on the first build; run it again after a kit upgrade.
- **The kit's pre-push hook fires only on the agent's push, in the container.** The clean clone doesn't use the kit's hooks: on the fallback push, your push check and CI do that job.
- **Protected changes are committed in the container,** with `HUMAN_APPROVED=1`, after your approval (two exceptions: `process.md`, Decision points). Never commit in the sandbox folder from Ubuntu.
- **The kit's hooks ask for approval on repo-root `.github/`, `.devcontainer/` and `.githooks/` changes.** An agent can set `HUMAN_APPROVED=1` itself, so your diff review is the real check.
- **Pushing:** after the push setup, the orchestrator pushes the issue branch and you review and merge its pull request on GitHub; otherwise use the Fallback below.
- **Open the sandbox with Dev Containers: Open Folder in Container on `<repo>-sandbox`** (not the clean clone; see the rule above on opening a clean clone in a container). Compare `.devcontainer/` with the clean clone's recipe before every open or rebuild (below).
- **The push check is a quality gate, not a security gate.** Whoever controls a project's Makefile controls what `verify` does, so an agent could make it pass. It proves the tests pass; your review proves the change is safe.
- **From Ubuntu, touch the sandbox folder only with `git fetch sandbox`, run from the clean clone.** The sandbox folder is shared with the container, so the agent can change files there without committing them:
  - `.devcontainer/`: an `initializeCommand` runs on your machine at the next rebuild, and extra mounts can expose your files to the container. Compare the recipe with the clean clone's before every open or rebuild.
  - `.git/config`: some settings run commands whenever git works in that folder.

  Keep git on your machine up to date, because fetching from a local folder has had security fixes.
- **Open the clean clone in VS Code's Restricted Mode,** and don't let direnv or mise load settings: `.vscode/tasks.json`, `.envrc` and `mise.toml` run commands when a folder opens. The pre-commit hook asks for approval on `.vscode/`, `.envrc` or `.gitmodules` at the repo root, but your review catches them.
- **One Claude login volume per repo is safer.** The reference recipe shares one `claude-config` volume across all sandboxes, so an agent in one sandbox could change settings other sandboxes use. Naming it `claude-config-${devcontainerId}` gives each repo its own; log in once per repo.
- **Docker isn't available in the container.** A project whose checks need Docker can't run them there, and from Ubuntu they'd run agent code outside the sandbox. Put it in a codespace, or give it a Compose-based recipe so its services run in containers it can reach but not control (see "The Compose variant" in `environments/local-sandbox/README.md`).

## Local, no sandbox

The agent runs in your own checkout, with your login and files within its reach. Run `make hooks` once; the kit's pre-push hook checks your pushes. It still works on an issue branch but never pushes: there is no environment marker, so the guard refuses, and in OpenCode and Kiro you refuse the prompt. You push the branch yourself (Fallback, below).

## Agent push setup

Once per repository, on GitHub, for a sandbox whose agent should push its issue branch. Codespaces can push already; apply the rulesets there.

- **A fine-grained token** for the sandbox and chosen repositories only, with Contents and Pull requests read and write, and Issues read and write. Withhold the Workflows permission: GitHub then refuses any push whose commits change `.github/workflows/`, so a workflow change reaches CI, with its secrets, only through your own push. No agent creates or reads the token.
- **The repository's default `GITHUB_TOKEN` permission set to read** (Settings, Actions, General, Workflow permissions).
- **The kit's rulesets**, in `environments/local-sandbox/rulesets/`. Run one command per file from the clean clone (never `make` there):

  ```
  gh api --method POST repos/<owner>/<repo>/rulesets --input _docs/agent-kit/environments/local-sandbox/rulesets/default-branch.json
  gh api --method POST repos/<owner>/<repo>/rulesets --input _docs/agent-kit/environments/local-sandbox/rulesets/other-branches.json
  gh api --method POST repos/<owner>/<repo>/rulesets --input _docs/agent-kit/environments/local-sandbox/rulesets/tags.json
  gh api --method POST repos/<owner>/<repo>/rulesets --input _docs/agent-kit/environments/local-sandbox/rulesets/issue-branches.json
  ```

  - `default-branch.json`: the default branch needs a pull request, merged with a merge commit (the close check in `scripts/issue-close.sh` needs `HEAD` to be an ancestor of the merge commit, which a squash or rebase merge breaks), and force-push and deletion are blocked.
  - `other-branches.json`: on every other branch, creation, update and deletion are refused unless the name matches `refs/heads/issue-*` or `refs/heads/claude/*`. GitHub's ref patterns don't let `*` cross `/`.
  - `tags.json`: tag creation, update and deletion are refused.
  - `issue-branches.json`: a force-push to an `issue-*` or `claude/*` branch is refused, so the agent's branch history can't be rewritten on GitHub (D-257-3). Deleting such a branch after its merge stays allowed.

  None has a bypass actor, because GitHub can't tell your token from the agent's: both act as the owner. So the rulesets bind you too. To cut a release, switch the tag ruleset off (Settings, Rules, Rulesets, "agent-kit: tags", Enforcement status: Disabled), push the tag, then set it back to Active. The other-branches ruleset may also refuse branches created by Dependabot, GitHub Apps or workflows (not tested against GitHub), so check this when you apply it.
- **The marker and the opt-in.** The dev container sets `AGENT_KIT_SANDBOX=1` in its `containerEnv` (a `.devcontainer/` change only you make), and the project sets `AGENT_KIT_PUSH=1` (for Claude Code in `.claude/settings.json` `env`).
- **Check it once** with the task file `_human-tasks/2026-12-03T1900Z-human-task-257-engineer-sandbox-push-setup.md`, which records each refused and allowed case.

Known gaps:
- The owner's token can merge its own pull request through the API, and no ruleset can stop it. What stops it is the git guard's refusal of `gh pr merge`, `gh api .../merge` and a `gh api graphql` merge mutation (Claude Code, CodeBuddy and Antigravity), each layer's ask on `gh api`, and your review.
- The guard checks the branch name, not where the push lands. `git push origin <branch>` follows the repository's `remote.origin.push` setting (a refspec such as `refs/heads/<branch>:refs/heads/main`) and the remote's URL, which the guard doesn't read. On GitHub the default-branch ruleset is the boundary for that; a repository without the rulesets has none.
- OpenCode and Kiro run no guard, so there the push prompt is the only check of the marker and the branch.
- The guard checks from every word that names git or gh (`git`, `gh`, `git-<sub>`, in any case, with or without `.exe`), so keywords, wrappers, `$'...'` quoting, redirections, global options and a command written inside a substitution don't hide it; an alias is refused only when `-c alias.*` or `--config-env alias.*` defines it (#281, #283). A string a shell runs later (`bash -c`, `eval`), a script, a variable, an alias `git config` sets, and a substitution that supplies the command, subcommand, option or option value still get past. The full list of its gaps and over-refusals is the docstring of `claude-code/hooks/guard_git.py`.

## Fallback: the human pushes the issue branch

Where the agent can't push (the read-only sandbox token, or a repository without the setup above), and where you refuse a push prompt in the "Local, no sandbox" profile, you push the issue branch yourself. Only this step changes.

- **Local sandbox**, from the clean clone: fetch the sandbox's branches with `git fetch sandbox`, read `git diff origin/main...sandbox/<branch>`, push that branch with `git push origin sandbox/<branch>:refs/heads/<branch>`, and open the pull request on GitHub. You fetch and push the issue branch, never `main`. The push check reads every pushed ref, so it checks this push. The steps are in `_human-tasks/2026-12-03T1905Z-human-task-257-engineer-push-issue-branch-from-clean-clone.md`.
- **Local, no sandbox**, from your checkout: read the same diff, then `git push -u origin <branch>` and open the pull request.
