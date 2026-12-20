# Supervise a local investigation

Use one Foreman procedure at any depth. A new adopted run delegating research decisions includes `investigations` in the existing private [control.json](recovery.md#opt-in-on-a-copy) at adoption, before its first claim. This example adds one lead to a journal with iteration `catalog` and operation `count`. Use the actual coordinator identifier as root lead. Add child leads under their existing iteration IDs, each with a strictly narrower question. Give tasks to the lead's iteration or an immediate child. Do not create another writer.

```json
{
  "catalog": {
    "lead": "coordinator",
    "question": "Can patrons find earlier donations?",
    "mode": "discovery",
    "state": "active",
    "premise": "The accession identifies the same book across editions",
    "epoch": 1,
    "uses": {},
    "limit": 4,
    "allowance": "Two hours total including reviews",
    "plan": ["count"],
    "accepted": [],
    "decision": {
      "by": "coordinator",
      "evidence": "The intake receipt has ten titles, the index shows three",
      "choice": "Compare accession coverage by edition",
      "alternative": "Retune title matches",
      "reason": "A missing import could affect every matcher",
      "until": "Return after the first two editions or an absent accession"
    }
  }
}
```

**Record the judgment.** Choose discovery, strategy, experiment, evaluation or delivery for `mode`. Use the lead's stable role identity for `by`. Include evidence references, competing uses of effort and what would change the choice. Update the judgment for each changed active plan, including a brief explanation in the evidence when only permission changes. Include a changed supervisor decision when adding a lead or renewing time or claims. A supervisor records the grant, the child owns subsequent choices. Give each level a finite cumulative `limit` of operations and a human-checked work allowance. All claims count against every ancestor once, including failed and pending attempts. Never add children’s budgets to a parent. Keep the independent monetary ledger and current zero-cost handoff rule.

**Compare alternatives.** For a new supervised comparison include the [evaluation](evaluation.md) on its lead. The finite claim limit is an operational safeguard. Keep it separate from research effort. Never assign a package quota to medium or high or prompt the owner for an arbitrary number.

**Control the next action.** The approved `plan` contains only the lead's own operation IDs. A new mandate, assignment, attempt, dependency or source needs a fresh operation ID. Retain earlier operations, nodes and evidence. Open a new iteration for a different question. To replace a lead, record the supervising decision, update the lead identity and advance the epoch. At the root also follow the normal writer transfer. A child’s `uses` must bind its direct parent and may bind other independent premises by ID and positive revision, for example `{"catalog":1}`. Keep the graph acyclic. Journal parentage controls resource accounting. Cross-references control invalidation. Propagate an upward contradiction by putting the affected ancestor into review, never by creating a cycle.

**Reassess.** Set `state` to `review` to suspend a question, `parked` to defer it or `returned` after a verified handoff. Reopening requires a current active decision. When an assumption changes, increment its `epoch`, clear prior `accepted` entries and revise the decision. Dependents become stale transitively. Reconsider each affected decision, update its `uses` and increment its own epoch. Preserve unrelated branches. Keep a late receipt with `--finish`. An earlier-epoch return cannot satisfy an operation dependency until separately rechecked and named in the issuing lead's `accepted` list at the new epoch. Record why its evidence still applies, even when marking the lead returned. Pending work needs a current plan and active ancestry. A restricted operation can still report its receipt. Changed evidence still fails normal verification.

Use the [normal record and inspection commands](recovery.md#record-and-verify-changes). The private inspection's `strategy` shows the parent, decision, used claims and premise status. The operation status governs eligibility. A current premise by itself gives no permission. Check the latest head again before effects and reconcile in-flight work on invalidation. An existing claim cannot be remotely revoked by a file check. Brief a lead through permitted mandate and sources. Do not copy the coordinator report into independent worker briefs, tracker updates or shared views.

The single journal writer preserves the existing recovery boundary. A flat checklist remains cheaper for fixed work. The new checks detect missing fields, stale declared dependencies, changed operation identities and exhausted claim limits. They cannot judge whether the lead actually explored alternatives, measure elapsed effort or prevent action outside the helper. Check those independently. Use the [fresh-run policy](recovery.md#when-the-workflow-changes) if the pin changes. Keep the old journal with its writer.

## Keep the parent decision in view

A lead owns a narrower question and chooses its next action. Group work by the decision it can change even if assignments have new names. Use `mode: discovery` with an open evaluation to identify the options. After the first claim, extending that plan across a child or a linked premise needs a new operation on the decision lead with role `Strategy reviewer`. Have a fresh reviewer challenge continuation using the objective, evidence and competing uses of effort. After the return, record the lead's response, the revised plan and the operation ID as `evaluation.review`. If a new discovery task comes in after that plan, review again. Preplanned work can continue within its allowance. The coordinator must still interrupt a preplanned sequence that stops changing the decision.

Use `strategy` or `experiment` only with an evaluation. Freeze the named operations before testing. Use a separate `delivery` lead for dependent work. A recorded delivery or evaluation operation retains that responsibility even before a trial exists. Changing its label fails. The helper cannot recognize the same work disguised as a new unrelated question. Inspect mandates and evidence at every renewal.
