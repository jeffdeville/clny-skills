# Consequential decisions

Use this contract in planning, implementation handoffs, and independent change review. Project engineering guidance owns concrete reflection triggers; discover its pointer through the engineering index or root instructions. Do not prescribe one technology-specific checklist for every project.

Record decisions whose rationale cannot be recovered easily from the resulting changes, especially meaningful tradeoffs, departures from established practice, uncertain assumptions, or constraints on future work. Ordinary local implementation choices need no diary entry. Missing project triggers do not exempt consequential choices from scrutiny; apply this general rule and identify the guidance gap without expanding into an unrelated overhaul.

## Minimal record

Discover the authoritative decision source through the [project mapping](../../clny-configure/references/planning-records.md). Record initiative-scope changes in the selected work record and enduring architectural choices in an ADR or equivalent linked from the owning guide. Each must be recoverable without the conversation. Each consequential entry states:

- Behavior or requirement served, distinguishing owner requirements from chosen mechanisms.
- Choice and the simpler credible alternative, including existing facilities inspected and source evidence.
- Why the choice is proportionate: concrete failure consequences, plausible frequency, detectability, recovery, and the obligations a future maintainer must understand.
- Assumptions, evidence limits, status, and conditions for reconsideration.

In the review itself explain the choice, credible alternative and tradeoff, and link the adequate record or identify the specific correction and destination. Scale entries to the choice. Do not invent estimates, numerical complexity scores, or universal reliability budgets. Explain cost and benefit concretely; asking whether the owner wants reliability conceals the tradeoff. An entry documents a choice, not approval or proof that it is justified. No special commit references or commit workflow are required.

## Reflection and escalation

During planning, compare the smallest complete flow with proposed additions. During implementation, consult project triggers when new evidence or a consequential departure appears. On first relevant use, check whether guidance is overdue or challenged and follow the [revalidation procedure](../../clny-configure/references/project-decisions.md) before treating it as settled justification. Investigate locally and choose simpler approaches that preserve the contract within delegated authority. Surface a concrete comparison before settling choices that materially change behavior, failure consequences, scope, or operational burden beyond that authority. Continue unaffected authorized work.

Update the human-facing proposal when structure changes; implementation detail must not quietly introduce a different design. Link the relevant changes to the decision and its accepted baseline. Project-specific triggers belong in project engineering guidance, not this shared contract.

### Investigate costly rework

When the active workflow sees committed work discarded or substantially redone, start one short, independent investigation for the related rework. Examples include abandoning implementation commits and restarting, replacing an accepted architecture after implementation began, or repeatedly correcting the same consequential decision across phases with evidence of substantial redo. A closure alone leaves its cause open. Extended discussion, ordinary revisions, a changed requirement, or an additive diff alone stays within the current workflow. Use the issue revisions, decisions, PRs and reviews already in view. Ordinary work needs no separate scan, report or approval.

1. **Check the work record.** Use the [project mapping](../../clny-configure/references/planning-records.md). Identify this occurrence by the affected issue or slice and the displaced decision, revision or PR. Let the current investigator finish if one is active and give them material new evidence. Resume a pending investigation from its handoff when independent capacity becomes available. Revisit a completed finding under the same record when new evidence could change it, such as a missing plan revision becoming available. Start a new investigation only for distinct costly rework.
2. **Initiate the investigation.** The agent who first observes qualifying rework coordinates it without requiring an owner request. When authorized, record the pending investigation and next owner before dispatch. Give a fresh, uninvolved investigator a bounded question and dated evidence references. An existing independent assignment can carry it if the investigator is uninvolved and its scope permits the work. When independent context is unavailable, leave a pending brief and the evidence locations with the coordinator for resumption.
3. **Reconstruct the choice.** Find where the consequential decision entered the plan. Cite what the owner required, what the guidance said at that revision, what the agent inferred, and the earliest point at which available evidence supported a different choice. Distinguish what was knowable then from later clarification or changed requirements. Use issue revisions, contemporaneous guidance or ADRs, diffs and review outcomes as available. Label supported facts, inferences and missing evidence. An author-handoff summary can corroborate access to a guide.
4. **Record the finding.** Recommend the smallest correction at the level the evidence supports. Distinguish ambiguous project guidance, a defect in a shared skill, an execution error despite clear guidance, a changed requirement, and insufficient evidence. Leaving guidance as written is a valid disposition. Send supported project guidance findings to its owner or configure workflow. Propose a shared-skill correction only when the evidence supports a suite responsibility. Record the outcome, citations, limits and next owner in the same investigation under the existing write authority.

Before writing, reread the record and check for a concurrent result. Verify the update afterward. In read-only work, initiate the independent investigation using permitted reads and give the coordinator the exact pending or completed update and destination. If a write or reply was interrupted, check the record and any active investigation before retrying. Separate sessions with no shared record may be unable to establish whether one already ran. Report that limit and retain the evidence in the permitted handoff. Investigation findings use the existing decision and approval routes.

## Independent review

Review implementation one PR or bounded increment at a time using clny-review-changes in a separate context. Supply the contract and plan references with their accepted baselines, applicable decision records, project guidance, relevant source, and current base/head; do not rely on inherited conversation or coach the reviewer toward the author's conclusion. Review cumulative feature behavior and dependencies for stacks, not merely isolated diffs. If an independent context or skill is unavailable, label self-review and the outstanding independent review explicitly; do not claim equivalence or silently skip it.

Check necessity, reuse evidence, simpler alternatives, and the concrete maintenance obligations of the complete flow. A project trigger without a rationale warrants investigation; do not manufacture a defect from missing paperwork alone. Evidence may show a guidance rule itself needs revision or removal.
