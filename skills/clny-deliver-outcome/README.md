# Deliver an outcome · experimental

Use this optional workflow when you want Colony to decide which investigations and changes will achieve a business result. It coordinates the existing [change workflow](../clny-plan-requirements/README.md). Routine edits and reviews keep their current route.

Try this with a disposable project and synthetic records.

> Run clny-deliver-outcome. Choose and implement a way to make library catalog search faster without losing relevant books. You may run local trials and publish to our test issues. Leave changes in draft PRs. No external services or merges.

The parent issue shows the objective, current evidence and links to independent questions. For example, one child can compare indexes with fixed queries while another checks relevance. If you ask only for a recommendation, the work stops at the decision. When you also authorize implementation, Colony compares the actual experience before and after.

```mermaid
flowchart TD
    A[Recover outcome and check guidance] --> B[Open parent iteration]
    B --> C[Select child and check local guidance]
    C -->|Standing rule missing| D[Focused Configure]
    D --> C
    C -->|Ready| E[Open child iteration]
    E --> F[Investigate or implement and review]
    F --> G[Close child with evidence]
    G --> H[Check combined result and close parent iteration]
    H -->|More work warranted| A
    H -->|Enough evidence or blocked| I[Report decision or gap]
```

Read the [journal examples](journal.md) to see what appears at each checkpoint. Expand the technical details to resume from another context. The [instructions](SKILL.md) guide an active agent. They install no scheduler or background service.
