# What the CLNY merger must carry forward

First inventory, November 29, 2026. These are proposed dispositions against the [approved planning assumptions](merge-colony-plugins.md). Readers can compare [CLNY 4351694](https://github.com/jeffdeville/clny-skills/tree/4351694) with [Colony 78b3c1a](https://github.com/jeffdeville/colony-plugins/tree/78b3c1a). A disposition identifies where a behavior would belong during implementation. The existing installations still have their original behavior.

## Workflow and evidence

| Colony source | Existing CLNY destination | What to retain and how to tell |
| --- | --- | --- |
| core/intake | find-requirements, plan-requirements, configure | Look for a smaller route and conflicts with adopted direction. The purpose page can link the charter. CLNY can answer a read-only question or act on a settled small edit. Keep its separation of product evidence and owner decisions. Trace where a direct edit discovers an applicable decision, including the route for a proposed reversal. |
| core/planning | plan-implementation | Bring the premise check, inspection of a real integration point and selection of guidance into the handoff. Keep the human brief and increment assignments. A planner using an existing agreement should avoid a second owner interview. |
| core/review | review-changes | Independently rediscover affected languages, interfaces and callers from the actual diff. Check missing signals, changed metrics and inline explanations. Preserve CLNY's direct-to-review route. Use one independent verdict at the reviewed revision. |
| core/tdd | Selectable engineering practice | Carry red/green controls for changed behavior and a working baseline for refactors. A customer discovery brief uses primary evidence. |
| core/debugging | Investigation and optional diagnostic guidance | Preserve reproduction, working controls, rejected hypotheses and recovery of existing effects. Finding a cause leaves unresolved product choices with the owner. |
| core/agent-discipline | Existing handoff and review guidance | Require accurate evidence, assess unfinished work and retain independent review. Re-evaluate blanket approval and fan-out requirements within the destination workflow. |

The CLNY charter records standing responsibilities, including declined work. Colony's purpose page describes direction and current priorities. A team can keep both and link them. Portfolio status stays in the team's chosen tracker. Historical gate evaluations are evidence of how particular prompts behaved on earlier revisions and clients. They do not establish today's client behavior. [Earlier intake evaluation](https://github.com/jeffdeville/colony-plugins/blob/78b3c1a/docs/research/gate-triage/eval3-intake-po.md)

## Guide inventory

| Colony package and skills | Proposed destination and limits |
| --- | --- |
| architecture: architecture, messaging | Optional cross-language architecture guide and narrower messaging guidance. Preserve ADR tracing, ownership and failure reasoning. Let each project select where current guides and diagrams live. |
| elixir: elixir, phoenix-liveview, elixir-boundaries | Optional Elixir guide with LiveView and boundary sections selected by affected surface. Review process ownership, types and callers. Keep tool installation, thresholds and hook policy visible to the adopting project. |
| python: python; rust: rust | Independent technology guides. Carry their language-specific evidence and checks. Projects adopt tooling and thresholds. |
| go: go, k8s-operator | Go guide plus a conditional controller guide. Operator reconciliation checks apply to controllers. |
| infra: kubernetes, fly-io | Two selectable infrastructure guides. Environment, credentials and deployment authority belong to the project. |
| web-ux: web-ux | Optional UX guidance selected for affected user journeys. Evaluate keyboard, visual or interaction behavior where applicable. |
| go-to-market: customer-research, marketing, sales-pipeline, fundraising | Preserve the four domain guides and the marketing voice-profile and pipeline-record assets. Keep primary customer evidence distinct from hypotheses. Trace the non-code handoff to its own evidence standard. Use observations from actual work to assess its usefulness. |
| Swift | No Colony skill at this revision. The proposed Swift guide is new work based on Observatory's conditional persistence and concurrency guidance. HealthKit permissions remain with the product. |

## Installation, executable surfaces and migration

| Source surface | Disposition and checks needed before cutover |
| --- | --- |
| Marketplace manifest, nine package manifests, README and AGENTS | At the pin, [Colony installation](https://github.com/jeffdeville/colony-plugins/blob/78b3c1a/README.md#install) uses the same manifests through the clients’ separate marketplace commands. [CLNY installation](https://github.com/jeffdeville/clny-skills/blob/4351694/README.md#install-on-each-computer) links or copies skill directories under .agents/skills for Codex and .claude/skills for Claude Code. Retain explicit routes for both clients. Preserve CLNY's five-skill relative references and single suite version. Test copied and linked installs with the original checkout inaccessible. |
| core/hooks/hooks.json, core/scripts/stance_hint.py | Inventory both prompt-submit commands and the session-start doctor. The advisory classifier can send prompt text, marker names and available skills to the Decisions API when enabled. Leave external hints opt-in; standard discovery must work without them. The gate reminder and doctor belong only to adopters of the corresponding verifier. |
| core/scripts/colony_gate.py | Legacy intent/triage can call the Decisions API with the objective and, for diff confirmation, structural metadata. Inspect its API-key and offline paths independently of the stance hint toggle. Preserve the lesson that a missing or stale review should be detectable. Retire the competing gate only after verification and rollback. |
| Gate policy and receipts | Colony uses refs/notes/colony, exchanged notes, TRIVIAL or PASS, a plan binding where required, and rules or Decisions triage. CLNY's optional pre-push verifier reads refs/notes/clny-review locally and requires an exact-head PASS or an owner-configured narrow existing-doc exception. A historical Colony receipt cannot grant a CLNY pass. Check effective local/worktree hooksPath, installed.json, refspecs and chained hooks; retain prior configuration for rollback. Keep the zero-hook route for projects that choose ordinary review. |
| scripts/setup-envrc, .envrc.template, tests/test_setup_envrc.py | Classify as source-repository developer tooling. It can run 1Password injection and install a post-checkout hook. Leave this out of the default CLNY install. Preserve user-owned env files and pre-existing hooks during transition. |
| scripts/check_plugins.py, tests/test_check_plugins.py, .github/workflows/lint.yml | Port applicable packaging/frontmatter/manifest checks after choosing destination layout. Preserve clean installs and trace the configured guidance route in each client. |
| tests/test_colony_gate.py, tests/test_stance_hint.py | Retain as legacy characterization of optional hooks, offline fallbacks and network boundaries. Port relevant cases to the retained verifier or opt-in tool. Keep the existing CLNY review_gate.py test and eligibility rules. |
| elixir/skills/elixir/assets | Account for boundary_surface.ex, coverage-ratchet.sh, function_length.ex, module_length.ex, no_bare_map_params.ex and no_nested_control_flow.ex as optional examples/checks. Review each against actual project configuration; never install a ratchet through a documentation upgrade. |
| docs/research and docs/vision | Preserve source provenance and reports, including gate-triage/eval.py, fixtures, labels and result data, Decisions scenarios, Rust research and greenfield history. Reuse calibrated cases with the old verdicts identified as historical. |
| .claude/agents, .claude/settings.local.json and .gitignore | Source-repo authoring agent, local client configuration and ignore rules. Check which packaging work still needs authoring help. Keep machine-specific permissions out of distributable client setup. |

## Tracker and ADR assumptions inside CLNY

| Current instruction | Required change in the later implementation slice |
| --- | --- |
| [Requirements skill](../../skills/clny-plan-requirements/SKILL.md) and [handoff format](../../skills/clny-plan-requirements/references/plan-and-handoff.md) request a canonical contract path and exact revision. | Accept a stable work-item reference plus recoverable, approved criteria. Distinguish access from permission to write back. |
| [Planner](../../skills/clny-plan-implementation/SKILL.md) and [assignment contract](../../skills/clny-plan-implementation/references/plan-and-assignments.md) bind plan, authority and evidence to accessible paths. | Support tracker-native parent and slice handoff and a repository-only equivalent. Retain exact code commit for code review. |
| [Decision contract](../../skills/clny-plan-implementation/references/decision-records.md) asks for a versioned log beside the plan; [review](../../skills/clny-review-changes/SKILL.md) expects the initiative plan and decision log. | Locate the authoritative source by decision scope. A dated ticket update can record changed acceptance. A repository ADR records enduring architecture, scope and supersession. Reviewers follow current owning guidance to both. |
| [Configure and project decisions](../../skills/clny-configure/references/project-decisions.md) already distinguish conventions, evidence and owner adoption. | Extend the existing map to name tracker bindings, guide revisions, applicable scopes, exception and verification routes. A board can be a view. Generic guidance need not know Jira field names. |

## Observed consumers and open work

- **Personal Observatory.** The project explicitly selects CLNY routing and enables architecture and Elixir while disabling core. Preserve those two selections and the present verifier while testing a disposable mapped install. Restore the old flags, guide revision and hook configuration on rollback. Use current main's issue and ADR procedure for new initiatives. Draft 537's branch supplies the earlier arity/HealthKit example. [Routing change](https://github.com/jeffdeville/personal-observatory/pull/535) · [Planning guidance](https://github.com/jeffdeville/personal-observatory/blob/a7b865c/docs/engineering/planning.md)
- **Tidal.** The pinned documentation skill records an older synchronized pack and revision; it also has project-local quality and refactor instructions. Diff the copied files against their recorded source, retain local deviations, switch one scope at a time in a disposable copy, and keep the original revision available for rollback. A copied skill does not prove marketplace activation. [Documentation skill](https://github.com/jeffdeville/tidal/blob/f82bac28/.agents/skills/documentation/SKILL.md) · [Local refactor skill](https://github.com/jeffdeville/tidal/blob/f82bac28/.claude/skills/refactor/SKILL.md)
- **Draft dependencies checked November 29.** GitHub reported all five PRs below open and in draft at inspection. Their proposed changes are outside the two pinned suite baselines. [CLNY #6](https://github.com/jeffdeville/clny-skills/pull/6) and [Colony #199](https://github.com/jeffdeville/colony-plugins/pull/199) supply proposed review and Elixir advisory changes. [Observatory #537](https://github.com/jeffdeville/personal-observatory/pull/537) supplies local evidence. Reconcile or port after disposition. [Colony #160](https://github.com/jeffdeville/colony-plugins/pull/160) and its stacked [#179](https://github.com/jeffdeville/colony-plugins/pull/179) propose an issue control plane and OTP daemon. Keep those separate from main's skill inventory and the tracker-neutral contract. Obtain owner disposition before upstream retirement.
- **Coverage limit.** These examples establish two observed consumer shapes. Other adopters, copied forks, user-global plugins, and privately configured work trackers have not been enumerated. No downstream configuration has been migrated.

[Baseline cases and observed results](../../evals/merger-baseline/README.md) are the empirical part of this slice.
