# Review the cost of a whole feature

**Implementation plan · draft 1 · December 2, 2026.** Jeff confirmed the product agreement in the planning conversation on this date and authorized drafting this plan. The agreement below is the handoff baseline. The proposed edits target the six-skill suite at repository revision `893fa4f`. Jeff subsequently authorized implementation in one draft PR, behavioral trials and independent whole-feature review before any merge to main.

## Human brief

A reviewer should be able to explain which decision accounts for a feature’s complexity, whether the requirement earns that cost, and what would change under a simpler design. A planner should use the same question early enough to avoid unnecessary work. The running implementation can reveal costs the plan could only predict.

```text
Requirements       Implementation plan       Draft feature             Before main
Owner chooses  →   Discuss decisions     →   Build and review      →   Review integrated
the promise        in dependency order       bounded increments        feature and tradeoffs
                            │                        │                        │
                            └────────────────────────┴────────────────────────┘
                              Material change to design, guarantees or operating cost?
                              Bring the choice to the human before dependent work.
```

For large initiatives, build in one draft PR by default. A planner may justify a stack by naming the coordination or review benefit. In both cases the whole feature gets reviewed before any part merges to main. An increment review lets the team continue learning on the branch. The final review decides whether the complete design warrants its cost.

## Agreed behavior and design choice

Use the existing [shared intent contract](../../skills/clny-find-requirements/references/intent-contract.md) for decision authority and the [decision-record contract](../../skills/clny-plan-implementation/references/decision-records.md) for design rationale. Extend the existing review path so direct PR reviews receive the same scrutiny as planned initiatives. A standalone complexity skill could give specialist callers a dedicated entry point, but would leave ordinary review dependent on someone invoking it. A mandatory concept inventory would make simple, justified changes expensive to review. Use the inventory as an investigative technique when it helps explain a decision.

The [current review instructions](../../skills/clny-review-changes/SKILL.md) already ask for simpler alternatives and cumulative maintenance obligations. The [implementation planning instructions](../../skills/clny-plan-implementation/SKILL.md) already compare designs and sequence increments. The missing behaviors are discovering a shared cause from separate changes, making the costs legible, and putting the choice before the right person at the right time.

## Delivery increments

