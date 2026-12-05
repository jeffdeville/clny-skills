# Configure where a project plans, decides and records evidence

During configure, locate the existing planning guide, project templates and accepted ADRs. Record the answers below in the project engineering map or link its existing authoritative instructions. Use the team's disclosure rules, actual work item types, transitions and update authority. A project can answer several questions in one record. A small direct edit needs only the records its workflow calls for.

| Handoff | What the project must be able to recover |
| --- | --- |
| Initiative or other tracked outcome | Canonical reference, owner, accepted criteria with a recoverable baseline, current evidence, remaining outcome and next action with owner |
| Authorized slice or proof | Parent when present, intended deliverable or question, criteria including what could disprove a hypothesis, applicable guides/ADRs, and which suggestions are provisional |
| Delivery evidence | Result per criterion, evidence and its limits, deviations, remaining work, required write-back destination and timing |
| Lasting decision | Relevant scope and owners, accepted decision or proposed successor, rationale, drawback, prior alternatives and any material premise that would change the choice |

A GitHub project can keep the initiative in a parent issue, the slice in a sub-issue and the portfolio view on a board. A Jira team can name its own parent relationship, fields and status transitions. A repository-only project can link named sections of existing Markdown files. Capture approved criteria via a Git revision, dated owner decision, ticket history or another retrievable baseline. A mutable link by itself can lose what was agreed.

At handoff, reload the applicable records. Preserve material amendments with date, owner and reason. Before an authorized write, read the latest state, preserve concurrent changes, and check whether the same evidence and disposition were already recorded. Verify the update afterward. A completed proof may leave the larger initiative open. A read-only review reports a missing update; if asked to write back without access, provide the exact proposed text and destination and mark handoff pending.

Use the [ADR rationale guidance](guides/architecture/guide.md#ground-an-architectural-decision-in-its-rationale) when drafting or interpreting the record. When another guide depends on the decision, link to its authoritative home. When a change conflicts with an accepted ADR, trace the affected callers and check the original premise. Recommend a repair or propose a superseding decision with new evidence. Keep the earlier decision in effect until the successor is accepted. Preserve the original rationale and link both records. The tracker holds progress and owner decisions about scope; current contract documentation stays near its owner.
