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

Use this path only for verified finished assignments with no blocker. For other structured outcomes use the issue handoff below. Take late reports and unsupported formats to supervised recovery. Never discard them or convert them to successes. The adapter checks the supplied batch. It cannot detect a whole assignment omitted from both sources or authenticate a journal.

## When work stops partway through

A child sends a partial answer, then finishes after a restart. Its sibling reports a failure. The lead needs to see the failure now, even if another child is still running. The [issue handoff](../../scripts/issue_handoff.py) checks a set of reports due to the same lead. It accepts issue paths of any depth. The supervisor still verifies the assignments and collects the native records.

Run this complete example from the repository root. The first message reports an obstacle. The second answers the outstanding question.

```sh
uv run --no-project python - <<'PY'
import json
from scripts.assignment_admission import Grant
from scripts.child_delivery import Delivery, Expected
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
message = Delivery(recipient="lead", sender="child", notice="delivery-a", body=answer)

from dataclasses import replace
from scripts import issue_handoff as handoff

progress = json.dumps(dict(json.loads(answer), outcome="partial", blocker="waiting for access",
                           evidence="one report saved", remaining="retrieve the second report"))
first = replace(result, body=progress)
last = replace(result, ordinal=2)
assignment = handoff.Assignment(grant=grant, sender="child", attempt=1,
                                notices=("progress", "delivery-a"))
updates = (
    handoff.Report(expected=first, notice="progress", outcome="partial",
                   blocker="waiting for access"),
    handoff.Report(expected=last, notice="delivery-a", outcome="finished", blocker="none"),
)
messages = (message, replace(message, notice="progress", body=progress))
window = handoff.Window(scope=parent, lineage=path, recipient="lead",
                        obligations=("check costs",), assignments=(assignment,),
                        reports=updates, deliveries=messages)
print([(r.child, r.ordinal, r.outcome) for r in handoff.collect(window=window)])
PY
```

Expect `[(30, 1, 'partial'), (30, 2, 'finished')]`. In live work, collect the partial answer as soon as it is due. When the final answer arrives, include the original partial answer again. The same parent store recognizes which notices already have confirmed decisions.

### Assemble the records independently

