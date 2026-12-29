"""The pull request flow in process.md, blueprints.md and the changelog (issue #239).

Opening the session branch's pull request and readying it are mechanical steps (C1); the
`gate` stop kind keeps a merge, a label and a waiver (C1, C6); Commits and pushes says who
pushes (C2), when the draft is readied (C5), what is refused (C6), how a records-only pull
request is readied (C7) and what CI does (C8); blueprints.md and the changelog name the
target (C9). These are reading checks: each pins a phrase a reader relies on.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "agent-kit"


def flat(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def section(text: str, heading: str) -> str:
    """The text of a `## ` or `### ` section, up to the next heading of any level."""
    match = re.search(r"(?m)^#{2,3} " + re.escape(heading) + r"\n(.*?)(?=^#{1,3} |\Z)", text, re.S)
    if not match:
        raise AssertionError(f"no section {heading!r}")
    return " ".join(match.group(1).split())


PROCESS = (KIT / "process.md").read_text(encoding="utf-8")
DECISION_POINTS = section(PROCESS, "Decision points")
COMMITS = section(PROCESS, "Commits and pushes")
LIFECYCLE = section(PROCESS, "Lifecycle")


class DecisionPointsTest(unittest.TestCase):
    def test_opening_and_readying_are_mechanical_steps(self):  # C1
        mechanical = re.search(r"Mechanical steps \((.*?)\) are not decision points and never ask", DECISION_POINTS)
        self.assertIsNotNone(mechanical)
        for phrase in ("posting a comment", "running a check", "opening the session branch's pull request",
                       "readying it"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, mechanical.group(1))
        self.assertIn("Opening or readying a pull request is never logged in the ledger and never asked.",
                      DECISION_POINTS)

    def test_the_gate_kind_keeps_merge_label_and_waiver(self):  # C1, C6
        # #242 C1: each case named, with the merge of the default branch left out (C5).
        self.assertIn("- `gate`: a label; a push to `main` or a merge of a pull request into it (the human's only); a "
                      "merge of any branch but the default one into the issue's branch; a push other than the issue's "
                      "own branch under the project's push opt-in; a waiver; an override.", DECISION_POINTS)
        self.assertNotIn("`gate`: a label, a merge,", DECISION_POINTS)

    def test_the_narrowed_stop_kinds_and_the_rule(self):  # #242 C1
        for phrase in ("A point whose effect git can roll back on a branch other than the default branch is a continue "
                       "point. A point whose effect a revert doesn't undo is a stop point",
                       "- `protected`: a change or commit that touches a live path, `AGENTS.md` included.",
                       "- `scope`: a change of what the issue delivers, such as new behaviour or a dropped criterion.",
                       "- `amend`: amending an approved criterion (Approved text)."):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, DECISION_POINTS)

    def test_doc_paths_and_live_paths(self):  # #242 C2
        part = DECISION_POINTS.split("**Doc paths and live paths.**", 1)[1].split("**Stop kinds**", 1)[0]
        doc, live = part.split("Every other protected path is live:", 1)
        for path in ("the `.md` files directly in the kit folder", "`procedures/`", "`team/`", "`templates/`"):
            with self.subTest(doc=path):
                self.assertIn(path, doc)
        for path in ("`scripts/`", "`githooks/`", "`environments/`", "`claude-code/`", "`opencode/`", "`codebuddy/`",
                     "`antigravity/`", "`kiro/`", "with any `.md` file inside them", "`agent-kit.conf`", "`AGENTS.md`",
                     "`CLAUDE.md`", "`Makefile`", "the tool settings",
                     "the repo-root paths the pre-commit dispatcher guards"):
            with self.subTest(live=path):
                self.assertIn(path, live)
                self.assertNotIn(path, doc)

    def test_the_guard_passes_logged_doc_commits_and_merges_of_main(self):  # #258 C7, C8
        for phrase in ("the target of `origin/HEAD`, and always `main` and `master`; a detached HEAD counts as the "
                       "default branch",
                       "the `commit-msg` hook with `scripts/check-commit-msg.sh`, which without `HUMAN_APPROVED=1` lets a "
                       "protected path pass only in a merge as above, or as a doc path on an issue branch whose trailer "
                       "names an open `docs` or `files` point or rework item in the ledger the commit holds, and refuses "
                       "whatever it can't check",
                       "a `docs` or `files` point that names a live path",
                       "the hook proves a doc change was logged, not approved"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, DECISION_POINTS)

    def test_the_interim_text_is_gone(self):  # #258 C8
        for name in ("process.md", "CHANGELOG.md", "team/software-engineer.md"):
            text = flat(KIT / name)
            for gone in ("Until #258", "until #258", "still waits for the human's approval before it is made"):
                with self.subTest(name=name, gone=gone):
                    self.assertNotIn(gone, text)
        self.assertNotIn("#258", flat(KIT / "process.md"))
        self.assertEqual(flat(KIT / "CHANGELOG.md").count("#258"), 1)

    def test_the_other_docs_name_both_exceptions(self):  # #258 C7
        phrases = {
            "team/software-engineer.md": "Two exceptions, on an issue branch (`process.md`, Decision points): kit docs "
                                         "alone, with the `Decision:` trailer of an open `docs` or `files` point; and a "
                                         "merge of the default branch without a live file you resolved.",
            "procedures/asking-the-human.md": "committing a protected file, unless `process.md`, Decision points, lets "
                                              "it pass",
            "procedures/formats.md": "a live path is refused for `docs` and `files`",
            "blueprints.md": "Fast-forward merges, cherry-pick and rebase are not gated",
            "setup.md": "`.githooks/` includes `pre-merge-commit` and `commit-msg`",
            "environments.md": "after your approval (two exceptions: `process.md`, Decision points)",
            "templates/AGENTS.md.template": "without human approval or, for kit docs on an issue branch, a "
                                            "logged decision point",
        }
        for name, phrase in phrases.items():
            with self.subTest(name=name):
                self.assertIn(phrase, flat(KIT / name))
        for name in ("README.md", "blueprints.md", "CHANGELOG.md"):
            with self.subTest(names_the_hook=name):
                self.assertIn("commit-msg", flat(KIT / name))
        self.assertIn("2.38", flat(KIT / "blueprints.md"))

    def test_merging_the_default_branch(self):  # #242 C5
        part = DECISION_POINTS.split("**Merging the default branch**", 1)[1].split("**Answers and rework.**", 1)[0]
        for phrase in ("A clean merge is no decision point",
                       "equals `main`'s version (`MERGE_HEAD`) or the branch's (`HEAD`)",
                       "A doc path that had a conflict and equals neither, because you resolved it, makes a `docs` "
                       "point; the merge commit carries its trailer.",
                       "A live path that had a conflict and equals neither is a `protected` stop: show the conflicted "
                       "hunks and your resolution, and commit with `HUMAN_APPROVED=1` only after the human approves.",
                       # #258 C7
                       "A protected file without a conflict that differs from git's own merge counts as one you "
                       "resolved by hand.",
                       "A live file the branch doesn't have is a `protected` stop unless it equals `main`'s "
                       "version."):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, part)

    def test_rework_reverts_through_the_hooks(self):  # #242 C11
        self.assertIn("Revert with `git revert --no-commit` and then `git commit`, so the hooks run; cherry-pick and "
                      "rebase are not gated (`blueprints.md`, Git hooks). The revert commit carries the same "
                      "`Decision:` trailer.", DECISION_POINTS)
        for phrase in ("A point whose commit is a merge is undone by committing the file as it should read, never by "
                       "reverting the merge, which would take out what `main` brought.",  # #258 C5
                       "The `reworked` entry follows the rework commit at once: until then `make decisions` lists that "
                       "commit among those to revert."):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, DECISION_POINTS)

    def test_the_review_stop_at_the_budget(self):  # #242 C12
        orchestrator = section(PROCESS, "Orchestrator")
        self.assertIn("makes a stop just for the review, with no other question, and launches no new role until it is "
                      "answered", orchestrator)
        step3 = LIFECYCLE.split("3. Before launching", 1)[1].split(" 4. ", 1)[0]
        self.assertIn("launch no new role and stop just for the review", step3)
        step7 = LIFECYCLE.split("7. On PASS", 1)[1].split(" 8. ", 1)[0]
        self.assertIn("the review of the open continued points", step7)
        self.assertIn("A stop just for the review, at the budget, comes earlier.", step7)


class CommitsAndPushesTest(unittest.TestCase):
    def test_who_pushes(self):  # #239 C2, rewritten by #257 C2 and C3
        for phrase in ("Only the human pushes to `main` and merges a pull request into `main`.",
                       "An agent may merge the default branch into its own issue branch; whether that "
                       "merge waits for the human is in Decision points, Merging the default branch.",  # #242 C5
                       "A merge into the default branch, and a merge of any other branch into the issue branch, stay "
                       "the human's (`gate`).",
                       "The orchestrator pushes the issue branch with the plain `git push -u origin <current branch>`",
                       "first after the Engineer's first commit and before QA is launched, so CI runs alongside QA",
                       "After that it pushes each new commit.",
                       "**Verify** with no `BASE` compares against the branch point (`procedures/verify.md`), so a "
                       "pushed branch and an unpushed one give the same result.",
                       "Where the agent can't push, the human pushes the branch from the clean clone instead "
                       "(`environments.md`)."):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, COMMITS)
        for gone in ("Merges into `main` need approval too", "AGENT_KIT_CLOUD_PUSH",
                     "an agent makes it only after the human approves it", "is #242 C5 and #258 C6",
                     "Lifecycle step 10 is unchanged"):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, COMMITS)
        step10 = LIFECYCLE.split("10. ", 1)[1].split(" 11. ", 1)[0]
        for phrase in ("The orchestrator pushed the issue branch and opened its draft pull request, and readies it "
                       "when the conditions hold (Commits and pushes).",
                       "The human reviews the diff and merges it into `main` with a merge commit.",
                       "Where the agent can't push, the human pushes the branch instead (`environments.md`)."):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, step10)

    def test_records_land_in_the_work_pull_request(self):  # #257 C5
        step8 = LIFECYCLE.split("8. ", 1)[1].split(" 9. ", 1)[0]
        step9 = LIFECYCLE.split(" 9. ", 1)[1].split(" 10. ", 1)[0]
        for phrase in ("The findings log, the session summary", "the ledger answers, the reflections and any change "
                       "to the planning roadmap file are committed on the issue branch before the pull request is "
                       "readied", "A records-only pull request is opened only for a record written after the merge."):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, step8)
        self.assertIn("The close waits for the human's merge (step 10)", step9)
        self.assertIn("post the Close comment (`procedures/orchestrator-comments.md`, Close), and run "
                      "`make issue-close N=<number>` on the issue branch", step9)
        self.assertIn("the session summary named for the issue is on the branch", COMMITS)
        close = " ".join((KIT / "procedures" / "orchestrator-comments.md").read_text(encoding="utf-8").split())
        self.assertIn("`Merge commit: <7 to 40 hex>` (the work's pull request's merge commit on the default branch)",
                      close)

    def test_opening_goes_through_make_pr_open(self):  # C3, C4 as described
        for phrase in ("`make pr-open N=<number> FILE=.scratch/<name>.md`", "`Refs #<number>`",
                       "`templates/github/pull_request_template.md`", "pre-approved wherever `make` is",
                       "a closing keyword before an issue reference", "the default branch, a detached HEAD",
                       "a branch whose `origin` copy is not at HEAD", "it prints that URL and creates nothing"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, COMMITS)

    def test_each_ready_condition(self):  # C5
        for phrase in ("takes the draft out of draft without asking, and records nothing in the ledger for it",
                       "every QA launch the tier requires posted PASS on the current head",
                       "**Assert clean** passed after each",
                       "A head whose only later commits touch `_docs/records/`",
                       "the body hash matches the recorded one (`make issue-hash N=<n>`)",
                       # #242 C13: three ways a protected commit counts, and the one that keeps the draft.
                       "every commit that touched a protected path was approved by the human, or is a merge Decision "
                       "points clears, or touched no live path and carries the `Decision:` trailer of a closed `docs` "
                       "or `files` point; a doc commit with neither keeps the draft;",
                       "**Verify**, and CI on the head commit, fail only on pre-existing failures named by finding id",
                       "`make decisions N=<n>` lists no open point and no rework item of the issue",
                       "no ship-or-fix, waiver or amend is waiting",
                       "no role return with `Needs the human: yes` is unanswered",
                       "the GitHub connector's update with `draft: false`",
                       "it leaves the draft and says in the message to the human that it is ready"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, COMMITS)

    def test_refused_steps(self):  # C6
        for phrase in ("Refused: readying while any condition fails. The pull request stays a draft, and the next "
                       "message to the human names each failed condition.",
                       "Refused to every agent: merging a pull request into `main`, closing a pull request or an "
                       "issue through a pull request, adding or removing a "
                       "label, and recording a waiver. Each stays with the human (`gate`) or with `make issue-close`."):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, COMMITS)

    def test_records_only_pull_requests(self):  # C7
        for phrase in ("files under `_docs/records/` and `_session-summaries/`",
                       "the planning roadmap file the docs index names",
                       "readied when CI passes, with no QA condition. It still waits for the human to merge.",
                       "Refused: readying a branch on this path that holds any other file"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, COMMITS)

    def test_ci_and_subscription(self):  # C8
        for phrase in ("Where the tool can subscribe to pull-request activity (Claude Code cloud), the orchestrator "
                       "subscribes after opening.",
                       "A CI failure that isn't a named pre-existing failure keeps the draft and goes to the "
                       "Engineer, and to the human in the next message; the orchestrator doesn't re-run, merge or "
                       "push around it.",
                       "Elsewhere, the orchestrator reads the CI result before readying."):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, COMMITS)


class CiBeforeQaTest(unittest.TestCase):
    """#269 C2, C3: Lifecycle step 4 reads CI for the head before QA is launched."""

    STEP4 = LIFECYCLE.split(" 4. Before launching QA", 1)[1].split(" 5. After QA", 1)[0]

    def test_both_read_points_and_the_routing(self):  # C2
        for phrase in ("It also reads the CI result for that head commit",
                       "A failure that isn't a pre-existing failure named by finding id goes to the Engineer as a "
                       "fix round (step 3), and QA is not launched on that head.",
                       "reads the result again when QA returns and before readying, and a failure then goes to the "
                       "Engineer the same way."):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.STEP4)

    def test_pending_and_skipped_cases(self):  # C2
        self.assertIn("A run still in progress doesn't delay QA: the orchestrator launches it", self.STEP4)
        self.assertIn("Where the tool can't read CI (no workflow, or no access to check runs), the read is skipped.",
                      self.STEP4)

    def test_the_two_places_agree(self):  # C2
        self.assertIn("goes to the Engineer, and to the human in the next message", COMMITS)
        self.assertNotIn("goes to the human in the next message", COMMITS)
        self.assertIn("Either way the human is told in the next message.", self.STEP4)

    def test_the_brief_names_the_four_values(self):  # C3
        self.assertIn("`passed`, `failed` with the pre-existing finding ids, `pending`, or `none` (no CI, or the "
                      "read skipped)", self.STEP4)


