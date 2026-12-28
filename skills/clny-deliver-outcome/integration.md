# Review a block and integrate an exact change

A librarian accepts a faster search result. The branch also contains an unreviewed export. The Foreman shows both changes and holds integration. The librarian can keep the result decision while the team separates the export. A different authorized decision is needed to land code.

The project owns the decision record, who may decide, integration rules and destination. The Foreman records authorized conclusions and their sources in the existing journal. An executor can act only under separate, current delegation. This separation keeps review available without a service. The cost is a fresh comparison before every effect. A direct branch update could bypass project protections. A saved HTML file cannot verify identity, revocation or the current target.

## Establish the block

Use [current project records](tracking.md) before relying on a decision. On enrolled runs pass `--tracker "$OBSERVATION"` with the current receipt on inspect, preview and execute. An affected hold stops integration. When reviews are listed for a selected item (otherwise its parent), an open review must match both revisions. Verify destination, branches, checks and actual authority separately. A new criteria or mandate reference changes the block scope. A read timestamp or record revision alone does not. Check changed text for material decisions even when the references still match.

Follow the project's disclosure rules and [recovery procedure](recovery.md). Verify the independent receipt, run, working tree, current writer and latest owner instruction. Use the installed skill directory for these commands. Use a complete local Git repository, with separate permission to inspect the requested history and paths. An inspection never authorizes publishing the result.

```sh
uv run --offline --no-project python -B integration.py inspect "$RECORDS" \
  --receipt "$RECEIPT" --block titles
```

