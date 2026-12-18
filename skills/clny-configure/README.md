# Configure a project

Run `clny-configure` to reassess a project from the top using its existing decisions. Name a concern such as “observability is poorly specified” to investigate that part of the project and interview its owner. A completed charter can still have a gap.

```mermaid
flowchart TD
    A[Read project entry points and charter] --> B{What did the owner request?}
    B -->|Plain Configure| C[Reassess responsibilities and domain concerns]
    B -->|First setup or upgrade| M[Select applicable migration entries]
    M --> C
    B -->|Named concern| E[Investigate that topic and its user paths]
    B -->|Audit only| J[Report scoped findings]
    C --> F[Reuse decisions and interview on consequential gaps]
    E --> F
    F --> G[Record answers in owning guides and save open questions]
    G --> D{Delegation in scope?}
    D -->|Yes| R[Rehearse a handoff and interrupted save]
    D -->|No| H[Check both routes and explain what the user can verify]
    R --> H
```

The [two reader entry points](references/contract-and-rubric.md#readmemd-and-agentsmd) take a person from README.md to use and verification, and a contributor from AGENTS.md to ownership, invariants and checks.

Where you use Deliver Outcome, a reader [rehearses a handoff](references/contract-and-rubric.md#rehearse-delegated-work) and checks what happens after a lost reply. Existing instructions can suffice. Revisit only missing standing decisions and record verification limits.

The charter records interview progress per responsibility. An owner can pause and resume. A deferred concern has a recorded disposition and can coexist with a complete interview. An open concern keeps the interview in progress.

```mermaid
stateDiagram-v2
    [*] --> Pending : Owner confirms the responsibility
    Pending --> InProgress : Interview starts
    InProgress --> Complete : Every concern adopted, declined or deferred
    Complete --> InProgress : Evidence reopens a concern
```

The suite version is a separate milestone. Configure advances it after applicable migration entries and release criteria are verified. First setup selects entries that explicitly opt in. An interrupted upgrade resumes from the last satisfied version and checks which edits already landed. When a checkout records a newer version than the installed suite, update the installation before revising its charter.

To revisit ADR rationale at the owner's request, use the [ADR migration procedure](migrations/0.10.4-adr-rationale.md). First setup and upgrades crossing its release discover the same procedure automatically.

[Skill instructions](SKILL.md) · [Charter states](references/repository-charter.md) · [Guide selection](references/component-coverage.md) · [Version migrations](references/changelog.md) · [Author a migration](migrations/README.md)

[How Colony explains the result to readers](../clny-write-for-humans/README.md)
