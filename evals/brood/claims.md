# Rehearse one claim per issue and worker

The [Brood board trial](https://github.com/jeffdeville/clny-skills/issues/71#issuecomment-8194141338) produced one winner for a card, then let the same winner hold another active card. In this synthetic exercise the operator uses one private [SQLite store](claim_receipts.py) for all claims. Its two unique indexes cover both races across local processes. No board checkout runs alongside it. GitHub still owns the issues and decisions.

From the repository root, run the [tests](../foreman/test_claim_receipts.py).

```sh
uv run --no-project python -m unittest discover -s evals/foreman -p test_claim_receipts.py
```

The tests simulate the tracker, operator observations and worker replies. They use real local processes for the claim races. The only controlled effect is an entry in the local `effects` table.

## What the operator supplies

1. Use `Receipts(directory, observe)` with one private absolute directory for the trial. Call `create()` once. On recovery use the same directory and `inspect()`. Stop on a missing database. Keep the store outside worker access and preserve it until all attempts are reconciled.
2. Supply a fresh `Observation` on each call to `observe()`. Use the [issue contract](contract.md) to resolve the current path, verify mandates independently of the approved bindings and check actual execution parents. The helper trusts these inputs. It cannot authenticate evidence or lock a remote decision.
3. Call `claim` immediately before a simulated launch with the issue ID, approved prior bindings and the worker's fixed slot (`one` or `two`). Only a new successful claim permits one launch. Use its fresh state directory. Never resume with `--agent-id`. Treat a lost reply or timeout as possibly running. Inspection never authorizes a second launch.
4. Call `bind` with the launch ID, state directory and actual agent ID observed by the operator independently of the answer. An agent ID can bind only once. A mismatch leaves both the slot and issue reserved.
5. Call `finish` with the agent's reply and `settled=True` only after independently confirming shutdown and reconciling any outstanding effects. Missing or mismatched replies keep the reservation. A verified reply ends the attempt. A hold, move or changed mandate leaves the answer available as evidence without an effect. A current answer commits its effect and consumes the attempt in one transaction.

## Close a failed attempt

If a bound worker exits without a usable reply, independently verify its state directory, identity and shutdown from private operator records. Reconcile every possible effect before calling `reject`. Keep the evidence and reason private. The helper trusts the operator's checks. A timeout or a worker's own account cannot establish shutdown.

```python
store.reject(launch.id, observed_state=state, agent_id=agent_id,
             evidence="Exit 1, no reply", reason="Worker failed",
             stopped=True, reconciled=True)
```

The first terminal operation wins. If its reply is lost, reopen the same store and call `inspect()`. A rejection stores the evidence in `response` and its reason in `rejection`, releases the slot and issue together and records no effect or parent decision. Late replies cannot replace it. A replacement requires a fresh approved assignment version and a new successful claim.

Existing stores keep their reservation indexes. The first rejection adds a table for reasons in the same transaction. Older readers see a terminal response without an effect and cannot distinguish failure from a stale answer. Use the updated reader before interpreting that evidence.

There is no automatic retry, expiry or forced release. If the operator cannot confirm what happened, leave the reservation in place. Direct invocations, another database and writes outside this helper bypass its checks. Live Brood dispatch, containment, manager decisions, shared budgets and external effects still need separate trials.

## Resume a parent with a failed child

Use [parent_packet](parent_packet.py) to prepare the private part of a fresh lead's briefing. Give it the parent ID, an approved list of direct `(issue, Binding)` commissions including superseded ones, the latest `Observation`, the complete result of `inspect()` and the parent's recorded dispositions keyed by launch ID. Use the original question as the mandate scope. Include only questions and decisions still permitted for this reader. An incomplete inventory can hide a commission that never acquired a claim.

Each row keeps the question, issue, assignment and criteria together. The launch ID points to evidence in the private store. An unresolved launch may have started. An unknown attempt has no matching receipt. A rejected answer failed validation. A withheld answer settled without a local effect. A returned answer had a local effect when recorded. None of these states settles the parent's question.

The separate `current` field compares the entire launch path against today's observation. It is null without a launch. A null disposition means no decision was supplied. Recheck permissions before supplying evidence or acting. Never copy the store, raw answers or private fragment to a public map. The helper neither wakes a manager nor authorizes a retry.

Run the [packet tests](../foreman/test_parent_packet.py) with `uv run --no-project python -m unittest discover -s evals/foreman -p test_parent_packet.py`. They reopen a synthetic ledger and check the serialized briefing. Whether a fresh lead uses it correctly requires a separate trial.

## Check a worker return and a dependent decision

The [private return check](return_review.py) is an alternative to asking a worker to copy three long identifiers in the [role rehearsal](roles.md). The operator still verifies all three. Use this path only for a fresh, authorized synthetic assignment. Preserve the original validation and receipts for existing trials.

1. Call `worker_brief(store, launch=...)` with the full launch ID from the new claim. Include its question, criteria, powers and exact reply instructions with approved evidence. Ask the worker to copy the eight-character reference into the response. The reference is a label. Never use it to select a worker, load a receipt or grant access. A collision stops this path for reconciliation under full IDs.
2. Independently observe and bind the worker. Retain the exact reply privately. After verifying shutdown and reconciliation, call `settle_return` with the original launch ID, observed state directory, worker identity, raw reply and private evidence locator. Inspect the receipt before using a result. The check verifies the response envelope. Review the answer against the task separately. Recheck current authority before any relay or action.
3. Build the private parent packet from the full ledger and authorized commissions. Pass it to `review_batch` with verified decisions read from the parent, keyed by full launch ID. With no verified decision, leave that ID out. The batch ignores the earlier free-text summaries. Each rejection has a limited explanation. An unknown or unresolved attempt stays visible for reconciliation. A timeout cannot release it.
4. Ask the lead for one JSON object keyed by the short references of **all undecided terminal attempts** in this parent review. Each value needs an action (`accept`, `stop`, `escalate` or `retry`), a reason and remaining obligations in `remaining`. A dependent repeat, including under a different issue, also needs a `change` explaining the different evidence, premise or capability. Without one, escalate. The lead owns that judgment. Review the substance before accepting a new commission.
5. Call `decisions` on the same batch and raw response. Record the proposed decisions on the authorized parent under full IDs. Read back the parent, compare the proposed batch with `check_readback` and rebuild from current records. Resolve any new terminal returns and recheck the entire mandate before dependent work. An unrelated sibling can continue. No check writes to a tracker, launches work, settles a silent worker or proves that a changed premise matters.

The [synthetic tests](../foreman/test_return_review.py) reopen the store, keep failures distinct and compare simulated readbacks. Run `uv run --no-project python -m unittest discover -s evals/foreman -p test_return_review.py`. A fresh worker and lead still need to demonstrate the behavior.

## Brief a replacement lead

In a fresh assessment, account for each direct attempt before briefing the lead. Match the tracker assignment, native delivery and inspected receipt. A lead may return a valid intermediate decision before it finishes. Keep those earlier turns in history. Include every delivered terminal attempt in the review batch. Keep missing deliveries and unresolved launches open for reconciliation. Handle a confirmed failure before launch by its commission separately. Never invent a receipt.

Give the lead the result of `lead_brief(rows, verified=facts)` with the unchanged rows from `review_batch`. Keep the original rows private for `decisions`. Check the audience for questions, recorded decisions and supporting evidence. Supply approved evidence separately. Do not send full launch IDs in surrounding history.

For example, a museum lead delegated a count to a clerk. The clerk started, but the lead's later retry decision omitted a required field. The parent still needs to decide what to do with that failed report.

```python
facts = {
    lead_report.id: Progress(earlier_turns=1, narrower_launches=1,
                             diagnosis="missing_retry_change")
}
brief = lead_brief(rows, verified=facts)
```

The operator counts completed earlier turns on that direct assignment and verified starts it commissioned, through the report time. Verify counts against private receipts and execution history. Leave unknowns unset. Zero requires evidence. A start proves neither completion nor usefulness. Only the immediate lead decides its own children's reports.

For an unspecified rejection, use `missing_retry_change`, `wrong_decision_keys` or `invalid_role` only when the operator verified that cause against the original validation. Never forward rejected text. Counts and diagnoses are supplied observations. The helper checks their shape and association, and cannot independently establish their truth.

The lead sees the required keys in `decide_now` with the available actions and fields for each. The current mandate is a snapshot. Recheck it before action. The checks do not repair malformed JSON, assess the value of a proposed change or prove that a fresh lead will use the brief correctly.
