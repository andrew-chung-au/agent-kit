# Choose the next issue

Read this at a close when the next issue in the agreed order is in the area that holds three or more of the last five closes (`process.md`, Backlog).

1. **Window and area.** Take the last five closed issues. An issue's area is the one named by its `Expected paths:` line or its merged paths. Say which area holds three or more.
2. **Still relevant?** For each approved issue whose trigger is met and that is not in that area, check from the code, the docs and the closed issues that it is still needed. It is stale when a merged issue already did it, the code no longer has the problem, or its premise changed. Read the Why and the findings only of the candidates the order puts first, at most three, and count them toward the three bodies of step 4. A stale or superseded issue is not suggested. The orchestrator lists it for the human with the evidence, as a proposal to close as not planned or to change its text. Only the human closes it or changes it, at a backlog review (`process.md`, Backlog).
3. **Order the candidates.** Importance first: an issue that blocks others or fixes a Critical or Medium defect (a Low finding is logged and doesn't count), then one that closes more logged findings, then plan order. Age limit: an issue that has waited more than `NEXT_AGE_LIMIT` closes (default 10) since it was approved goes first, oldest first. A follow-up written during the issue just closed waits behind these unless the human says so.
4. **Read little.** Read titles and labels. Read a body only where a title doesn't settle the choice, and at most three.
5. **Settled questions.** If the human has settled this in a dated order line of the plan, don't ask again; continue the plan.
6. **Say it plainly.** Suggest one issue, its reason, and at most two alternatives, in plain words. The human's word wins. If nothing outranks the plan, continue it and say which issue you take.

When open issues have grades (#209), the grades refine step 3.
