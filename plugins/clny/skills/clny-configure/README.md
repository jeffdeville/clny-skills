# Configure a project

Run `clny-configure` when a project first adopts CLNY, when its responsibilities change, or when its recorded suite version falls behind. Its lasting output is the project’s engineering map. Someone working on a Python importer, for example, should be able to find the applicable guide, local exception and verification procedure from that map.

```mermaid
flowchart TD
    A[Read the project entry point and charter marker] --> B{What prompted configuration?}
    B -->|Changed responsibilities| C[Map the work the project owns]
    B -->|Suite upgrade| D[Check intervening release criteria]
    D --> M[Select and verify due migration entries]
    B -->|First setup| M
    M --> C
    B -->|Focused audit| E[Inspect the requested scope and report gaps]
    C --> F[Reconcile existing decisions and ask the owner about open concerns]
    F --> G[Record shared guides, local guidance, exceptions and gaps by scope]
    G --> H[Check README and AGENTS routes, hook delivery and the author handoff]
    H --> I[Report the map, evidence and remaining gaps]
```

The [two reader entry points](references/contract-and-rubric.md#readmemd-and-agentsmd) take a person from README.md to use and verification, and a contributor from AGENTS.md to ownership, invariants and checks.

The charter records interview progress per responsibility. An owner can pause and resume. A deferred concern has a recorded disposition and can coexist with a complete interview. An open concern keeps the interview in progress.

```mermaid
stateDiagram-v2
    [*] --> Pending : Owner confirms the responsibility
    Pending --> InProgress : Interview starts
    InProgress --> Complete : Every concern has a disposition
    Complete --> InProgress : Evidence reopens a concern
```

The suite version is a separate milestone. Configure advances it after applicable migration entries and release criteria are verified. First setup selects entries that explicitly opt in. An interrupted upgrade resumes from the last satisfied version and checks which edits already landed. When a checkout records a newer version than the installed suite, update the installation before revising its charter.

To revisit ADR rationale at the owner's request, use the [ADR migration procedure](migrations/0.10.4-adr-rationale.md). First setup and upgrades crossing its release discover the same procedure automatically.

[Skill instructions](SKILL.md) · [Charter states](references/repository-charter.md) · [Guide selection](references/component-coverage.md) · [Version migrations](references/changelog.md) · [Author a migration](migrations/README.md)
