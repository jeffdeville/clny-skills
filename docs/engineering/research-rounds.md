# Checking a supervised research round

A lead has two plausible fixes for a paused conversation. Should Brood queue incoming reports or wait until just before calling the model to enforce the pause? Both can prevent a call. Only a test that checks the **first input after release** can tell us whether the lead saw the evidence in time.

Use [the round checker](../../scripts/research_round.py) when several approaches compete for one allowance. Skip it for a settled implementation task. It checks a snapshot supplied by a supervisor. It cannot verify a tracker, decide the merits of an idea, reserve a turn or start a worker.

## Before asking for work

1. Keep one supervisor in charge of the whole allocation through the last reservation. If another writer can act, stop. Verify the project, stable run ID, owner’s question, baseline and required comparisons against the current brief. Assign one unit per attempt, including retries, follow-ups and lead turns. Enforce all other limits separately.
2. Build a `Study` from the issue tree. Give each alternative a distinct `Line` with its origin, owner, question, evidence sought, cheapest test, predicted effect on the parent decision, limit and stop condition. In `test`, pair the action with the observation you need. For example, “Pause the lead, send a report and resume. Count calls during the pause and look for the original report in the first resumed input.” Use `prediction` to say which result would change the parent’s choice. Keep required names on direct children. A deeper lead can commission a single follow-up. Keep old issues on their original paths. Park an option with a reason and a condition for reopening it. Parking alone preserves past overlap. Change the revision when terms or the question change, including on reopening if the old timing no longer applies. Represent a move with a new issue.
3. Reconcile the complete history for that project and run, including replaced branches. Use one stable attempt token bound to the exact work, worker, project, run and revision path. The first path entry pairs the root issue with the run ID. Never reuse tokens. Resolve conflicting observations at the source. Keep uncertain starts as `unknown` and outstanding work as `reserved` until settled. Use `ran` even for a failed turn. Only evidence of a nonstart permits `not_started`. If the history could be incomplete, stop.
4. Gather every pending first success, blocker, contrary result and request for resources. Give each `Trigger` a fresh key tied to its evidence and the current decision. Record a `Choice` for each, including the strongest rival, possible combination and evidence that would reverse it. Bind each choice to the **same full batch** of proposed tokens. A stop or escalation funds nothing. A human must check for missing triggers, weak reasons and stale approvals.

## Read the result

Call `assess(study=…, history=…, requests=…, triggers=…, choices=…)` with tuples for the four collections. Pass every concurrent request together. A `Hold` means pause and reconcile the inputs. A successful result gives proposed, reserved and spent counts and the remaining allowance at every issue. Each attempt counts once at the target and each ancestor. Never add those totals together.

For example, with six turns at the root and three per alternative, two investigators leave four turns. If the second lead commissions another investigator and then reports back, that branch has spent all three. A parent decision leaves one turn at the root. That last turn cannot fund more work in the exhausted branch.

Verify and reserve through the runner separately while retaining exclusive control. After an interruption or change, discard unlaunched proposals, reconcile real starts and reservations, and check again before proceeding. Do not call back into a locked runner or treat a control version as proof of unchanged history. Keep the decisions, actual assignments, manual steps, costs and returns in the authorized work record.

## Report what actually overlapped

Use comparable positive millisecond timestamps from a single clock and one kind of observation per snapshot. Leave both endpoints absent for unknown timing. `overlap_ms` lists pairs from different current top-level branches with intersecting observed intervals. Intervals that touch do not overlap. Never sum the pairs or count overlapping lead conversations as proof that the underlying experiments ran concurrently. Report why parallel work was constrained when known.

[Walk through the executable examples](../../evals/foreman/test_research_round.py) or run `uv run --no-project python -m unittest evals.foreman.test_research_round` from the repository root.
