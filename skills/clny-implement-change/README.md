# Deliver a reviewable change

Start with an authorized issue, plan or small direct request. Finish with evidence a reviewer can check and a next action the owner can find outside the chat.

```mermaid
flowchart LR
    A[Implement and test] --> B[Draft PR]
    B --> C{Independent review}
    C -->|Repair| A
    C -->|Pass| D[Update slice and parent]
    D --> E[Ready for review]
```

[Implementation instructions](SKILL.md) · [Write the PR description](references/pr-descriptions.md) · [Independent review](../clny-review-changes/README.md)