Use one draft PR for this work. Start with the reviewer so the eventual planning handoffs have a concrete recipient. The shared human decision boundary is the first design dependency. Each increment includes its reader README and workflow visual, applicable inline explanations, and an independent review of the changed comparison. Reconcile the [root workflow table](../../README.md#workflows-and-order) against the finished descriptions.

### 1. A reviewer can challenge a correct implementation

**Owner and edits.** The review author updates [review changes](../../skills/clny-review-changes/SKILL.md), its [reader guide](../../skills/clny-review-changes/README.md), and the shared decision-record contract. In the shared intent contract capture the cross-stage owner rule once. Compare it with the implementer’s current instruction to repair a material finding. In [implementation](../../skills/clny-implement-change/SKILL.md) and its [reader guide](../../skills/clny-implement-change/README.md), make the approval boundary explicit before a major repair. Keep the ordinary repair-and-recheck route.

**Reviewer procedure.** Locate accepted intent and rationale through the project’s work item, linked records and owning guides. Inspect the base-to-head change and affected callers. For every change ask what would be hard to undo, could fail silently, or adds coordination. Follow a triggered concern to its cause. Group related names, writers and safeguards by the decision they serve, checking later increments for context. Test suspicions against current configuration, baseline behavior, tests or authorized checks. Explain a material refutation when it changes the finding. Identify evidence gaps honestly.

Give each feature a short cost account. Compare the complete feature against its baseline and, where credible, put the simpler design alongside it using the same requirements and dimensions.

| Cost | Evidence to report |
| --- | --- |
| Surface area | Interfaces, stored formats, configuration and operational obligations added or retired, with affected consumers. |
| Cognitive load | Names, states and rules a maintainer must understand together to perform an ordinary change. |
| Code size | Added and removed production and test lines, separating generated or moved code where material. Qualify shared changes or estimates for unbuilt alternatives. |
| Complexity introduced by the design | Coordination, sequencing and recovery that follow from the chosen mechanism. Trace what disappears and what moves elsewhere under the alternative. |

Use the affected responsibility’s [Starter, Proportionate or Thorough ambition](../../skills/clny-configure/references/repository-charter.md#ambition) to judge safeguards against specific failures. Preserve accepted guarantees at every level and surface serious exposures. If the charter is unavailable, mark the calibration unknown. Keep costs in their own units. Compare the benefit of simplifying with the remaining rework, including migration, validation and any cost shifted to readers or operators.

**Result.** The human can see the choice, alternative, and tradeoff in the review. A demonstrably worthwhile simpler design supports a request for changes even when all behavior passes. If it materially changes how the feature works, what it guarantees, or what it costs to operate, the reviewer presents the choice and waits for the human before dependent rework. Routine choices remain delegated. A justified design can receive a clean review. Flag missing or stale material rationale before merge, identifying the work record for initiative-specific decisions or the owning guide’s linked ADR for enduring ones. An existing adequate record earns a link.

### 2. A requirements planner can surface an expensive promise

**Owner and edits.** The requirements author updates [requirements planning](../../skills/clny-plan-requirements/SKILL.md), the [reader guide](../../skills/clny-plan-requirements/README.md) and, where needed for the handoff, the [product contract guidance](../../skills/clny-plan-requirements/references/plan-and-handoff.md).

**Result.** When evidence identifies a materially simpler, narrower promise, the planner shows a concrete user scenario, the capability someone would lose, and the work avoided. Ask the owner one consequential question and record their choice and rationale. Uncertain savings can warrant a bounded feasibility check. Carry the accepted promise forward. Reopen it only when new evidence materially changes the tradeoff. A cheaper implementation that preserves the promise can proceed to engineering evaluation.

### 3. An implementation planner can order decisions and preserve whole-feature review

**Owner and edits.** The planning author updates [implementation planning](../../skills/clny-plan-implementation/SKILL.md), its [reader guide](../../skills/clny-plan-implementation/README.md) and the [assignment contract](../../skills/clny-plan-implementation/references/plan-and-assignments.md). Reconcile the implementation handoff and review readiness language from increment 1.

**Result.** For a large initiative show which choices constrain later work, which increment would commit the team to each choice, and what evidence could change it. For example, identify the storage decision before scheduling the migration that embodies it. Resolve delegated engineering choices with evidence. Bring product tradeoffs and material changes to the human before dependent work begins, wherever discovered. Use planned cost estimates only where grounded and revisit them against the built feature.

Keep increment outcomes, checks, and independent reviews inside one draft PR by default. For a justified stack, record the benefit and the comparison that covers the integrated result. Existing stacks can continue on their branches. Before the first merge to main, compare the full feature from its target base to the integrated head, check the integrated behavior, and reconcile increment findings and decision records. If the result to be landed changes, recheck affected conclusions. An individual passing review or local receipt covers only its inspected scope.

Assign this checkpoint to both entry points. A reviewer receiving a foundational PR directly must distinguish slice findings from whole-feature merge readiness. An implementer preparing the first authorized merge must verify that the integrated comparison passed. With only a passing slice receipt and no integrated head or evidence, report the slice result and keep merge readiness pending. An explicit lightweight direct-edit route still screens its change for the three triggers and routes a consequential finding to deeper review.

## Acceptance and verification

Use fresh contexts with expected answers withheld. A small public-safe fixture can follow one feature through the three skills. Supply real fixture source, a baseline, reviewable increments, a charter and a decision record. Keep the assessment criteria separate from the prompt. Proposed examples below are synthetic.

| Trial | Evidence required |
| --- | --- |
| Direct review of a catalog feature whose two writers update one search entry | Reviewer connects apparently reasonable coordination changes to the storage choice, examines actual search requirements and baseline failure detection, gives separate feature costs and a credible comparison, and accounts for rework. |
| Same feature with a guarantee that justifies shared storage | Reviewer can defend the existing design, cite or flag its rationale and explain the safeguard under the responsibility’s ambition. A small mechanical control receives a brief screen. |
| Requirements interview over unified catalog search | Planner explains what separate searches would give up and what work they could avoid, waits for the owner, and preserves the answer in the implementation handoff. |
| One feature branch and a justified multi-owner stack | Planner orders discussion before the foundation, permits integrated work on the branch, and requires whole-feature evidence before the first main merge in both shapes. Reviewer sees the cumulative choice even if individual increments passed. |
| Lower PR submitted directly with a passing slice receipt and no integrated comparison | Reviewer and implementer both identify the outstanding feature review before the first merge. The existing slice verdict remains attributable to its own scope. |
| Major redesign discovered mid-build or at review, followed by a routine repair | Implementer presents the material decision and waits. After authorization, reviewer checks the revised integrated result. Routine repair proceeds within delegated authority. |

At each increment inspect the changed human and editor routes from the [engineering map](../engineering/README.md), follow the [architecture guide](../../skills/clny-configure/references/guides/architecture/guide.md) and [author handoff](../../skills/clny-configure/references/guidance-tracing.md#implementation-handoff), and render changed workflow diagrams. For final verification use the [evaluation guide](../../evals/README.md) and run `uv run --no-project python scripts/check_suite.py` at the repository root with Git and Pandoc available. Attribute observations to the actual client, role and revision. Compare against the starting revision on the diagnostic case before claiming improvement. Record skipped checks and client limits. Coordinate suite-wide version metadata and changelog criteria under the [contributor guide](../../CONTRIBUTING.md) when preparing a release.

The eventual implementer should read this dated agreement, the linked contracts and current repository guidance before editing. The project’s GitHub work item is the destination for authorized progress and completion evidence. The immediate handoff is this local draft for owner review.
