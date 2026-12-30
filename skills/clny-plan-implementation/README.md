# Plan how to deliver an agreed change

Use `clny-plan-implementation` when the intended outcome is established and delivery needs coordination. It gives the implementer a detailed plan and gives the owner a short decision brief showing what the independent assessment found, the effort at stake and any choice that needs their judgment.

For unresolved consequential alternatives use [Evaluate Strategies](../clny-evaluate-strategies/README.md). Reuse an existing comparison when its assumptions still hold. Preserve owner choices and distinguish proposed trials from observed results.

```mermaid
flowchart TD
    O[Read accepted intent and existing work] --> A[Fresh strategist reads objectives and constraints]
    O -->|Material amendment| P[Trace decisions tied to the prior promise]
    P --> A
    O -->|Substantial rework discovered| R[Start or resume an independent investigation]
    A --> B[Read charter ambition, planning practices and ADRs]
    B --> C[Justify ownership and reassess patterns before copying]
    C --> D[Record an independent assessment]
    D --> Lead[Lead checks every requested comparison against the dated agreement]
    Lead --> E[Evaluate competing strategies for unresolved choices]
    E --> F{Does a material tradeoff need the owner?}
    F -->|Yes| G[Explain the options and their costs to the owner]
    G --> H[Settle the plan]
    F -->|No| H
    H --> I[Save starting approach, first check and reason to revise]
    I --> J[Hand off authorized work]
```

For a lasting architectural choice, the planner explains who depends on the outcome and which implementation choices remain open. A future editor can follow the [ADR rationale guidance](../clny-configure/references/guides/architecture/guide.md#ground-an-architectural-decision-in-its-rationale) to check a proposed alternative.

A large initiative normally uses one draft PR. A stack can help distinct owners review their parts. Both routes require review of the integrated feature before anything merges to main.

The implementer picks up one current plan. A material revision records what changed and why, with earlier versions reachable as history where available. If a settled choice reopens, the planner compares the relevant revisions. When replanning exposes substantial rework, the planner starts or resumes an [independent investigation](references/decision-records.md#investigate-costly-rework) using the existing work record.

When the owner changed an agreed requirement, the planner [traces dependencies on the prior promise](../clny-find-requirements/references/intent-contract.md#trace-a-material-requirement-change) and reconciles the affected parts of the delivery plan.

For a writer and a downstream reader that change together, the plan identifies which must ship first, what evidence demonstrates compatibility and who checks the combined outcome. The handoff distinguishes an increment someone can start now from one waiting on a decision.

[Skill instructions](SKILL.md) · [Implementing the change](../clny-implement-change/SKILL.md) · [Plan and assignment criteria](references/plan-and-assignments.md) · [Decision records](references/decision-records.md) · [Independent review](../clny-review-changes/README.md)

[How Colony explains the result to readers](../clny-write-for-humans/README.md)
