# What did the lead decide, and who still needs to hear it?

Two investigators return. The first shows that a supervisor can stop a local launch. The second finds that a process which already started might still call the model. The lead keeps the local check and asks for evidence inside the runner. A replacement lead needs both reports to understand why.

The [Foreman decision checks](../../scripts/foreman_decisions.py) let a trusted supervisor check a proposed decision before recording it and recover it afterward. Run [the examples](../../evals/foreman/test_foreman_decisions.py) with `uv run --no-project python -m unittest evals.foreman.test_foreman_decisions`. This is a local library. The supervisor supplies authority and evidence, saves the records and controls execution.

## Establish who can decide

Take the current mandate from the owner agreement and verified issue ancestry. Include the exact outcome, required comparisons, open obligations, scope revision and source of authority. Give a leaf a bounded return. Only the lead of an issue can decide how to use its children's reports.

| Mode | What the lead must explain | Boundary |
| --- | --- | --- |
| Research | Question, alternatives, evidence needed and allocation | Recommend an approach and report dissent. A successful prototype cannot authorize delivery. |
| Implementation | Accepted behavior, dependencies, verification, independent review and documentation | Deliver the agreed change. If a premise fails, preserve unaffected work and escalate or reopen the specific question. |

For a mode change, first reconcile every effective decision and verify the supporting evidence for any closures. Rebuild the prior mandate with only the outstanding obligations. Retain the original mandate and decision history. Stop if there is no work left to hand over. A pure mode change cannot add or remove obligations. It changes the role for one whole issue. If only one premise needs investigation while implementation continues, keep that lead in delivery mode and open a separate child issue for the question. New scope needs a separate owner decision.

Require a distinct approval reference for each transition, even if two approvals are separate clauses of one brief. Then verify the owner's approval for the precise affected obligations, a previously unused revision and the same issue path. Call `handover` with the prior and proposed mandates, approval reference and affected obligations. Preserve all open obligations and comparisons. Record both mandates, approval, reason, time, affected work and unresolved items with the handoff. Preserve late reports with the revision that commissioned them. Reconcile effects and costs separately. Never let an obsolete report supersede the current decision or restore closed work. If approval is missing, keep the current mandate and hold or escalate. The helper checks consistency. It cannot determine whether a person actually approved a change.

If research is finished, keep its final decision. Use `commission` for a distinct delivery authorized by the owner. Supply the independently confirmed, complete approved mandate and the proposed one. Both must match exactly. Link the approval to the final research record, retain the same outcome, comparisons and issue path, and verify a previously unused revision. Closure by itself cannot start implementation.

## Account for every new report

1. The supervisor identifies the immediate children independently and constructs a `Batch` from every new substantive report in the decision. Match each immutable notice to the original assignment, attempt and result, including evidence, contrary findings and outstanding work. Preserve that complete source privately. Reconcile duplicates and obsolete reports separately. A child can report twice while another is still working.
2. Set triggers independently for first success, material blocker, contrary evidence or more resources. Failed, stuck and cancelled returns require the blocker trigger. Preserve partial progress as partial and mark any applicable triggers, including blockers or first success. The lead supplies a `Proposal` explaining what it accepts, declines or defers per notice, why, what it will do next and the verification for each obligation it wants to close. A trigger requires a reversal criterion and the strongest rival use of effort or a reason no viable rival exists.
3. Verify the evidence, judgment and resource authority independently. `decide` checks coverage and derives remaining obligations. Stopping a branch leaves unresolved items visible. Neither a valid proposal nor a recovered record grants spending, execution or merge authority.

## Check the decision before saving it

A lead pauses work to ask the owner about cost. A second investigator then sends good news. The lead must account for the evidence. Only the owner can answer the cost question.

