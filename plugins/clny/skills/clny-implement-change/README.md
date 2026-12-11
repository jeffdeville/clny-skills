# Deliver a reviewable change

Start with an authorized issue, plan or small direct request. Finish with evidence a reviewer can check and a next action the owner can find outside the chat.

```mermaid
flowchart TD
    M[Pick up authorized work and check migration advice] --> A[Implement and test]
    A --> T[Check new terms and read each changed test]
    T --> O[Describe the responsibility of each touched source module]
    O --> B[Draft PR and link diagram decisions to code or tests]
    B --> C{Independent review}
    C -->|Routine repair| A
    C -->|Material redesign| F[Human decides before rework]
    F -->|Authorized| A
    C -->|Pass| D[Update slice and parent]
    D --> E[Whole-feature review before first main merge for large initiatives]
    M -->|Substantial rework discovered| R[Start or resume an independent investigation]
    A -->|Substantial rework discovered| R
    D -->|Substantial rework discovered| R
```

The first workflow to see discarded or substantially redone committed work [initiates the investigation](../clny-plan-implementation/references/decision-records.md#investigate-costly-rework). The work record lets later phases resume it and reuse the finding.

[Implementation instructions](SKILL.md) · [Write the PR description](references/pr-descriptions.md) · [Independent review](../clny-review-changes/README.md)

Read every new or materially changed function in full and apply the [single-level-of-abstraction and naming check](../clny-configure/references/guides/naming/guide.md#read-a-whole-function).