class DocsTest(unittest.TestCase):
    def test_blueprints_names_the_target_and_the_template(self):  # C9
        text = flat(KIT / "blueprints.md")
        self.assertIn("GitHub module: `issue-create`, `issue-comment`, `issue-close` and `pr-open` targets", text)
        self.assertIn("`scripts/pr-open.sh`", text)
        self.assertIn("so `make pr-open` takes the body from this template", text)

    def test_changelog_has_the_entry_with_the_upgrade_step(self):  # C9
        text = (KIT / "CHANGELOG.md").read_text(encoding="utf-8")
        release = text.split("## Changes in 1.11", 1)[1].split("\n## ", 1)[0]
        entry = next((line for line in release.splitlines() if "#239)" in line), "")
        self.assertIn("`make pr-open N=<n> FILE=.scratch/<name>.md`", entry)
        self.assertIn("Behaviour change: no question before opening or readying a pull request.", entry)
        self.assertIn("add the `pr-open` target from `templates/Makefile.github.mk` and copy `scripts/pr-open.sh`",
                      entry)
        self.assertLess(release.index("#206)"), release.index("#239)"))

    def test_readme_lists_the_script(self):
        self.assertIn("pr-open.sh", flat(KIT / "README.md"))


if __name__ == "__main__":
    unittest.main()
