# Keep an execution journal for the outcome and each independent child

Follow the project's [planning records](../clny-configure/references/planning-records.md) and [tracking rules](./tracking.md). Retain every operational event in an approved local journal or private register. Give each child a stable reference and one writer. Linked sections can share a register. The coordinator owns the combined account. Check that an authorized replacement can recover it before relying on a local path for handoff.

Record every iteration's opening and closing here, including failed or abandoned attempts. Key each entry by journal, iteration and phase. Record time, owner, reason, action, evidence and limits. Link corrections and preserve earlier entries. Keep sensitive inputs, raw conversations, secrets and private traces out. Collapsing details changes no access rights.

An internal trial needs no issue or comment by default. Link the journal to the relevant durable work. Reconcile shared records at material milestones, reusing implementation evidence and combining related changes into one current summary with dated history. Show the objective, status, latest verified result, open decision and next owner. On the parent, explain how independent work fits together and which dependencies remain. Include only references safe and accessible to that audience. Never publish the journal or replay just to satisfy a tracker update.

## Confirm a delegated handoff

A child updates only its authorized slice. Return the approved evidence, unresolved work, next owner and proposed parent or board changes to the coordinator. For any required parent update, the coordinator checks current state, reconciles an uncertain reply before retrying, applies only missing authorized changes and reads back the result. If a project reserves the write for someone else, obtain their confirmation and verify the destination. Return the permitted reference to the implementer.

Keep readiness pending while a required update is unverified. Name the missing action, destination and authorized owner. The implementer checks the confirmation against the current scope and includes a direct link where required before requesting merge. A completed slice can leave the parent open. No tracker or extra approval is required where the project has no such obligation.

## Keep the replay current

Check the [Configure setting](mobile.md#choose-visible-projects-with-clny-configure) for the canonical project directory. Keep each journal in its approved local location. If the project is visible and phone access is authorized for this run, pass the returned `grant` as `CLNY_MOBILE_GRANT` on that run's first external checkpoint command only. Run it from the canonical project root or set `CLNY_PROJECT_ROOT` for that command. Later checkpoints from the same project update the registered location automatically. Never export the grant across sessions. For an existing journal use the [receipt-checked registration command](mobile.md#register-a-journal-in-place) with the original grant and authority before sharing. Preserve existing permissions and locations on resume.

When no location is specified, the returned `runs` directory remains available. Use `mktemp -d "$RUNS/run-XXXXXXXX"` with `records/` directly inside it. These managed runs register as before. Give each parallel outcome a distinctive phone-safe title, one directory and one writer.

A successful map refresh registers the session automatically. Save the independent receipt as usual. Check the map result for `mobile` with the stable run ID. If absent, `private` or `unavailable`, check permission, paths and the latest receipt before an authorized map refresh. Never repeat a decision to repair registration. Keep ordinary private storage for hidden projects, unavailable settings or excluded work. A private register or a ban on files or export takes precedence. Never move existing journals or change visibility on delivery's own initiative.

For each new local outcome start the [work map](work-map.md) in this journal. Assign one directory per run. The Foreman reconciles each child’s proposed explanation alongside the existing findings. The map follows the same decision chain. Keep shared publications separate from local annotations.

Maintain the [replay index](replay.md) in or beside the parent execution journal. For each iteration record its parent, role, trigger, affected criteria, journal times, return, findings, decision, resulting assignments and evidence. At each return compare with the child's journal. Carry failures and bypassed prerequisites back to the parent even when the child succeeded. Name every unowned obligation explicitly.

For a local run keep the index in `records/index.json`, the independent review when present in `records/review.json`, and the printed History head in `records/checkpoint.md`. Follow [local recovery](recovery.md) on every wake. After explicit adoption use its version 2 commands for **all** subsequent decisions and replay. The following renderer commands apply to the original format only.

Append each assignment, return, reassignment, reopening, correction and verification separately as it happens. Keep the [decision directory and latest receipt](replay.md#append-a-decision) with the durable checkpoint in the authorized scope. Before resuming compare with the receipt saved outside the directory. Run [the renderer](replay.py) with `--history`, `--head`, `--record` and `--check` on the updated index and [separate reviewer inventory](replay.md#independent-source-comparison) when available at each checkpoint. Verify the summary, links and flagged findings against the source records. Keep the generated HTML with the journal. Verify sharing authority and audience access before linking it elsewhere. Refresh the same artifact on retry. Respect the [fallback and privacy rules](replay.md#generate-at-each-checkpoint).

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

Keep the next trial's plan in its **next opening**. If the cache invalidates a result others rely on, correct that conclusion on the authorized tracker and name the next owner. Otherwise the retry stays in the journal.

Before appending, reread recent entries. Match children by parent and purpose and check the entry key. Preserve concurrent edits and verify writes by reading them back. If interrupted, inspect the actual effects before retrying. Repair a missing parent link from the child's verified close without repeating work. For a required tracker update, follow [milestone reconciliation](./tracking.md). Never claim a shared checkpoint or dispatch work requiring it while publication is pending.

## Replacement checkpoint

Keep this short current view above the private execution history. Link stable sources instead of copying mutable state. Refresh before waiting, on handoff and after consequential effects. Verify the update. Within a local-only mandate use the authorized project record and disclose its reach.

- Original mandate, mode, consumer, contract revision and owner-approved amendments
- Control state by scope (active, paused, cancelled), owner instruction and exact resumption condition
- Foreman, active assignments, last confirmed ownership and exact artifact revisions
- Authority, exclusions, cumulative paid and outstanding commitments, remaining cap, metering gaps
- [Criterion notebooks](foreman.md#criterion-notebook), latest failed and passed checks, remaining obligations
- Pending decision IDs with affected criteria, applied answer revisions and supersessions
- Operation identities, last verified effects or uncertain receipts, next executable action and owner
- Next independent review, proposed disposition, challenge and resolution

A replacement should be able to identify the first safe operation without the transcript. On resume, read applicable tracker records, owner instructions, Git revisions and destination receipts through approved routes. Reconcile changes with the appended decisions before acting. Repair only the summary when the effect already exists.

## Check a proposed transition

For a supervised dispatch include the lead's current [decision](supervision.md) as `strategy` in the snapshot. An absent field keeps older standalone snapshots readable. This check validates the choice and rival fields only when supplied. The adopted run's recovery command checks the supervision tree, limits and actual operation. Neither command judges the quality of an alternative.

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
