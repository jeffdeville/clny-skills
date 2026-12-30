# Find the intended behavior

Use `clny-find-requirements` when a report or PR leaves you wondering what was supposed to happen. It compares the reported outcome with the best available evidence of intent. A useful answer can explain an existing limitation, identify a defect, or show exactly which decision the owner still needs to make.

```mermaid
flowchart TD
    A[Read the report and identify the disputed outcome] --> B[Compare observed behavior with requirements and decisions]
    B --> T[Keep required comparisons and their source]
    T --> C{What does the evidence settle?}
    C -->|Behavior explained| D[Explain the limitation, expected behavior or misunderstanding]
    C -->|Correction supported| E[Identify the defect and the requirement it violates]
    C -->|Owner choice remains| F[Hand the specific choice to requirements planning]
    C -->|Evidence missing| G[Explain the gap and what evidence would settle it]
    E --> H{What work was requested?}
    H -->|Review an existing change| I[Resume review with the recovered intent]
    H -->|Make a correction| J[Use the smallest authorized implementation or planning step]
```

For example, a one-file importer rejecting a batch is a defect if an accepted requirement promises batch support. If batch support was only suggested, the handoff is a product decision. The output carries the supporting source and its limits so the next person can tell the difference.

[Skill instructions](SKILL.md) · [Evidence and routing rules](references/intent-contract.md) · [Owner interview](../clny-plan-requirements/README.md) · [Review](../clny-review-changes/README.md)

[How Colony explains the result to readers](../clny-write-for-humans/README.md)
