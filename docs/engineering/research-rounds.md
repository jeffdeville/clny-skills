# Checking a supervised research round

A lead has two plausible fixes for a paused conversation. Should Brood queue incoming reports or wait until just before calling the model to enforce the pause? Both can prevent a call. Only a test that checks the **first input after release** can tell us whether the lead saw the evidence in time.

Use [the round checker](../../scripts/research_round.py) when several approaches compete for one allowance. Skip it for a settled implementation task. It checks a snapshot supplied by a supervisor. It cannot verify a tracker, decide the merits of an idea, reserve a turn or start a worker.

## Before asking for work

1. Keep one supervisor in charge of the whole allocation through the last reservation. If another writer can act, stop. Verify the project, stable run ID, owner’s question, baseline and required comparisons against the current brief. Assign one unit per attempt, including retries, follow-ups and lead turns. Enforce all other limits separately.
2. Build a `Study` from the issue tree. Give each alternative a distinct `Line` with its origin, owner, question, evidence sought, cheapest test, predicted effect on the parent decision, limit and stop condition. In `test`, pair the action with the observation you need. For example, “Pause the lead, send a report and resume. Count calls during the pause and look for the original report in the first resumed input.” Use `prediction` to say which result would change the parent’s choice. Keep required names on direct children. A deeper lead can commission a single follow-up. Keep old issues on their original paths. Park an option with a reason and a condition for reopening it. Parking alone preserves past overlap. Change the revision when terms or the question change, including on reopening if the old timing no longer applies. Represent a move with a new issue.
3. Reconcile the complete history for that project and run, including replaced branches. Use one stable attempt token bound to the exact work, worker, project, run and revision path. The first path entry pairs the root issue with the run ID. Never reuse tokens. Resolve conflicting observations at the source. Keep uncertain starts as `unknown` and outstanding work as `reserved` until settled. Use `ran` even for a failed turn. Only evidence of a nonstart permits `not_started`. If the history could be incomplete, stop.
4. Gather every pending first success, blocker, contrary result and request for resources. Give each `Trigger` a fresh key tied to its evidence and the current decision. Record a `Choice` for each, including the strongest rival, possible combination and evidence that would reverse it. Bind each choice to the proposals it governs. A human must check for missing triggers, weak reasons and stale approvals.

## Match the research question to the actual assignments

Before the first reservation, record the project, research root issue, exact question, baseline, comparisons and allocation. Bind that agreement to the verified revision of the research root. Use that revision as the study’s `run` and the first revision in every research path. Keep the original [launch grant](supervised-admission.md) intact. Its run ID identifies the whole delivery and can differ from the revision of the question being studied.

For example, a delivery called `work` starts at issue 10. The grant follows issues 10, 20 and 30. Issue 20 is the research question at revision `q1`. Verify the project, delivery run, full ancestry and all revisions against the grant and tracker. For this study use `root=20`, `run="q1"` and the path starting at issue 20. Keep the attempt token, worker and all revisions from that part of the grant. Charge the work against the enclosing delivery separately. If you cannot establish the mapping, hold the request.

Changing the question text alone leaves old overlap visible. A changed question or baseline at the research root needs a new revision and study. Follow [the launch procedure for changed instructions](supervised-admission.md#if-the-owner-changes-direction). Replace a changed branch. If the delivery root itself changes, pause and retire the old run. Reconcile old attempts, commitments and costs first. Carry forward only the verified remaining allowance. Never rewrite history to make a result current.

## When one branch stops and another should continue

Set `Choice.scope` to the current issue and revision path from the research root through the issue governed by the decision. The default empty tuple governs the entire study. Verify the scope against the original trigger and the lead’s authority. A finding on one branch can require a decision for the whole project. Never narrow a parent hold to make a request pass.

A decision covers exactly the proposed attempts on that issue and its descendants. Every proposal needs coverage and every applicable decision must agree. A stop or escalation funds nothing in its scope. For example, if the provider investigation stops, use its path with an empty `fund`. A separate decision for the queue investigation can fund its restart check. Submit both decisions and all proposed work together so both branches share one limit. A root stop blocks both branches.

Before another round, retain stopped branches as parked with a reason and reopening condition. Keep escalations and root holds in the [lead’s decision record](foreman-decisions.md). Verify release authority and unresolved late notices before dispatch. `assess` cannot remember a hold from a previous call.

## Read the result

Call `assess(study=…, history=…, requests=…, triggers=…, choices=…)` with tuples for the four collections. Pass every concurrent request together. A `Hold` means pause and reconcile the inputs. A successful result gives proposed, reserved and spent counts and the remaining allowance at every issue. Each attempt counts once at the target and each ancestor. Never add those totals together.

For example, with six turns at the root and three per alternative, two investigators leave four turns. If the second lead commissions another investigator and then reports back, that branch has spent all three. A parent decision leaves one turn at the root. That last turn cannot fund more work in the exhausted branch.

Verify and reserve through the runner separately while retaining exclusive control. After an interruption or change, discard unlaunched proposals, reconcile real starts and reservations, and check again before proceeding. Do not call back into a locked runner or treat a control version as proof of unchanged history. Keep the decisions, actual assignments, manual steps, costs and returns in the authorized work record.

## Report what actually overlapped

Use comparable positive millisecond timestamps from a single clock and one kind of observation per snapshot. Leave both endpoints absent for unknown timing. `overlap_ms` lists pairs from different current top-level branches with intersecting observed intervals. Intervals that touch do not overlap. Never sum the pairs or count overlapping lead conversations as proof that the underlying experiments ran concurrently. Report why parallel work was constrained when known. If a worker or issue really ran twice at once, retain both intervals and costs. Suspend new approvals through this checker and reconcile the duplicate with the supervisor. Never delete an observation to make a check pass.

[Walk through the executable examples](../../evals/foreman/test_research_round.py) or run `uv run --no-project python -m unittest evals.foreman.test_research_round` from the repository root.
