# Evaluate guardrails

Ask “Would our checks stop an agent that works here all night?” You get the promises nothing enforces, the likeliest ways a passing run goes wrong and a short list of checks worth building.

> **A restarted import can charge a member twice and every test stays green.** The charter promises one charge per renewal. The tests never interrupt an import. Proposed: stop it between the charge and the receipt, restart it and count charges per member. Estimated at an hour to build and a second to run. Changing the receipt layout does not trip it.

```mermaid
flowchart TD
    A[Promises and existing checks] --> B{Would anything turn red?}
    B -->|Yes| K[Keep the current check]
    B -->|No| C[Prose-only cliff]
    A --> F[Fresh context: five ways a passing run fails]
    C --> T[Threats confirmed against the code]
    F --> T
    T --> O[Domain oracles with a change each must stop and must allow]
    O --> L[Ranked backlog]
    L --> D{Owner decides}
    D -->|Adopt| I[Build as an ordinary change and prove both cases]
    D -->|Defer or decline| R[Record the reason and revisit trigger]
```

Run it from [Configure](../clny-configure/README.md) or directly with “Use clny-evaluate-guardrails on this repository.” It proposes and changes nothing unless you ask for more. A proposed check stays unproven until it has stopped a bad change and allowed a good one.

[Workflow instructions](SKILL.md) · [Oracle patterns](references/oracle-patterns.md)
