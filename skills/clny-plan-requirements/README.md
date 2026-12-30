# Agree on what a change must deliver

Use `clny-plan-requirements` when a product choice still belongs to the owner. It turns evidence and owner decisions into an accessible contract with acceptance scenarios, exclusions, delegated choices and a record of what the owner approved.

For unresolved consequential alternatives use [Evaluate Strategies](../clny-evaluate-strategies/README.md). Reuse an existing comparison when its assumptions still hold. Preserve owner choices and distinguish proposed trials from observed results.

```mermaid
flowchart TD
    A[Read the request and existing agreements] --> B[Identify the consumer, outcome, conditions and contrary evidence]
    B --> C{What prevents handoff?}
    C -->|Answerable from evidence| D[Investigate or compare strategies and revise the contract]
    D --> C
    C -->|Consequential owner choice| E[Show the user tradeoff and work avoided when a narrower promise is credible]
    E --> K[Ask one question and record the owner decision]
    K -->|Material amendment| R[Trace decisions tied to the prior promise]
    K -->|Other answer| B
    R --> B
    C -->|Feasibility may overturn the promise| F[Scope a bounded investigation]
    F --> J[Hand off the investigation with its limits]
    C -->|Essential evidence inaccessible| G[Identify the blocker and complete independent work]
    C -->|Product decisions settled| H[Explain the agreement with a concrete example]
    H --> L[Check each requested test and who can change it]
    L --> I[Send the dated agreement and remaining permissions to the lead]
```

Suppose an owner asks to compare keyword and semantic search against today's search, and invites other ideas. If the criteria, costs and authority are clear, skip further questions. A scout suggests a hybrid. The lead still owes both named tests against today's search. Dropping one requires permission unless the owner delegated that choice. A successful test alone gives no authority to ship.

For a batch import, the owner may need to decide whether one invalid row rejects the batch. The contract records the promised outcome and an example the planner can verify. If recovery feasibility is still unknown, the next authorized step can be an investigation. Contract completion and permission to implement are separate decisions.

The agreement records who approved which criteria. Saving or completing the draft leaves its approval status unchanged. A change to the criteria sends the affected terms back for reconciliation before anyone relies on the revised baseline.

For a material amendment, the planner explains what depended on the old promise and which decisions can be retired, retained or need the owner's decision. [Trace a material requirement change](../clny-find-requirements/references/intent-contract.md#trace-a-material-requirement-change)

```mermaid
stateDiagram-v2
    [*] --> Proposed
    Proposed --> Proposed : Save or complete the draft
    Proposed --> Approved : Owner approves this baseline
    Approved --> Proposed : Changed terms need reconciliation
```

[Skill instructions](SKILL.md) · [Shared intent contract](../clny-find-requirements/references/intent-contract.md) · [Implementation planning](../clny-plan-implementation/README.md)

[How Colony explains the result to readers](../clny-write-for-humans/README.md)
