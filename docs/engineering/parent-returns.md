# When a lead has already acted on a result

Two investigators send reports. The lead reads both and decides to combine them. A minute later Brood delivers the same two reports from its queue. Calling the model again could start the investigation twice.

The [parent decision store](../../scripts/parent_returns.py) lets a supervisor record which reports the lead considered. On restart the next lead can inspect the evidence, objections, cost, remaining work, decision and follow-up. A third investigator who reaches the same conclusion still gets a hearing.

## Where to use it

This is a library for supervised work in a checkout. It does not change Brood or write to GitHub. The supervisor must identify each return from the assignment record and Brood journal. Check the sender against the authorized immediate child, the issue path, attempt and result number within that attempt. Bind that source to the durable inbox ID. Record the revision that commissioned the work. Say whether the investigator finished, failed or got stuck (`finished`, `failed` or `stuck`) and name the blocker, even if the answer is “none”. Keep the original report with its evidence links, contrary findings, cost, completion time, unfinished work and proposal. Write “unknown” for unavailable facts. Use the same immutable record on replay.

Use this check when the lead first considers the results, including queued ones, and before paying for another automatic response. A transcript alone cannot establish what triggered a turn. Stock Brood at [3b9c2f7](https://github.com/dextermiguel/brood/blob/3b9c2f7f818fe00e18b3a68e18c2c120fdfc582a/server/lib/brood/server/conversation.ex#L1564-L1598) records inbox IDs separately. If the trigger, journal or source is uncertain, stop and investigate. Route ordinary user requests and tool continuations separately.

## Use one private file for the lifetime of the parent

Run from the repository root with uv and Python 3.10 or later on POSIX. Use a trusted local directory owned by the supervisor with mode 0700, outside the checkout and published records. Keep the file private. Protect it against replacement and rollback. Bind the project, unique run, complete parent path, mode and revision at first assignment. Keep the same file when the mode or instructions change. Keep controls and live work separate.

```python
from scripts.parent_returns import ParentReturns, Scope

scope = Scope(project="example/project", run="delivery-1", path=(1, 2),
              mode="research", revision="approved-plan-1")
store = ParentReturns.create(private_directory / "parent.db", scope)  # once
```

On restart open `ParentReturns(path, scope)` and inspect `store.history()`. Never initialize a replacement for a missing receipt. Reconcile the journal against **all** the records, including any notices that arrived while a batch waited for a decision. Preserve unprocessed returns in the source journal until confirmed.

1. Call `store.wake(returns, current=current, decide=lead)` with a tuple of verified [Return records](../../scripts/parent_returns.py). The supervisor's fast local `current()` must return the live scope or `None` when paused or uncertain. It can run under a database lock. Recheck authorization before each external effect.
2. The store reserves new results before calling `lead(fresh, prior_history)` outside the lock. The lead sees all batches and the initial and subsequent mandates under `prior_history["batches"]` and `prior_history["handovers"]`. The lead returns one Decision listing every fresh notice exactly once, the action, reason, outstanding obligations and next step. Keep evidence references in the reason. Never dispatch follow-up work inside this callback.
3. A **decided** result means the local answer is saved. Inspect the batch in history, check authority, and record the decision on the authorized tracker. Include only permitted evidence. After an uncertain write, read the tracker before attempting another write.
4. Verify which scope and batch the tracker record belongs to. Reconstruct the Decision from that independent read, preserving notice order. Call `store.confirm(batch_id, readback, current=current)`. A **covered** result on a subsequent wake means every supplied result already has a confirmed decision. No lead callback ran.

## Recover after an interruption

On **Hold** or any exception, stop automatic action. Inspect `store.context()`, the assignment, the provider and the tracker. Establish that the original caller has stopped. Keep genuinely uncertain effects on hold. Elapsed time alone tells you nothing about whether a call ran.

- **not_started** means the supervisor saw the authorization check stop this call before reaching the lead. **reserved** could mean a crash before calling or a lost answer after spending tokens.
- For a verified answer recovered from the original call, use `store.resolve(batch_id, answer, current=current, evidence=reference, basis="recovered")`. For a verified non-start or a settled call with no usable answer, obtain an authorized supervisor decision on every notice. Use the same method with `basis="supervisor"`. Cite the evidence and decision maker. Both paths save a decision without calling the provider. The former preserves the original authority. The latter records the current authority. Decision times show when this store saved the answer.
- **decided** requires the independent tracker check above, even after manual resolution. A conflicting or incomplete decision stays blocked. Never clear a reservation by deleting the file.

## When the owner changes instructions

Stop the old caller and verify the new authority. Reconcile the source journal against all prior batches. Account for missing answers, costs, contrary evidence and obligations. Record a disposition on the authorized tracker for any late, previously unseen report from an older revision. Include its reference and any new obligations in the handover or a later supervised update before proceeding. Never relabel a stale report as new.

With the old handle call `store.handover(new_scope, current=current, evidence=reference, obligations=remaining)`. Use a fresh revision and a live check returning the new scope. Reopen the same file under that scope. Old handles stop working. Confirmed reports stay covered. Unresolved batches still block new calls until resolved and confirmed. A new supervisor can verify the original record and confirm a previous decision. This documents history only. Recheck any proposed follow-up under the current mandate.

Child attempt numbers must stay unique for that child across revisions. Use the assigned attempt and result number even after restart. Hold if the source cannot guarantee this. Local reservations cannot make a provider call, an owner edit and a tracker write atomic.

The earlier draft used an incompatible file layout. Use this version for new assignments. If a prior file exists, retain it and reconcile its records with the supervisor before moving work. This version does not import or modify earlier draft files.

[Executable examples](../../evals/foreman/test_parent_returns.py) cover a mixed delivery, an interrupted callback, a pause and an independent readback. Run `uv run --no-project python -m unittest evals.foreman.test_parent_returns` from the root.
