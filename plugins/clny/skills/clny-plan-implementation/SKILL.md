---
name: clny-plan-implementation
description: >-
  Use when a product contract or agreed feature direction needs a repository-grounded implementation plan with reviewable increments, bounded agent assignments, documentation responsibilities, and validation procedures. Not for the initial product interview, implementing the plan, or a general documentation overhaul. Change workflow, step 3: after requirements are established and before implementation and clny-review-changes.
metadata:
  version: "0.26.0"
  status: "draft"
---

# Plan implementation

For a [delegated outcome](../clny-deliver-outcome/work-map.md), use the existing return. Identify the question, responsibility boundary, credible alternative and trade-off behind each consequential choice. Return the governing decision and status to the Foreman.

**Where this fits.** Change workflow, step 3 of 5. Before: established requirements, from `clny-plan-requirements`, `clny-find-requirements`, or an adequate existing document. Next: `clny-implement-change`, then `clny-review-changes` for each increment.

For unresolved consequential alternatives use [Evaluate Strategies](../clny-evaluate-strategies/SKILL.md). Reuse an existing comparison when its assumptions still hold. Preserve owner choices and distinguish proposed trials from observed results.

Apply [Write for humans](../clny-write-for-humans/SKILL.md) before presenting or updating anything intended for people.

Turn a versioned product contract and repository engineering guidance into a canonical delivery plan a fresh implementer can use. Settle ordinary technical decisions through evidence. Preserve product commitments and delegated discretion. Specify enough to coordinate outcomes, boundaries, interfaces, and verification without prescribing every coding move.

## Establish input and authority

Read the established intent record or canonical product contract and its exact revision, approval status, rationale, evidence, exclusions, conditional preferences, and delegated choices. A contract produced by `clny-plan-requirements` is a suitable input, but that skill is not required. Use equivalent supplied direction; do not rerun a settled product interview. If a missing decision blocks a consequential design choice, investigate what evidence can settle before asking the owner.

Record the authorized stage. Planning, saving a plan, approving product behavior, implementing, and deploying are distinct actions. Continue all useful authorized planning; do not dispatch implementation workers or change application behavior merely because the plan is ready. Preserve explicit read-only boundaries. A later "proceed" continues the authorized stage unless the user clearly expands it.

Read [the shared intent contract](../clny-find-requirements/references/intent-contract.md). Established intent may come from an interview or evidence-based investigation. A ticket labeled Bug is not an accepted requirement. Use `clny-find-requirements` for unresolved factual intent and `clny-plan-requirements` for residual product choices; reuse adequate prior work.

Inspect existing branches, PRs, reviews, and reported checks when supplied. Plan remaining work rather than duplicating existing implementations. Verify their relevance to current source and distinguish reported historical checks from current evidence.

