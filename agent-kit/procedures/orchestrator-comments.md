# Orchestrator comments

Layouts for the orchestrator's six issue comments, and its second QA launch message. Copy one; fill in the facts.

Rules: start with `Orchestrator:`. Post with `make issue-comment N=<n> FILE=.scratch/<name>.md`, never a raw `gh` write (`templates/Makefile.github.mk`). Name no env file: the scanner refuses.

Lines scripts read: each is `<Label>: <value>` alone on its line from column 1, the label worded exactly, in an owner comment with the named first line.

## Claim

Fixed: `Approved by: approved label, seen <date>`, naming the body hash the label covers; the body hash with its re-check (`make issue-hash N=<n>`, `Body sha256:` against `Recorded sha256:`); the "live scripts" warning when the issue touches `scripts/` or hooks; cloud `gh` limits; REST fallback for reads; writes still use `make issue-comment`; "do not close or merge"; the return path.
**Fact:** issue, branch, hash, expected paths, protected files needing approval.
Never name an env file in a claim.

## Release

Fixed: the claim is released; nothing is merged or closed.
**Fact:** why, the branch and commit left behind, what is unfinished.

## Confirm

Fixed: the human confirmed the new body; the hash re-check ran; the PM records the hash in a `PM:` comment. After a label first: `Approved by: human confirmation in session, <date>` and the new hash; the label stays. No Confirm for a `body` point: the review replaces it (`process.md`, Approved text).
**Fact:** the new hash, the old hash, what changed; an amend's criterion id and its finding or review.

## Ruling

Fixed: first line `Orchestrator: Ruling`, then `Human ruled: <YYYY-MM-DD>`; record only what the human said. Each `Ruling: NAME=value` sets a setting for this issue; other `Ruling:` text records a process ruling, such as a human ship naming the finding. `Waiver: <gate> - <reason>` names a QA gate the human waived: `heavy-second-qa` or `qa-recheck`, as `WAIVABLE_GATES` allows (`customizing.md`). `make issue-close` accepts a waiver only when the Close comment names it with `Waived: <gate>`.
**Fact:** the date, each ruling and waiver.

## Close

Fixed: who built it, what moved or wasn't done, what isn't verified, and the lines below. `make issue-close` (`scripts/issue-close.sh`) refuses unless:
- it is an owner comment starting `Orchestrator:`, posted at or after the latest owner `QA:` PASS (by `createdAt`). One posted before a later PASS doesn't count, so post a new one. When several qualify, the latest counts;
- `QA PASS commit: <7 to 40 hex>` (its text appears in the latest owner `QA:` PASS; not for Light) and `Merge commit: <7 to 40 hex>` (the work's pull request's merge commit on the default branch) each hold exactly one lowercase hash with nothing after it on the line;
- when a record was committed after the work's merge, `Merge commit:` names the records-only pull request's merge commit instead: the latest merge commit HEAD is an ancestor of (`process.md`, Records-only pull requests);
- `Verify: <text>` and `Summary: <path>` hold any one-line text;
- for Light, `Human approved diff: yes`, in a comment at or after the `tier-check: PASS` Engineer comment;
- `Waived: <gate>`: one line per gate the close relied on, only a gate it needed, each backed by a counted `Waiver:` (Ruling); never a gate `WAIVABLE_GATES` leaves out, and never on a Light or not-planned close;
- then, on a completed close: a clean working tree, HEAD on the issue branch or a `claude/...` branch, the merge commit present locally (after `git fetch origin`) and on the default branch, and HEAD an ancestor of it.
Logged findings: `Findings (<grade>: logged)` headings, one bullet each (`asking-the-human.md`).
**Fact:** every value in those lines; each shipped finding, and how; each logged finding; each decision point, with its impact, effort, mode and answer.
Never close without QA PASS. Post after the human's merge and `git fetch origin`; right before posting, run `make issue-dump N=<n>`, then `make check-format KIND=close N=<n> FILE=<file>`. Then `make issue-close N=<n>`. Close as not planned only after the human approved that closure: `Orchestrator: Close as not planned` with `Human approved closure: <YYYY-MM-DD>` and `Backlog review: <path or comment URL>`, then add `REASON=not-planned`.

## Assert clean record

Fixed: after each QA launch, first and second, once **Assert clean** and the HEAD check of `process.md`, Lifecycle step 5, have run, post one line, whatever they found: `Orchestrator: Assert clean after <QA comment URL> at <short HEAD>: clean, HEAD unmoved`, or `not clean: <what failed>` in its place. Its reader is `make next` (`scripts/next.py`): a QA verdict with no record naming it counts as not clean, and a not-clean record discards the verdict. Add no Close comment line; `make issue-close` doesn't read it.
**Fact:** the QA comment's URL, the short HEAD, the result.

## Second QA launch message

For a Heavy issue's second QA launch, the launch message limits QA to the whole checklist of `team/qa-engineer.md`, Code review, with nothing added or dropped.
