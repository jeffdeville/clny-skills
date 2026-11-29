# Agree on what a change must deliver

Use `clny-plan-requirements` when a product choice still belongs to the owner. It turns evidence and owner decisions into an accessible contract with acceptance scenarios, exclusions, delegated choices and a record of what the owner approved.

```mermaid
flowchart TD
    A[Read the request and existing agreements] --> B[Draft the behavior and acceptance scenarios]
    B --> C{What prevents handoff?}
    C -->|Answerable from evidence| D[Investigate and revise the contract]
    D --> C
    C -->|Consequential owner choice| E[Ask a focused question and record the answer]
    E --> B
    C -->|Feasibility may overturn the promise| F[Scope a bounded investigation]
    C -->|Essential evidence inaccessible| G[Identify the blocker and complete independent work]
    C -->|Product decisions settled| H[Check the contract from the next reader's perspective]
    H --> I[Hand off the criteria baseline, approval status and authorized next step]
```

For a batch import, the owner may need to decide whether one invalid row rejects the batch. The contract records the promised outcome and an example the planner can verify. If recovery feasibility is still unknown, the next authorized step can be an investigation. Contract completion and permission to implement are separate decisions.

[Skill instructions](SKILL.md) · [Shared intent contract](../clny-find-requirements/references/intent-contract.md) · [Implementation planning](../clny-plan-implementation/README.md)
