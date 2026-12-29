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
5. Call `finish` with the agent's reply and `settled=True` only after independently confirming shutdown and reconciling any outstanding effects. Missing or mismatched replies keep the reservation. A verified reply ends the attempt. A hold, move or changed mandate leaves the answer available as evidence without an effect. A current answer commits its effect and consumes the attempt in one transaction. Read back with `inspect()` if the reply was lost. Replacements require a fresh approved assignment version.

There is no automatic retry, expiry or forced release. If the operator cannot confirm what happened, leave the reservation in place. Direct invocations, another database and writes outside this helper bypass its checks. Live Brood dispatch, containment, manager decisions, shared budgets and external effects still need separate trials.
