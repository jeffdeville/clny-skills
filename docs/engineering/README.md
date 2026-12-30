---
clny_guidance:
  version: "0.8.2"
  reviewed: 2026-11-29
  responsibilities:
    - id: product
      interview: complete
---

# Maintaining CLNY

CLNY ships portable workflow skills and selectable guidance for projects using Claude Code and Codex. Start with the [workflow index](../../README.md#workflows-and-order) for a human explanation. Jeff maintains this as one product for use across his projects. The skills, guide catalog, installation tools and checks all serve that responsibility. Each consuming project decides which guides to adopt and how to implement them.

## Ownership and guidance

Use the tracked guide paths below from either client. For this self-hosting repository the guide revision travels with the reviewed source commit. Editors read the affected rows before editing. Reviewers select the rows again from the changed responsibilities. A sample inside a bundled Elixir, Swift or business guide is distribution content: its presence alone does not enroll this repository in that practice.

[Recover a draft PR and its review requests](draft-handoff.md) when a supervised publication or launch reply is missing.

[Choose specialists for a plan or pull request](specialist-briefs.md) and check which files or guide changes need a second look. [Find missing reviews](review-roles.md) by comparing the project’s roles with GitHub checks.

| Area | What it owns and which guidance to use | Evidence |
| --- | --- | --- |
| Skill directories and their reader guides | Workflow contracts, decisions and handoffs. Use the [workflow index](../../README.md#workflows-and-order), the affected skill's instructions and [contributor guide](../../CONTRIBUTING.md). Apply [architecture](../../skills/clny-configure/references/guides/architecture/guide.md) where a handoff changes authority or state ownership. | Walk the human route and the editor route from the root. Render changed diagrams. |
| Configure references, shared catalog and bundled assets | Guidance scope, adoption and release obligations. Start with the [catalog](../../skills/clny-configure/references/guides/README.md) and [adoption rules](../../skills/clny-configure/references/guides/adoption.md). | Verify copied and linked routes when package layout or guide selection changes. |
| Python scripts in the suite and workflow skills | Packaging checks, guide installation, tracing and optional receipt verification. Use [Python](../../skills/clny-configure/references/guides/python/guide.md), [naming](../../skills/clny-configure/references/guides/naming/guide.md) for changed caller contracts, and [behavior verification](../../skills/clny-configure/references/guides/behavior-verification/guide.md) for observable changes. Local execution uses uv. | Run the [suite checks](../../CONTRIBUTING.md#check-a-release-candidate) and exercise the changed entry point. |
| [Supervised assignment report](assignment-report.md) | Record opportunities before dispatch and check replies, retries and missing costs locally. Keep the input and report private. | Run the [command-line tests](../../evals/foreman/test_colony_evidence.py) with `uv run --no-project python -m unittest evals.foreman.test_colony_evidence` and try the guide’s example. |
| Skill evals and top-level evals | Regression evidence for tools, charter decisions and client behavior. Use the [verification guide](../../evals/README.md). | Keep evidence attributable to the client, role and revision that produced it. |
| [Front page](../../site/index.html) and its [deployment](../../scripts/deploy_site.py) | A static index of published runs, deployed by the release workflow. The [publisher](../../skills/clny-deliver-outcome/publish.md) owns the names and headers it reads. | Publish to a disposable S3 store, then browse runs, a timeline and a report at phone width. |
| docs, root instructions and installation guidance | Contributor navigation, accepted proposals, migration and rollback. README is the public entry, AGENTS is the editor entry and CLAUDE points to AGENTS. The root ignore rules exclude local environment and generated Python files. | Follow relevant links from a clean checkout and check both audiences against the change. |
| [Which answers a lead can use](child-delivery.md#which-answers-can-the-lead-still-use) | The [supervised check](../../scripts/current_reports.py) verifies eligible reports against the [launch record](supervised-admission.md) and [parent decisions](parent-returns.md). | Run the [recovery tests](../../evals/foreman/test_current_reports.py) with `uv run --no-project python -m unittest evals.foreman.test_current_reports`. |
| [Project review roles](review-roles.md) | When adding a component, check the [role selectors](../../.clny/review-roles.json) against its code and guides. | Run `uv run --no-project python -m unittest evals.foreman.test_review_roles`. |
| [Compare PR review evidence](review-comparison.md) | Identify stale comparisons and conflicting provider records before handoff. Keep independent confirmation and merge approval separate. | Run the [command tests](../../evals/foreman/test_compare_review.py) with `uv run --no-project python -m unittest evals.foreman.test_compare_review`. |
| Project tracing configuration | The registry maps short labels to the guides above. Inspect [tracing setup and evidence limits](../../skills/clny-configure/references/guidance-tracing.md). | Verify a registered read and an unrelated read in each actual client profile before claiming delivery. |

After committing an increment, use the [local author handoff](../../skills/clny-configure/references/guidance-tracing.md#implementation-handoff). Independent reviewers start from the PR comparison and inspect each covered increment through the helper. Use its decision summary and keep raw traces local. After configuration, follow the [validation sequence](../../skills/clny-configure/references/guidance-tracing.md#after-configure). The project adopts the corrected recorder pin in 0.8.2 and distributes the repaired optional Elixir asset. The project hook registrations use the reviewed Git blob of the recorder so a branch edit to the Python file cannot silently change which code runs. When adopting a recorder change, verify its new blob and update both registrations together. Each client still controls hook trust. Claude Code editing and plan review, and Codex CLI writable editing and read-only review, each delivered the expected registered read with the revised pin. Codex required local trust for this checkout and exact handler. Recheck trust and delivery when either changes. The [native profile results](../../evals/client-walkthrough/native-profile-verification.md) record the control reads, privacy restrictions and limits.

## Planning and decisions

For supervised Brood work, see [what to do when a worker might already have started](supervised-admission.md).

[Check whether a lead has already acted on a queued result](parent-returns.md) before requesting another response during supervised work.

The [clny-skills project board](https://github.com/users/jeffdeville/projects/9) tracks work for this repository. Use GitHub Issues for a work item's agreed outcome, remaining work, next owner and completion evidence. Use GitHub Projects to see status across those issues and PRs. Record a dated agreement or exact criteria revision before handoff. When authorized, record evidence on its issue, update the board and verify each write. A merged PR can finish one slice while the parent issue stays open. Record scope decisions on the issue. Link lasting decisions from the affected guide to a repository ADR when the decision warrants one.

For [delegated work](../../skills/clny-deliver-outcome/tracking.md), the coordinator reconciles the parent issue and board at material milestones within publication authority. Keep one current summary and dated changes, read back each update and resolve uncertain writes before retrying. Keep execution history and receipts in the authorized local journal through recovery, review and handoff. The run owner checks outstanding obligations and project retention rules before disposal. [Planning record contract](../../skills/clny-configure/references/planning-records.md)

See [what the lead decided and who still needs to hear it](foreman-decisions.md) for supervised handoffs.

## Product charter

On November 29, 2026, Jeff confirmed one responsibility at **proportionate** ambition: give his projects a dependable way to configure guidance, plan changes and review outcomes in Claude Code and Codex. The operating choices below are endorsed for this repository. Other projects may choose different trackers, technologies and release policies.

| Concern | Decision and when to revisit |
| --- | --- |
| Promises | **Adopted.** Keep the workflows portable, the human explanations discoverable and shared guidance selectable. Each project owns its exceptions. A proposed external-team service or mandatory vendor would require a new scope decision. |
| Change | **Adopted.** Keep workflow and guide changes reviewable on a PR, with an independent review of the actual revision and owner review before release. Record lasting scope or architecture decisions in Git and use the board for remaining delivery work. |
| Verification | **Adopted.** Run the suite checks. For a change in workflow behavior, follow the affected configured path and investigate concrete failures. The old synthetic merger comparison stays in history because both project-only controls passed. Reconsider a broader comparison when a specific decision warrants its cost. [Verification guide](../../evals/README.md) |
| Delivery | **Adopted.** Release the skills at one reviewed version with migration criteria. Owner review of the version, changelog and migration advice precedes merge. A shipped change publishes the reviewed version. Marketplace installs follow the release and each consumer chooses when to migrate its own configuration. See the [distribution ADR](../adr/0001-release-distribution.md). [Installation](../../README.md#install-on-each-computer) |
| Health | **Adopted.** Use failures from ordinary project work and targeted client probes to spot broken handoffs. Record evidence gaps with an owner. **Deferred.** Additional monitoring can be reconsidered when an adopting project needs it. |
| State | **Adopted.** Git retains the suite, charter and ADRs. GitHub Issues and Projects retain work and completion evidence. Read traces are local, disposable evidence. **Deferred.** Additional backups can be reconsidered if a project's recovery needs exceed this arrangement. |
| Dependencies | **Adopted.** Follow the project-owned Python and packaging checks and the supported client installation routes. Recheck discovery, Markdown links and hook delivery in the affected profile after a client, layout or recorder change. [Release checks](../../CONTRIBUTING.md#check-a-release-candidate) |
| Exposure | **Adopted.** Keep raw chats, private tickets, credentials and machine-specific settings out of the repository and board. A new data destination, paid evaluation or consumer migration needs authority for that work. Routine verification uses targeted checks without recurring paid model runs. |

The scope map above adopts the repository's tracked guides at the revision under review, including the naming and behavior-verification guidance revised in 0.8.1. Native profile checks establish delivery in the tested configurations. Each feature still needs its own attributable evidence. A reviewer's own reads cannot establish which guidance the author consulted.

[See who was asked to review a pull request](github-reviews.md) and check submitted reviews and unresolved conversations.

[Build a local issue map](issue-map.md) from a complete public GitHub tree and privately reviewed explanations. Use the [map checks](../../evals/foreman/test_issue_map.py) when changing how the map handles edits, links and failed updates.

[Check a long GitHub discussion](github-threads.md) before refreshing the work map, especially when evidence spans several pages or an earlier comment has changed.

[Checking a supervised research round](research-rounds.md) explains how to compare competing issue branches within a shared allowance and verify which work overlapped.

[Match child reports to the right lead](child-delivery.md) before asking a parent to act on Brood deliveries.

## Work carried forward

The [project board](https://github.com/users/jeffdeville/projects/9) tracks owner review of [the merger PR](https://github.com/jeffdeville/clny-skills/pull/7) and the following verification and adoption work. Each issue names the evidence or decision needed to close it.

- [Native profile verification](https://github.com/jeffdeville/clny-skills/issues/8) completed for the revised recorder in this checkout.
- [Trace an actual author's decisions in independent feature review](https://github.com/jeffdeville/clny-skills/issues/9).
- [Record Personal Observatory and Tidal adoption decisions](https://github.com/jeffdeville/clny-skills/issues/10).
- [Decide the disposition of colony-plugins after consumer review](https://github.com/jeffdeville/clny-skills/issues/11).
