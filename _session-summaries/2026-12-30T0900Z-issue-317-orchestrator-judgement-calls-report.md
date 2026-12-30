# Issue #317: research: record the agents' judgement calls and how they turned out

**Date:** 2026-12-30T09:00Z (UTC)
**Spec version:** none

## What changed and why

#316 was merged (4445f47) and closed; its Close comment is https://github.com/andrew-chung-au/agent-kit/issues/316#issuecomment-8212557244. Then #317 (Standard, groom-first, labelled by the human):

- Claim comment 8212570134. The Engineer wrote the research report `_docs/records/2026-12-30T0650Z-measure-judgement-calls.md` (427d409), reading eight closed issues, 75 ledger points and 244 reflection sections.
- QA failed it first (comment 8213561403, F-317-1, C2): the five analysis scripts lived only in git-ignored `.scratch/`. Fix round 1 put them in an appendix of the report (e57e51b, 516c538). A fresh fix check cleared it; the fresh QA re-check passed at a59758a (comment 8214529615). Assert clean after each. CI green.
- The human chose option O0 (D-317-1): do nothing now, keep the report, revisit at the next sweep. No issue was filed. F-317-3 stays logged without an amend (D-317-2).
- Draft pull request: #336.

**What I learned:** a research issue whose check is "the script is kept with the report" must have its scripts inside the report from the first draft; the Files line allows only one file, so the report carries them as an appendix.

## Reflection

`_docs/records/reflections/317.md`.

## Launch usage

- PM, re-check: unknown, unknown.
- Engineer, report: unknown, unknown.
- QA, first launch: unknown, unknown.
- Engineer, fix round 1: unknown, unknown.
- Fix check: unknown, unknown.
- QA, re-check: unknown, unknown.

## Files created or modified

- `_docs/records/2026-12-30T0650Z-measure-judgement-calls.md` (new), `_docs/index.md` (its row), `_docs/records/decisions/317.jsonl`, `_docs/records/findings/317.json`, `_docs/records/reflections/317.md`, this summary. No kit file changed.

## Decisions made by the human

- Labelled #317 `approved` and approved its one-line body edit (it names #316).
- D-317-1 q1=A: O0, do nothing now. D-317-2 q1=A: log F-317-3, no amend of C8.

## Mismatches with the spec or design docs

none

## Commands to validate

**Verify:** `make verify BASE=4445f47` (PASS: 2774 tests, 0 failed, 2 skipped, no warnings).

## Proposed AGENTS.md changes

none

## Temporary changes

none

## Interruptions

none

## Unrelated problems noticed but not fixed

- F-317-2 (two count wordings in the report) and F-317-3 (C8 asks for a choice that cannot exist when QA runs) are in `_docs/records/findings/317.json`.
- The report's measures M2 (the human's corrections of suggestions) and the reasons for each next issue are in no record today; revisit O1 or O2 at the next sweep if the #316 rule is not enough.
- The parked project-stage setting idea (see the #316 summary) is still not built and not filed.

## Follow-ups for the next session

1. The human reviews and merges pull request #336. Then: `git fetch origin`, the Close comment, `make issue-close N=317`, `make clean-scratch`.
2. Then #327 and #328 (groomed, approved), unless the human pauses the guard issues.
