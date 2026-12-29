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
