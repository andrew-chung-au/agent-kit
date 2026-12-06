# Verify a change

Done means the gates were run and their results observed, not that the code looks right.

**When:** before the Engineer hands over, when QA checks an issue, and whenever you're about to say work is finished. The pre-push hook runs the same gate again before the orchestrator pushes the issue branch (on the human's fallback push from the clean clone, the push check does).

1. Run **Verify** (`make verify`). With no `BASE`, it chooses the base itself and prints it as `BASE: <resolved commit> (<reason>)`. It looks for a main branch among `origin/main`, the branch named by `refs/remotes/origin/HEAD`, then local `main`, skipping a candidate whose merge base is `HEAD`, and compares against `git merge-base HEAD <main>`; a pushed branch and an unpushed one then give the same result. When none of those gives a branch point it falls back to the current branch's upstream (`@{upstream}`) and then `HEAD`. When the base is `HEAD` it says the checks compare `HEAD` with itself and cover no change. An explicit `BASE=<commit>` still wins: `make verify BASE=<commit>`.
2. Read the diff yourself (`git diff <base> -- .`), plus any untracked files the output lists.
3. For every WARN, give a one-line reason it's legitimate, such as "assertion rewritten for the renamed field". If you can't, treat it as a FAIL.
4. Report in this form:

   ```
   Verify: PASS | FAIL
   - tests: <passed and failed counts>
   - lint / type check: <result, or "not configured">
   - whitespace: PASS | FAIL
   - weakened tests: none | <what was found, with your reason for each>
   - files changed: <from the diff stat>
   ```

What the gate checks, so you know what a failure means:

- **Tests, lint and type check:** the commands set in `agent-kit.conf`.
- **Whitespace:** `git diff --check` on this folder.
- **Weakened tests:** deleted test files and newly added skip, xfail or focus markers fail the gate. Removed or rewritten assertions and changed fixtures are warnings.

Never edit a test just to make the gate pass, unless the issue's acceptance criteria change that behaviour; if you do, say so in the report. Never skip the gate or the hooks (`--no-verify`).
