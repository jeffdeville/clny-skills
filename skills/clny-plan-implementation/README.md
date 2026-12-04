# Plan how to deliver an agreed change

Use `clny-plan-implementation` when the intended outcome is established and delivery needs coordination. It gives the implementer a detailed plan and gives the owner a short decision brief showing what the independent assessment found, the effort at stake and any choice that needs their judgment.

```mermaid
flowchart TD
    O[Read accepted intent and existing work] --> A[Fresh strategist reads objectives and constraints]
    O -->|Substantial rework discovered| R[Start or resume an independent investigation]
    A --> B[Read charter ambition, planning practices and ADRs]
    B --> C[Trace current behavior and compare feasible approaches]
    C --> D[Record an independent assessment]
    D --> E[Original chat compares findings with earlier proposals]
    E --> F{Does a material tradeoff need the owner?}
    F -->|Yes| G[Discuss the decision brief]
    G --> H[Settle the plan]
    F -->|No| H
    H --> I[Save plan to configured destination and return brief]
    I --> J[Hand off authorized work]
```

A large initiative normally uses one draft PR. A stack can help distinct owners review their parts. Both routes require review of the integrated feature before anything merges to main.

When replanning exposes substantial rework, the planner starts or resumes an [independent investigation](references/decision-records.md#investigate-costly-rework) using the existing work record.

For a writer and a downstream reader that change together, the plan identifies which must ship first, what evidence demonstrates compatibility and who checks the combined outcome. The handoff distinguishes an increment someone can start now from one waiting on a decision.

[Skill instructions](SKILL.md) · [Implementing the change](../clny-implement-change/SKILL.md) · [Plan and assignment criteria](references/plan-and-assignments.md) · [Decision records](references/decision-records.md) · [Independent review](../clny-review-changes/README.md)