When reconciling a baseline superseded by a material owner amendment, [trace the prior promise and its dependencies](../clny-find-requirements/references/intent-contract.md#trace-a-material-requirement-change). Update affected decisions, assignments and acceptance checks in the existing plan.

When a settled choice reopens, [compare the saved plan revisions](references/decision-records.md#version-the-delivery-plan) and identify displaced work. When replanning reveals committed work discarded or substantially redone, [initiate or resume the independent investigation](references/decision-records.md#investigate-costly-rework) through the existing work record. Continue the planning work within its authority.

## Find and apply project guidance

Read root instructions and README. Locate the engineering entry point named in root `AGENTS.md` or equivalent instructions; read its root architecture guidance and follow relevant component, coding, documentation, and validation links. Repeat this discovery in each affected repository, including scoped instructions. When the repository has a charter marker, compare it with this skill’s version using "When versions differ" in [the suite changelog](../clny-configure/references/changelog.md).

Do not assume a fixed path. If the index is missing, inspect existing authoritative guidance and make its location or curation a bounded prerequisite. Where the component map shows no guide, or a stale one, for a part the change touches, writing or refreshing that guide is prerequisite work for the change. Apply the `clny-configure` rubric when available. Its essential checks are discoverability, authority, architectural fidelity, local usefulness, validation usefulness, change coherence, maintainability, and recipient accessibility. Responsibility coverage belongs to curation: a missing or unfinished repository charter is a gap to report, practices marked tolerated or unexamined are not exemplars, and a change that would add a responsibility or contradict a recorded charter decision needs that decision reconciled before dependent design is treated as settled. A substantial handbook overhaul is explicit prerequisite work, not an implicit expansion of this task. Resolve small factual gaps within scope; surface material contradictions.

Inspect the surrounding source, configuration, tests, and actual callers/callees. Trace a representative behavior across the necessary boundaries and repositories. Select concrete coding and test exemplars that fit the approved architecture; a legacy violation is not a convention to copy. Separate observed implementation, approved architectural intent, deviations, and proposed changes. Do not silently weaken an architectural rule to match current code.

For consequential changes, check the requested mechanism against a smaller existing route. Inspect the intended integration point and at least one actual caller. Choose evidence that can disprove the proposal in its own domain. For example, a customer research deliverable needs attributable observations and a counterexample; a changed program can exercise the affected boundary.

Carry the adopted components and scoped local exceptions from the engineering map into the implementation handoff. If the change reaches another owner, select its applicable guidance before dependent edits. Surface substantial gaps through configure.

## Make technical decisions with evidence

Start the strategist in a fresh context with the approved objectives, constraints, neutral evidence and project guidance. Give it the affected charter responsibility and level of ambition, local planning practices and relevant accepted ADRs. Keep the interview transcript and suggested designs in the original context for the second pass. If an independent context is unavailable, surface that limitation and provide the portable brief for a fresh session.

First record feasible approaches, including existing capabilities, their costs and consequences, and what evidence would change the choice. Explain how the responsibility’s ambition influences the investment. Compare credible alternatives in proportion to the decision. Then have the responsible lead [preserve requested comparisons](../clny-find-requirements/references/intent-contract.md#preserve-requested-comparisons) and reconcile the assessment with the dated agreement and available earlier proposals. Use the agreement even when the original chat is unavailable. Recover omitted constraints and bring material differences and the strongest alternative back to the owner before settling the plan. After resolving those differences, save the detailed plan at the configured destination, linked to the dated requirements baseline. Choose ordinary mechanisms using project conventions and proportionate investigation. Explain consequential choices with their evidence, rationale, and limitations. Reuse established interfaces where they fit; label proposed interfaces as new work.

| Discovery | Response |
| --- | --- |
| Fact available from source, configuration, or permitted checks | Investigate and update the plan. Source inspection is not runtime verification. |
| Choice within delegated engineering discretion | Decide and record the rationale; leave local details to the implementer where coordination does not require a decision. |
| Shared interface or cross-task dependency | Coordinate ownership and ordering in the plan; do not send the owner ordinary engineering questions. |
| Ambiguous required behavior, changed product promise, architecture exception, or material cost/scope trade-off outside delegated authority | Explain evidence, consequence, alternatives, and recommendation; ask the smallest owner question before dependent design is treated as settled. |
| Unverified capability | Define a bounded investigation with the question, evidence needed, and dependent work; continue independent planning. |

Preserve "I don't care" as delegation. Do not convert a convenient implementation behavior into product acceptance. Conversely, technical expense does not erase a required outcome. Keep conditional preferences conditional; revisit only when their condition or the limits of delegated discretion require it. Distinguish a chosen engineering invariant from an owner requirement so future changes use the right decision authority.

## Make consequential choices visible

Read [the decision-record contract](references/decision-records.md). Discover project-owned reflection triggers and assess applicable overdue or challenged guidance through [the revalidation procedure](../clny-configure/references/project-decisions.md). Keep implementation mechanisms distinct from owner requirements. Compare the smallest complete design with proposed additions, describing concrete maintenance obligations and failure tradeoffs rather than abstract reliability preferences.

Expose every consequential structural addition in the human-facing proposal. Link significant choices and reuse evidence from the plan to their authoritative records; do not bury new architecture in assignments. Resolve ordinary choices independently, and bring only residual consequential tradeoffs outside delegated authority to the owner.

## Plan reviewable delivery

Read [the plan and assignment contract](references/plan-and-assignments.md) before consolidating. Scale the plan to the work: a small change can have one increment and one implementer. Prefer an early integrated demonstration of a meaningful behavior across the relevant boundaries, then expand coverage. Necessary foundations are valid increments, but name what they enable and what they do not yet prove. Avoid deferring all integration evidence until the end.

Justify new or changed ownership by the responsibility each module has today. Before copying a pattern for another consumer, distinguish shared policy from consumer-specific choices and explain what to reuse, move or keep separate. See [Assign responsibility](../clny-configure/references/guides/architecture/guide.md#assign-responsibility).

For large initiatives, show the discussion order alongside delivery dependencies. Name each consequential choice, the first increment that commits the team to it, and what evidence could change the decision. A migration can settle ownership before the team sees either writer. Resolve the ownership question first. Estimate costs where grounded and carry assumptions forward for comparison with the integrated result. Apply the shared intent contract’s human decision boundary whenever a material departure emerges.

Default to one draft PR with reviewable increments for a large initiative. Use a stack when the plan can name its concrete coordination or review benefit. Existing stacks can keep building on their branches. Specify the intended target base, how to obtain the integrated head and run integrated checks, and who reviews that comparison before the first merge to main. Keep the per-increment reviews as development checkpoints.

Give each increment an observable outcome, dependencies, bounded responsibilities, applicable guidance and exemplars, documentation impact, and completion evidence. Include shared interface ownership and sequencing where workers could otherwise conflict. Distinguish implementation dependencies from merge, migration, release, or deployment dependencies when relevant. Record rollback and compatibility work when the change actually requires it; do not invent release machinery for a trivial edit.

Turn product acceptance into concrete validation routes using project guidance. Identify prerequisites, procedures or commands, working directories, expected observations, and limits. Separate existing runnable checks from tests or procedures to be authored. Missing commands become explicit work; never present guessed commands as verified. Honor targeted testing policies. A green unit test does not establish an integrated user outcome, runtime permissions, or performance.

Documentation is part of each affected increment. Identify the authoritative component guides, architecture explanations, validation procedures, and navigation that may need updates. Planned behavior stays labeled proposed until implemented. Require implementers to review actual documentation impact; a no-change conclusion can be justified. Do not postpone all documentation to a final cleanup phase or mandate a new guide for every changed folder.

## Plan correction evidence and recovery

In the successor's plan, give the starting approach, the material uncertainty it tests, a feasible first observation and the result that would change the approach. Match the check to the claim. For example, correct component output can still reach the consumer too late. Reserve measurements of deployed performance for promises that depend on it and operations within scope.

For a confirmed defect, plan a regression check that fails on the affected baseline and passes with the fix where feasible; state limits when that comparison is unavailable. Cover the reported symptom, working controls, affected permissions and boundaries, and an integrated outcome proportional to risk. Do not manufacture an exhaustive matrix unrelated to the failure.

Distinguish preventing future failures from repairing existing effects. Establish whether replay, cache invalidation, re-ingestion, migration, or backfill is needed; verify relevant skip conditions before promising that the next run repairs data. Preserve explicit exclusions and separate implementation, merge, migration, deployment, and recovery dependencies. Read applicable PR templates and release guidance before deciding sequencing.

Explicitly include inline documentation review in each affected increment. Completion requires documentation reconciliation under the shared intent contract, including a reasoned no-edit conclusion when appropriate.

## Consolidate and check readiness

Use the [project's planning-record mapping](../clny-configure/references/planning-records.md). [Version the delivery plan](references/decision-records.md#version-the-delivery-plan) at its configured destination. Maintain one recoverable plan or slice reference with its accepted criteria baseline and the source of authority. A work-item key and dated decision, a ticket revision, or a versioned repo document can supply the handoff. Save within authorized scope; verify links, recipient access, and ignore/worktree constraints. Supply accessible copies with canonical origin when needed. Do not claim local ignored files will reach another checkout. If saving is explicitly forbidden, deliver a clearly labeled chat proposal and identify persistence needed before formal handoff.

Deliver the detailed agent plan together with the compressed human brief and any visuals needed to explain the decision. Apply the [plan completion criteria](references/plan-and-assignments.md#fresh-reader-rehearsal-and-completion) to both before handoff. Include acceptance criteria for each increment showing how its final reviewer will verify [guidance for both readers](../clny-find-requirements/references/intent-contract.md#guidance-for-human-oversight-and-editing).

Check every required outcome has planned completion evidence and every proposed assignment has clear authority, dependencies, and pause conditions. Distinguish ready assignments from ones gated by owner decisions, feasibility, or access. Do not mark the whole feature ready just because one investigation is executable. When useful and permitted, rehearse one consequential brief with a fresh reader using the plan and source evidence, not the interview transcript or expected answer. Otherwise label a self-review.

Report completed planning work, evidence established, open decisions or gates, canonical location and revision, and next-stage authority. Routine progress checkpoints do not require user approval. Keep planning until requested scope is complete, a consequential owner decision is needed, or evidence/access blocks remaining work. On contract revisions or resumed sessions, re-read canonical documents and reconcile affected decisions, assignments, and acceptance evidence before continuing.

## Implementation handoff obligations

Hand the agreed increment, criteria, guidance and authority to [clny-implement-change](../clny-implement-change/SKILL.md). It owns verification, independent review and delivery of each increment.

The handoff must include the project reflection-guidance pointer, the decision-record contract, and the obligation to reassess overdue or challenged guidance on first relevant use during implementation. Carry its independent-review checkpoint into the project workflow guidance when authorized, so execution does not depend on remembering this conversation. Review cumulative stack behavior; resolve findings before advancing dependent work. Use the existing author handoff for provenance.
