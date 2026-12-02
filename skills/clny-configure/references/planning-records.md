# Configure where a project plans, decides and records evidence

During configure, locate the existing planning guide, project templates and accepted ADRs. Record the answers below in the project engineering map or link its existing authoritative instructions. Use the team's disclosure rules, actual work item types, transitions and update authority. A project can answer several questions in one record. A small direct edit needs only the records its workflow calls for.

| Handoff | What the project must be able to recover |
| --- | --- |
| Initiative or other tracked outcome | Canonical reference, owner, accepted criteria with a recoverable baseline, current evidence, remaining outcome and next action with owner |
| Authorized slice or proof | Parent when present, intended deliverable or question, criteria including what could disprove a hypothesis, applicable guides/ADRs, and which suggestions are provisional |
| Delivery evidence | Result per criterion, evidence and its limits, deviations, remaining work, required write-back destination and timing |
| Lasting decision | Relevant scope and owners, accepted decision or proposed successor, rationale, drawback, prior alternatives and reconsideration trigger |

A GitHub project can keep the initiative in a parent issue, the slice in a sub-issue and the portfolio view on a board. A Jira team can name its own parent relationship, fields and status transitions. A repository-only project can link named sections of existing Markdown files. Capture approved criteria via a Git revision, dated owner decision, ticket history or another retrievable baseline. A mutable link by itself can lose what was agreed.

At handoff, reload the applicable records. Preserve material amendments with date, owner and reason. Before an authorized write, read the latest state, preserve concurrent changes, and check whether the same evidence and disposition were already recorded. Verify the update afterward. A completed proof may leave the larger initiative open. A read-only review reports a missing update; if asked to write back without access, provide the exact proposed text and destination and mark handoff pending.

Link an architectural decision from affected owner guidance. When a change conflicts with an accepted ADR, trace the affected callers and check the original premise. Recommend a repair or propose a superseding decision with new evidence. Keep the earlier decision in effect until the successor is accepted. Preserve the original rationale and link both records. The tracker holds progress and owner decisions about scope; current contract documentation stays near its owner.

## Write a pull request description

Write for the person deciding whether to merge. Lead with one sentence saying what someone can now do and why it matters. Aim for a first screen that stands on its own. Use the project's PR template when it has one.

| What the reviewer needs to see | What to show |
| --- | --- |
| A visible interaction changed | A cropped before/after screenshot with a caption naming the difference |
| A request, decision or retry takes a new path | A short labeled arrow sequence or Mermaid diagram showing who does what |
| Results vary by case | A small before/after or case/result table with meaningful values |

Choose the smallest visual that explains the change. A one-line example can carry a tiny PR. Check the rendered body and give images descriptive alt text. Use synthetic or redacted examples.

Give the observed result of the check that matters. State any limit that affects the merge decision. For a slice, link the parent and name what remains and who takes the next step. Link detailed evidence, design history or rollout instructions where needed. Cut file inventories, empty headings and prose that repeats the visual.

**Example PR body**

> Editors can now recover an unsent draft after closing the browser tab.
>
> Type → close tab → reopen in the same browser → **draft restored**
>
> **Verified** in the browser test with a saved paragraph and an empty draft. Both reopened with the expected contents.
>
> **Next** — Sync across devices remains open in parent issue #42. The editor team owns that slice.
