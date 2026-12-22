# Kiro permissions layer

The kit's Kiro coverage is one permission fragment, `agent-kit/kiro/permissions.yaml`, and one optional agent profile, `.kiro/agents/kit.json`. Kiro asks for every `make` call by default, so the fragment adds the kit's rules. This is not a steering layer: #212 owns the always-loaded core rules.

## What it allows and asks

- `make *` allows the project's targets, so a target the kit cannot know runs without a prompt.
- Six `ask` rules stop a call that can turn make into a command runner: a leading option (`make -*`), an option after the target (`make * -*`), a `$` in a command-line variable (`make *$*`), and `SHELL=`, `.SHELLFLAGS=` or `MAKEFILES=` (`make *SHELL=*`, `make *.SHELLFLAGS=*`, `make *MAKEFILES=*`).
- One `fs_write` allow rule covers four classes: scratch (`.scratch/**`), records (`_docs/records/**`, `_session-summaries/**`), tests (`tests/**`, `e2e/**`, `TEST_FILES` globs) and release prose (`_docs/agent-kit/README.md`, `_docs/agent-kit/CHANGELOG.md`, `_docs/agent-kit/releasing.md`). Three ask rules cover the rest: root files, tool dirs and the kit tree except that prose.
- Kiro ships no `fs_write` deny, so the shell deny rules are unchanged.
- Kiro's priority is deny > ask > allow, so an ask wins over the broad allow.
- Kiro splits a compound command and checks each part, so a chained `make` call is checked on its own.

## Push

No rule allows `git push`, so every agent push asks. One deny rule refuses force (`--force`, `-f`, a `+` refspec), delete (`--delete`, `-d`), `--mirror`, `--all`, `--tags`, `--follow-tags`, a `:` refspec and the default branch (`git push * main *`; change `main` if yours differs), and deny wins over ask. Kiro runs no guard, so it can't check `AGENT_KIT_PUSH`, the environment marker or the current branch: your answer to the prompt is that check. Allow only the plain `git push -u origin <current issue branch>` in a profile whose token may push (a set-up sandbox, Codespaces); in the "Local, no sandbox" profile refuse it, because the push would use your own login, and push from your clean clone instead (`agent-kit/environments.md`). Kiro Web asks for every action and reads no `permissions.yaml` (the first limit below). Known gap: a token that can push can merge its own pull request through the API; the prompt and your review stop it.

## Merge the fragment

Merge the `rules:` list in `agent-kit/kiro/permissions.yaml` into one of Kiro's own files. Never copy the fragment over either file: each may already hold rules.

1. **User scope:** `~/.kiro/settings/permissions.yaml` applies to every project.
2. **Workspace scope:** `~/.kiro/workspace-roots/<hash>/permissions.yaml` applies to one project. Kiro keeps it per user outside the repository, so a cloned repository cannot inject rules.
3. **Agent scope:** `.kiro/agents/kit.json` carries only the shell (make and push) rules; the four `fs_write` edit rules are not in it, as `agent-kit/permissions.md` Gaps records, so every edit asks when the fragment is not merged at user or workspace scope. Kiro loads it only when that profile is the session agent.

Keep the existing `rules:` list and add the fragment's entries to it. If the file has no `rules:` key, add the whole list. Restart the session after the change; Kiro reads permissions at session start.

## The three limits

1. **Kiro Web has no `permissions.yaml`.** Its permissions model does not apply there: the agent runs in an isolated cloud sandbox and asks for each action. Every shell rule in this fragment is unverified in Kiro Web, and no rule can be carried into it.
2. **An untrusted workspace asks before every shell command.** Even when a broad rule allows it, Kiro asks, so the fragment is read but cannot remove the ask. Trust the workspace first; the answer is stored outside the repository.
3. **The in-repo profile applies only when it is the session agent.** `.kiro/agents/kit.json` is not the default agent, so the fragment installed at user or workspace scope is the complete coverage. The profile is a convenience for a session that selects it.

## Cases no text rule can express

A shell glob matches the command text, so a leading option, a post-target option and a `$` are caught by the patterns above in a trusted Kiro workspace. The one gap is every shell rule in Kiro Web, from the first limit. The post-target cases in the prefix-based layers (CodeBuddy and Antigravity) are recorded in `agent-kit/codebuddy/START.md` and `agent-kit/antigravity/START.md` and left to their guard follow-ups.