1. From the approved assignments and the supervisor's receipt index, build one `Assignment` per child attempt due for this decision. Supply the original grant, native sender, numeric attempt and every notice ID in result order starting at ordinal one. Include previously covered results of that attempt. Use separate windows for different attempts of one child or worker. Reconcile the previous attempt first. A sibling with nothing due can keep working. If a due report is missing, hold the window and reconcile it. A result cannot establish its own assignment or permission to act.
2. From each independently verified worker record, supply a `Report` with its `Expected` values, notice ID, outcome and blocker. A finished answer keeps the original eight fields and uses `blocker="none"` on the report. Other message bodies add exactly two text fields, `outcome` and `blocker`. Both must agree with the separate report. A partial answer can have no blocker. Explain the blocker for stuck, failed or cancelled work. A partial or stuck report can have a successor. Finished, failed and cancelled reports end this attempt. Escalate conflicting histories. A cancellation notice alone cannot establish that the process stopped.
3. From the verified parent inbox, supply the actual `Delivery` records. Preserve their IDs and exact bodies. The order of arrival and exact duplicate enqueues do not change the answer. Check that the issue and worker assignments still match the full path and current authority. Never invent a message for a missing or malformed reply. Preserve those records and use [supervised recovery](parent-returns.md) for unstructured failures, earlier mandates, missing notices or uncertain effects.
4. Supply the current outstanding obligations from the approved mandate and verified decision history. Use `collect` to match records. For live decisions, follow [the current reports check](#which-answers-can-the-lead-still-use) and choose [one decision route](#ask-the-lead). Never send the original window straight to `handoff.wake`. Parent instructions can stay the same when a child is replaced. Reconcile the source inventory first. The library cannot detect a whole assignment missing from every source.

The lower-level handoff provides historical messages to its trusted caller. Keep those messages private. Give the lead the approved brief described in [what the next lead needs](#what-the-next-lead-needs). Use the [Foreman checks](foreman-decisions.md) to verify the action and any obligations it would close.

In [the live incident](https://github.com/jeffdeville/clny-skills/issues/73#issuecomment-8212360632), a supervisor confused the original assignment with a change of instructions and hardcoded the list of issues. Reusing one check avoids asking each caller to interpret the first record and assemble returns by hand. It costs a full read of the due history per attempt. Reconsider that tradeoff if the supervisor can verify a durable prefix without losing conflicts across restarts. Existing successful deliveries keep their original references. Older readers reject the extra fields. Partial and cancelled reports require version 3 or later. A batch containing a supervisor exit observation [requires version 4](parent-returns.md#reading-a-history-that-includes-worker-exits). Check all readers before enabling these outcomes. Keep a compatible reader through recovery. Do not downgrade the store.

### If a replacement lead has a new inbox

Keep each multi-report attempt on the issue handoff route through completion. The original success-only route cannot check an omitted cancellation and could start a second decision.

Suppose the first report reached `lead` and was confirmed. The final report reached `replacement`. First verify the same logical assignment, current authority and uninterrupted issue revisions. Reconcile both journals, confirm that the former lead can no longer act and check for earlier effects. If the parent mandate changed, follow [the handover procedure](parent-returns.md). If only a child was replaced, keep its reports in the window and check them as described below.

- Set `window.recipient` to the new inbox. For the example, use `replace(assignment, prior_recipients=("lead",))`. Each earlier recipient corresponds in order to one notice starting at ordinal one. Keep each original delivery exactly as received. If an investigator stopped before the change, every notice for that attempt can belong to former inboxes. Any remaining reports must belong to the current inbox. Recheck these assignments during every refresh.
- `collect` only matches records. Before a new decision, either route requires every earlier report for current work to match a confirmed receipt in the same parent store. Only the fresh reports go to the callback. Never move old messages to the new inbox by editing their recipient or ordinal.
- For current work, reconcile an unconfirmed report in its original inbox before using the new one. For any existing reservation, reconcile the whole call first. Missing proof or an uncertain effect requires a supervised hold. A change of inbox alone grants no authority.
- Suppose a replaced investigator sent progress to the first lead. Neither lead acted on it. Verify both journals, call records and effects, including that there was no reservation. Record that finding with the exact reports in the private journal referenced by `Clearance.evidence`. In `unused_prior`, list the notice IDs of precisely these unused earlier messages from excluded attempts, in `collect` order. For example, supply `("progress",)` even if progress was the investigator’s only message before cancellation. Verify the silent exit separately. Keep the full exclusion. The next lead can now consider the other investigator’s answer. Never use this for a confirmed receipt, a pending call or work that is still current.

Run `uv run --no-project python -m unittest evals.foreman.test_issue_handoff` for [the handoff tests](../../evals/foreman/test_issue_handoff.py). They exercise a local store with simulated callbacks. This code does not install a listener, grant authority or restart a worker.

## Which answers can the lead still use?

Two investigators finish. You replace one assignment before the lead acts. The original answer and its cost belong in the record. Only the other investigator’s answer should guide the next decision. Checking the parent issue alone misses the change because its instructions stayed the same.

Use the [current reports check](../../scripts/current_reports.py) for active and completed attempts under one open parent mandate. In [the local control check](https://github.com/jeffdeville/clny-skills/issues/71#issuecomment-8212918388) five answers reached their inboxes. Two were obsolete when recorded. A later pause invalidated two more permissions. Check again when preparing the decision.

### Try the sibling example

Run this [worked example](../../evals/foreman/test_current_reports.py) from the checkout.

```sh
uv run --no-project python -m unittest evals.foreman.test_current_reports.CurrentReports.test_replace_after_settlement_leaves_one_current_answer_even_after_restart
```

The simulated lead should receive issue 502 once. The supervisor keeps the answer to 501 separately. Reopening both stores and submitting the deliveries again should produce no call.

### Prepare a decision

One trusted supervisor must serialize decisions for this parent, including every writer to its history. Use the same private assignment store, parent store and journal across restarts. Use this check exclusively for the assigned work. It checks a supervisor’s records. It cannot discover missing assignments, authenticate a tracker or prevent another caller from bypassing it.

1. Keep the full [issue handoff](#when-work-stops-partway-through) window. Match all notices with `collect` before excluding any. Keep each attempt’s entire sequence, including progress before a failure or cancellation. Use this same checked route for progress, blockers and later completion. Never bypass it by passing an unfiltered history to a lead. If the parent mandate changed, follow [the handover procedure](parent-returns.md) instead.
2. Verify each launch from independent worker and runner records. Supply one `Launch(attempt=grant.attempt, sender=sender, native=native)` per assignment. The Brood sender identifies the inbox message. The native identity identifies the actual launch. Reconcile the final outcome, effects and costs, including unknown costs, separately from the individual progress reports.
   For a running attempt, set `Launch.active_evidence` to a verified reference for that live process. Recheck liveness independently on every refresh. Only a partial or stuck report qualifies. Keep the slot, unfinished effects and costs open even if the assignment has been replaced. An uncertain start or exit requires reconciliation. After verified settlement clear the live reference and supply the entire prefix again. The lead sees only new eligible reports.
3. Inspect the [assignment store](supervised-admission.md). Verify the owner’s instructions, all revisions, the present control version and any pause, release or replacement. A release cannot restore old permissions. Resolve every stale report independently, including any previous use. Record the cause, authority, obligations, original evidence, costs, contrary findings and disposition in the private journal. Check uniqueness by notice and by child, attempt and ordinal across the whole journal. Preserve earlier decisions. Never enter a stop for the entire parent to exclude a child.
4. Check every prior decision and [outstanding obligation](foreman-decisions.md). A pending answer, unresolved escalation, missing history, unverified release or uncertain effect blocks the decision. Keep an immutable reference to the verified disposition of the complete window. Save the current `history_ref(store)` with it. This fingerprint covers private corrections. It cannot prove permission.
5. Build a `Clearance` from that independent determination. Supply `window`, the tuple of `launches`, the saved `history` fingerprint, `control_version` and the `evidence` reference. For `excluded`, supply the exact tuple of previously reconciled obsolete returns in the order produced by `collect`. Include their earlier progress. Use an empty tuple when none are obsolete. Never generate a clearance from a stale flag alone.
6. Explain every excluded assignment to the lead in `exclusions`, in assignment order. Include one `Exclusion` per affected child with the issue number, numeric attempt, all its ordered notice IDs, an approved reason, a safe disposition reference and the replacement status. For example, “The owner changed the comparison. A second answer is still due.” Retain that obligation until resolved. Keep the obsolete text out of the explanation. An exclusion cannot close the parent’s work.

### What the next lead needs

Include one `EarlierDecision` in `previous` for every confirmed batch in its original order. Use the batch ID, ordered notice IDs, deciding revision, original basis, effective basis and action after corrections. For `original_basis`, use the first correction’s saved basis or the batch basis if there were no corrections. A supervisor can correct a lead’s decision or another supervisor’s decision. Keep that distinction visible. Add the approved reason, evidence references and remaining risks. Mark obsolete notice IDs in that batch’s `replaced` tuple. Check dependencies outside today’s inbox too. If an earlier decision quoted a replaced answer, explain what changed using a safe disposition reference. Never copy the obsolete answer into a summary. Include an approved explanation in `handovers` for each change after the founding instructions. Hold if the lead cannot see enough to decide. The check compares identities, coverage and recorded actions. The supervisor verifies the meaning and disclosure of every summary.

A worker can stop after sending only a progress update or a blocker. Verify independently that it sent no terminal message. Put the evidence reference in `Launch.no_final_message` only in that case. A missing receipt is insufficient. Keep the original partial or stuck report unchanged. A verified cancellation or failure can end that attempt. Success requires a matching finished report. For a current assignment a terminal report must agree with the settlement. A conflicting report stays on hold.

A replaced worker can finish its answer before the process is cancelled. It can also exit successfully after sending only progress. Preserve both facts. Verify the exact last message, absence of any further message, exit, effects and costs independently. Only for a settled obsolete attempt whose outcomes differ, set `Launch.reconciled_difference` to the private verification reference. Use this instead of a live or missing-message reference and include the complete exclusion. A missing receipt, uncertain effect or unresolved conflict still holds the decision. The supervisor retains both outcomes. The lead sees the approved explanation of the missing work and can consider the sibling’s answer.

### Reconsider an answer after a pause

Suppose two investigators finished before a pause. During the pause the owner replaced one investigation. After an authorized release, the other answer may still be useful. Neither worker needs to start again. Their old launch permissions stay invalid.

By default, both reports remain excluded. To consider the unchanged work, verify the latest release, all path revisions, dependencies including replaced descendants, the original messages, outstanding obligations, prior use and corrections, process status, costs, permission to disclose and the current purpose. Check for other holds. Record fresh independent permission for this exact attempt and its entire ordered set of reports at the current control version. Set `Launch.reuse_after_release` to that private reference. Keep the original reports in the window and omit only this newly approved attempt from the exclusions. Retain its complete history in the journal. Repeat the review after any further control change.

The launch record must show an older generation and the same revision at every level. The reference cannot override a replaced path, an uncertain call, a conflicting outcome or the checks on earlier inboxes. The same rules apply to progress and work that finished during the pause. Never release a retired run. Reusing evidence conveys no permission to launch, retry or act on a decision.

### Ask the lead

For new supervised work use `wake_with_exits` in [current_reports.py](../../scripts/current_reports.py). Run it when a report arrives, when you verify a worker has stopped, and when you reconcile outstanding assignments after restart. The supervisor supplies those events. The library has no background listener.

```python
from scripts.current_reports import wake_with_exits

status = wake_with_exits(admission=admission, store=store, clearance=approval,
                         authorized=refresh, decide=lead)
```

The older `wake_current` takes the same arguments and only asks about new worker reports. Keep that route for existing work until you can account for all earlier decisions and [upgrade every reader](parent-returns.md#reading-a-history-that-includes-worker-exits). Use a single route per parent. Never switch routes to get past a hold.

- On every call, `refresh()` must independently check current permission and reread the approved records. Return the same determination with stable ordering or return `None` on doubt. Never echo the input as proof. Keep this check local and fast. It may run under the parent lock, so avoid network calls and parent store access.
- `lead(fresh, brief)` receives fresh eligible reports. The brief carries the current scope, obligations, reviewed history, handovers, exclusions and eligible settlements. Each settlement and each entry in `active` names the child issue, numeric attempt and last notice. Never infer those numbers from a message ID. Active assignments cover only workers in this window, including replaced workers still running. Match these references to the supervisor’s private journal for final costs, exit evidence and open effects. Those private settlement fields stay out of the brief. Include approved cost information in the report or reviewed summary when needed for a decision. Use the reports in `fresh` and the approved summary for each fresh exit. Never infer an answer from the settlement status alone. Consider a failure or cancellation separately from the worker’s own words. Treat it as a blocker when deciding what remains. Keep obsolete answers out of prompts, including quoted history. Save the response privately before returning a decision covering exactly those notices. Never start follow-up work here.

### When the last message was progress

An investigator proposes checking a missing invoice. The lead agrees. Then the investigator stops without doing the check. Replaying the proposal tells the lead nothing new. The [earlier manual recovery](https://github.com/jeffdeville/clny-skills/issues/134) needed a separate request to decide who would finish the work.

1. Verify the complete source history, process identity, effects, price or unknown cost, and absence of another message. Settle the failed or cancelled attempt in the assignment record. Retain the original delivery and set `Launch.no_final_message` as described above. A worker that never reported at all still needs separate reconciliation.
2. Before presenting a new exit, verify that nobody already decided what to do about it. Check previous calls, private records, tracker updates and decisions about siblings that might have addressed it. Put the private reference for that check in `Launch.exit_unanswered`. Withhold it if another response exists or a call is uncertain. Reconcile those cases under supervision. Never use an empty store to force another call. A verified outside response stays in the private history. Account for it in the approved earlier decision summary and obligations. Once independently reconciled, omit that resolved attempt from the next due window when considering a sibling. Keep unresolved work on hold.
3. Supply a disclosure-approved `Launch.exit_summary` for each new exit. Verify the exact dispatch, attempt and last message. Preserve the approved summary with the clearance and call record privately before contacting the lead. For example, use `ExitSummary(last_notice="invoice-1", evidence="Invoice list in issue 30", contrary="The vendor says it sent the invoice", cost="unknown", blocker="The investigator stopped", remaining="Check the missing invoice", proposed="Ask accounting for the receipt")` from `scripts.current_reports`.
4. Rebuild the clearance from the verified records. Pass the original reports unchanged. The new route adds a supervisor observation to `fresh` for each eligible unanswered exit. Check `item.is_exit` before interpreting an item as a worker report. Match `item.notice` to `settlement.exit_notice` in the brief to find the last actual report. Use that settlement’s `summary` for the evidence, contrary findings, cost or “unknown”, blocker, unfinished work and proposed action. The exit observation alone cannot supply those facts. Only new exits receive summaries. Give the lead the approved evidence and cost once. Do not charge the worker again or parse the observation as a worker proposal.
5. Require a decision covering every fresh notice, including any new sibling results. Preserve the unfinished check as an obligation, record who will act next and confirm the exact decision against the tracker. An old progress decision stays intact. Keep exit and receipt times, missed calls, manual help and the decision link in the private journal. Link the [assignment report](assignment-report.md) by project, run and assignment. Use only its supported events for opportunities, actual attempts, results and decisions. Record costs once and mark unknowns explicitly. Verify the follow-up separately.
6. On restart, reconcile pending decisions before a new call. An exit already confirmed here needs no new unanswered attestation. Keep the no-message evidence. If the owner replaces that work, mark both the worker notices and the associated exit notice as replaced in the earlier decisions. For a later conflicting result, use [the private disposition procedure](parent-returns.md#a-message-turns-up-after-a-recorded-exit), even if the worker was replaced. Once the parent is clear, rebuild a separate verified window for unaffected siblings and preserve the prior disposition in the approved history.

A `covered` response means a disposition exists for the items on this route. A supervisor may have resolved a reservation. Check the original and effective basis, corrections and independent call receipts before counting a lead review. The older route can return `covered` while the exit still needs attention.

An `excluded` result means every report has a supervisor disposition outside the parent store. No lead was called. For a mixture, `covered` and `decided` refer only to eligible reports and any exit observations included on that route. Recheck permission before any effect. Confirm a decision against the actual tracker. On `Hold`, inspect both stores and the private journal before proceeding. A call may already have happened. Recover the entire reservation without replay.

### If a worker exits while the lead is answering

Keep one supervisor in charge of settling the attempts in this decision. Record every exit and cost immediately in the journal. Apply a verified settlement before opening the decision or after reconciling a call already in progress. Other workers can continue. Never delay a pause, misreport a worker as live or keep using a clearance after an exit.

A change to any included attempt, even a replaced worker, deliberately holds this decision. The lead saw a particular set of active workers, obligations and costs. An exit can change what still needs doing. We accept the cost of checking the saved answer instead of letting a decision based on old information authorize new work.

If permission changed before the call, check for a verified non-start. If a lead already answered, match the saved response with the original notices, reconcile effects and [recover the answer](parent-returns.md) with the recovered basis. Preserve its original assumptions and assess the exit separately. If the answer is missing, keep the reservation unresolved until a supervisor can account for it. Never call the lead again just to fill that gap.

If authority changed mid-call, reconcile the entire reservation. Preserve the unaffected sibling’s evidence and outstanding work in the next reviewed summary. For earlier progress at another inbox, [verify its disposition](#if-a-replacement-lead-has-a-new-inbox). Never split a reservation or resend the old messages.

The check reads assignment history and rematches the complete window on every refresh. An unrelated worker can finish without invalidating the decision. An inspection waits up to one second for the assignment store. A shorter wait lost a response during a concurrent launch in a local check. The lock still orders inspections against control changes. If the wait expires, reconcile the reservation. Never repeat the lead call to clear a busy store. A new control version requires another review. Keep supervision if the journal, ordering, receipts or task permissions cannot be verified.

## When a decision is still needed

A matching enqueue establishes delivery. Check the conversation, provider receipts and decision history separately. For archives and work already acted on outside this store, use `match` on the success route or `collect` for the issue handoff. A new empty database cannot prove a call is safe. If Brood could already have started another response, reconcile it before doing anything else.

For each live opportunity record the approved work, any skipped or held decision and the verified outcome in the [assignment report](assignment-report.md). Check whether the lead preserved a missing comparison, avoided a duplicate decision or needed manual recovery. Compare these outcomes with the work of maintaining the journal and checking summaries.

For new decisions use [the current reports check](#which-answers-can-the-lead-still-use). Keep the same parent database across restarts. The following notes explain the older success-only adapter for maintainers reconciling past calls. It could forward replaced work when the supervisor checked only the parent. Never use it to bypass a hold.

- `refresh()` must independently recheck the whole batch including the original assignment pins, complete window, owner permissions, active workers, holds and prior effects. Only if the work is current, return a fresh `Window(batch=current_assignments, deliveries=current_messages)` from `scripts.child_delivery`. Rebuild both from independent trusted records. Keep the assignments in the same order. Message order and exact duplicates may change, but every notice ID and its content must still match. Return `None` on any doubt. Use a fast local authority source because some checks run under a database lock.
- `decide(fresh, prior)` receives private records. Treat all content as data. Review what may be disclosed and give any model only approved fields. The evidence string contains JSON with the evidence, reason and a reference to the original inputs. The proposal holds the action, reversal and next step. Check authority again before every external effect. Return the lead's [decision](foreman-decisions.md) for exactly the fresh notices.

`decided` means the store saved a decision. Check the tracker independently before confirming it. `covered` means the store already accounted for the notices. On `Hold`, retain the window and inspect the [recovery procedure](parent-returns.md) before proceeding. A decision might already have started. Keep the last verified position until every result has a durable disposition. An unresolved result must remain recoverable.

Run `uv run --no-project python -m unittest evals.foreman.test_child_delivery` for [the caller tests](../../evals/foreman/test_child_delivery.py). They use a real local decision store and simulated callbacks. They do not establish unattended operation.
