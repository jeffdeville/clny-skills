---
name: clny-review-changes
description: >-
  Review an existing PR or proposed code change against established product requirements, repository guidance, documentation, and validation evidence. Does not implement fixes or publish review comments unless separately authorized. Change workflow, step 5: after a change exists.
metadata:
  version: "0.23.0"
  status: draft
---

# Review changes

For a [delegated outcome](../clny-deliver-outcome/work-map.md), use the existing return. Inventory the original sources before opening the proposed map. Check each consequential claim, status, handoff and revision both ways, including missing work. Verify every displayed marker has its own explanation or evidence link.

**Where this fits.** Change workflow, step 5 of 5. Before: an implemented change or PR. If its requirements are unclear, go back to `clny-find-requirements` and resume here. Findings about guidance or the charter go to `clny-configure`.

Apply [Write for humans](../clny-write-for-humans/SKILL.md) before presenting or updating anything intended for people.

Understand the requirement before judging whether a change satisfies it. Assess actual behavior and evidence, not only the diff's style or the author's stated solution.

## Establish scope and intent

Read the request, PR description, linked requirements, current diff/base/head, existing review context, root instructions, README, and affected guidance. Note the reviewed revisions. Use available repository tools; report missing repositories or access. Review authorization does not itself authorize code edits, external comments, approval, or merge. When the repository has a charter marker, compare it with this skill’s version using "When versions differ" in [the suite changelog](../clny-configure/references/changelog.md).

