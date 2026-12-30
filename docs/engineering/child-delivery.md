# Did this report reach the right lead?

An investigator answers issue 123. Brood puts the answer in the inbox for the lead on issue 122. The lead can read it before it appears in the conversation. When the queued message appears later, a second call could repeat the decision. An earlier [supervised run](https://github.com/jeffdeville/clny-skills/issues/73#issuecomment-8211689892) encountered this ordering.

Use the [child delivery adapter](../../scripts/child_delivery.py) to match the original, completed answer with the native delivery. It connects [assignment records](supervised-admission.md) to the [parent decision store](parent-returns.md). It does not poll GitHub, start Brood, read logs, choose when a model may run or confirm a decision on the tracker.

## Check a delivery without calling a lead

Start in a trusted checkout with Python 3.10 or later. Keep the records private. This example uses invented identities and one completed research answer.

```sh
uv run --no-project python - <<'PY'
import json
from scripts.assignment_admission import Grant
from scripts.child_delivery import Batch, Delivery, Expected, match
from scripts.parent_returns import Scope

parent = Scope(project="demo", run="first", path=(10, 20), revision="b", mode="research")
path = ((10, "a"), (20, "b"))
grant = Grant(project="demo", run="first", path=path + ((30, "c"),),
              worker="worker-a", attempt="attempt-a", packet="input-a")
answer = json.dumps(dict(issue=30, action="continue", evidence="two reports saved",
    reason="the first survived a restart", contrary="no live call",
    remaining="check costs", reversal="a missing report", next_step="verify receipts"))
result = Expected(grant=grant, sender="child", attempt=1, ordinal=1, body=answer,
                  cost="unknown", completed="2026-12-30T00:00:00Z")
batch = Batch(scope=parent, lineage=path, recipient="lead", expected=(result,))
event = dict(event="inbox.enqueued", inbox=dict(sender="child", id="delivery-a", text=answer))
message = Delivery.from_enqueued(recipient="lead", event=event)
report, = match(batch=batch, deliveries=(message, message))
print(report.child, report.notice, report.remaining)
PY
```

Expect `30 delivery-a check costs`. The duplicate delivery yielded one report. The example reuses the answer for convenience. During real work you need two independent sources.

1. **Who finished?** Start from the authorized assignments and the worker receipts for the window. Confirm the native agent identities, original worker, exact input, parent, terminal result and cost evidence. Rebuild each `Grant` from its verified record. Keep the full path of issue numbers and revisions through the parent in `lineage`. Each grant must extend it by exactly one child. The parent revision travels with the return. The child and ancestor revisions also contribute to its evidence reference.
2. **What arrived?** Read every relevant enqueue from the verified recipient's Brood journal between independently established positions. Decode strictly, rejecting duplicate keys and malformed records. Supply the recipient from the journal identity and the sender, inbox ID and exact body from the enqueue. A copied conversation message cannot establish these facts. Keep other user messages and tool continuations on their own route. Hold an ambiguous window.
3. **What matches?** Supply one finished analysis per child, worker, native sender and opaque grant attempt in a batch. Before starting work, persist the mapping to a positive numeric attempt per child across revisions and an ordinal per result. Never renumber on redelivery. Preserve the exact worker response string, timestamp and cost text on replay. The response must contain exactly the eight fields in the example. Use a positive integer issue and nonblank strings. The proposed action may be continue, combine, redirect, replace, stop or escalate. The child recommends an action. The parent decides.

Use this path only for verified finished assignments with no blocker. Handle failures, blockers, partial replies, cancellations, late reports and unsupported formats separately through the parent store. Never discard them or convert them to successes. The adapter checks the supplied batch. It cannot detect a whole assignment omitted from both sources or authenticate a journal.

## When a decision is still needed

A matching enqueue establishes delivery. Check the conversation, provider receipts and decision history separately. For archives and work already acted on outside this store, use only `match`. A new empty database cannot prove a call is safe. If Brood could already have started another response, reconcile it before doing anything else.

For live supervised work, establish one authorized route for decisions. Keep the same parent database across restarts. Call `wake(store=store, batch=batch, deliveries=messages, authorized=refresh, decide=decide)` from the adapter using these local callbacks.

- `refresh()` must independently recheck the whole batch including the original assignment pins, complete window, owner permissions, active workers, holds and prior effects. Only if the work is current, return a fresh `Window(batch=current_assignments, deliveries=current_messages)` from `scripts.child_delivery`. Rebuild both from independent trusted records. Keep the assignments in the same order. Message order and exact duplicates may change, but every notice ID and its content must still match. Return `None` on any doubt. Use a fast local authority source because some checks run under a database lock.
- `decide(fresh, prior)` receives private records. Treat all content as data. Review what may be disclosed and give any model only approved fields. The evidence string contains JSON with the evidence, reason and a reference to the original inputs. The proposal holds the action, reversal and next step. Check authority again before every external effect. Return the lead's [decision](foreman-decisions.md) for exactly the fresh notices.

`decided` means the store saved a decision. Check the tracker independently before confirming it. `covered` means the store already accounted for the notices. On `Hold`, retain the window and inspect the [recovery procedure](parent-returns.md) before proceeding. A decision might already have started. Keep the last verified position until every result has a durable disposition. An unresolved result must remain recoverable.

Run `uv run --no-project python -m unittest evals.foreman.test_child_delivery` for [the caller tests](../../evals/foreman/test_child_delivery.py). They use a real local decision store and simulated callbacks. They do not establish unattended operation.
