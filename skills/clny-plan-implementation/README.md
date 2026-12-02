# Plan how to deliver an agreed change

Use `clny-plan-implementation` when the intended outcome is established and delivery needs coordination. It gives the implementer a detailed plan and gives the owner a short brief with a visual of the proposed change.

```mermaid
flowchart TD
    A[Read the agreed criteria and their revision] --> B[Follow the current behavior across affected owners]
    B --> C[Read the project map, local decisions and checks]
    C --> D{Can the proposed flow satisfy the contract?}
    D -->|Consequential uncertainty| E[Identify the owner decision or feasibility investigation]
    E --> F[Separate dependent work from ready work]
    D -->|Supported by evidence| F
    F --> G[Plan bounded increments, dependencies and completion evidence]
    G --> H[Prepare the detailed assignments and the visual human brief]
    H --> I[Verify that a fresh reader can find the baseline and act within authority]
    I --> J[Hand off PR guidance, author evidence and independent review]
```

For a writer and a downstream reader that change together, the plan identifies which must ship first, what evidence demonstrates compatibility and who checks the combined outcome. The handoff distinguishes an increment someone can start now from one waiting on a decision.

[Skill instructions](SKILL.md) · [Writing a PR description](../clny-configure/references/planning-records.md#write-a-pull-request-description) · [Plan and assignment criteria](references/plan-and-assignments.md) · [Decision records](references/decision-records.md) · [Independent review](../clny-review-changes/README.md)