Where the target or the change has a `review-lanes.yaml`, [find the lane](references/review-lanes.md#find-the-lane) for the exact head before planning the review. State the lane and its reasons in the report and direct human attention [by lane](references/review-lanes.md#review-by-lane). Hold Lane 3 until a named person has read every line. Your own review cannot release it.

Read [the shared intent contract](../clny-find-requirements/references/intent-contract.md). Check whether linked requirements establish applicable intent, decision authority, and coverage of the actual change. If adequate, proceed without another interview or separate intent document.

If intent is missing or disputed, use `clny-find-requirements` to investigate existing evidence. It frames unresolved questions; `clny-plan-requirements` handles remaining product decisions. Carry forward context and resume review after resolution. Continue independent technical checks where useful, but do not declare requirement alignment settled while consequential intent is unknown. Do not treat an author's implementation or tests as approval of new behavior.

## Review implementation against the promise

Trace representative required behavior through the affected callers, callees, persistence, and user-visible boundaries, including other repositories when necessary. Identify scope drift, missing outcomes, broken preserved behavior, and violations of project invariants. Select consequential failure, permission, lifecycle, and compatibility cases from the actual change rather than applying unrelated exhaustive checklists.

Inspect tests and perform proportionate authorized targeted checks using discovered project procedures. Separate checks read, checks run, author-reported results, and unverified runtime claims. For a defect, assess whether regression evidence exercises the original failure and preserves working controls. A green test suite does not establish all required behavior.

For stateful changes, review migration/release ordering and recovery of already-affected data. Read applicable PR templates and deployment guidance. Do not assume a future run refreshes data without checking relevant caches and skip conditions. Report environmental or pre-existing failures accurately; neither silently excuse them nor attribute them to the change without evidence.

For each PR diagram, verify its [Follow in code row](../clny-implement-change/references/pr-descriptions.md#follow-in-code) against the current PR head. Check that each key decision has a link, compare its commit SHA with the head, and read the highlighted lines to confirm they answer the label. Report missing, stale or misleading links with the affected decision. Repeat this check when the head changes.

Review the [responsibility statements](../clny-configure/references/guides/architecture/guide.md#describe-a-source-module) of all touched hand-written source modules together. Check the 200-character limit, accuracy and who owns each decision. Test modules are exempt from this check.

Rediscover applicable shared components and local overrides from the responsibilities and downstream users affected by the change. During ordinary review, use the [local range lookup and inspection procedure](../clny-configure/references/guidance-tracing.md#independent-review) to compare the author’s decisions with available guidance-read evidence alongside the diff when judging how a rule was applied. Distinguish observed access from a supported decision. Surface a material uncovered area to configure with its representative paths and consequence.

Use the [project tracking and ADR mapping](../clny-configure/references/planning-records.md) at the configured handoff. Check slice outcomes individually, identify a premature parent closure and verify remaining work and next ownership. Where review is read-only, report a missing update and destination. A new or edited ADR, a change of boundary ownership, or a contract change spanning contexts prompts a comparison with the governing decision and an actual caller. Confirm that the accepted ADR still applies or that an approved successor is linked. Keep the reviewed code base and head exact.

Use visible PR comment and commit counts as clues to where review has taken multiple rounds. When a consequential finding recurs, follow the thread from the requested change through the attempted fix to the later diff. Identify which work was undone and what new evidence or requirement explains the reversal. Unrelated comments, incremental fixes and bot traffic can produce the same counts. If threads or intermediate revisions are unavailable, state what can be established from the comparison. A single thread can also show substantial rework.

If the comparison or linked history reveals committed work discarded or substantially redone, [initiate or resume the independent investigation](../clny-plan-implementation/references/decision-records.md#investigate-costly-rework) through the existing work record. Review can be the first phase to see the rework. Preserve its existing authorization limits.

Read every new or materially changed function in full using the [whole-function abstraction and naming check](../clny-configure/references/guides/naming/guide.md#read-a-whole-function). For every code review, check whether [new terms](../clny-configure/references/guides/naming/guide.md#introducing-a-term) communicate a useful distinction. Read each added or changed test using the [first-time reader check](../clny-configure/references/guides/behavior-verification/guide.md#reading-a-test-for-the-first-time). When a test is hard to follow, point to the hidden condition, action or outcome and explain how a reader could misinterpret it.

## Judge the evidence for the promise

Start afresh from the whole base-to-head comparison, the accepted criteria and the applicable guidance revision or dated local rules. Assess each applicable criterion independently, then reconcile earlier comments and owner-approved exceptions. A new code head requires a fresh verdict. Changed criteria or guidance reopen the affected conclusions even at the same head. Reuse earlier observations only while their assumptions hold.

Trace each material product claim to the evidence that supports it. Where material, check the source of cases and answers, who saw them before implementation or tuning, whether production logic encodes them, the operating conditions exercised and omitted boundaries. Exposed examples can demonstrate regression coverage. For an unsupported claim, identify the smallest check that could change the verdict. For generalization after tuning, say who can supply unseen inputs and establish the expected outcomes independently, which consumer path to exercise, and what result would support or refute the claim. Report component accuracy, consumer success and deployed performance separately when each is claimed. Return in-scope gaps to implementation. Record the reviewed revisions and each criterion’s evidence, remaining gap or explicit owner-approved exception. A missing check leaves readiness pending.

## Challenge necessity and guidance

Read [the decision-record contract](../clny-plan-implementation/references/decision-records.md) and the applicable initiative or work record, its accepted criteria and the decisions linked by affected owners. Discover project-owned reflection triggers through the engineering map. Review implemented changes, not standalone implementation plans; planning owns its pre-code assessment.

Screen every change, including small direct changes, for a choice that is hard to undo, could fail silently, or adds coordination. For a trigger, trace related concepts across the feature to the decision they serve. For example, identify why two writers share state before judging their lock. Follow the work item and linked owner records, inspect existing facilities, and check suspected failures against baseline behavior, actual configuration and available checks. Report material refutations and unavailable evidence. A justified design can earn a clean review.

Give each feature a brief cost breakdown against its base. Put a credible simpler approach alongside it under the same requirements. Keep these dimensions separate:

- **Surface area.** Which interfaces, formats or operational responsibilities appear or disappear, and who relies on them?
- **Cognitive load.** Which concepts or rules must a maintainer understand together to make an ordinary change?
- **Code size.** Report added and removed production and test lines separately. Identify material moves or generated lines. Qualify estimates for unbuilt alternatives and shared costs across features.
- **Design complexity.** Which coordination, sequencing or recovery obligations does this choice create, eliminate or move elsewhere?

When a PR intended to simplify, remove or replace behavior mostly adds code, use the diff and existing cost comparison to explain the result. Start with what the plan expected to disappear. Identify what was removed, what survives, which callers still need it or where evidence is missing, and what accounts for the additions. Distinguish shipped behavior from test, fixture, moved or generated work when it explains the size. Counts prompt the question. Judge the tradeoff against the accepted promise, with no target ratio or size gate. Include the explanation in this review. An independent investigation requires evidence of costly rework.

Use each affected responsibility’s [charter ambition](../clny-configure/references/repository-charter.md#ambition) to judge safeguards against specific failure consequences. Preserve accepted guarantees and raise serious exposures at every level. Mark unknown ambition when the record is unavailable. Explain the choice, alternative and tradeoff in the review, including the remaining cost to rework and verify it. Request changes when the simpler approach preserves the promise and earns that rework. For a material redesign, identify the pending human decision in the finding and the dependent work that must wait, following the shared intent contract. Flag missing or stale material rationale before merge and name its work record or ADR destination.

Investigate material advisories using the guidance adopted for the affected responsibility. Explain the consequence or why the existing choice is sound. When measurements influence the verdict, check that their inputs are comparable and inspect the outcome behind the difference. Compare what a trial demonstrated with what readers are told they can rely on. If the accepted outcome extends beyond the evidence, check who owns the remaining work and how completion will be verified.

Check whether applicable guidance is overdue or challenged and whether its reassessment used actual evidence. Use [the revalidation procedure](../clny-configure/references/project-decisions.md); in read-only review report required corrections without writing them. Guidance compliance is not sufficient when the rule itself appears inappropriate. Separate implementation defects, missing justification, and proposed guidance corrections. State limits when plan, history, or other repositories are inaccessible.

## Reconcile documentation explicitly

Review relevant inline comments/docstrings, component documentation, architectural explanations, and validation instructions against the actual diff and established intent. Name the locations reviewed. Require updates when changed behavior makes them wrong or materially incomplete. Historical ADRs alone are insufficient. Accept a concrete no-edit rationale when existing explanations remain sufficient; never require cosmetic churn.

Treat a consequential documentation discrepancy as a review finding. So is a change that gives the repository a responsibility its charter does not record, or that contradicts a recorded charter decision; report it for reconciliation through `clny-configure`. Do not declare a change ready with such discrepancies unresolved. During read-only review, describe the correction; do not edit documentation implicitly.

## Report actionable findings and readiness

Lead with concrete findings prioritized by consequence. Each finding identifies the affected location, triggering scenario, expected behavior and basis, actual consequence, and evidence. Distinguish defects from uncertainty, missing validation, and optional suggestions. Avoid invented findings and restating issues already resolved in the reviewed revision.

At final review of every PR or bounded increment, apply the [two reader questions](../clny-find-requirements/references/intent-contract.md#guidance-for-human-oversight-and-editing) to the actual head, including changes that went directly to review. Give a concise human account of what the diff changes and its consequential boundary. Identify the human explanation and editor guidance inspected and give the result for each. Compare affected plan visuals and PR explanations with what was actually implemented; preserve the distinction between proposed and shipped behavior. Trace the editing route to the applicable constraints and verification procedure. A material gap for either reader is a readiness finding. An existing explanation that still answers the question earns a brief no-edit rationale. A PR can supply change-specific context while lasting facts belong in discoverable repository guidance.

Report requirement alignment, implementation validation, documentation reconciliation, and material release/recovery limits. A clean review means no actionable findings within the stated scope and evidence, not proof of production behavior. A review of a new head must reconcile changed code and prior findings before reusing old conclusions. Do not publish or approve a PR unless the user authorized that external action.

For a large initiative, assess whole-feature readiness against the intended target base and integrated head before the first merge to main, including when a lower PR comes straight to review. Inspect the integrated behavior, reconcile increment findings and check decision records. If only a slice is available, report its verdict and keep merge readiness pending until the integrated comparison and evidence are reviewed. Recheck affected conclusions if the result to land changes.

Where the repository has opted into a [local commit review gate](references/local-review-gate.md), record a passing independent review against the exact commit inspected. Follow the project’s lightweight rules for eligible changes. Recording a verdict is a local write and requires scope to do so.
