# Issue #316: research: a clear way to choose what to work on next

**Date:** 2026-12-30T06:10Z (UTC)
**Spec version:** none

## What changed and why

#269 was merged (1c63034) and closed after its records-only pull request #334; its Close comment is https://github.com/andrew-chung-au/agent-kit/issues/269#issuecomment-8198811439. Then:

- #317 got a one-line body edit (an Out of scope bullet now names #316) and a PM hash record (comment 8198895080); both #316 and #317 were labelled `approved` by the human.
- #316 (Standard, groom-first): Claim comment 8200994267. The Engineer wrote the research report `_docs/records/2026-12-29T2200Z-measure-next-issue-choice.md` (cb109b9). QA passed (comment 8202086612, three Low findings).
- D-316-1 (human): option O1. The rule text went into `process.md` (Backlog) with a new procedure `agent-kit/procedures/choosing-next-issue.md`, and the setting `NEXT_AGE_LIMIT` (default 10 closes) in `customizing.md`, `settings.py`, the conf template and tests (de5e196). The human shaped it: a separate procedure document, a relevance check before ordering, importance first with an age limit, no "defect before a feature", and the project-stage idea parked.
- QA failed that change once (F-316-4: step 2's reading had no limit, 6ed58bc). The human approved the one-sentence fix (fb1a50c). The fresh fix check cleared it and raised a Low wording point (F-316-5). QA re-check PASS at 4934a1d (comment 8211873984); Assert clean after each.
- Draft pull request: #335. No new issue was filed.

**What I learned:** research that ends in "pick one of four options" is best closed by the human choosing in the same session; the follow-up then goes onto the same pull request as a recorded scope change, with no new issue.

## Reflection

`_docs/records/reflections/316.md` (and `317.md` for the PM re-check).

## Launch usage

- PM, re-check of #316 and #317: unknown, unknown.
- Engineer, report: unknown, unknown.
- QA, first launch: unknown, unknown.
- Engineer, O1 scope change: unknown, unknown.
- QA, re-check of the scope change: unknown, unknown.
- Engineer, fix of F-316-4: unknown, unknown.
- Fix check: unknown, unknown.
- QA, final re-check: unknown, unknown.

## Files created or modified

- Kit: `agent-kit/process.md`, `agent-kit/procedures/choosing-next-issue.md` (new), `agent-kit/procedures/writing-kit-docs.md`, `agent-kit/customizing.md`, `agent-kit/scripts/settings.py`, `agent-kit/templates/agent-kit.conf.template`, `agent-kit/README.md`, `agent-kit/CHANGELOG.md`, `tests/test_settings.py`.
- Records: the report, `_docs/index.md` (its row), `_docs/records/decisions/316.jsonl`, `_docs/records/findings/316.json`, `_docs/records/reflections/316.md` and `317.md`, this summary.

## Decisions made by the human

- Labelled #316 and #317 `approved`; approved the #317 body edit.
- D-316-1 q1=A: option O1 with `NEXT_AGE_LIMIT`. The human approved the wording of the rule and the procedure in steps, and the exact diffs of de5e196 and fb1a50c.
- F-316-4: fix, with the exact sentence the human approved.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=f01b3fe` (PASS; the warning is six count assertions, 19 to 20, each with a reason).

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

none

## Unrelated problems noticed but not fixed

- F-316-1 to F-316-3 (count wording in the report) and F-316-5 (the word "the order" in step 2 is ambiguous: agreed order or importance order) are in `_docs/records/findings/316.json`.
- The project-stage idea (a setting that records whether the project is prototyping, building or live, and shifts how issues are weighted) is parked, with no issue. It would refine step 3 of the procedure.
- #327 and #328 (guard issues) are groomed and approved; they stay behind #317.
- The two sweep entries on `main` (`2026-12-29T1242Z` from a separate branch and `2026-12-29T1703Z`) both call themselves the first sweep.

## Follow-ups for the next session

1. The human reviews and merges pull request #335. Then: `git fetch origin`, the Close comment, `make issue-close N=316`, `make clean-scratch`.
2. Then #317 (approved, groomed, Standard): Claim, Engineer, QA.
3. Then #327 and #328.
