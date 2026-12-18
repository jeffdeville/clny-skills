# One journal per outcome or independent child

Use the project's [planning records](../clny-configure/references/planning-records.md) and disclosure rules. On GitHub default to an existing or authorized new parent issue and linked sub-issues for children. Keep iterations as comments on the same issue. Link PRs, revisions and evidence. A configured draft PR or durable project document can serve instead if it survives the worktree and supports resumption. Keep both directions navigable. A local scratch file alone cannot hand off work.

Maintain one short current summary in each record with the objective, status, owner, latest verified learning, open decision and links. The parent also shows how the work was divided, why, dependencies, child owners and dispositions, and what their combined evidence establishes. Only the coordinator reconciles the parent and shared tracker. Each child has one writer. Reuse the implementing skill's status and evidence where they already fulfill this contract.

Publish an opening and closing entry for **each iteration at both levels**. Use a stable key from the record, iteration number and phase. Put the human takeaway first. Place technical details under a collapsible section or a linked durable equivalent. Collapsed content is public to the same readers. Keep sensitive inputs, raw conversations, secrets and private traces out. Record reproducible evidence and concise reasons.

## Confirm a delegated handoff

A child updates only its authorized slice. Return the approved evidence, unresolved work, next owner and proposed parent or board changes to the coordinator. For any required parent update, the coordinator checks current state, reconciles an uncertain reply before retrying, applies only missing authorized changes and reads back the result. If a project reserves the write for someone else, obtain their confirmation and verify the destination. Return the permitted reference to the implementer.

Keep readiness pending while a required update is unverified. Name the missing action, destination and authorized owner. The implementer checks the confirmation against the current scope and includes a direct link where required before requesting merge. A completed slice can leave the parent open. No tracker or extra approval is required where the project has no such obligation.

## Keep the replay current

For each new local outcome start the [work map](work-map.md) in this journal. Assign one directory per run. The Foreman reconciles each child’s proposed explanation alongside the existing findings. The map follows the same decision chain. Keep shared publications separate from local annotations.

Maintain the [replay index](replay.md) in the parent agent section or its linked durable record. For each iteration record its parent, role, trigger, affected criteria, posted times, return, findings, decision, resulting assignments and evidence. At each return compare with the child's journal. Carry failures and bypassed prerequisites back to the parent even when the child succeeded. Name every unowned obligation explicitly.

For a local run keep the index in `records/index.json`, the independent review when present in `records/review.json`, and the printed History head in `records/checkpoint.md`. Follow [local recovery](recovery.md) on every wake. After explicit adoption use its version 2 commands for **all** subsequent decisions and replay. The following renderer commands apply to the original format only.

Append each assignment, return, reassignment, reopening, correction and verification separately as it happens. Keep the [decision directory and latest receipt](replay.md#append-a-decision) with the durable checkpoint in the authorized scope. Before resuming compare with the receipt saved outside the directory. Run [the renderer](replay.py) with `--history`, `--head`, `--record` and `--check` on the updated index and [separate reviewer inventory](replay.md#independent-source-comparison) when available at each checkpoint. Verify the summary, links and flagged findings against the source records. Deliver the generated HTML alongside the parent record and link it near the opening. Refresh the same artifact on retry. Respect the [fallback and privacy rules](replay.md#generate-at-each-checkpoint).

### Opening example

**Catalog comparison · 2 · open**
Can either index return the correct inventory within the agreed wait? We will replay identical requests against both.

<details>
<summary>Agent plan</summary>

Parent link and criterion, owner, authorized scope and exclusions, applicable guidance revision or resolved gap, base and workspace, dependencies, inputs and baseline, expected results and their source, controls, proposed actions, verification and stop rule. At parent level include delegation and integration checks.

</details>

### Closing example

**Catalog comparison · 2 · close · inconclusive**
Both returned the right items. A shared cache warmed the second candidate, so the timing comparison is invalid.

<details>
<summary>Agent findings</summary>

Opening link, exact versions and conditions, actions taken, measurements with denominators, failures and deviations, evidence locations, what changed in our understanding, review or PR links where applicable, affected criteria, unresolved limits and who owns the handoff. At parent level reconcile child links, costs and combined evidence.

</details>

Keep the next trial's plan in its **next opening**. A required tracker next action can identify the pending decision and owner. Preserve prior entries and link corrections.

Before creating or updating, reread the canonical record and recent entries. Match existing children by parent and purpose, check the stable key and preserve concurrent edits. Verify writes by reading them back. After interruption or an uncertain response inspect actual artifacts, commits and external effects before retrying. Reconcile a missing parent link from the child's verified close without repeating work. If publication is unavailable or unauthorized, retain the exact proposed entry and destination in an approved durable location or return them in the handoff. Mark publication pending. Do not claim a shared checkpoint or dispatch work requiring it.

## Replacement checkpoint

Keep this short current view above the history. Link stable sources instead of copying mutable state. Refresh before waiting, on handoff and after consequential effects. Verify the update. Within a local-only mandate use the authorized project record and disclose its reach.

- Original mandate, mode, consumer, contract revision and owner-approved amendments
- Control state by scope (active, paused, cancelled), owner instruction and exact resumption condition
- Foreman, active assignments, last confirmed ownership and exact artifact revisions
- Authority, exclusions, cumulative paid and outstanding commitments, remaining cap, metering gaps
- [Criterion notebooks](foreman.md#criterion-notebook), latest failed and passed checks, remaining obligations
- Pending decision IDs with affected criteria, applied answer revisions and supersessions
- Operation identities, last verified effects or uncertain receipts, next executable action and owner
- Next independent review, proposed disposition, challenge and resolution

A replacement should be able to identify the first safe operation without the transcript. Check a stale summary against the appended decisions and destination before acting. Repair only the summary when the effect already exists.

## Check a proposed transition

For a contested close or replay across iterations, derive this disposable JSON snapshot from the record. Run [check_transition.py](check_transition.py) with Python 3 and the snapshot path. Without Python, check the same invariants manually. Resolve contradictions before acting. Never persist a competing source of truth.

```json
{
  "control": "active", "proposal": "deliver",
  "cap": 10000, "spent": 6200, "committed": 2400, "next_cost": 0,
  "answered": ["D1/r1"], "applied": ["D1/r1"],
  "ready": [], "open": [],
  "revision": "v1/tree3/input2", "required": ["C1", "journey"],
  "challenged": ["C1", "journey"],
  "accepted": {"C1": "v1/tree3/input2", "journey": "v1/tree3/input2"},
  "challenge": "v1/tree3/input2"
}
```

Use one control scope but include all siblings and retries in the shared cap, paid total and outstanding commitments. Use integer minor currency units and a bounded incremental cost excluding existing commitments. Report any overrun immediately and preserve hard stops. Keep unknowns explicit and hold unbounded charges. Include each authorized actionable answer revision once and every actual application across iterations, retaining duplicates. Reconcile superseded or blocked answers separately. List ready independent actions and all unresolved obligations. Bind acceptance and independent stop review to the full contract, artifact and evidence revision. Include the integrated journey in required claims. Count a claim as challenged only when its notebook contains the independent first assessment for this contract and applicable premises. Proposals are dispatch, deliver, await, limit or exhausted. A pause or cancellation needs no permission from the checker. Exit 1 means contradiction, 2 invalid input, 0 only internal consistency. A reviewer must still check the source, missing work, actual receipts, remaining alternatives and the claimed stop reason.
