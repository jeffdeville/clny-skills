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
    C --> P[Locate work, decisions and private execution records]
    P --> F[Reuse decisions and interview on consequential gaps]
    E -->|Mobile visibility| Z[Check permission and return the current grant for approved journals]
    E -->|Guidance| F
    F --> G[Record answers in owning guides and save open questions]
    G --> D[Check guidance and applicable delegation rules]
    D --> H{Explicit rehearsal request during setup or upgrade?}
    H -->|Yes| R[Walk through the agreed project task in isolation]
    H -->|No| V[Verify both entry points and report gaps]
    R --> V
```

The [two reader entry points](references/contract-and-rubric.md#readmemd-and-agentsmd) take a person from README.md to use and verification, and a contributor from AGENTS.md to ownership, invariants and checks.

Check the [planning records](references/planning-records.md) in your engineering map. For example, a team might keep accepted scope on a ticket, a lasting decision in Git and individual trials in a private register. A replacement should know which result belongs on the ticket, who can publish it and how long to keep the trial history.

If reviews are being skimmed, ask Configure about [review lanes](../clny-review-changes/references/review-lanes.md). You choose which paths need every line read by a person and which can rely on their checks. Once you adopt lanes, changes to recognized agent instructions and to paths you add get the full read.

Ask Configure to [show or hide a project on your phone](../clny-deliver-outcome/mobile.md#choose-visible-projects-with-clny-configure). For example, “Show this checkout as Library on my phone.” Approved sessions appear together under Library even if they live in different working directories. [Enroll an existing journal](../clny-deliver-outcome/mobile.md#register-a-journal-in-place) only with permission for that run. The choice stays on this machine. Setup and upgrades leave it unchanged.

For [delegated work](references/contract-and-rubric.md#check-delegated-work), Configure checks who can act, where evidence belongs and how to confirm an uncertain update. Existing guidance can answer all three. If you want to [rehearse a project task](references/contract-and-rubric.md#requested-project-rehearsal), ask explicitly during setup or upgrade. Routine work continues without a drill.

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
