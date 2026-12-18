# Configure where a project plans, decides and records evidence

During configure, locate the existing planning guide, project templates and accepted ADRs. Record the answers below in the project engineering map or link its existing authoritative instructions. Use the team's disclosure rules, actual work item types, transitions and update authority. A project can answer several questions in one record. A small direct edit needs only the records its workflow calls for.

## Establish the project rules

- **Work.** Identify the authoritative tracker and stable references for outcomes and independently owned work. Specify when to create or reuse an item, how to link its parent and PRs, which fields a board owns and how to read current state. Preserve an existing private or repository-only route.
- **Decisions.** Locate accepted scope and amendments, standing guidance and lasting design decisions. Name who can decide each, how to verify an instruction's source and authority, and which record settles a conflict. Apply holds immediately. Verify identity, scope and current authority before acting on a chat or tracker request to proceed.
- **Publication.** Name the audience, allowed content, required milestones, writer and verification route for each destination. Include any reserved approvals and who resolves a lost reply. An available integration grants no publication authority.
- **Execution.** For delegated work, specify where to retain every operational event, who may read it and how a replacement recovers it. Cover checkpoints, receipts, review and replay, including export restrictions, retention period or disposal trigger and responsible owner. Prefer an approved local journal or existing private register. Record limits when required evidence cannot be kept.

Reuse the same record for multiple purposes only where access and retention rules agree. A private register can reserve its summary for a lead and give analysts separate sections. If evidence cannot leave it, perform authorized checks there and flag any unavailable verification.

## Recover the handoff

| Handoff | What the project must be able to recover |
| --- | --- |
| Initiative or other tracked outcome | Canonical reference, owner, accepted criteria with a recoverable baseline, current evidence, remaining outcome and next action with owner |
| Authorized slice or proof | Parent when present, intended deliverable or question, criteria including what could disprove a hypothesis, applicable guides/ADRs, and which suggestions are provisional |
| Delivery evidence | Result per criterion, evidence and its limits, deviations, remaining work, required write-back destination and timing |
| Lasting decision | Relevant scope and owners, accepted decision or proposed successor, rationale, drawback, prior alternatives and any material premise that would change the choice |

A GitHub project can keep the initiative in a parent issue, the slice in a sub-issue and the portfolio view on a board. A Jira team can name its own parent relationship, fields and status transitions. A repository-only project can link named sections of existing Markdown files. Capture approved criteria via a Git revision, dated owner decision, ticket history or another retrievable baseline. A mutable link by itself can lose what was agreed.

At handoff, reload the applicable records. Preserve material amendments with date, owner and reason. Before an authorized write, read the latest state, preserve concurrent changes and check for the same evidence and disposition. Read back each update. Reconcile a lost reply against the destination before retrying. A completed proof may leave the larger initiative open. A read-only review reports a missing update. If asked to write without access, return the exact proposed text and destination within disclosure rules and mark handoff pending.

For [delegated outcomes](../../clny-deliver-outcome/tracking.md), default to one current summary per durable item with dated material history. Reconcile changes in scope or assumptions, blockers, owner decisions, PRs, deferrals, handoffs and verified results. Routine iteration openings and closings stay in the execution record.

Use the [ADR rationale guidance](guides/architecture/guide.md#ground-an-architectural-decision-in-its-rationale) when drafting or interpreting the record. When another guide depends on the decision, link to its authoritative home. When a change conflicts with an accepted ADR, trace the affected callers and check the original premise. Recommend a repair or propose a superseding decision with new evidence. Keep the earlier decision in effect until the successor is accepted. Preserve the original rationale and link both records. The tracker holds progress and references the accepted scope. Current contract documentation stays near its owner.
