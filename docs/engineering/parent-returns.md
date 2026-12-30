# When a lead has already acted on a result

Two investigators send reports. The lead reads both and decides to combine them. A minute later Brood delivers the same two reports from its queue. Calling the model again could start the investigation twice.

The [parent decision store](../../scripts/parent_returns.py) lets a supervisor record which reports the lead considered. On restart the next lead can inspect the evidence, objections, cost, remaining work, decision and follow-up. A third investigator who reaches the same conclusion still gets a hearing.

## Where to use it

This is a library for supervised work in a checkout. It does not change Brood or write to GitHub. The supervisor must identify each return from the assignment record and Brood journal. Check the sender against the authorized immediate child, the issue path, attempt and result number within that attempt. Bind that source to the durable inbox ID. Record the revision that commissioned the work. Record the outcome (`finished`, `failed`, `stuck`, `partial` or `cancelled`) and name the blocker, even if the answer is “none”. Keep the original report with its evidence links, contrary findings, cost, completion time, unfinished work and proposal. Write “unknown” for unavailable facts. Use the same immutable record on replay.

Use `completed` for the time the report was completed. A partial report leaves work open. Give the next result a new notice and ordinal in the same attempt. A cancellation report records what was cancelled and why. Neither report proves a process stopped or authorizes a retry. Reconcile conflicting outcomes against the assignment and runner before acting. A later report after a change of authority still belongs to the original assignment.