Use `active` for the independently verified starting mandate of this revision. Build `history` as a nonempty tuple of `Evidence(batch=..., record=..., decision=...)` in decision order, including the proposed decision last. Each entry pairs the independently established batch with its full record and projected summary. The next batch must start with exactly the work left open. Verify completeness and order against the original notices and store. A single recent decision can hide an earlier stop.

Call `check_history(active=active, history=history)` before returning a decision to the store, before correcting one and again during recovery. It returns the remaining mandate and whether work is on hold. An invalid history raises `Hold`. Preserve the response privately and reconcile it before committing a decision or doing more work.

- While held, give each new report a reasoned response. Use `stop` or `escalate` and leave all remaining obligations open. Record the reason for the hold, who can lift it and what answer is needed. Preserve pending notifications.
- For a correction, replace that entry in place. Include every earlier version of that batch in its `superseded` tuple, oldest first, without nesting. Recheck the entire history. A correction cannot change the remaining work or undo a hold. Reconcile any disputed closure separately with the owner.
- Keep reports from obsolete assignments and their original decision basis under the commissioning revision, even if handled later. Check the source journal, including prior versions of corrected decisions. Hold disputed or incomplete histories for manual reconciliation.

## Recover without repeating the decision

Save the full record privately and immutably before recording its summary. Pass only a fresh, unmodified result of `decide` to `project`. It returns the fields for a narrower decision with the next step and a SHA-256 digest of the full record. Index the record by digest. Keep sensitive content out of public updates.

With the [parent decision store](parent-returns.md), return `Decision(**project(record))` from the lead callback. Preserve the store's authoritative order of fresh notices. On restart, read both `handovers` and `batches` from `store.context()`. Check outstanding obligations even if no batch exists. Account for corrections and held deliveries in the source journal. Independently recover the mandate in effect for that specific decision, its input batch and latest effective decision. Convert the summary's JSON notice list back to a tuple. Call `recover` with that batch, saved record and summary. A missing, orphaned, superseded or inconsistent record requires reconciliation. A later correction needs its own matching record. Never infer permission to replay a model call.

Keep partial and cancelled reports in the batch with their original outcomes. For example, if one investigator finds a useful clue and the other is cancelled, the lead needs to say which clue to pursue and who still owes an answer. Include the blocker trigger for the cancellation. A cancellation report alone cannot prove that the worker stopped.

Before recording either outcome, [check every reader and writer](parent-returns.md#when-the-owner-changes-instructions). The first such record upgrades the store to version 3. If an older reader is still in use or compatibility is uncertain, preserve the whole batch privately and hold it for manual reconciliation.

On restart, independently establish the current mandate revision first. A later approved and recorded transition takes precedence over every earlier decision. Verify the transition again against its original evidence and owner approval. If delivery was approved after research ended and no delivery decision exists yet, resume from the recorded delivery mandate. Never restore the prior research role or treat completed research as the end of approved delivery. Hold for reconciliation if a transition is uncertain.

With decisions in the current revision, pass the same `active` and complete `history` to `continuation`. It raises `Hold` while work is paused. Otherwise it returns the remaining mandate, or `None` when finished. Use the same history for `commission` after research ends. Verify authority separately for any redirection, replacement, follow-up or use of resources.

To resume paused work in the same mode, verify a fresh owner approval for that hold. Call `resume` with `active`, `history`, the independently approved mandate as `approved` and the proposed one as `proposed`. Only the authority reference and revision may change. A change of mode requires the separate approval and `handover` check above, using the verified remaining mandate and explicit authority to lift any hold. Save the transition and call the parent store’s `handover` with the new scope, approval evidence and new mandate’s obligations. Verify the recorded transition before proceeding. Start a new history for that revision and retain the old one.

Verify tracker readback separately. Keep parent notification pending until the supervisor verifies a receipt tied to this exact decision and parent, including time. Pass that reference as `notified`. Record actual provider effort, retries, manual intervention and later rework separately. These checks establish agreement between supplied records. They cannot detect a report the supervisor overlooked, measure actual overlap or deliver a notification.
