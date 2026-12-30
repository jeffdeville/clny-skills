# Deliver a reviewable change

Start with an authorized issue, plan or small direct request. Finish with evidence a reviewer can check and a next action the owner can find outside the chat.

```mermaid
flowchart TD
    M[Pick up authorized work and check migration advice] --> A[Implement and test]
    M -->|Updated rule or follow-up edit| U[Recover issue and PR decisions and inspect the full diff]
    U --> A
    A -->|Authorized slice demonstrated| T
    A --> Q{Does the consumer succeed under agreed conditions?}
    Q -->|In-scope failure| V[Record failure, revise approach and retest]
    V --> A
    Q -->|Reserved decision or exhausted options| W[Present evidence, options and recommendation]
    Q -->|Demonstrated or owner-excepted| T[Check new terms and read each changed test]
    T --> O[Describe the responsibility of each touched source module]
    O --> B[Lead with the user result and link decisions to code]
    B --> C{Independent review}
    C -->|Routine repair| A
    C -->|Material redesign| F[Human decides before rework]
    F -->|Authorized| A
    C -->|Pass| P{Delegated slice?}
    P -->|No| D[Verify authorized tracker updates]
    P -->|Yes| H[Return evidence and proposed update to coordinator]
    H --> I{Required parent update confirmed?}
    I -->|Pending| J[Keep draft and name next owner]
    I -->|Confirmed or unnecessary| D
    D --> Check[Reconcile named tests and follow-up at closeout]
    Check -->|Slice passed and parent outcome remains| N[Keep parent open and hand off to next owner]
    Check --> E[Whole-feature review before first main merge for large initiatives]
    M -->|Substantial rework discovered| R[Start or resume an independent investigation]
    A -->|Substantial rework discovered| R
    D -->|Substantial rework discovered| R
```

A delegated implementer returns the proposed parent update to the coordinator. Before readiness, check the [required confirmation](../clny-deliver-outcome/journal.md#confirm-a-delegated-handoff) and include the reference where the project requires it.

On a resumed PR, a changed rule reopens affected conclusions even at the same code head. A later code edit needs independent review of the new head. The issue records each criterion’s evidence, exception or gap so a successor can pick up the work.

The first workflow to see discarded or substantially redone committed work [initiates the investigation](../clny-plan-implementation/references/decision-records.md#investigate-costly-rework). The work record lets later phases resume it and reuse the finding.

[Implementation instructions](SKILL.md) · [Write the PR description](references/pr-descriptions.md) · [Independent review](../clny-review-changes/README.md)

Read every new or materially changed function in full and apply the [single-level-of-abstraction and naming check](../clny-configure/references/guides/naming/guide.md#read-a-whole-function).

[How Colony explains the result to readers](../clny-write-for-humans/README.md)
