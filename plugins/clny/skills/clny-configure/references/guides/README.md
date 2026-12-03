# Shared guidance components

Choose components for a project responsibility. A project adopts a component by recording its identifier, scope, pinned source, local decisions and verification route in its engineering map. Installation makes guidance available. The map determines which guidance an implementer or reviewer applies.

| Component | Consult it for |
| --- | --- |
| [naming](naming/guide.md) | Caller relationships, directional names, replay behavior and complexity |
| [architecture](architecture/guide.md) | Ownership, authorization, state, recovery and durable decisions |
| [behavior-verification](behavior-verification/guide.md) | Red/green evidence for changed behavior and working controls for refactors |
| [diagnosis](diagnosis/guide.md) | Reproduction, competing explanations, controls and prior-state recovery |
| [messaging](messaging/guide.md) | Independent delivery, ordering, idempotency and schema evolution |
| [elixir](elixir/guide.md) | Elixir contracts, OTP, Credo advisories and process-scoped tests |
| [elixir-boundaries](elixir-boundaries/guide.md) | Cross-context dependencies, shared schemas and boundary checks |
| [phoenix-liveview](phoenix-liveview/guide.md) | Live state, reconnect, markup, events, forms and browser interactions |
| [swift](swift/guide.md) | Actor isolation, async outcomes and persisted Swift values |
| [python](python/guide.md) | Python contracts, imports, distribution and async ownership |
| [go](go/guide.md) | Interfaces, errors, cancellation and goroutine lifetimes |
| [k8s-operator](k8s-operator/guide.md) | Kubernetes reconciliation, external side effects and status |
| [rust](rust/guide.md) | Ownership, error and panic boundaries, unsafe invariants and async |
| [kubernetes](kubernetes/guide.md) | Workload configuration, rollout, resource scope and recovery |
| [fly-io](fly-io/guide.md) | Machine identity, release, routing, storage and restart behavior |
| [web-ux](web-ux/guide.md) | Rendered interaction, navigation, accessibility and failure states |
| [customer-research](customer-research/guide.md) | Primary evidence, counterexamples and synthetic hypotheses |
| [marketing](marketing/guide.md) | Claim accuracy, audience, voice, channel and conversion evidence |
| [sales-pipeline](sales-pipeline/guide.md) | Qualification, source quality, stage transitions and follow-up |
| [fundraising](fundraising/guide.md) | Investment decisions, consistent numbers, materials and outreach |

Use the [adoption rules](adoption.md) to distinguish a question, a default and a binding local requirement. These rules travel with offline project snapshots.

These guides adapt the [Colony stances at 78b3c1a](https://github.com/jeffdeville/colony-plugins/tree/78b3c1a) to CLNY's project selection model. The [Observatory engineering guidance](https://github.com/jeffdeville/personal-observatory/tree/2106a901/docs/engineering) informs the naming, architecture, Swift and Elixir contracts. The Elixir arity advisory and caller review incorporate the substance of the open [Elixir proposal](https://github.com/jeffdeville/colony-plugins/pull/199). The project decides which additional tools, limits, vendors, deployments and operational obligations it adopts.

On a material upgrade, compare the adopted guide and local exceptions with the proposed revision. Keep the old revision reachable while the owner considers new mandatory tooling or external data flows. A project using a linked suite can pin the source checkout. A project needing stable offline access independent of the installed workflow can use the [component copy utility](../../scripts/install_guides.py) to snapshot selected guides and their linked assets into its chosen versioned directory. A bundled dependency is available to follow for context; adopting it as an additional policy is a separate choice.
