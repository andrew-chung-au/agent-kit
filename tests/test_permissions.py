"""Configuration tests for the kit's tool permission rules.

These tests read the kit's permission settings and evaluate the rules with a
small model of each tool's matching:

- agent-kit/claude-code/settings.json (deny > ask > allow)
- agent-kit/opencode/opencode.json (last match wins)
- agent-kit/codebuddy/settings.json (prefix `Bash(<prefix>:*)`, deny > ask > allow)
- agent-kit/kiro/permissions.yaml and .kiro/agents/kit.json (shell globs,
  deny > ask > allow, read with the standard library because the kit takes no
  YAML dependency)

They check configuration, not the live tools: QA and the human check the
behaviour in each tool that is available.

The OpenCode tests check structure and order only, under this file's model of
last-match-wins. They never run OpenCode's real matcher, so they do not show
how OpenCode splits a chain, treats a path argument or applies
`external_directory`; those are by-hand checks (agent-kit/opencode/START.md).

Kiro's own parser (splitting a compound command and checking each part) is not
modeled either; C10 checks the live tool.

Antigravity is not modeled: its only permission rules live in a global file
outside the repository (`~/.gemini/antigravity-cli/settings.json`), and the
docs do not yet establish that `command(...)` applies to `run_command`. The
documented block in agent-kit/antigravity/START.md is checked for its content
only; C10 measures whether it matches. The one exception is #257's push cases,
read with a token-prefix model (`antigravity_decision`) whose live behaviour the
human task of #257 records.

Models used:
- Claude Code: a deny rule wins over an ask and an allow, whatever the order.
  In a command rule `*` matches any characters, a trailing ` *` also matches
  the bare command (`git status *` matches `git status`), and a rule without
  `*` matches exactly. An Edit rule without a `/` matches the file name, and
  `*` there doesn't cross `/`.
- OpenCode: the last matching rule wins (agent-kit/opencode/START.md), so the
  general `*` rule comes first and specific rules after it. `*` matches any
  characters.
- CodeBuddy: `Bash(<prefix>:*)` is a literal prefix match; deny wins over ask
  and ask over allow. `Read`/`Edit` follow gitignore semantics (not modeled).
- Kiro: a `shell` rule's `match` globs use `*` for any sequence; deny wins
  over ask and ask over allow. With no matching rule the default is ask.
"""
from __future__ import annotations

import fnmatch
import json
import re
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent / "agent-kit"
CLAUDE = json.loads((KIT / "claude-code" / "settings.json").read_text(encoding="utf-8"))["permissions"]
OPENCODE = json.loads((KIT / "opencode" / "opencode.json").read_text(encoding="utf-8"))["permission"]
CODEBUDDY = json.loads((KIT / "codebuddy" / "settings.json").read_text(encoding="utf-8"))["permissions"]

ALLOWED_COMMANDS = [
    "git remote", "git remote -v", "git remote show origin", "git remote get-url origin",
    "git cat-file -p HEAD", "gh issue view 22", "gh issue list", "gh run list",
    "gh run view 123", "sha256sum file",
]
REFUSED_COMMANDS = [
    "git remote add origin x", "git remote remove origin", "git remote rename origin up",
    "git remote set-url origin x", "git remote set-head origin -a",
    "git remote set-branches origin main", "git remote prune origin", "git remote update",
    "git remote update origin", "gh run view 123 --log", "gh run view 123 --log-failed",
    "gh run view --log 123",
]
ENV_DENIED = [".env", ".env.local", ".env.production.local"]
EDIT_DENY_RULES = ["Edit(.env)", "Edit(.env.local)", "Edit(.env.*.local)"]


def wildcard(pattern: str, text: str) -> bool:
    """`*` matches any characters; a trailing ` *` also matches the bare command."""
    optional_tail = pattern.endswith(" *")
    if optional_tail:
        pattern = pattern[:-2]
    regex = "".join(".*" if ch == "*" else re.escape(ch) for ch in pattern)
    if optional_tail:
        regex += "(?: .*)?"
    return re.fullmatch(regex, text, flags=re.DOTALL) is not None


def rule_body(rule: str, tool: str):
    prefix = tool + "("
    if rule.startswith(prefix) and rule.endswith(")"):
        return rule[len(prefix):-1]
    return None


def path_matches(pattern: str, path: str) -> bool:
    """Claude Code / CodeBuddy / Kiro path match: `*` stays in one segment, `**` crosses
    folders, `/` anchors to the project root, and a pattern without `/` matches a
    basename at any depth."""
    path = path.lstrip("/")
    anchored = pattern.startswith("/")
    if anchored:
        pattern = pattern[1:]
    basename_anywhere = not anchored and "/" not in pattern

    def segment(part: str) -> str:
        out, i = "", 0
        while i < len(part):
            if part.startswith("**", i):
                out += ".*"
                i += 2
            elif part[i] == "*":
                out += "[^/]*"
                i += 1
            elif part[i] == "?":
                out += "[^/]"
                i += 1
            else:
                out += re.escape(part[i])
                i += 1
        return out

    regex = "/".join(segment(part) for part in pattern.split("/"))
    if basename_anywhere:
        regex = "(?:.*/)?" + regex
    return re.fullmatch(regex, path) is not None


def claude_matches(rule: str, tool: str, value: str) -> bool:
    body = rule_body(rule, tool)
    if body is None:
        return False
    if tool == "Bash":
        return wildcard(body, value)
    return path_matches(body, value)


def claude_decision(tool: str, value: str) -> str:
    """Claude Code: deny wins over ask and allow, whatever the order."""
    for decision in ("deny", "ask", "allow"):
        if any(claude_matches(rule, tool, value) for rule in CLAUDE.get(decision, [])):
            return decision
    return "ask"


def opencode_decision(section: str, value: str) -> str:
    """OpenCode: the last matching rule wins."""
    decision = "ask"
    for pattern, action in OPENCODE[section].items():
        if wildcard(pattern, value):
            decision = action
    return decision


def codebuddy_matches(rule: str, tool: str, value: str) -> bool:
    body = rule_body(rule, tool)
    if body is None:
        return False
    if tool == "Bash":
        if not body.endswith(":*"):
            return body == value
        return value.startswith(body[:-2])
    return path_matches(body, value)


def codebuddy_decision(tool: str, value: str) -> str:
    """CodeBuddy: a literal `Bash(<prefix>:*)` prefix match; deny wins over ask and allow."""
    for decision in ("deny", "ask", "allow"):
        if any(codebuddy_matches(rule, tool, value) for rule in CODEBUDDY.get(decision, [])):
            return decision
    return "ask"


