# Evaluate strategies

Ask “How should readers find corrections to earlier editions?” Colony can compare full reading, a change index and automatic detection. A suggestion that detection might be noisy becomes a test with unchanged editions. If all approaches find obvious corrections, the next comparison needs harder cases. Counting calls after the fact cannot settle which works best.

If the owner asks to compare two settings of the same detector, report both results. A single advocate can cover the family. Only the owner or their authorized delegate can remove a requested test.

Use this [decision step](SKILL.md) directly for advice or let [Deliver Outcome](../clny-deliver-outcome/README.md) call it before a consequential choice. High effort is the default for open-ended work. Medium focuses on the comparisons most likely to matter. Say “skip storage research” to leave storage alone. That instruction leaves the search question open.

```mermaid
flowchart TD
    Q[What choice remains?] --> D{Owner fixed it?}
    D -->|Yes| V[Record scope and verify assumptions]
    D -->|No| S[Discover mechanisms and challenge omissions]
    S --> Evidence[Check scout and challenger returns]
    Evidence --> Named[Retain each requested test within a family]
    Named --> F[Freeze common tests and assign advocates]
    F --> Returns[Verify every advocate return]
    Returns --> G[Match the independent scorecard]
    G --> C{Enough evidence?}
    C -->|No| H{Useful test permitted?}
    H -->|Yes| S
    H -->|No| U[Return uncertainty and reopening condition]
    C -->|Yes| A{Would this surprise the owner?}
    A -->|Yes| R[Resolve the question before commitment]
    R --> Q
    A -->|No| P[Return the recommendation]
    V --> P
```

See the [private record](../clny-deliver-outcome/evaluation.md) for an example of how a Foreman keeps alternatives available through interruptions.
