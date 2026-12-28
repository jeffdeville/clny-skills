# Review a completed change

Use `clny-review-changes` on a PR or a bounded increment. Start with the outcome the owner accepted and the revision actually under review. The result tells the owner what the change delivers, which claims have evidence and which findings affect readiness.

```mermaid
flowchart TD
    A[Identify the change, base and head] --> B{Is the intended outcome clear?}
    B -->|No| C[Recover the requirement or route the open choice to its owner]
    C -->|Intent settled| Lane
    B -->|Yes| Lane{Does the project use review lanes?}
    Lane -->|No| D[Identify affected responsibilities from the actual change]
    Lane -->|Yes, state the lane and direct attention| D
    D --> E[Check guidance, ADRs and evidence from review rounds]
    E --> F[Trace claims to consumer results, conditions and case provenance]
    E -->|Substantial rework discovered| R[Start or resume an independent investigation]
    F --> L[Verify diagram links at the current PR head]
    L --> M[Compare source module responsibilities with each other and the code]
    M --> T[Read changed tests and check new terms]
    T --> K[Trace costly choices across the feature and compare alternatives]
    K --> G{What does the evidence support?}
    K -->|Simplification mostly adds code| S[Explain removals, surviving users and additions]
    S --> G
    G -->|Material issue| H[Report the scenario, consequence and evidence]
    G -->|Evidence unavailable| I[Identify the unverified claim and its effect on readiness]
    G -->|No actionable finding| J[Explain what users can rely on and where the evidence ends]
    J -->|Lane 3| N[Hold until a named person has read every line]
```

A fresh reviewer judges the cumulative diff against current guidance before reconciling earlier comments. A code change needs a new verdict, and a guidance change at the same head reopens affected conclusions. Implementation picks up repairable findings within delivery authority.

A feature review explains what the design costs and what a simpler choice would trade away. For large initiatives, a passing slice can advance work on the branch while readiness for main awaits review of the integrated feature.

When a simplification mostly adds code, the reviewer explains what was supposed to go away, what still has consumers, and what the new code does. Diff counts prompt that explanation. The review verdict follows the accepted behavior and the evidence.

A busy PR can reflect many independent fixes. If the same finding returns, review follows it through the attempted fix and later diff. New or amended ADRs and changes to contracts between contexts prompt a check of the governing decision and affected callers. Review may be the first workflow to see a discarded implementation. It [starts or resumes the independent investigation](../clny-plan-implementation/references/decision-records.md#investigate-costly-rework) and hands the finding back through the existing work record and its write permissions.

A project can opt into [review lanes](references/review-lanes.md) so people spend their time where a mistake costs most. A docs typo relies on its checks. A change to billing or AGENTS.md waits for a person to read every line, whatever the branch says about its own review.

A trace can show that the author’s session accessed a registered guide. The reviewer still checks the decision against the change. Their own reads provide evidence about the review. A project using the optional commit gate can record a passing independent review for the exact commit; a later revision needs its own review before that receipt can cover it.

[Skill instructions](SKILL.md) · [Guidance-read evidence](../clny-configure/references/guidance-tracing.md) · [Optional commit gate](references/local-review-gate.md) · [Optional review lanes](references/review-lanes.md) · [Recover unclear intent](../clny-find-requirements/README.md)

Read every new or materially changed function in full and apply the [single-level-of-abstraction and naming check](../clny-configure/references/guides/naming/guide.md#read-a-whole-function).

[How Colony explains the result to readers](../clny-write-for-humans/README.md)