def parse_kiro_rules(text: str) -> list:
    """Parse the fragment's `rules:` list with the standard library only.

    Limit: this is not a YAML parser. It reads exactly the shape the fragment
    uses: a top-level `rules:` key, then `- capability:` items with a one-line
    `match:` flow list and an `effect:` at fixed indentation, and comments on
    their own lines. Anything else raises, so it cannot silently misread the
    file the test protects.
    """
    lines = [line for line in text.splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    if not lines or lines[0] != "rules:":
        raise ValueError("expected a top-level rules: key")
    rules, current = [], None
    for line in lines[1:]:
        item = re.fullmatch(r"  - capability: (\S+)", line)
        if item:
            if current is not None:
                rules.append(current)
            current = {"capability": item.group(1)}
            continue
        field = re.fullmatch(r"    (match|effect): (.+)", line)
        if field is None or current is None:
            raise ValueError(f"unexpected line: {line!r}")
        key, value = field.groups()
        if key == "match":
            if not (value.startswith("[") and value.endswith("]")):
                raise ValueError(f"match is not a flow list: {value!r}")
            parts = [part.strip().strip("\"'") for part in value[1:-1].split(",")]
            current["match"] = [part for part in parts if part]
        else:
            current["effect"] = value.strip()
    if current is not None:
        rules.append(current)
    return rules


def kiro_decision(rules: list, command: str) -> str:
    """Kiro: a shell glob match, deny wins over ask and allow; no match asks."""
    matched = {rule["effect"] for rule in rules
               if rule.get("capability") == "shell"
               and any(wildcard(pattern, command) for pattern in rule.get("match", []))}
    for decision in ("deny", "ask", "allow"):
        if decision in matched:
            return decision
    return "ask"


def kiro_fs_decision(rules: list, path: str) -> str:
    """Kiro fs_write: `*` is one segment, `**` crosses folders, deny > ask > allow; default ask."""
    matched = {rule["effect"] for rule in rules
               if rule.get("capability") == "fs_write"
               and any(path_matches(pattern, path) for pattern in rule.get("match", []))}
    for decision in ("deny", "ask", "allow"):
        if decision in matched:
            return decision
    return "ask"


KIRO_RULES = parse_kiro_rules((KIT / "kiro" / "permissions.yaml").read_text(encoding="utf-8"))
KIRO_PROFILE_RULES = json.loads(
    (KIT.parent / ".kiro" / "agents" / "kit.json").read_text(encoding="utf-8"))["permissions"]["rules"]


class WildcardModelTest(unittest.TestCase):
    def test_model_matches_exactly_without_star(self):
        self.assertTrue(wildcard("git remote", "git remote"))
        self.assertFalse(wildcard("git remote", "git remote add origin x"))
        self.assertTrue(wildcard("gh run view *--log*", "gh run view 1 --log-failed"))

    def test_model_deny_wins_and_last_match_wins(self):
        self.assertEqual(claude_decision("Bash", "git push origin main"), "deny")
        self.assertEqual(opencode_decision("read", ".env.example"), "allow")
        self.assertEqual(opencode_decision("read", ".env"), "deny")


class EnvEditDenyTest(unittest.TestCase):
    def test_claude_code_has_exact_env_edit_denies(self):
        for rule in EDIT_DENY_RULES:
            self.assertIn(rule, CLAUDE["deny"])
        self.assertNotIn("Edit(.env*)", CLAUDE["deny"])
        for rule in CLAUDE["deny"]:
            if rule.startswith("Edit("):
                self.assertFalse(rule.startswith("Edit(/"), rule)

    def test_claude_code_env_edit_mirrors_read_deny(self):
        reads = sorted(r[len("Read("):] for r in CLAUDE["deny"] if r.startswith("Read(.env"))
        edits = sorted(r[len("Edit("):] for r in CLAUDE["deny"] if r.startswith("Edit(.env"))
        self.assertEqual(reads, edits)

    def test_claude_code_denies_env_edits(self):
        for name in ENV_DENIED:
            self.assertEqual(claude_decision("Edit", name), "deny", name)
            self.assertEqual(claude_decision("Edit", "config/" + name), "deny", name)

    def test_claude_code_keeps_env_example_editable(self):
        for rule in EDIT_DENY_RULES:
            self.assertFalse(claude_matches(rule, "Edit", ".env.example"), rule)
        self.assertNotEqual(claude_decision("Edit", ".env.example"), "deny")

    def test_opencode_has_exact_env_edit_rules_in_order(self):
        edit = list(OPENCODE["edit"].items())
        self.assertEqual(edit[0], ("*", "allow"))
        self.assertIn(("*.env", "deny"), edit)
        self.assertIn(("*.env.*", "deny"), edit)
        self.assertIn(("*.env.example", "allow"), edit)
        self.assertNotIn("*.env*", OPENCODE["edit"])
        keys = [k for k, _ in edit]
        self.assertLess(keys.index("*.env.*"), keys.index("*.env.example"))

    def test_opencode_denies_env_edits(self):
        for name in ENV_DENIED:
            self.assertEqual(opencode_decision("edit", name), "deny", name)

    def test_opencode_keeps_env_example_editable(self):
        self.assertEqual(opencode_decision("edit", ".env.example"), "allow")


class ReadOnlyAllowTest(unittest.TestCase):
    def test_claude_code_allows_read_only_commands(self):
        for command in ALLOWED_COMMANDS:
            self.assertEqual(claude_decision("Bash", command), "allow", command)

    def test_claude_code_refuses_mutating_and_log_commands(self):
        for command in REFUSED_COMMANDS:
            self.assertEqual(claude_decision("Bash", command), "deny", command)

    def test_opencode_allows_read_only_commands(self):
        for command in ALLOWED_COMMANDS:
            self.assertEqual(opencode_decision("bash", command), "allow", command)

    def test_opencode_refuses_mutating_and_log_commands(self):
        for command in REFUSED_COMMANDS:
            self.assertEqual(opencode_decision("bash", command), "deny", command)

    def test_no_broad_git_remote_allow(self):
        self.assertNotIn("Bash(git remote *)", CLAUDE["allow"])
        self.assertNotIn("git remote*", OPENCODE["bash"])
        self.assertNotIn("git remote *", OPENCODE["bash"])

    def test_no_allow_rule_matches_a_mutating_git_remote(self):
        # The required `gh run view` allows do match `--log` forms; the denies
        # above refuse those (deny wins / last match wins), as the refused
        # command tests show.
        for command in REFUSED_COMMANDS:
            for rule in CLAUDE["allow"]:
                if command.startswith("git remote"):
                    self.assertFalse(claude_matches(rule, "Bash", command), (rule, command))
            allows = [p for p, a in OPENCODE["bash"].items() if a == "allow" and p != "*"]
            if command.startswith("git remote"):
                for pattern in allows:
                    self.assertFalse(wildcard(pattern, command), (pattern, command))

    def test_opencode_denies_come_after_their_allows(self):
        keys = list(OPENCODE["bash"])
        for deny in ("git remote add *", "git remote set-head *", "git remote set-branches *",
                     "gh run view *--log*", "gh run view *--log-failed*"):
            self.assertEqual(OPENCODE["bash"][deny], "deny")
            self.assertGreater(keys.index(deny), keys.index("gh run view*"), deny)

    def test_claude_code_has_every_listed_rule(self):
        for rule in ("Bash(git cat-file *)", "Bash(git remote)", "Bash(git remote -v)",
                     "Bash(git remote show *)", "Bash(git remote get-url *)", "Bash(gh issue view *)",
                     "Bash(gh issue list *)", "Bash(gh run list *)", "Bash(gh run view *)",
                     "Bash(sha256sum *)"):
            self.assertIn(rule, CLAUDE["allow"])
        for rule in ("Bash(git remote add *)", "Bash(git remote remove *)", "Bash(git remote rename *)",
                     "Bash(git remote set-head *)", "Bash(git remote set-branches *)",
                     "Bash(git remote set-url *)", "Bash(git remote prune *)",
                     "Bash(git remote update *)", "Bash(gh run view *--log*)",
                     "Bash(gh run view *--log-failed*)"):
            self.assertIn(rule, CLAUDE["deny"])


# ---- Issue #47: the OpenCode bash template refresh ----------------------------
# Every check below is structure and order under this file's model of
# last-match-wins (see the module docstring). None of it runs OpenCode's real
# matcher, so it cannot show how OpenCode treats a path argument, a chain or
# `external_directory`: those are three by-hand checks for the human (START.md).

BASH = OPENCODE["bash"]
KEYS = list(BASH)
FIRST_DENY = next(i for i, k in enumerate(KEYS) if BASH[k] == "deny")
ALLOW_KEYS = [k for k in KEYS if BASH[k] == "allow"]
META_ASKS = ["*$*", "*`*", "*;*", "*&*", "*|*", "*>*", "*<*", "*\n*"]
PATH_ASKS = ["* /*", "*../*", "* ..", "* ~*", "grep -r*", "grep -R*", "grep * -r*",
             "grep * -R*", "grep *--recursive*"]

NEW_ALLOWED = [
    "make test", "git status", "git status -s", "git diff HEAD", "git log -1", "git show HEAD",
    "git rev-parse HEAD", "git rev-list HEAD", "git ls-files", "git blame x", "git describe",
    "git cat-file -p HEAD", "git worktree list", "git remote", "git remote -v",
    "git remote show origin", "git remote get-url origin", "git fetch", "git fetch origin",
    "git branch --show-current", "git branch -vv", "git config --get user.name",
    "gh issue list", "gh issue view 47", "gh run list", "gh run view 1", "gh pr list",
    "gh pr view 3", "gh label list", "gh repo view", "command -v make", "id", "pwd", "ls x",
    "date", "date -u", "realpath x", "basename x", "dirname x", "wc -w x", "grep x y",
    "head -n 1 x", "tail x", "diff a b", "stat x", "file x", "sha256sum x",
    "git commit -m x", "git diff --output-indicator-new=x", "git log main..HEAD",
    "git diff HEAD~1",
]
NOT_ALLOWED_PATTERNS = [
    "echo *", "jq *", "rg *", "date*", "git branch -vv*", "git branch --show-current*",
    "git add *", "git fetch*", "git push*", "gh run watch*", "gh issue comment*", "pgrep *",
    "python3 *", "python *", "node *", "bash *", "sh *",
]
NOT_ALLOWED_COMMANDS = [
    "echo $GITHUB_TOKEN", "echo x", "jq -n env", "jq . x", "rg --pre x y", "rg x", "date -s x",
    "date -d x", "git branch -D x", "git branch -vv -D x", "git branch --show-current -D x",
    "git add x", "git add src", "git push", "gh run watch 1", "gh issue comment 5 --body x",
    "pgrep -a x", "pgrep -f x", "python3 x.py", "node x.js", "bash x.sh", "sh x.sh",
    "gh auth status", "git config --get-regexp .", "git config --list",
]
FETCH_ASK = [
    "git fetch --upload-pack=touch origin", "git fetch --upload-pack touch", "git fetch -u x",
    "git fetch origin main", "git fetch --all", "git fetch origin; ls",
]
GH_WRITE_ASK = [
    "gh issue comment 5 --body x", "gh issue create", "gh issue edit 5", "gh issue close 5",
    "gh issue reopen 5", "gh issue delete 5", "gh api repos/x/y",
]
NOT_ALLOW_COMMIT = [
    "git commit --amend -m x", "git commit -m x --amend", "git commit -n -m x",
    "git commit -m x -n", "git commit -nm x", "git commit -am x", "git commit -m x -a",
]
COMMIT_DENY = [
    "git commit -n -m x", "git commit -m x -n", "git commit -nm x", "git commit -am x",
    "git commit -m x -a", "git commit --all -m x", "git commit -m x --all",
    "git commit -m x --no-verify",
]
CREDENTIAL_DENY = [
    "gh auth token", "gh auth status --show-token", "gh auth status -t",
    "gh auth git-credential get", "git credential fill", "git credential approve",
    "git credential reject", "git config --get credential.helper",
    "git config --get-all credential.helper",
]
PATH_ASK = [
    "head -n 1 /proc/self/environ", "tail /proc/self/environ", "grep -r x /etc",
    "diff /etc/passwd x", "stat /etc/hostname", "file /bin/ls",
    "sha256sum /proc/self/environ", "head ../../x", "head ~/.bashrc", "ls /proc/self",
]
RECURSIVE_ASK = [
    "grep -r x .", "grep -R x .", "grep -rn x .", "grep --recursive x .", "grep x -r .",
]
CHAIN_ASK = [
    "ls ; touch x", "ls && touch x", "ls | head", "ls $(touch x)", "ls `touch x`",
    "ls > x", "ls >x", "ls<x", "ls\ntouch x", "make test; touch x", "git status; git push",
]
ENV_SHELL_DENY = [
    "cat .env", "cat .env.local", "cp .env x", "cat .env.example .env",
    "cat .env .env.example", "head .env", "grep x .env.production", "cat .env.example",
]
EDIT_ASKS = ["AGENTS.md", "CLAUDE.md", "Makefile", "agent-kit.conf", "_docs/specs.md",
             "_docs/agent-kit/*", "opencode.json", ".opencode/*", ".claude/*"]


# ---- Issue #47, revision: sibling subcommands, option abbreviations, chain wording ----
# Every `git <sub>` name from `git help -a` (git 2.5x, the sandbox's version).
GIT_SUBCOMMANDS = """
add am archive backfill bisect branch bundle checkout cherry-pick citool clean clone commit
describe diff fetch format-patch gc gitk grep gui history init log maintenance merge mv notes
pull push range-diff rebase reset restore revert rm scalar shortlog show sparse-checkout stash
status submodule switch tag worktree config fast-export fast-import filter-branch mergetool
pack-refs prune reflog refs remote repack replace annotate blame bugreport count-objects
diagnose difftool fsck gitweb help instaweb merge-tree rerere show-branch verify-commit
verify-tag version whatchanged apply checkout-index commit-graph commit-tree hash-object
index-pack merge-file merge-index mktag mktree multi-pack-index pack-objects prune-packed
read-tree replay symbolic-ref unpack-objects update-index update-ref write-tree cat-file
cherry diff-files diff-index diff-pairs diff-tree for-each-ref for-each-repo format-rev
get-tar-commit-id last-modified ls-files ls-remote ls-tree merge-base name-rev pack-redundant
repo rev-list rev-parse show-index show-ref unpack-file var verify-pack check-attr
check-ignore check-mailmap check-ref-format column credential credential-cache
credential-store fmt-merge-msg hook interpret-trailers mailinfo mailsplit merge-one-file
patch-id stripspace url-parse
""".split()
SIBLING_REFUSED = [
    "git difftool", "git difftool --extcmd=touch HEAD~1", "git difftool -x touch",
    "git show-ref", "git diff-tree HEAD",
]
ABBREV_DENY = ["git commit -m x --no-veri", "git commit -m x --no-verif", "git commit --no-v -m x"]
ABBREV_ASK = ["git commit --amen -m x", "git commit -m x --am"]
ABBREV_ALLOW = [
    "git commit --dry-run -m x", "git commit -m x --no-edit",
    "git commit --allow-empty-message -m x", 'git commit -m "fix the amendment text"',
]


def trailing_star_git_allows(bash):
    return [k for k, v in bash.items() if v == "allow" and k.startswith("git ") and k.endswith("*")]


def sibling_matches(bash):
    """(allow pattern, command) pairs where a trailing-star git allow matches a refused sibling."""
    hits = []
    for pattern in trailing_star_git_allows(bash):
        own = pattern[len("git "):-1].rstrip()
        for name in GIT_SUBCOMMANDS:
            if name != own and wildcard(pattern, "git " + name):
                hits.append((pattern, "git " + name))
        for command in SIBLING_REFUSED:
            if wildcard(pattern, command):
                hits.append((pattern, command))
    return hits


class SiblingAndAbbreviationTest(unittest.TestCase):
    def decide(self, command):
        return opencode_decision("bash", command)

    def test_no_trailing_star_git_allow_matches_a_sibling_subcommand(self):
        self.assertEqual(sibling_matches(BASH), [])

    def test_diff_and_show_are_paired_not_trailing_star(self):
        for key in ("git diff", "git diff *", "git show", "git show *"):
            self.assertEqual(BASH.get(key), "allow", key)
        for key in ("git diff*", "git show*"):
            self.assertNotIn(key, BASH)

    def test_refused_siblings(self):
        for command in SIBLING_REFUSED:
            self.assertNotEqual(self.decide(command), "allow", command)

    def test_allowed_diff_and_show(self):
        for command in ("git diff", "git diff --stat HEAD~1", "git show HEAD", "git show"):
            self.assertEqual(self.decide(command), "allow", command)

    def test_abbreviated_no_verify_denied(self):
        for command in ABBREV_DENY:
            self.assertEqual(self.decide(command), "deny", command)

    def test_abbreviated_amend_asks(self):
        for command in ABBREV_ASK:
            self.assertEqual(self.decide(command), "ask", command)

    def test_ordinary_commits_stay_allowed(self):
        for command in ABBREV_ALLOW:
            self.assertEqual(self.decide(command), "allow", command)

    def test_abbreviation_rules_sit_in_the_right_group(self):
        last_allow = max(KEYS.index(k) for k in ALLOW_KEYS)
        self.assertEqual(BASH["git commit *--am*"], "ask")
        self.assertGreater(KEYS.index("git commit *--am*"), last_allow)
        self.assertLess(KEYS.index("git commit *--am*"), FIRST_DENY)
        self.assertEqual(BASH["git commit *--no-v*"], "deny")
        self.assertGreater(KEYS.index("git commit *--no-v*"), last_allow)


START = (KIT / "opencode" / "START.md").read_text(encoding="utf-8")


def chain_claim_problems(text: str) -> list:
    """Why START.md misstates how OpenCode 1.19.5 treats chains (it checks each command)."""
    problems = []
    if "checks each command of a chain on its own" not in text:
        problems.append("missing the per-command statement")
    if "1.19.5" not in text or "one model" not in text:
        problems.append("missing the one-version, one-model evidence")
    for needle in (r"(?:chain|operator)s?\s+(?:always\s+)?prompts?\b",
                   r"slipped chain", r"splits a (?:command|chain)", r"because it is a chain"):
        if re.search(needle, text, re.I):
            problems.append("claims operators prompt: " + needle)
    return problems


class StartMdChainWordingTest(unittest.TestCase):
    def test_start_md_states_per_command_checking_and_makes_no_operator_claim(self):
        self.assertEqual(chain_claim_problems(START), [])

    def test_check_refuses_the_old_claims(self):
        self.assertNotEqual(chain_claim_problems(START + " A slipped chain is not cheap."), [])
        self.assertNotEqual(chain_claim_problems(START + " Chains prompt."), [])
        self.assertNotEqual(chain_claim_problems(START.replace("checks each command of a chain on its own", "x")), [])


class BashTemplateOrderTest(unittest.TestCase):
    def test_bash_object_is_ordered(self):
        self.assertEqual(KEYS[0], "*")
        self.assertEqual(BASH["*"], "ask")
        self.assertEqual(KEYS[-1], "*.env*")
        self.assertEqual(BASH["*.env*"], "deny")
        last_allow = max(KEYS.index(k) for k in ALLOW_KEYS)
        for key in META_ASKS + PATH_ASKS:
            self.assertEqual(BASH[key], "ask", key)
            self.assertGreater(KEYS.index(key), last_allow, key)
            self.assertLess(KEYS.index(key), FIRST_DENY, key)

    def test_no_ask_comes_after_a_deny(self):
        # An ask after a deny would downgrade it (`git push $X`).
        for key in KEYS[FIRST_DENY:]:
            self.assertEqual(BASH[key], "deny", key)

    def test_no_env_example_allow_in_bash(self):
        for key in KEYS:
            self.assertNotIn("example", key)

    def test_credential_denies_sit_after_the_allows_they_would_lose_to(self):
        self.assertLess(KEYS.index("git config --get remote.origin.url"), KEYS.index("git config *credential*"))
        for key in ("gh auth token*", "gh auth status*--show-token*", "gh auth status*-t*",
                    "gh auth git-credential*", "git credential*", "git config *credential*"):
            self.assertEqual(BASH[key], "deny", key)
            self.assertGreater(KEYS.index(key), max(KEYS.index(a) for a in ALLOW_KEYS), key)
            self.assertGreater(KEYS.index(key), max(KEYS.index(m) for m in META_ASKS), key)

    def test_amend_ask_is_before_the_denies(self):
        self.assertEqual(BASH["git commit *--amend*"], "ask")
        self.assertGreater(KEYS.index("git commit *--amend*"), KEYS.index("git commit *"))

    def test_template_edit_asks_follow_the_env_rules(self):
        edit = OPENCODE["edit"]
        keys = list(edit)
        for key in EDIT_ASKS:
            self.assertEqual(edit[key], "ask", key)
            self.assertLess(keys.index(key), keys.index("*.env"), key)
        self.assertLess(keys.index("*.env.*"), keys.index("*.env.example"))


class BashTemplateDecisionTest(unittest.TestCase):
    def decide(self, command):
        return opencode_decision("bash", command)

    def test_allowed_commands(self):
        for command in NEW_ALLOWED:
            self.assertEqual(self.decide(command), "allow", command)

    def test_every_listed_allow_exists(self):
        for key in ("make *", "git status*", "git rev-parse*", "git worktree list*", "git fetch",
                    "git fetch origin", "git branch --show-current", "git branch -vv",
                    "git config --get user.name", "git commit *", "gh pr view*", "gh repo view*",
                    "command -v *", "id", "pwd", "ls *", "date", "date -u", "wc *", "grep *",
                    "head *", "tail *", "diff *", "stat *", "file *", "sha256sum *"):
            self.assertEqual(BASH.get(key), "allow", key)

    def test_not_allowed_patterns_are_absent_from_the_allows(self):
        for pattern in NOT_ALLOWED_PATTERNS:
            self.assertNotEqual(BASH.get(pattern), "allow", pattern)

    def test_not_allowed_commands_are_refused(self):
        for command in NOT_ALLOWED_COMMANDS:
            self.assertIn(self.decide(command), ("ask", "deny"), command)

    def test_git_fetch_only_in_two_exact_forms(self):
        for command in FETCH_ASK:
            self.assertEqual(self.decide(command), "ask", command)

    def test_raw_gh_writes_ask(self):
        for command in GH_WRITE_ASK:
            self.assertEqual(self.decide(command), "ask", command)
        for pattern in ("gh issue comment*", "gh issue create*", "gh issue edit*",
                        "gh issue close*", "gh issue reopen*", "gh issue delete*", "gh api*"):
            self.assertEqual(BASH[pattern], "ask", pattern)
        self.assertEqual(BASH["make *"], "allow")
        self.assertEqual(self.decide("make issue-comment N=5"), "allow")

    def test_commit_rules(self):
        for command in NOT_ALLOW_COMMIT:
            self.assertNotEqual(self.decide(command), "allow", command)
        self.assertEqual(self.decide("git commit --amend -m x"), "ask")
        self.assertEqual(self.decide("git commit -m x --amend"), "ask")
        for command in COMMIT_DENY:
            self.assertEqual(self.decide(command), "deny", command)

    def test_human_approved_commit_prompts(self):
        self.assertEqual(self.decide("HUMAN_APPROVED=1 git commit -m x"), "ask")

    def test_merge_no_verify_is_denied(self):
        for command in ("git merge --no-verify feature", "git merge feature --no-verify"):
            with self.subTest(command=command):
                self.assertEqual(self.decide(command), "deny", command)

    def test_merge_no_verify_prefix_is_only_asked(self):
        # Git accepts any unambiguous prefix. The general `*--no-verify*` deny does not
        # match `--no-ver`, and the commit-only prefix rule does not cover merge, so
        # OpenCode only asks: the documented prefix gap (#58).
        self.assertEqual(self.decide("git merge --no-ver feature"), "ask")

    def test_credential_commands_denied(self):
        for command in CREDENTIAL_DENY:
            self.assertEqual(self.decide(command), "deny", command)

    def test_config_listing_asks(self):
        self.assertEqual(self.decide("git config --get-regexp ."), "ask")
        self.assertEqual(self.decide("git config --list"), "ask")
        self.assertEqual(self.decide("gh auth status"), "ask")

    def test_path_arguments_ask(self):
        for command in PATH_ASK:
            self.assertEqual(self.decide(command), "ask", command)

    def test_recursive_grep_asks(self):
        for command in RECURSIVE_ASK:
            self.assertEqual(self.decide(command), "ask", command)

    def test_chains_and_substitution_ask(self):
        for command in CHAIN_ASK:
            self.assertEqual(self.decide(command), "ask", command)

    def test_chain_after_a_denied_command_stays_denied(self):
        self.assertEqual(self.decide("git push $X"), "deny")
        self.assertEqual(self.decide("git push; ls"), "deny")

    def test_env_in_shell_commands_denied(self):
        for command in ENV_SHELL_DENY:
            self.assertEqual(self.decide(command), "deny", command)

    def test_documented_env_false_positives_are_denied(self):
        for command in ("cat my.env.txt", "ls .envrc", "cat .environment",
                        'git commit -m "document the .env rule"'):
            self.assertEqual(self.decide(command), "deny", command)

    def test_output_flag_narrowed(self):
        self.assertNotIn("*--output*", BASH)
        for command in ("git diff --output=x", "git log --output x"):
            self.assertEqual(self.decide(command), "deny", command)
        self.assertEqual(self.decide("git diff --output-indicator-new=x"), "allow")


# ---- Issue #49: OpenCode permission patterns, round 2 ------------------------
# Same model and same limits as #47: structure and order under last-match-wins, not
# OpenCode's real matcher. Each new ask pattern maps to cases only it catches, so
# dropping one entry (a mutation) turns a listed case from `ask` to something else.

REPO_OPENCODE = json.loads((KIT.parent / "opencode.json").read_text(encoding="utf-8"))["permission"]

PATTERN_CASES = {
    "*=/*": ["git commit --file=/proc/self/environ", "wc --files0-from=/proc/self/environ",
             "diff --from-file=/proc/self/environ x", "grep --file=/proc/self/environ x",
             "git blame --contents=/proc/self/environ x"],
    '*"/*': ['head "/proc/self/environ"', 'stat "/etc/hostname"'],
    "*'/*": ["head '/etc/passwd'"],
    '*"..*': ['ls ".."'],
    "*'..*": ["ls '..'"],
    "*\t/*": ["head\t/proc/self/environ", "grep x\t/proc/self/environ"],
    "* -F/*": ["git commit -F/proc/self/environ"],
    "* -f/*": ["grep -f/etc/passwd x"],
    "* -O/*": ["git diff -O/proc/self/environ"],
    "grep *-*r*": ["grep -d recurse x .", "grep --directories=recurse x .",
                   "grep --dereference-recursive x .", "grep -ir x .", "grep -nr x .", "grep -rn x ."],
    "diff *-*r*": ["diff -r a b", "diff --recursive a b", "diff -ru a b"],
    "tail -f*": ["tail -f x"], "tail * -f*": ["tail -n 5 -f x"],
    "tail -F*": ["tail -F x"], "tail * -F*": ["tail -n 5 -F x"], "tail *--follow*": ["tail --follow x"],
    "file -C*": ["file -C"], "file *--compile*": ["file --compile"],
    "make -*": ["make -f .scratch/x.mk", "make --file=.scratch/x.mk test",
                "make --makefile=.scratch/x.mk", "make --eval=x test"],
    "make * -*": ["make help --eval=x"],
    "make *SHELL=*": ["make test SHELL=touch"],
    "make *.SHELLFLAGS=*": ["make test .SHELLFLAGS=-c"],
    "make *MAKEFILES=*": ["make test MAKEFILES=.scratch/x.mk"],
}
EXACT_CONFIG_GETS = ["git config --get user.name", "git config --get user.email",
                     "git config --get core.hooksPath", "git config --get remote.origin.url"]
CONFIG_ASKS = ["git config --get http.https://github.com/.extraheader", "git config --get url.x.insteadof",
               "git config --get --global http.extraheader", "git config --get-regexp .", "git config --list"]
STILL_ALLOWED_49 = ["grep -n x file", "grep -i x file", "diff a b", "diff -u a b", "tail x", "tail -n 5 x",
                    "file x", "make test", "make verify BASE=origin/main", "make issue-comment N=5 FILE=.scratch/x.md",
                    "make tier-check TIER=light", "git commit --allow-empty -m x"]
ALL_COMMIT_DENY = ["git commit --all -m x", "git commit -m x --all", "git commit --all"]


def decision_with(rules: dict, value: str) -> str:
    decision = "ask"
    for pattern, action in rules.items():
        if wildcard(pattern, value):
            decision = action
    return decision


class OpenCodeRoundTwoTest(unittest.TestCase):
    def decide(self, command):
        return opencode_decision("bash", command)

    def test_every_listed_case_asks(self):
        for pattern, cases in PATTERN_CASES.items():
            for command in cases:
                with self.subTest(command=command):
                    self.assertEqual(self.decide(command), "ask", command)

    def test_each_new_entry_is_needed_so_dropping_one_fails_a_case(self):
        for pattern, cases in PATTERN_CASES.items():
            with self.subTest(pattern=pattern):
                self.assertEqual(BASH.get(pattern), "ask", pattern)
                mutated = {k: v for k, v in BASH.items() if k != pattern}
                self.assertTrue(any(decision_with(mutated, c) != "ask" for c in cases),
                                "no listed case depends on " + pattern)

    def test_the_new_asks_sit_after_the_allows_and_before_the_denies(self):
        last_allow = max(KEYS.index(k) for k in ALLOW_KEYS)
        for pattern in PATTERN_CASES:
            self.assertGreater(KEYS.index(pattern), last_allow, pattern)
            self.assertLess(KEYS.index(pattern), FIRST_DENY, pattern)

    def test_still_allowed(self):
        for command in STILL_ALLOWED_49:
            self.assertEqual(self.decide(command), "allow", command)

    def test_git_config_get_is_four_exact_keys(self):
        self.assertNotIn("git config --get *", BASH)
        self.assertEqual(sorted(k for k in ALLOW_KEYS if k.startswith("git config")), sorted(EXACT_CONFIG_GETS))
        for command in EXACT_CONFIG_GETS:
            self.assertEqual(self.decide(command), "allow", command)
        for command in CONFIG_ASKS:
            self.assertEqual(self.decide(command), "ask", command)

    def test_the_credential_and_hooks_path_denies_stay(self):
        for key in ("git config *credential*", "git config core.hooksPath*"):
            self.assertEqual(BASH[key], "deny", key)
        self.assertEqual(self.decide("git config core.hooksPath x"), "deny")
        self.assertEqual(self.decide("git config --get credential.helper"), "deny")

    def test_commit_all_is_denied_and_allow_empty_is_not(self):
        for command in ALL_COMMIT_DENY:
            self.assertEqual(self.decide(command), "deny", command)
        self.assertNotIn("git commit *--all*", BASH)
        self.assertEqual(self.decide("git commit --allow-empty -m x"), "allow")

    def test_the_template_and_this_repos_bash_blocks_are_identical(self):
        self.assertEqual(list(REPO_OPENCODE["bash"].items()), list(BASH.items()))

    def test_a_pattern_missing_from_the_repo_copy_would_be_noticed(self):
        trimmed = {k: v for k, v in REPO_OPENCODE["bash"].items() if k != "*=/*"}
        self.assertNotEqual(list(trimmed.items()), list(BASH.items()))


START_49_NEEDLES = ("`make *` runs any command", "Makefile is the trust root", "`git cat-file -p <hash>`",
                    'git show HEAD:.e"nv"', "quoted absolute paths", "`--format=/x`", "four exact keys")


class StartMdRoundTwoTest(unittest.TestCase):
    def test_start_md_documents_the_limits_and_over_prompts(self):
        flat = " ".join(START.split())
        for needle in START_49_NEEDLES:
            self.assertIn(needle, flat)
        self.assertIn("symlinks", flat)
        self.assertIn("shell indirection", flat)


# ---- Issue #44: the issue-create and issue-comment wrappers -------------------
# No new allow rule is added: `make *` already covers the wrappers, which is why
# the validation lives in the make targets and scripts. Raw `gh` writes stay
# approval-gated in both tools, and an explicit `ask` entry keeps them so after a
# later broad allow. These are configuration checks under this file's models.

WRAPPER_COMMANDS = [
    "make issue-create FILE=.scratch/x.md",
    "make issue-comment N=1 FILE=.scratch/x.md",
]
RAW_ISSUE_WRITES = [
    "gh issue create", "gh issue create --title x --body-file -", "gh issue comment 5",
    "gh issue comment 5 --body-file -", "gh issue edit 5 --title x", "gh issue close 5",
    "gh issue close 5 --reason completed", "gh issue reopen 5", "gh issue delete 5 --yes",
    "gh api repos/o/r/issues/5/labels", "gh api -X POST repos/o/r/issues", "gh api graphql",
]
CLAUDE_GH_ASKS = [
    "Bash(gh issue create *)", "Bash(gh issue comment *)", "Bash(gh issue edit *)",
    "Bash(gh issue close *)", "Bash(gh issue reopen *)", "Bash(gh issue delete *)", "Bash(gh api *)",
]
OPENCODE_GH_ASKS = [
    "gh issue create*", "gh issue comment*", "gh issue edit*", "gh issue close*",
    "gh issue reopen*", "gh issue delete*", "gh api*",
]


def claude_decision_with(extra_allow: list, tool: str, value: str) -> str:
    """The Claude Code model with extra allow rules added (a later broad allow)."""
    for decision, rules in (("deny", CLAUDE.get("deny", [])), ("ask", CLAUDE.get("ask", [])),
                            ("allow", CLAUDE.get("allow", []) + extra_allow)):
        if any(claude_matches(rule, tool, value) for rule in rules):
            return decision
    return "ask"


def opencode_decision_with(broad_allow: str, value: str) -> str:
    """The OpenCode model with a broad allow inserted right after the general `*` rule."""
    rules = list(BASH.items())
    rules.insert(1, (broad_allow, "allow"))
    decision = "ask"
    for pattern, action in rules:
        if wildcard(pattern, value):
            decision = action
    return decision


class IssueWrapperPermissionTest(unittest.TestCase):
    def test_wrapper_commands_are_allowed_in_claude_code(self):
        for command in WRAPPER_COMMANDS:
            self.assertEqual(claude_decision("Bash", command), "allow", command)

    def test_wrapper_commands_are_allowed_in_opencode(self):
        for command in WRAPPER_COMMANDS:
            self.assertEqual(opencode_decision("bash", command), "allow", command)

    def test_the_wrappers_are_covered_by_the_existing_make_rule_not_a_new_one(self):
        self.assertIn("Bash(make *)", CLAUDE["allow"])
        self.assertEqual(BASH["make *"], "allow")
        for command in WRAPPER_COMMANDS:
            self.assertEqual([r for r in CLAUDE["allow"] if claude_matches(r, "Bash", command)], ["Bash(make *)"])
            self.assertEqual([p for p, a in BASH.items() if a == "allow" and wildcard(p, command)], ["make *"])
        for rule in CLAUDE["allow"] + list(BASH):
            self.assertNotIn("issue-create", rule)
            self.assertNotIn("issue-comment", rule)

    def test_no_allow_rule_matches_a_raw_issue_write_in_claude_code(self):
        for command in RAW_ISSUE_WRITES:
            self.assertEqual([r for r in CLAUDE["allow"] if claude_matches(r, "Bash", command)], [], command)
            self.assertEqual(claude_decision("Bash", command), "ask", command)

    def test_no_allow_rule_matches_a_raw_issue_write_in_opencode(self):
        for command in RAW_ISSUE_WRITES:
            self.assertEqual([p for p, a in BASH.items() if a == "allow" and wildcard(p, command)], [], command)
            self.assertEqual(opencode_decision("bash", command), "ask", command)

    def test_claude_code_lists_the_raw_writes_under_ask(self):
        for rule in CLAUDE_GH_ASKS:
            self.assertIn(rule, CLAUDE["ask"])
            self.assertNotIn(rule, CLAUDE["allow"])
            self.assertNotIn(rule, CLAUDE["deny"])

    def test_opencode_lists_the_raw_writes_under_ask_after_the_general_rule_and_every_allow(self):
        last_allow = max(KEYS.index(k) for k in ALLOW_KEYS)
        for pattern in OPENCODE_GH_ASKS:
            self.assertEqual(BASH[pattern], "ask", pattern)
            self.assertGreater(KEYS.index(pattern), KEYS.index("*"), pattern)
            self.assertGreater(KEYS.index(pattern), last_allow, pattern)

    def test_the_asks_survive_a_later_broad_allow(self):
        for command in RAW_ISSUE_WRITES:
            for broad in ("Bash(gh *)", "Bash(gh issue *)", "Bash(*)"):
                self.assertEqual(claude_decision_with([broad], "Bash", command), "ask", (broad, command))
            for broad in ("gh *", "gh issue*", "*"):
                self.assertEqual(opencode_decision_with(broad, command), "ask", (broad, command))

    def test_the_wrappers_themselves_are_not_caught_by_those_asks(self):
        for command in WRAPPER_COMMANDS:
            self.assertEqual(claude_decision_with([], "Bash", command), "allow")
            for rule in CLAUDE["ask"]:
                self.assertFalse(claude_matches(rule, "Bash", command), (rule, command))
            for pattern in OPENCODE_GH_ASKS:
                self.assertFalse(wildcard(pattern, command), (pattern, command))

    def test_editing_and_closing_an_issue_have_no_allow_rule_in_either_tool(self):
        words = ("issue create", "issue comment", "issue edit", "issue close", "issue reopen",
                 "issue delete", "gh api", "gh *", "gh issue *", "gh issue*")
        allows = list(CLAUDE["allow"]) + [k for k in ALLOW_KEYS]
        for rule in allows:
            for word in words:
                self.assertNotIn(word, rule, rule)
        self.assertEqual(sorted(r for r in CLAUDE["allow"] if "gh issue" in r),
                         ["Bash(gh issue list *)", "Bash(gh issue view *)"])
        self.assertEqual(sorted(k for k in ALLOW_KEYS if k.startswith("gh issue")),
                         ["gh issue list*", "gh issue view*"])


# ---- Issue #63 D: this repo's own .claude/settings.json carries the kit's gh asks ----

REPO_CLAUDE = json.loads((KIT.parent / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]


def kit_gh_asks() -> list:
    return [rule for rule in CLAUDE["ask"] if rule.startswith("Bash(gh ")]


def missing_gh_asks(repo_permissions: dict) -> list:
    """The kit's `gh` ask rules that the repo copy lacks (empty list: parity)."""
    return [rule for rule in kit_gh_asks() if rule not in repo_permissions.get("ask", [])]


def repo_decision(command: str, permissions: dict) -> str:
    for decision in ("deny", "ask", "allow"):
        if any(claude_matches(rule, "Bash", command) for rule in permissions.get(decision, [])):
            return decision
    return "ask"


class RepoClaudeGhAskTest(unittest.TestCase):
    def test_the_kit_has_the_seven_gh_asks(self):
        self.assertEqual(sorted(kit_gh_asks()), sorted(CLAUDE_GH_ASKS))

    def test_every_kit_gh_ask_is_in_the_repo_copy(self):
        self.assertEqual(missing_gh_asks(REPO_CLAUDE), [])

    def test_deleting_one_entry_is_named(self):
        for rule in CLAUDE_GH_ASKS:
            with self.subTest(rule=rule):
                trimmed = dict(REPO_CLAUDE, ask=[r for r in REPO_CLAUDE["ask"] if r != rule])
                self.assertEqual(missing_gh_asks(trimmed), [rule])

    def test_no_repo_allow_rule_matches_a_raw_gh_write(self):
        for command in RAW_ISSUE_WRITES:
            with self.subTest(command=command):
                self.assertEqual([r for r in REPO_CLAUDE["allow"] if claude_matches(r, "Bash", command)], [])

    def test_a_raw_gh_issue_comment_asks_under_both_files(self):
        command = "gh issue comment 5 --body-file -"
        self.assertEqual(claude_decision("Bash", command), "ask")
        self.assertEqual(repo_decision(command, REPO_CLAUDE), "ask")
        self.assertTrue(any(claude_matches(r, "Bash", command) for r in REPO_CLAUDE["ask"]),
                        "the repo copy asks only by default, not because a rule asks")


# ---- Issue #36: deleting old permission logs asks; the read-only report stays allowed ----

PRUNE_COMMANDS = ["make permission-logs-prune DAYS=30", "make permission-logs-prune", "make permission-logs-prune DAYS=1"]
REPORT_COMMANDS = ["make permission-report", "make permission-report SINCE=2026-11-01"]


class PermissionLogsPruneAskTest(unittest.TestCase):
    def test_opencode_asks_for_prune_and_allows_the_report(self):
        for command in PRUNE_COMMANDS:
            self.assertEqual(opencode_decision("bash", command), "ask", command)
        for command in REPORT_COMMANDS:
            self.assertEqual(opencode_decision("bash", command), "allow", command)

    def test_claude_code_asks_for_prune_and_allows_the_report(self):
        self.assertIn("Bash(make permission-logs-prune*)", CLAUDE["ask"])
        self.assertNotIn("Bash(make permission-logs-prune*)", CLAUDE["allow"])
        for command in PRUNE_COMMANDS:
            self.assertEqual(claude_decision("Bash", command), "ask", command)
        for command in REPORT_COMMANDS:
            self.assertEqual(claude_decision("Bash", command), "allow", command)

    def test_the_pattern_sits_between_the_last_allow_and_the_first_deny(self):
        self.assertEqual(BASH["make permission-logs-prune*"], "ask")
        self.assertGreater(KEYS.index("make permission-logs-prune*"), max(KEYS.index(k) for k in ALLOW_KEYS))
        self.assertLess(KEYS.index("make permission-logs-prune*"), FIRST_DENY)

    def test_the_template_and_this_repos_bash_blocks_stay_identical(self):
        repo = json.loads((KIT.parent / "opencode.json").read_text(encoding="utf-8"))["permission"]["bash"]
        self.assertEqual(list(repo.items()), list(BASH.items()))
        self.assertEqual(repo["make permission-logs-prune*"], "ask")

    def test_no_allow_rule_names_the_prune_target(self):
        for rule in list(CLAUDE["allow"]) + ALLOW_KEYS:
            self.assertNotIn("permission-logs-prune", rule)


# ---- Issue #66: make's own options ask in every tool -------------------------
# A broad `make` allow keeps project targets prompt-free. Six `ask` patterns per
# text-rule tool catch a leading option, an option after the target, a `$` in a
# command-line variable, and SHELL=, .SHELLFLAGS= and MAKEFILES=. CodeBuddy's
# prefix matcher can express only the leading forms, and Antigravity's matching
# is not modeled (module docstring). Kiro states the whole set as shell globs.

MAKE_CASES = {
    "leading": ["make -f .scratch/x.mk", "make -j4 test", "make --eval=x test",
                "make -C .scratch test"],
    "later": ["make help --eval=x", "make help -s", "make test -j4"],
    "dollar": ["make help 'X=$(shell touch .scratch/m)'", "make test X=$HOME"],
    "SHELL": ["make test SHELL=touch"],
    ".SHELLFLAGS": ["make test .SHELLFLAGS=-c"],
    "MAKEFILES": ["make test MAKEFILES=.scratch/x.mk"],
}
MAKE_ASK_CASES = [case for cases in MAKE_CASES.values() for case in cases]

DOCUMENTED_CALLS = [
    "make help", "make test", "make verify", "make verify BASE=HEAD",
    "make issue-hash N=1", "make issue-dump N=1",
    "make issue-create FILE=.scratch/x.md", "make issue-comment N=1 FILE=.scratch/x.md",
    "make settings N=1", "make tier-check TIER=light", "make clean-scratch", "make sweep-due",
]

SYNTHETIC_TARGET = "kit-probe-target-66"
ANTIGRAVITY_START = (KIT / "antigravity" / "START.md").read_text(encoding="utf-8")

CLAUDE_MAKE_ASKS = {
    "Bash(make -*)": ["make -f .scratch/x.mk", "make -j4 test", "make --eval=x test"],
    "Bash(make * -*)": ["make help --eval=x", "make help -s", "make test -j4"],
    "Bash(make *$*)": ["make help 'X=$(shell touch .scratch/m)'", "make test X=$HOME"],
    "Bash(make *SHELL=*)": ["make test SHELL=touch"],
    "Bash(make *.SHELLFLAGS=*)": ["make test .SHELLFLAGS=-c"],
    "Bash(make *MAKEFILES=*)": ["make test MAKEFILES=.scratch/x.mk"],
}
CODEBUDDY_MAKE_ASKS = {
    "Bash(make -:*)": ["make -f .scratch/x.mk", "make -j4 test", "make --eval=x test"],
    "Bash(make SHELL=:*)": ["make SHELL=touch test"],
    "Bash(make .SHELLFLAGS=:*)": ["make .SHELLFLAGS=-c test"],
    "Bash(make MAKEFILES=:*)": ["make MAKEFILES=.scratch/x.mk test"],
}
KIRO_MAKE_ASKS = {
    "make -*": ["make -f .scratch/x.mk", "make -j4 test", "make --eval=x test"],
    "make * -*": ["make help --eval=x", "make help -s", "make test -j4"],
    "make *$*": ["make help 'X=$(shell touch .scratch/m)'", "make test X=$HOME"],
    "make *SHELL=*": ["make test SHELL=touch"],
    "make *.SHELLFLAGS=*": ["make test .SHELLFLAGS=-c"],
    "make *MAKEFILES=*": ["make test MAKEFILES=.scratch/x.mk"],
}


def antigravity_block() -> dict:
    """The documented `~/.gemini/antigravity-cli/settings.json` block in START.md."""
    match = re.search(r"```json\n(.*?)\n```", ANTIGRAVITY_START, flags=re.DOTALL)
    if match is None:
        raise AssertionError("antigravity/START.md has no json block")
    return json.loads(match.group(1))["permissions"]


def claude_decision_from(permissions: dict, tool: str, value: str) -> str:
    for decision in ("deny", "ask", "allow"):
        if any(claude_matches(rule, tool, value) for rule in permissions.get(decision, [])):
            return decision
    return "ask"


def codebuddy_decision_with(permissions: dict, value: str) -> str:
    for decision in ("deny", "ask", "allow"):
        if any(codebuddy_matches(rule, "Bash", value) for rule in permissions.get(decision, [])):
            return decision
    return "ask"


class MakeRulesAskTest(unittest.TestCase):
    def test_make_rules_ask_for_the_cross_tool_cases(self):
        for command in MAKE_ASK_CASES:
            with self.subTest(tool="claude", command=command):
                self.assertEqual(claude_decision("Bash", command), "ask", command)
            with self.subTest(tool="opencode", command=command):
                self.assertEqual(opencode_decision("bash", command), "ask", command)

    def test_every_claude_code_make_ask_is_present_and_never_an_allow(self):
        for rule in CLAUDE_MAKE_ASKS:
            with self.subTest(rule=rule):
                self.assertIn(rule, CLAUDE["ask"])
                self.assertNotIn(rule, CLAUDE["allow"])
                self.assertNotIn(rule, CLAUDE["deny"])

    def test_every_opencode_make_ask_is_present_and_never_an_allow(self):
        for pattern in ("make -*", "make * -*", "make *SHELL=*", "make *.SHELLFLAGS=*",
                        "make *MAKEFILES=*", "*$*", "make permission-logs-prune*"):
            with self.subTest(pattern=pattern):
                self.assertEqual(BASH.get(pattern), "ask", pattern)
        for gone in ("make *-f *", "make *--file*", "make *--makefile*", "make *--eval*"):
            self.assertNotIn(gone, BASH, gone)

    def test_dropping_a_claude_code_make_rule_fails_a_case(self):
        for rule, cases in CLAUDE_MAKE_ASKS.items():
            with self.subTest(rule=rule):
                mutated = dict(CLAUDE, ask=[r for r in CLAUDE["ask"] if r != rule])
                self.assertTrue(any(claude_decision_from(mutated, "Bash", c) == "allow" for c in cases), rule)

    def test_dropping_a_kiro_make_rule_fails_a_case(self):
        for pattern, cases in KIRO_MAKE_ASKS.items():
            with self.subTest(pattern=pattern):
                mutated = [rule for rule in KIRO_RULES if rule.get("match") != [pattern]]
                self.assertTrue(any(kiro_decision(mutated, c) == "allow" for c in cases), pattern)


class CodeBuddyMakeRulesTest(unittest.TestCase):
    def test_codebuddy_make_rules_cover_the_leading_forms(self):
        for rule in CODEBUDDY_MAKE_ASKS:
            with self.subTest(rule=rule):
                self.assertIn(rule, CODEBUDDY["ask"])
                self.assertNotIn(rule, CODEBUDDY["allow"])
                self.assertNotIn(rule, CODEBUDDY["deny"])
        for command in ("make -f .scratch/x.mk", "make -j4 test", "make --eval=x test",
                        "make SHELL=touch test", "make .SHELLFLAGS=-c test",
                        "make MAKEFILES=.scratch/x.mk test"):
            with self.subTest(command=command):
                self.assertEqual(codebuddy_decision("Bash", command), "ask", command)

    def test_the_post_target_and_dollar_cases_stay_the_documented_gap(self):
        for command in ("make help --eval=x", "make help 'X=$(shell touch .scratch/m)'"):
            with self.subTest(command=command):
                self.assertEqual(codebuddy_decision("Bash", command), "allow", command)

    def test_dropping_a_codebuddy_make_rule_fails_a_case(self):
        for rule, cases in CODEBUDDY_MAKE_ASKS.items():
            with self.subTest(rule=rule):
                mutated = dict(CODEBUDDY, ask=[r for r in CODEBUDDY["ask"] if r != rule])
                self.assertTrue(any(codebuddy_decision_with(mutated, c) == "allow" for c in cases), rule)


class KiroMakeRulesTest(unittest.TestCase):
    def test_kiro_rules_cover_the_cross_tool_cases(self):
        for command in MAKE_ASK_CASES:
            with self.subTest(command=command):
                self.assertEqual(kiro_decision(KIRO_RULES, command), "ask", command)

    def test_kiro_fragment_and_profile_agree_on_shell_rules(self):
        shell_rules = [rule for rule in KIRO_RULES if rule["capability"] == "shell"]
        self.assertEqual(shell_rules, KIRO_PROFILE_RULES)
        self.assertEqual([rule["match"] for rule in shell_rules],
                         [["make *"], ["make -*"], ["make * -*"], ["make *$*"],
                          ["make *SHELL=*"], ["make *.SHELLFLAGS=*"], ["make *MAKEFILES=*"],
                          NARROW_PUSH_DENIES])

    def test_the_parser_refuses_what_it_does_not_read(self):
        for text in ("rules: []", "other:\n  - capability: shell\n",
                     "rules:\n  - capability: shell\n    match: make *\n    effect: ask\n"):
            with self.subTest(text=text):
                self.assertRaises(ValueError, parse_kiro_rules, text)


class DocumentedMakeCallsTest(unittest.TestCase):
    def test_the_documented_calls_stay_allowed_in_every_tool(self):
        for command in DOCUMENTED_CALLS:
            with self.subTest(tool="claude", command=command):
                self.assertEqual(claude_decision("Bash", command), "allow", command)
            with self.subTest(tool="opencode", command=command):
                self.assertEqual(opencode_decision("bash", command), "allow", command)
            with self.subTest(tool="codebuddy", command=command):
                self.assertEqual(codebuddy_decision("Bash", command), "allow", command)
            with self.subTest(tool="kiro", command=command):
                self.assertEqual(kiro_decision(KIRO_RULES, command), "allow", command)

    def test_no_documented_call_matches_an_antigravity_leading_form(self):
        block = antigravity_block()
        prefixes = [rule[len("command("):-1] for rule in block["ask"]
                    if rule.startswith("command(make")]
        self.assertTrue(prefixes)
        for command in DOCUMENTED_CALLS:
            with self.subTest(command=command):
                self.assertFalse(any(command.startswith(prefix) for prefix in prefixes), command)


class MakeRulesKeepProjectTargetsAllowedTest(unittest.TestCase):
    def test_the_synthetic_target_is_absent_from_every_makefile(self):
        for path in (KIT.parent / "Makefile", KIT / "templates" / "Makefile.mk",
                     KIT / "templates" / "Makefile.github.mk"):
            with self.subTest(path=str(path)):
                self.assertNotIn(SYNTHETIC_TARGET, path.read_text(encoding="utf-8"))

    def test_make_rules_keep_project_targets_allowed(self):
        command = f"make {SYNTHETIC_TARGET}"
        self.assertEqual(claude_decision("Bash", command), "allow")
        self.assertEqual(opencode_decision("bash", command), "allow")
        self.assertEqual(codebuddy_decision("Bash", command), "allow")
        self.assertEqual(kiro_decision(KIRO_RULES, command), "allow")
        block = antigravity_block()
        self.assertIn("command(make)", block["allow"])
        prefixes = [rule[len("command("):-1] for rule in block["ask"]
                    if rule.startswith("command(make")]
        self.assertFalse(any(command.startswith(prefix) for prefix in prefixes))

    def test_options_on_that_target_still_ask_where_the_matcher_can_express_them(self):
        target = SYNTHETIC_TARGET
        leading, later, dollar = f"make -j4 {target}", f"make {target} -j4", f"make {target} X=$HOME"
        for command in (leading, later, dollar):
            with self.subTest(tool="claude", command=command):
                self.assertEqual(claude_decision("Bash", command), "ask", command)
            with self.subTest(tool="opencode", command=command):
                self.assertEqual(opencode_decision("bash", command), "ask", command)
            with self.subTest(tool="kiro", command=command):
                self.assertEqual(kiro_decision(KIRO_RULES, command), "ask", command)
        # CodeBuddy's prefix matcher expresses only the leading form; the other
        # two are the documented gap (C11).
        self.assertEqual(codebuddy_decision("Bash", leading), "ask")
        self.assertEqual(codebuddy_decision("Bash", later), "allow")
        self.assertEqual(codebuddy_decision("Bash", dollar), "allow")


class AntigravityDocumentedBlockTest(unittest.TestCase):
    def test_the_block_has_the_make_allow_and_the_four_leading_asks(self):
        block = antigravity_block()
        self.assertIn("command(make)", block["allow"])
        for rule in ("command(make -)", "command(make SHELL=)", "command(make .SHELLFLAGS=)",
                     "command(make MAKEFILES=)"):
            with self.subTest(rule=rule):
                self.assertIn(rule, block["ask"])
                self.assertNotIn(rule, block["allow"])
                self.assertNotIn(rule, block["deny"])

    def test_the_start_file_marks_the_leading_forms_as_unproved(self):
        flat = " ".join(ANTIGRAVITY_START.split())
        self.assertIn("The leading forms are an attempt until the C10 check measures them", flat)
        self.assertIn("A post-target option runs without a prompt", flat)


class MakeDocumentationTest(unittest.TestCase):
    def flat(self, *parts):
        return " ".join(KIT.joinpath(*parts).read_text(encoding="utf-8").split())

    def test_claude_code_states_what_asks(self):
        text = self.flat("claude-code", "START.md")
        for rule in ("Bash(make -*)", "Bash(make * -*)", "Bash(make *$*)", "Bash(make *SHELL=*)",
                     "Bash(make *.SHELLFLAGS=*)", "Bash(make *MAKEFILES=*)"):
            self.assertIn(rule, text)

    def test_opencode_corrects_the_old_claim(self):
        text = self.flat("opencode", "START.md")
        self.assertIn("`make -*` and `make * -*` ask", text)
        self.assertIn("abbreviated options and clusters", text)
        self.assertNotIn("abbreviated options (`--fi`), clusters (`-sf`) and project variables stay open", text)

    def test_codebuddy_states_the_leading_forms_and_the_gap(self):
        text = self.flat("codebuddy", "START.md")
        for rule in ("Bash(make -:*)", "Bash(make SHELL=:*)", "Bash(make .SHELLFLAGS=:*)",
                     "Bash(make MAKEFILES=:*)"):
            self.assertIn(rule, text)
        self.assertIn("A prefix cannot match an option after the target or a `$` mid-command", text)

    def test_kiro_permissions_md_names_the_three_limits_and_the_merge(self):
        text = self.flat("kiro", "PERMISSIONS.md")
        for needle in ("Kiro Web has no `permissions.yaml`",
                       "An untrusted workspace asks before every shell command",
                       "applies only when it is the session agent",
                       "Never copy the fragment over either file"):
            self.assertIn(needle, text)


# ---- Issue #257: push permissions in every tool layer ---------------------------
# Claude Code, OpenCode and Kiro share one list of narrow push denies (wildcard
# globs); CodeBuddy has prefix denies; Antigravity's documented block has
# token-prefix denies. Same models and limits as above: they read the rules and
# never run the tools, so the live checks are the human task of #257.

NARROW_PUSH_DENIES = [
    "git push *--force*", "git push -f *", "git push * -f *", "git push *+*", "git push *--delete*",
    "git push -d *", "git push * -d *", "git push *--mirror*", "git push *--all*", "git push *--tags*",
    "git push *--follow-tags*", "git push *:*", "git push * main *",
]
PUSH_REFUSED_EVERYWHERE = [
    "git push --force origin issue-12-x", "git push -f origin issue-12-x", "git push --delete origin issue-12-x",
    "git push --tags origin issue-12-x", "git push origin main", "git push -u origin main",
]
PUSH_REFUSED_GLOB_LAYERS = PUSH_REFUSED_EVERYWHERE + [
    "git push -u origin issue-12-x --force", "git push -u origin issue-12-x -f", "git push origin +issue-12-x",
    "git push -d origin issue-12-x", "git push --mirror origin", "git push --all origin",
    "git push --follow-tags origin issue-12-x", "git push origin issue-12-x:main", "git push origin :issue-12-x",
    "git push --force-with-lease origin issue-12-x", "git push -u origin issue-12-x main",
]
PUSH_NOT_REFUSED = ["git push -u origin issue-12-maintain-docs", "git push -u origin issue-12-x",
                    "git push -u origin issue-12-f", "git push -u origin issue-12-d"]


def antigravity_decision(block: dict, command: str) -> str:
    """Antigravity: a `command(<prefix>)` rule matches when the command's tokens start with
    the prefix's tokens; deny wins over ask and allow. An unmatched command asks."""
    words = command.split()
    for decision in ("deny", "ask", "allow"):
        for rule in block.get(decision, []):
            if rule.startswith("command(") and rule.endswith(")"):
                prefix = rule[len("command("):-1].split()
                if words[:len(prefix)] == prefix:
                    return decision
    return "ask"


class PushPermissionsTest(unittest.TestCase):
    def test_push_to_main_is_denied_in_every_modeled_layer(self):
        command = "git push origin main"
        self.assertEqual(claude_decision("Bash", command), "deny")
        self.assertEqual(codebuddy_decision("Bash", command), "deny")
        self.assertEqual(opencode_decision("bash", command), "deny")
        self.assertEqual(kiro_decision(KIRO_RULES, command), "deny")
        self.assertEqual(antigravity_decision(antigravity_block(), command), "deny")

    def test_issue_branch_push_is_allowed_or_asks(self):
        command = "git push -u origin issue-12-maintain-docs"
        self.assertEqual(claude_decision("Bash", command), "allow")
        self.assertEqual(codebuddy_decision("Bash", command), "allow")
        self.assertEqual(opencode_decision("bash", command), "ask")
        self.assertEqual(kiro_decision(KIRO_RULES, command), "ask")
        self.assertEqual(antigravity_decision(antigravity_block(), command), "ask")

    def test_claude_branch_push_is_allowed_where_the_guard_runs(self):
        command = "git push -u origin claude/x-1"
        self.assertEqual(claude_decision("Bash", command), "allow")
        self.assertEqual(codebuddy_decision("Bash", command), "allow")

    def test_force_push_is_denied_in_every_layer(self):
        command = "git push --force origin issue-12-x"
        self.assertEqual(claude_decision("Bash", command), "deny")
        self.assertEqual(codebuddy_decision("Bash", command), "deny")
        self.assertEqual(opencode_decision("bash", command), "deny")
        self.assertEqual(kiro_decision(KIRO_RULES, command), "deny")
        self.assertEqual(antigravity_decision(antigravity_block(), command), "deny")

    def test_refused_forms_in_the_prefix_layers(self):
        for command in PUSH_REFUSED_EVERYWHERE:
            with self.subTest(command=command):
                self.assertEqual(codebuddy_decision("Bash", command), "deny", command)
                self.assertEqual(antigravity_decision(antigravity_block(), command), "deny", command)

    def test_refused_forms_in_the_glob_layers(self):
        for command in PUSH_REFUSED_GLOB_LAYERS:
            with self.subTest(command=command):
                self.assertEqual(claude_decision("Bash", command), "deny", command)
                self.assertEqual(opencode_decision("bash", command), "deny", command)
                self.assertEqual(kiro_decision(KIRO_RULES, command), "deny", command)

    def test_a_slug_with_main_f_or_d_is_not_denied(self):
        for command in PUSH_NOT_REFUSED:
            with self.subTest(command=command):
                self.assertNotEqual(claude_decision("Bash", command), "deny", command)
                self.assertNotEqual(codebuddy_decision("Bash", command), "deny", command)
                self.assertNotEqual(opencode_decision("bash", command), "deny", command)
                self.assertNotEqual(kiro_decision(KIRO_RULES, command), "deny", command)
                self.assertNotEqual(antigravity_decision(antigravity_block(), command), "deny", command)

    def test_other_pushes_ask_not_allow(self):
        for command in ("git push origin feature", "git push", "git push origin issue-12-x"):
            with self.subTest(command=command):
                self.assertEqual(claude_decision("Bash", command), "ask", command)
                self.assertEqual(codebuddy_decision("Bash", command), "ask", command)
                self.assertEqual(opencode_decision("bash", command), "ask", command)
                self.assertEqual(kiro_decision(KIRO_RULES, command), "ask", command)

    def test_the_same_narrow_denies_in_the_glob_layers(self):
        for rule in NARROW_PUSH_DENIES:
            with self.subTest(rule=rule):
                self.assertIn(f"Bash({rule})", CLAUDE["deny"])
                self.assertEqual(BASH[rule], "deny")
        self.assertNotIn("Bash(git push *)", CLAUDE["deny"])
        self.assertNotIn("git push*", BASH)
        self.assertEqual([r for r in CLAUDE["allow"] if r.startswith("Bash(git push")],
                         ["Bash(git push -u origin issue-*)", "Bash(git push -u origin claude/*)"])

    def test_opencode_push_ask_sits_before_the_denies(self):
        self.assertEqual(BASH["git push -u origin issue-*"], "ask")
        self.assertLess(KEYS.index("git push -u origin issue-*"), FIRST_DENY)
        self.assertEqual([k for k in KEYS if k.startswith("git push") and BASH[k] != "deny"],
                         ["git push -u origin issue-*"])
        for command in ("git push $X", "git push; ls", "git push origin x && ls", "git push `x`"):
            with self.subTest(command=command):
                self.assertEqual(opencode_decision("bash", command), "deny", command)

    def test_antigravity_block_asks_for_push(self):
        block = antigravity_block()
        self.assertIn("command(git push)", block["ask"])
        self.assertNotIn("command(git push)", block["deny"])
        for rule in ("command(git push --force)", "command(git push -f)", "command(git push --delete)",
                     "command(git push --tags)", "command(git push origin main)"):
            self.assertIn(rule, block["deny"])


# ---- Issue #226: one edit class list for every layer ------------------------------

def antigravity_target_matches(target: str, path: str) -> bool:
    target = target.lstrip("/")
    path = path.lstrip("/")
    if path == target or path.startswith(target.rstrip("/") + "/"):
        return True
    if "*" in target or "?" in target:
        return path_matches(target, path)
    return False


def antigravity_edit_decision(block: dict, path: str) -> str:
    """Antigravity: write_file rules, plus read_file denies (a read deny also denies writes);
    a folder target grants its tree; deny > ask > allow; no match asks."""
    for decision in ("deny", "ask", "allow"):
        for rule in block.get(decision, []):
            if rule.startswith("write_file(") or (decision == "deny" and rule.startswith("read_file(")):
                target = rule[rule.index("(") + 1:-1]
                if antigravity_target_matches(target, path):
                    return decision
    return "ask"


def repo_opencode_edit_decision(permission: dict, value: str) -> str:
    decision = "ask"
    for pattern, action in permission["edit"].items():
        if wildcard(pattern, value):
            decision = action
    return decision


def claude_edit_rules(permissions: dict) -> list:
    return [(rule, decision) for decision in ("allow", "ask", "deny")
            for rule in permissions.get(decision, [])
            if rule.startswith(("Edit(", "Write("))]


def antigravity_edit_rules(block: dict) -> list:
    return [(rule, decision) for decision in ("allow", "ask", "deny")
            for rule in block.get(decision, [])
            if rule.startswith(("write_file(", "read_file("))]


def kiro_edit_rules(rules: list) -> list:
    return [(f"fs_write: {', '.join(rule['match'])}", rule["effect"])
            for rule in rules if rule["capability"] == "fs_write"]


def parse_permissions_page(text: str) -> dict:
    sections, current = {}, None
    for line in text.splitlines():
        if line.startswith("### "):
            current = line[4:].strip()
            sections[current] = []
        elif current is not None and line.startswith("| `"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) != 3:
                raise AssertionError(f"malformed permissions row: {line!r}")
            rule = cells[0]
            if not (rule.startswith("`") and rule.endswith("`")):
                raise AssertionError(f"rule cell is not one code span: {line!r}")
            sections[current].append((rule[1:-1], cells[1], cells[2]))
    return sections


PERMISSIONS_PAGE = (KIT / "permissions.md").read_text(encoding="utf-8")


class PermissionsInventoryTest(unittest.TestCase):
    """C1: permissions.md lists every edit-class rule in each named file, no more, no fewer."""

    def expected_sections(self) -> dict:
        return {
            "Claude Code template": claude_edit_rules(CLAUDE),
            "This repo's Claude Code copy": claude_edit_rules(REPO_CLAUDE),
            "OpenCode template": list(OPENCODE["edit"].items()),
            "This repo's OpenCode copy": list(REPO_OPENCODE["edit"].items()),
            "CodeBuddy template": claude_edit_rules(CODEBUDDY),
            "Kiro fragment": kiro_edit_rules(KIRO_RULES),
            "Antigravity documented global block": antigravity_edit_rules(antigravity_block()),
        }

    def test_the_inventory_lists_every_edit_rule_per_layer(self):
        sections = parse_permissions_page(PERMISSIONS_PAGE)
        expected = self.expected_sections()
        self.assertEqual(set(sections), set(expected))
        for name, rules in expected.items():
            with self.subTest(layer=name):
                rows = sections[name]
                self.assertEqual(len(rows), len(rules), name)
                self.assertEqual(len({rule for rule, _, _ in rows}), len(rows), "duplicate row")
                self.assertEqual(sorted((rule, cls.split(":", 1)[0]) for rule, cls, _ in rows),
                                 sorted(rules), name)
                for rule, decision in rules:
                    row = next(row for row in rows if row[0] == rule)
                    self.assertTrue(row[1].startswith(decision + ":"), (rule, row[1]))
                    self.assertTrue(row[2].strip(), f"missing why for {rule}")

    def test_the_inventory_sections_name_the_seven_named_files(self):
        sections = parse_permissions_page(PERMISSIONS_PAGE)
        self.assertEqual(len(sections), 7)
        for name, source in (
                ("Claude Code template", "agent-kit/claude-code/settings.json"),
                ("This repo's Claude Code copy", ".claude/settings.json"),
                ("OpenCode template", "agent-kit/opencode/opencode.json"),
                ("This repo's OpenCode copy", "opencode.json"),
                ("CodeBuddy template", "agent-kit/codebuddy/settings.json"),
                ("Kiro fragment", "agent-kit/kiro/permissions.yaml"),
                ("Antigravity documented global block", "agent-kit/antigravity/START.md")):
            start = PERMISSIONS_PAGE.index(f"### {name}")
            block = PERMISSIONS_PAGE[start:start + 400]
            self.assertIn(f"`{source}`", block, name)

    def test_removing_a_row_from_the_page_is_noticed(self):
        trimmed = "\n".join(line for line in PERMISSIONS_PAGE.splitlines()
                            if not line.startswith("| `Edit(/AGENTS.md)`"))
        sections = parse_permissions_page(trimmed)
        rows = sections["Claude Code template"]
        self.assertNotIn("Edit(/AGENTS.md)", [rule for rule, _, _ in rows])
        self.assertNotEqual(sorted((rule, cls.split(":", 1)[0]) for rule, cls, _ in rows),
                            sorted(claude_edit_rules(CLAUDE)))


class RefusedEditClassTest(unittest.TestCase):
    """C6: named cases. Editing each protected path asks; each deny keeps refusing."""

    def all_decisions(self, template_path: str, repo_path: str) -> dict:
        return {
            "claude-template": claude_decision("Edit", template_path),
            "claude-repo": claude_decision_from(REPO_CLAUDE, "Edit", repo_path),
            "codebuddy": codebuddy_decision("Edit", template_path),
            "opencode-template": opencode_decision("edit", template_path),
            "opencode-repo": repo_opencode_edit_decision(REPO_OPENCODE, repo_path),
            "kiro": kiro_fs_decision(KIRO_RULES, template_path),
            "antigravity": antigravity_edit_decision(antigravity_block(), template_path),
        }

    def test_editing_agents_md_asks(self):
        self.assertEqual(set(self.all_decisions("AGENTS.md", "AGENTS.md").values()), {"ask"})
        self.assertIn("Edit(/AGENTS.md)", CLAUDE["ask"])
        self.assertIn("Edit(/AGENTS.md)", REPO_CLAUDE["ask"])
        self.assertIn("Edit(AGENTS.md)", CODEBUDDY["ask"])
        self.assertEqual(OPENCODE["edit"]["AGENTS.md"], "ask")
        self.assertEqual(REPO_OPENCODE["edit"]["AGENTS.md"], "ask")
        self.assertIn("AGENTS.md", [g for rule in KIRO_RULES
                                    if rule["capability"] == "fs_write" and rule["effect"] == "ask"
                                    for g in rule["match"]])
        self.assertIn("write_file(AGENTS.md)", antigravity_block()["ask"])

    def test_editing_agent_kit_conf_asks(self):
        self.assertEqual(set(self.all_decisions("agent-kit.conf", "agent-kit.conf").values()), {"ask"})
        self.assertIn("Edit(/agent-kit.conf)", CLAUDE["ask"])
        self.assertIn("Edit(/agent-kit.conf)", REPO_CLAUDE["ask"])
        self.assertIn("Edit(agent-kit.conf)", CODEBUDDY["ask"])
        self.assertEqual(OPENCODE["edit"]["agent-kit.conf"], "ask")
        self.assertEqual(REPO_OPENCODE["edit"]["agent-kit.conf"], "ask")
        self.assertIn("agent-kit.conf", [g for rule in KIRO_RULES
                                         if rule["capability"] == "fs_write" and rule["effect"] == "ask"
                                         for g in rule["match"]])
        self.assertIn("write_file(agent-kit.conf)", antigravity_block()["ask"])

    def test_editing_specs_asks(self):
        self.assertEqual(set(self.all_decisions("_docs/specs.md", "_docs/specs.md").values()), {"ask"})
        self.assertIn("Edit(/_docs/specs.md)", CLAUDE["ask"])
        self.assertIn("Edit(/_docs/specs.md)", REPO_CLAUDE["ask"])
        self.assertIn("Edit(_docs/specs.md)", CODEBUDDY["ask"])
        self.assertEqual(OPENCODE["edit"]["_docs/specs.md"], "ask")
        self.assertEqual(REPO_OPENCODE["edit"]["_docs/specs.md"], "ask")
        self.assertIn("_docs/specs.md", [g for rule in KIRO_RULES
                                         if rule["capability"] == "fs_write" and rule["effect"] == "ask"
                                         for g in rule["match"]])
        self.assertIn("write_file(_docs/specs.md)", antigravity_block()["ask"])

    def test_editing_a_role_file_asks(self):
        decisions = self.all_decisions("_docs/agent-kit/team/pm.md", "agent-kit/team/pm.md")
        self.assertEqual(set(decisions.values()), {"ask"}, decisions)
        self.assertIn("Edit(/_docs/agent-kit/team/**)", CLAUDE["ask"])
        self.assertIn("Edit(/agent-kit/team/**)", REPO_CLAUDE["ask"])
        self.assertIn("Edit(_docs/agent-kit/team/**)", CODEBUDDY["ask"])
        self.assertEqual(OPENCODE["edit"]["_docs/agent-kit/*"], "ask")
        self.assertEqual(REPO_OPENCODE["edit"]["agent-kit/*"], "ask")
        self.assertIn("_docs/agent-kit/team/**", [g for rule in KIRO_RULES
                                                  if rule["capability"] == "fs_write"
                                                  and rule["effect"] == "ask"
                                                  for g in rule["match"]])

    def test_editing_verify_sh_asks(self):
        decisions = self.all_decisions("_docs/agent-kit/scripts/verify.sh",
                                       "agent-kit/scripts/verify.sh")
        self.assertEqual(set(decisions.values()), {"ask"}, decisions)
        self.assertIn("Edit(/_docs/agent-kit/scripts/**)", CLAUDE["ask"])
        self.assertIn("Edit(/agent-kit/scripts/**)", REPO_CLAUDE["ask"])
        self.assertIn("Edit(_docs/agent-kit/scripts/**)", CODEBUDDY["ask"])
        self.assertEqual(OPENCODE["edit"]["_docs/agent-kit/*"], "ask")
        self.assertEqual(REPO_OPENCODE["edit"]["agent-kit/*"], "ask")
        self.assertIn("_docs/agent-kit/scripts/**",
                      [g for rule in KIRO_RULES
                       if rule["capability"] == "fs_write" and rule["effect"] == "ask"
                       for g in rule["match"]])

    def test_editing_a_tool_settings_file_asks(self):
        for path in ("opencode.json", ".claude/settings.json", ".codebuddy/settings.json",
                     ".kiro/agents/kit.json", ".githooks/pre-commit"):
            with self.subTest(path=path):
                decisions = self.all_decisions(path, path)
                self.assertEqual(set(decisions.values()), {"ask"}, decisions)
        block = antigravity_block()
        for rule in ("Edit(/opencode.json)", "Edit(/.claude/**)", "Edit(/.codebuddy/**)",
                     "Edit(/.kiro/**)", "Edit(/.githooks/**)"):
            self.assertIn(rule, CLAUDE["ask"])
        for rule in ("Edit(opencode.json)", "Edit(.claude/**)", "Edit(.codebuddy/**)",
                     "Edit(.kiro/**)", "Edit(.githooks/**)"):
            self.assertIn(rule, CODEBUDDY["ask"])
        for key in ("opencode.json", ".claude/*", ".codebuddy/*", ".kiro/*", ".githooks/*"):
            self.assertEqual(OPENCODE["edit"][key], "ask", key)
            self.assertEqual(REPO_OPENCODE["edit"][key], "ask", key)
        for glob in ("opencode.json", ".claude/**", ".codebuddy/**", ".kiro/**", ".githooks/**"):
            self.assertIn(glob, [g for rule in KIRO_RULES
                                 if rule["capability"] == "fs_write" and rule["effect"] == "ask"
                                 for g in rule["match"]])
        for rule in ("write_file(opencode.json)", "write_file(.claude)", "write_file(.codebuddy)",
                     "write_file(.kiro)", "write_file(.githooks)"):
            self.assertIn(rule, block["ask"])

    def test_editing_a_dotenv_file_is_refused(self):
        block = antigravity_block()
        for name in ENV_DENIED:
            with self.subTest(name=name):
                self.assertEqual(claude_decision("Edit", name), "deny")
                self.assertEqual(codebuddy_decision("Edit", name), "deny")
                self.assertEqual(opencode_decision("edit", name), "deny")
                self.assertEqual(repo_opencode_edit_decision(REPO_OPENCODE, name), "deny")
                self.assertEqual(antigravity_edit_decision(block, name), "deny")
        self.assertIn("read_file(.env)", block["deny"])
        self.assertIn("*.env", OPENCODE["edit"])
        self.assertIn("*.env", REPO_OPENCODE["edit"])
        for rule in EDIT_DENY_RULES:
            self.assertIn(rule, CLAUDE["deny"])
            self.assertIn(rule, CODEBUDDY["deny"])
        # Recorded gaps: this repo's Claude Code copy has no Edit deny, Kiro ships no fs_write deny.
        self.assertEqual(claude_decision_from(REPO_CLAUDE, "Edit", ".env"), "ask")
        self.assertEqual(kiro_fs_decision(KIRO_RULES, ".env"), "ask")
        gaps = PERMISSIONS_PAGE.split("## Gaps", 1)[1]
        self.assertIn("no `Edit(.env)` deny", gaps)
        self.assertIn("Kiro ships no `fs_write` deny", gaps)

    def test_editing_in_the_dev_container_is_refused(self):
        path = ".devcontainer/devcontainer.json"
        self.assertEqual(claude_decision_from(REPO_CLAUDE, "Edit", path), "deny")
        self.assertEqual(repo_opencode_edit_decision(REPO_OPENCODE, path), "deny")
        self.assertIn("Edit(/.devcontainer/**)", REPO_CLAUDE["deny"])
        self.assertEqual(REPO_OPENCODE["edit"][".devcontainer/*"], "deny")

    def test_editing_the_push_check_is_refused(self):
        path = "agent-kit/environments/local-sandbox/pre-push"
        self.assertEqual(claude_decision_from(REPO_CLAUDE, "Edit", path), "deny")
        self.assertEqual(repo_opencode_edit_decision(REPO_OPENCODE, path), "deny")
        self.assertIn(f"Edit(/{path})", REPO_CLAUDE["deny"])
        self.assertEqual(REPO_OPENCODE["edit"][path], "deny")


FOLDER_SAMPLE_PATHS = {
    "scratch": [".scratch/x.txt", ".scratch/sub/y.py"],
    "records": ["_docs/records/x.md", "_session-summaries/x.md"],
    "tests": ["tests/test_x.py", "e2e/flow.py"],
    "release prose": ["_docs/agent-kit/README.md", "_docs/agent-kit/CHANGELOG.md",
                      "_docs/agent-kit/releasing.md"],
    "config": ["AGENTS.md", "CLAUDE.md", "agent-kit.conf", "_docs/specs.md", "Makefile"],
    "settings": [".claude/settings.json", "opencode.json", ".opencode/x", ".codebuddy/x",
                 ".kiro/x", ".agents/x", ".githooks/pre-commit", ".github/workflows/ci.yml"],
    "kit": ["_docs/agent-kit/team/pm.md", "_docs/agent-kit/process.md",
            "_docs/agent-kit/procedures/verify.md", "_docs/agent-kit/templates/task-template.md",
            "_docs/agent-kit/environments.md", "_docs/agent-kit/scripts/verify.sh",
            "_docs/agent-kit/claude-code/settings.json"],
}
TEST_GLOB_SAMPLES = ["test_root.py", "src/test_x.py", "pkg/widget_test.py", "conftest.py",
                     "widget.test.ts", "app.spec.js"]
EXPECTED_EFFECT = {"scratch": "allow", "records": "allow", "tests": "allow",
                   "release prose": "allow", "config": "ask", "settings": "ask", "kit": "ask"}
REPO_PATH_CLASSES = ("release prose", "kit")


def repo_path(cls: str, path: str) -> str:
    if cls in REPO_PATH_CLASSES and path.startswith("_docs/agent-kit/"):
        return "agent-kit/" + path[len("_docs/agent-kit/"):]
    return path


def normalize_kit_path(path: str) -> str:
    if path.startswith("_docs/agent-kit/"):
        return "agent-kit/" + path[len("_docs/agent-kit/"):]
    return path


def to_template_kit_path(path: str) -> str:
    if path.startswith("agent-kit/"):
        return "_docs/" + path
    return path


class EditClassParityTest(unittest.TestCase):
    """C7: every layer carries the same classes in its own syntax; no layer widens or drops one."""

    def check_classes(self, decide):
        for cls, paths in FOLDER_SAMPLE_PATHS.items():
            for path in paths:
                with self.subTest(cls=cls, path=path):
                    self.assertEqual(decide(path), EXPECTED_EFFECT[cls], (cls, path))

    def test_claude_code_template_carries_every_class(self):
        self.check_classes(lambda path: claude_decision("Edit", path))
        for path in TEST_GLOB_SAMPLES:
            with self.subTest(path=path):
                self.assertEqual(claude_decision("Edit", path), "allow")
        for name in ENV_DENIED:
            self.assertEqual(claude_decision("Edit", name), "deny")

    def test_claude_code_repo_copy_carries_every_class(self):
        self.check_classes(lambda path: claude_decision_from(REPO_CLAUDE, "Edit",
                                                             repo_path(self._cls(path), path)))
        for path in TEST_GLOB_SAMPLES:
            self.assertEqual(claude_decision_from(REPO_CLAUDE, "Edit", path), "allow")
        for name in ENV_DENIED:
            self.assertEqual(claude_decision_from(REPO_CLAUDE, "Edit", name), "ask")

    def _cls(self, path):
        for cls, paths in FOLDER_SAMPLE_PATHS.items():
            if path in paths:
                return cls
        raise KeyError(path)

    def test_opencode_template_carries_every_class(self):
        self.check_classes(lambda path: opencode_decision("edit", path))
        for path in TEST_GLOB_SAMPLES:
            self.assertEqual(opencode_decision("edit", path), "allow", path)
        for name in ENV_DENIED:
            self.assertEqual(opencode_decision("edit", name), "deny")

    def test_opencode_repo_copy_carries_every_class(self):
        self.check_classes(lambda path: repo_opencode_edit_decision(
            REPO_OPENCODE, repo_path(self._cls(path), path)))
        for path in TEST_GLOB_SAMPLES:
            self.assertEqual(repo_opencode_edit_decision(REPO_OPENCODE, path), "allow")
        for name in ENV_DENIED:
            self.assertEqual(repo_opencode_edit_decision(REPO_OPENCODE, name), "deny")

    def test_codebuddy_carries_every_class(self):
        self.check_classes(lambda path: codebuddy_decision("Edit", path))
        for path in TEST_GLOB_SAMPLES:
            self.assertEqual(codebuddy_decision("Edit", path), "allow", path)
        for name in ENV_DENIED:
            self.assertEqual(codebuddy_decision("Edit", name), "deny")

    def test_kiro_fragment_carries_every_class_with_the_dotenv_gap(self):
        self.check_classes(lambda path: kiro_fs_decision(KIRO_RULES, path))
        for path in TEST_GLOB_SAMPLES:
            self.assertEqual(kiro_fs_decision(KIRO_RULES, path), "allow", path)
        for name in ENV_DENIED:
            self.assertEqual(kiro_fs_decision(KIRO_RULES, name), "ask", name)

    def test_antigravity_carries_every_class_it_can_express(self):
        block = antigravity_block()
        self.check_classes(lambda path: antigravity_edit_decision(block, path))
        for path in TEST_GLOB_SAMPLES:
            self.assertEqual(antigravity_edit_decision(block, path), "ask", path)
        for name in ENV_DENIED:
            self.assertEqual(antigravity_edit_decision(block, name), "deny", name)
        for rule in block["allow"] + block["ask"]:
            if rule.startswith("write_file("):
                self.assertNotIn("*", rule, rule)

    def test_claude_template_and_repo_copy_differ_only_in_kit_path_and_recorded_gaps(self):
        template = set(claude_edit_rules(CLAUDE))
        repo = set()
        for rule, decision in claude_edit_rules(REPO_CLAUDE):
            if rule.startswith("Edit(/"):
                inner = rule[len("Edit(/"):-1]
                rule = f"Edit(/{to_template_kit_path(inner)})"
            repo.add((rule, decision))
        self.assertEqual(repo - template,
                         {("Edit(/.devcontainer/**)", "deny"),
                          ("Edit(/_docs/agent-kit/environments/local-sandbox/pre-push)", "deny")})
        self.assertEqual(template - repo, {(rule, "deny") for rule in EDIT_DENY_RULES})

    def test_opencode_template_and_repo_copy_differ_only_in_kit_path_and_repo_denies(self):
        normalized = {normalize_kit_path(key): action for key, action in OPENCODE["edit"].items()}
        repo_edit = dict(REPO_OPENCODE["edit"])
        self.assertEqual(repo_edit.pop(".devcontainer/*"), "deny")
        self.assertEqual(repo_edit.pop("agent-kit/environments/local-sandbox/pre-push"), "deny")
        self.assertEqual(repo_edit, normalized)


if __name__ == "__main__":
    unittest.main()
