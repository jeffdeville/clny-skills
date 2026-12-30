# Carry a comparison through recovery

For a new [supervised](supervision.md) strategy decision put `evaluation` on the investigation that owns the choice. Use [Evaluate Strategies](../clny-evaluate-strategies/SKILL.md) for the judgments. A single private control record keeps the alternatives, direction and freeze beside the same premise and receipt. A separate comparison file could drift after a restart. This costs a larger record and requires a compatible reader. For a different writer follow the [fresh-run policy](recovery.md#when-the-workflow-changes).

Here is a value for `evaluation` just before testing. Its containing node identifies the scope, Foreman, epoch, plan, evidence, rationale and stopping condition. Link the actual independent assessments and assignments in that decision. Keep the private comparison out of briefs, especially held-out answers. Share applicable steering through each approved mandate.

```json
{
  "stage": "frozen",
  "effort": "high",
  "direction": "Owner request 2. Find corrections using catalog search.",
  "surprise": "low",
  "impact": "Both methods keep the same reader path. A rebuild is reversible.",
  "consent": "",
  "baseline": "read",
  "challenge": "Scout S1 identified revision indexing. Reviewer R1 checked for missing mechanisms.",
  "trial": {
    "id": "T1",
    "consumer": "Catalog search",
    "cases": "Blind set H1 including reverted edits and unchanged books",
    "rule": "No false positives. Require two additional verified corrections to distinguish.",
    "grader": "Independent catalog auditor",
    "tie": "defer",
    "scout": "discover",
    "challenge": "challenge",
    "runs": {"read": "run-read", "index": "run-index"},
    "grade": "grade",
    "scorecard": "scores/T1.json"
  },
  "options": {
    "read": {
      "mechanism": "Read each edition",
      "advocate": "Edition reader",
      "prediction": "Long editions exhaust the reading window",
      "state": "open",
      "evidence": "Current behavior in pilot P1",
      "reopen": "Larger reading window"
    },
    "index": {
      "mechanism": "Index revision differences",
      "advocate": "Revision indexer",
      "prediction": "Corrections vanish when revision identifiers change",
      "state": "open",
      "evidence": "Pilot P2 indexed corrections with stable IDs",
      "reopen": "Different revision policy"
    }
  }
}
```

```mermaid
stateDiagram-v2
    [*] --> open
    open --> frozen: Record shared test
    open --> directed: Owner settles choice
    frozen --> selected: Distinguishing result or agreed tie rule
    frozen --> inconclusive: Insufficient evidence
    open --> inconclusive: Cannot test
    inconclusive --> open: Reconsider
    selected --> open: Reopen at new epoch
    directed --> open: New steering and epoch
```

### Evidence for this example

Use one decision lead, here `catalog` at epoch 1. Each ID below is a different operation in its plan. Give each a distinct role and mandate and its own assignment and attempt pair. The decision lead may use separate child assignments directly under its iteration. To delegate a smaller decision, open a lead with its own question, evaluation and operations.

1. In discovery mode, record and verify the returns from `discover` and `challenge`. Use two fresh contexts. Give the scout neutral constraints. Then have a challenger review omissions and prior evidence. Require the lead to reconcile the returns. For an extended plan see [supervision](supervision.md#keep-the-parent-decision-in-view).
2. At freeze, add the advocate operations and grader to the plan. Set their roles to the exact advocate and grader strings above. Set the grader's `depends_on` to exactly `["run-read", "run-index"]`. Leave all three unclaimed until the freeze is recorded. Give each advocate the same test conditions. A verified return establishes delivery of the referenced files. Distinct receipts can point to the same file. Inspect each mandate, worker context and attributable result before accepting it. A reviewer of one method cannot substitute for an advocate of another.
3. After both returns, give the grader masked observations. The grader returns the specified scorecard among its evidence. A tie has this form.

   ```json
   {"decision":"catalog","epoch":1,"trial":"T1","results":{"run-read":"best","run-index":"best"}}
   ```

4. Record those results as inconclusive under this tie rule. Every tested option needs the matching grade. If a trial was interrupted, preserve partial observations in evidence and leave it inconclusive without grades. Missing or changed proof suspends dependent work. A review or new epoch never gives an earlier trial credit for fresh work.

### Record a decision

1. Start `open` with a baseline and the available rivals. Omit the trial until ready. Record the latest owner words and the [effort and surprise](../clny-evaluate-strategies/SKILL.md) judgments. Use `consent` for the actual owner response and reference, never the agent’s interpretation. Mark unresolved material questions for review and [show the question](work-map.md#follow-an-update).
2. Give each family a stable ID, distinguishing prediction and distinct responsible advocate. Retain all IDs. Group variants in the evidence. [Check every requested variant separately](../clny-evaluate-strategies/SKILL.md#run-one-comparison) before selection. Keep distinct observations and grades for each name even when a single advocate covers the family. Use `excluded` only for supported duplicates or binding infeasibility, with the reason and evidence. For an owner-named test, exclusion only records a blocker. Keep the comparison open and any recommendation incomplete until testing or an authorized change. Leave a weak prototype `weak` and an interrupted line `parked`. Neither can be dismissed as a loss.
3. Record `frozen` with common trial, grader and named criteria **before** seeing results. Use `defer` if no tie rule exists. On return set each graded option to `tested`, add `"trial": "T1"` and `"result": "best"` or `"result": "behind"` and cite its observations in `evidence`. Equal leaders all receive `best`. Use `inconclusive` without a choice for an unresolved comparison, including a sole feasible approach. Report the limitation and verification separately.
4. For `selected` include `choice` with a leading ID and `basis` of `difference` or `tiebreak`. Explain the difference or exact application of the frozen rule in the lead decision. High surprise needs an owner response. If the owner fixes the choice, record `directed` with `choice` and `consent`, without a basis. This route requires no trial. Leave prior grades in history or carry forward the previous baseline, trial and options unchanged. Owner direction cannot introduce or revise a grade. A skip by itself cannot pick a solution.
5. Use the normal [record and inspect commands](recovery.md#record-and-verify-changes). Update the lead decision. Reopening a freeze, settled choice or inconclusive decision, changing steering, or invalidating earlier work requires a new epoch. Use a fresh trial ID and new independent observations for a new comparison. Never regrade historical results under a new rule. Retain high surprise until the owner's response is recorded, including across epochs. Preserve previous evidence, clear invalid grades, record the updated freeze and reconsider affected descendants. Keep late receipts. Follow [oversight](oversight.md) before renewing.

Declare dependent implementation as `mode: delivery` on a separate lead with the relevant `uses` bindings. The helper blocks its brief and claim while a referenced comparison is unresolved. Keep existing delivery assignments under delivery. Use separate leads for independent discovery and experiments within authority. Review the private `strategy` report after interruption. A decision never overrides a hold or creates permission.

The helper checks named operations, mandates, roles, ordering, matching returns, scorecard and declared dependencies. A previously recorded delivery operation cannot be relabeled as research. The helper cannot identify a hidden dependency, a new assignment disguised as unrelated work, a dishonest grade, a false owner quote or two roles played by one person. Review actual briefs, permissions, evidence and consumer behavior separately.