The reader checks the current checkpoint and returns the scope digest, direct commits, open assignments, finding gaps, context and decisions. The digest covers the recorded block, its visible assignments, linked local report digests and contract revision, excluding the decisions themselves. Confirm stable IDs and the meaning of the evidence with the owner. Reconcile missing, stale or held work first. An original journal supports inspection and decisions by its authorized writer. Execution requires an active [adopted run](recovery.md#resume-an-adopted-run). Never adopt solely to bypass a restriction.

## Show the actual proposal

Obtain the destination identity, source and target refs and their full current commit IDs from the authorized project. Include every relevant competing branch, even if individually green. State what could not be inspected. Stop integration on unknown coverage. Repeat `--block` for jointly reviewed work and `--peer` for other branch tips. Omit the peer argument only after checking for competing work.

```sh
uv run --offline --no-project python -B integration.py preview "$RECORDS" \
  --receipt "$RECEIPT" --block titles --repository "$CHECKOUT" \
  --destination "$PROJECT" --source "$SOURCE" --target "$TARGET" \
  --head "$SOURCE_SHA" --base "$TARGET_SHA" --peer "$OTHER_SHA"
```

The default output is JSON. For a separate local HTML review copy, add `--map` and save standard output to a fresh authorized HTML destination outside the journal. Confirm that the entire Git comparison may be displayed to these readers. This option refuses a map containing status-only rows. Preserve the automatic work map and earlier copies separately.

- Compare all commits reachable from the source outside the target, including merged histories. Read each diff and verify the **Commit** records and assignment owners. A matching hash can still contain unrelated work. Distinguish direct, shared, already landed, missing, extra and unmapped work. For equivalent patches with different IDs, verify the actual result first. Never silently expand approval to an ancestor or co-owner.
- Follow transitive `after` links. A prerequisite branch includes its blocks. Check the actual callers, downstream consumers and shared contracts. `informed_by` supplies context only. If an upstream finding is needed, confirm its current acceptance. If its code would land, include and review that block explicitly. Split mixed changes and rerun checks, or show the complete proposal.
- The helper uses Git's built-in merge behavior in temporary storage with local objects. It needs `git --attr-source` and `merge-tree --write-tree`. It ignores configured drivers and remote refs. Compare with the project's actual strategy. Only merge commits are supported by this executor. A missing object, different strategy or uncertain equivalence requires resolution. A clean comparison proves only textual compatibility.
- Each peer is compared separately with the simulated combined target. Inspect multi-branch interactions in the intended order and repeat after each landing. On conflict, explain the competing behaviors, revisions, paths, options and disproof tests. Keep the affected work on hold for discussion. Never choose a side merely to clear the conflict.
- Review the full proposed change and its integrated tree, not just its ID. Keep the proposal and evidence in the authorized review record. The proposal digest binds the run, destination, source, target, strategy, exact revisions, selected and prerequisite scopes, owners, tree and peer comparisons. Show stops separately. A different proposal needs fresh approval.

## Record a decision

Treat map actions as editable requests only. After explicit confirmation verify the decision maker, latest project record, exact scope, conditions, expiry and permission to record. Preserve the canonical source and its revision. The single authorized writer appends one item to the block's `decisions` array in the index. Use a unique decision ID. Repeated input with the same ID and meaning reuses the existing record. Resolve inconsistent repeats with the owner.

```json
{
  "id": "desk-18", "kind": "accept", "by": "Catalog owner",
  "at": "2026-12-18T14:00:00Z", "source": "Private review 12, revision 3",
  "reason": "The earlier donations now pass the agreed checks",
  "scope": "<64 hex characters from inspect>"
}
```

Use `accept` for a result, including a finding without code. Use `approve` for an exact code decision, adding `"proposal"` with the preview digest. Use `revoke` to withdraw the prior decision and stop dependent activity immediately. Preserve prior items in order. The latest entry supersedes earlier ones for this block. If authority or evidence changes, withdraw or re-confirm through the project record. Scope matching alone cannot detect external changes.

Follow the [original checkpoint procedure](replay.md) or [adopted record procedure](recovery.md#record-and-verify-changes). Verify the saved receipt and inspect the block again. Verify the independent source and conditions before relying on any entry. The software checks record consistency. It cannot authenticate the person behind a journal entry. Keep sensitive decision details in the private project record. Refresh the preview using the new receipt. A code decision must match each selected block and the exact proposal. No decision grants merge authority.

### Hold a Lane 3 change

When the target has adopted [review lanes](../clny-review-changes/references/review-lanes.md), preview adds `lanes` to the change with the lane and reasons for each file in the integrated result. The proposal digest covers it. Lane 3 stops integration until every selected block has a current approval of that exact proposal that also records `"review": "line-by-line"`.

```json
{"kind": "approve", "review": "line-by-line", "proposal": "<digest from preview>"}
```

Add the other decision fields shown above. Record it only after the named person confirms that they read every changed line. Never infer it from an ordinary approval, a fast reply or an agent's review. Lanes 1 and 2 keep every existing check, because a delegated merge still needs an approval of its exact proposal.

## Delegate and reconcile

Without separate delegation leave the proposal pending. Where authorized, the Foreman assigns a named executor, destination, exact scope, restrictions, deadline and operation ID (the proposal digest). Preserve the assignment before dispatch. For automated execution, [record the operation](recovery.md#record-and-verify-changes) on an open integration assignment. Use the proposal digest as its key, the executor ID as role and the project grant ID as attempt. Name the exact scope in the mandate, include approved evidence bindings and declare dependencies. Require zero incremental cost. Verify the brief and claim the operation before handoff. Pass the new receipt to the executor. The executor needs this outstanding claim. Other uncertain effects must be reconciled first. Verify the parent handoff, required independent review of the actual revisions, whole-feature review when applicable, project rules, competing branches and tests of the exact combination. Reconcile any worker effects. Confirm all current owner instructions including holds. A no-merge instruction always wins.

Use the project's existing protected integration mechanism. Give the executor the proposal and decision references, never credentials. Require the destination to verify authority, revocations, conditions and current tips at the effect, enforce the exact integrated tree and prevent duplicate effects. When the host cannot enforce these, stop at review. No direct fallback push. Recheck remaining proposals and record the verified outcome against the relevant blocks after landing.

### Optional project adapter

For automated execution the operator explicitly supplies an absolute path to a trusted project program. Review it independently of the proposed change. Never take a command or executable from a map, incoming branch or copied prompt. Verify its identity, permissions and allowed data flows first. No adapter is installed by default. The ordinary review and decision workflow requires none.

Use `integration.py execute` with the same arguments as preview, the latest receipt and the following additional options. Only use it for an authorized effect. The executor runs this command under the Foreman's coordinated handoff.

```text
--owner CURRENT_FOREMAN --executor DELEGATE --delegation PROJECT_GRANT_ID
--proposal REVIEWED_DIGEST --adapter ABSOLUTE_TRUSTED_EXECUTABLE
```

The program receives one JSON object on stdin with `version` 1, `action` and `proposal`. Use stdout for one JSON reply echoing action and proposal. Reject unknown versions or actions. Keep all messages within project permissions. The project is the authority for identity and effect receipts.

| Action | Destination contract |
| --- | --- |
| status | Read the durable operation by proposal. Return `state` of `absent`, `pending`, `blocked` or `merged`. A merged result needs a verified nonempty `receipt`. Never report absence for uncertain work. |
| check | Receive `handoff` containing the fresh report, owner, executor, delegation and restrictions, plus its `binding` digest. Recheck the authorized record, expected tips, combined tree, checks and executor. Echo the binding. Only on success return `authorized` true, nonempty evidence references `review`, `tests`, `parent`, `authority` and an offset ISO time `expires`. |
| apply | Receive the same handoff and binding plus `evidence` containing those five fields. Authenticate again. Atomically enforce the live grant, decision revisions, expiry, restrictions, checks, tips and tree. Reserve by proposal and refuse a different request for the same operation. Commit once and retain a durable receipt. Echo the action and proposal. The caller reads status independently. |

The helper does a fresh local check under the journal writer lock before apply. This cannot lock a remote project. After a timeout, crash or ambiguous reply, use status even if the journal, tips or grant have since changed.

```sh
uv run --offline --no-project python -B integration.py status \
  --proposal "$PROPOSAL" --adapter "$TRUSTED_EXECUTABLE"
```

Inspect the destination, PR, target and receipt. Reuse confirmed effects. Leave uncertain effects pending. Retry only after authoritative confirmation of absence and fresh verification. If a completed integration must be undone, open a separately authorized revert proposal. Preserve both receipts. After verifying a terminal result, the Foreman records the actual disposition and [finishes the claim](recovery.md#resume-an-adopted-run) with its evidence. A retry after a lost response starts by reconciling this claim, never by issuing a new one.