A cancellation can arrive while the lead is preparing to read other reports. First check for [a recorded exit](#a-message-turns-up-after-a-recorded-exit). If there is none, check which instructions apply.

- **Earlier instructions.** If the supervisor commits a newly discovered report with `accept_late` between reservation and admission, the waiting call stays `not_started`. Confirming that late report does not release the call.
- **Current instructions.** A second `wake` with a cancellation can raise `Hold` because a batch is pending. That cancellation remains in the journal. The first call can still run. The supervisor must stop follow-up work, check the journal for held deliveries and reconcile them with the response before acting.

After admission the store cannot recall the call. Recheck the journal, owner controls and authority before publishing a decision or starting work.

Use this check when the lead first considers the results, including queued ones, and before paying for another automatic response. A transcript alone cannot establish what triggered a turn. Stock Brood at [3b9c2f7](https://github.com/dextermiguel/brood/blob/3b9c2f7f818fe00e18b3a68e18c2c120fdfc582a/server/lib/brood/server/conversation.ex#L1564-L1598) records inbox IDs separately. If the trigger, journal or source is uncertain, stop and investigate. Route ordinary user requests and tool continuations separately.

## Use one private file for the lifetime of the parent

Run from the repository root with uv and Python 3.10 or later on POSIX. Use a trusted local directory owned by the supervisor with mode 0700, outside the checkout and published records. Keep the file private. Protect it against replacement and rollback. Bind the project, unique run, complete parent path, mode and revision at first assignment. Keep the same file when the mode or instructions change. Keep controls and live work separate.

```python
from scripts.parent_returns import ParentReturns, Scope

scope = Scope(project="example/project", run="delivery-1", path=(1, 2),
              mode="research", revision="approved-plan-1")
store = ParentReturns.create(private_directory / "parent.db", scope)  # once
```

On every restart, reopen the same file with `store = ParentReturns(path, scope)`. Read `snapshot = store.context()` before deciding what to do. Check both `snapshot["handovers"]` for outstanding obligations and `snapshot["batches"]` for reports and decisions. A lead may owe a follow-up even when `store.history()` returns no batches. A repeated delivery may skip the lead entirely.

Reconcile the snapshot with the source journal, including held deliveries and notices received while a batch waited for a decision. Preserve unprocessed returns there until confirmed. Never initialize a replacement for a missing receipt.

1. Use [`wake_with_exits` for new supervised decisions](child-delivery.md#ask-the-lead). For existing work, [check compatibility and reconcile earlier decisions](#reading-a-history-that-includes-worker-exits) before switching. It checks every assignment before asking this store to reserve the eligible [returns](../../scripts/parent_returns.py). Never call `store.wake` directly for these reports. A parent’s instructions can stay the same after a child is replaced. The supervisor's fast local `current()` must return the live scope or `None` when paused or uncertain. It can run under a database lock. Recheck authorization before each external effect.
2. The store reserves new results before calling the local adapter outside the lock. The adapter checks the private history and passes only eligible fresh reports and a reviewed brief to the lead. The lead returns one Decision listing every fresh notice exactly once, the action, reason, outstanding obligations and next step. Keep evidence references in the reason. Before returning, the adapter must durably save the original response, even a malformed one, in a private receipt keyed by the exact parent, revision, source set and attempt. Keep the receipt available to the next supervisor. The library cannot preserve a callback response if a handover, validation failure or storage error prevents the write. Never dispatch follow-up work inside this callback.
   Both `wake_current` and `wake_with_exits` recheck authority inside the final write transaction. A change while waiting for that transaction leaves a reservation and the privately saved answer. The ordinary `wake` path retains its earlier behavior of saving a late answer for reconciliation. Neither path permits publishing it without a fresh check.
3. A **decided** result means the local answer is saved. Locate its batch by the exact fresh notice set in history, check authority, and record the decision on the authorized tracker. Include only permitted evidence. Never send raw history or private receipts to an external provider or tracker. The local adapter checks authority and selects permitted fields before any model call. For example, send an approved finding and remaining question while keeping source paths local. The callback view excludes archived decisions, supervisor notes and tracker references. Even current results can contain private material. After an uncertain write, read the tracker before attempting another write.
4. Verify which scope and batch the tracker record belongs to. Reconstruct the Decision from that independent read, preserving notice order. Call `store.confirm(batch_id, readback, current=current, tracker=reference)`. A **covered** result on a subsequent wake means every supplied result already has a confirmed decision. No lead callback ran. This says nothing about execution of the follow-up.

Check the callback’s `basis` and `original_basis`. A lead answered directly (`lead`) or its verified reply was recovered (`recovered`). A supervisor supplied a disposition (`supervisor`) or handled a late report (`late`). The original label survives a correction. A supervisor’s disposition alone cannot show that the lead weighed the report. Carry unexamined findings and obligations to the next authorized lead review even when the decision is confirmed. A verified non-start still requires manual resolution.

Record each attempted wake and its outcome in the private assignment record, including repeated or missed notifications, pauses and manual relays. The store leaves covered receipts unchanged. Reconcile the record against child completions to find omissions.

## Check publication and follow-up separately

If an unconfirmed answer includes private details or a wrong instruction, stop. Reconcile outstanding writes with the tracker first. If already published, preserve that record and obtain permission for a correction. Never post a second copy on an uncertain result. For an authorized replacement, use `store.supersede(batch_id, version=version, expected=original, replacement=safe, evidence=reference, current=current)` before publishing. The version starts at one and increases with each entry in the batch’s private `corrections` list. The supervisor must address the same notices, retain obligations and cite the reason and authority. After a lost correction reply, check the saved version and history before taking further action. Only the replacement can then be confirmed. Keep a tracker-safe alias for private identifiers and verify the mapping on readback. Hold when no safe publication is authorized.

On restart and after confirmation, inspect the assignment record for each planned action and each report up the tree. Key it by project, run, parent path, batch and specific effect. Check current authority and earlier attempts before dispatch. Record intent first, then the independently observed result, time and reference or reason for declining. An uncertain effect needs reconciliation with Brood and the tracker before another attempt. Never infer execution from a confirmed decision. If a prior plan has changed, obtain the required decision before acting.

## Recover after an interruption

On **Hold** or any exception, stop automatic action. Inspect `store.context()`, the assignment, the provider and the tracker. Establish that the original caller has stopped. Keep genuinely uncertain effects on hold. Elapsed time alone tells you nothing about whether a call ran.

- **not_started** means the store has not admitted the call. A waiting caller might still proceed. Stop it and verify that it has stopped before resolving the batch. **reserved** could mean a crash before calling or a lost answer after spending tokens.
- For a verified answer recovered from the original call, use `store.resolve(batch_id, answer, current=current, evidence=reference, basis="recovered")`. For a verified non-start or a settled call with no usable answer, obtain an authorized supervisor decision on every notice. Use the same method with `basis="supervisor"`. Cite the evidence and decision maker. Both paths save a decision without calling the provider. The former preserves the original authority. The latter records the current authority. Decision times show when this store saved the answer.
- **decided** requires the independent tracker check above, even after manual resolution. A conflicting or incomplete decision stays blocked. Never clear a reservation by deleting the file.

For a conflicting return, check the journal and source attempt independently. If a new inbox ID demonstrably repeats the same result, link the alias to the original in the private assignment record and present only the original receipt to the store. Record later cost information as a separate linked observation. Never edit an earlier payload or discard an unverified conflict. Keep disputed results on hold and process verified independent work separately.

## When the owner changes instructions

1. Stop the old caller and verify the new authority. Compare the journal with both parts of `store.context()`. Account for missing answers, costs, contrary evidence and obligations.
2. With the old handle call `store.handover(new_scope, current=current, evidence=reference, obligations=remaining)`. Use a fresh revision and a live check returning the new scope. Old handles stop working.
3. Reopen the same file with `store = ParentReturns(path, new_scope)` and check both parts of `store.context()` again. Confirmed reports stay covered. For a previously reserved or corrected result, use the recovery steps above. Unresolved batches block new calls.
4. For each previously unseen report from an earlier revision, verify the original assignment. For a new message after a recorded exit, follow [the conflict procedure](#a-message-turns-up-after-a-recorded-exit) instead. Otherwise call `store.accept_late(report, decision, current=current, evidence=reference)` under the new instructions. This records the supervisor’s decision and obligations without a provider call. Confirm the batch before resubmitting a mixed delivery. For reports under the current parent revision, recheck the children with [the supervised route](child-delivery.md#which-answers-can-the-lead-still-use).

A new supervisor can verify and confirm a previous decision. Confirmation records history. Check each proposed follow-up under the current instructions before acting.

Child attempt numbers must stay unique for that child across revisions. Use the assigned attempt and result number even after restart. Hold if the source cannot guarantee this. Local reservations cannot make a provider call, an owner edit and a tracker write atomic.

### A message turns up after a recorded exit

An investigator’s final answer turns up after the lead has acted on evidence that no answer arrived. Even if both outcomes say “failed”, that message may change what the lead would have decided.

1. Stop affected actions. Record the disputed message in the private supervisor journal and add its reference to [pending late work](foreman-decisions.md#when-evidence-arrives-after-closure-or-a-change-of-instructions). Verify the original sender, identity and attempt. A proven duplicate of an existing message follows the existing duplicate procedure.
2. For a genuinely new message after a recorded exit, preserve it separately under **any** revision, including an open mandate. Do not use `accept_late`, an ordinary wake, a new attempt number or a replay to force the message into the store. Keep the original exit and decision intact. Reconcile existing reservations first.
3. Ask the responsible authority under the current mandate for a verified disposition. In the private journal bind the disposition to the exact message, exit, affected decisions and their latest revisions. Record who decided, when, what effects and costs occurred, which obligations remain, any corrective action and the confirmed tracker and parent receipts. Keep sensitive details private. Escalate a change of scope to the owner.
4. Only after an independent check of that disposition, evidence, receipts and current authority may the supervisor remove the reference from `pending_late`. An unresolved dispute blocks new decisions under this parent. Recheck corrections. Separately authorized work outside this hold can continue.

### Reading a history that includes worker exits

The [supervised exit check](child-delivery.md#when-the-last-message-was-progress) records a verified silent failure or cancellation alongside the worker's progress. The exit and any new reports share one reservation. A separate database could lose the link between a sibling's answer and the lead's response to the stop. Keep this approach while one lead owns both decisions.

Worker reports use positive ordinals. Ordinal zero identifies a supervisor observation. Its notice starts with `supervisor-exit-1:sha256:`, reserved for this purpose. The notice identifies the dispatch within the project and run. The stored evidence binds its last report and original settlement. A conflicting observation or a new message for the same attempt after a recorded exit stops processing. Preserve the disputed evidence privately and reconcile it before any further action.

The first exit upgrades the file to version 4 in the reservation transaction. [Older readers](https://github.com/jeffdeville/clny-skills/blob/4517e69717aa82782e5db007d1f04666923ae0b8/scripts/parent_returns.py#L176) refuse it. Upgrade every reader and writer first. Check for earlier messages using the reserved prefix and resolve any collision before switching. Retain a compatible reader for recovery. If rolling back the application, stop affected decisions and reconcile using that reader. Never lower the marker or delete the history.

Stores marked version 2 remain readable. Recording the first partial or cancelled return raises a version 2 store to version 3 in the same transaction, including for late work. The [version 2 reader](https://github.com/jeffdeville/clny-skills/blob/99746882478720028c935f92759547663459bb5e/scripts/parent_returns.py#L165-L182) then refuses to reopen it. Verify every reader and writer before enabling the new outcomes. Reconcile any older callbacks still in flight. If support is uncertain, hold the entire affected batch privately. Never downgrade the marker or discard a report to resume.

The earlier draft used an incompatible file layout. Use this version for new assignments. If a prior file exists, retain it and reconcile its records with the supervisor before moving work. This version does not import or modify earlier draft files.

[Executable examples](../../evals/foreman/test_parent_returns.py) cover a mixed delivery, an interrupted callback, a pause and an independent readback. Run `uv run --no-project python -m unittest evals.foreman.test_parent_returns` from the root.
