# Deliver a reviewable change

Start with an authorized issue, plan or small direct request. Finish with evidence a reviewer can check and a next action the owner can find outside the chat.

```mermaid
flowchart LR
    M[Check applicable migration advice] --> A[Implement and test]
    A --> T[Check new terms and read each changed test]
    T --> B[Draft PR]
    B --> C{Independent review}
    C -->|Routine repair| A
    C -->|Material redesign| F[Human decides before rework]
    F -->|Authorized| A
    C -->|Pass| D[Update slice and parent]
    D --> E[Whole-feature review before first main merge for large initiatives]
```

[Implementation instructions](SKILL.md) · [Write the PR description](references/pr-descriptions.md) · [Independent review](../clny-review-changes/README.md)
