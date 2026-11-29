# Maintaining CLNY

CLNY ships five portable workflow skills and selectable guidance for projects using Claude Code and Codex. Start with the [workflow index](../../README.md#workflows-and-order) for a human explanation. The working tree currently carries suite 0.8.1. First-time charter configuration is in progress.

## Ownership and guidance

Use the tracked guide paths below from either client. For this self-hosting repository the guide revision travels with the reviewed source commit. Editors read the affected rows before editing. Reviewers select the rows again from the changed responsibilities. A sample inside a bundled Elixir, Swift or business guide is distribution content: its presence alone does not enroll this repository in that practice.

| Area | What it owns and which guidance to use | Evidence |
| --- | --- | --- |
| Five skill directories and their reader guides | Workflow contracts, decisions and handoffs. Use the [workflow index](../../README.md#workflows-and-order), the affected skill's instructions and [contributor guide](../../CONTRIBUTING.md). Apply [architecture](../../skills/clny-configure/references/guides/architecture/guide.md) where a handoff changes authority or state ownership. | Walk the human route and the editor route from the root. Render changed diagrams. |
| Configure references, shared catalog and bundled assets | Guidance scope, adoption and release obligations. Start with the [catalog](../../skills/clny-configure/references/guides/README.md) and [adoption rules](../../skills/clny-configure/references/guides/adoption.md). | Verify copied and linked routes when package layout or guide selection changes. |
| Python scripts in the suite and workflow skills | Packaging checks, guide installation, tracing and optional receipt verification. Use [Python](../../skills/clny-configure/references/guides/python/guide.md), [naming](../../skills/clny-configure/references/guides/naming/guide.md) for changed caller contracts, and [behavior verification](../../skills/clny-configure/references/guides/behavior-verification/guide.md) for observable changes. Local execution uses uv. | Run the [suite checks](../../CONTRIBUTING.md#check-a-release-candidate) and exercise the changed entry point. |
| Skill evals and top-level evals | Regression evidence for tools, charter decisions and client behavior. Use the [verification guide](../../evals/README.md). | Keep evidence attributable to the client, role and revision that produced it. |
| docs, root instructions and installation guidance | Contributor navigation, accepted proposals, migration and rollback. README is the public entry, AGENTS is the editor entry and CLAUDE points to AGENTS. The root ignore rules exclude local environment and generated Python files. | Follow relevant links from a clean checkout and check both audiences against the change. |
| Project tracing configuration | The registry maps short labels to the guides above. Inspect [tracing setup and evidence limits](../../skills/clny-configure/references/guidance-tracing.md). | Verify a registered read and an unrelated read in each actual client profile before claiming delivery. |

The project hook registrations use the reviewed Git blob of the recorder so a branch edit to the Python file cannot silently change which code runs. When adopting a recorder change, verify its new blob and update both registrations together. Each client still controls hook trust. Local positive and negative controls passed for both registrations. In a native read-only Codex review session on November 29, 2026, both reads succeeded but no session-bound trace was delivered. Native Claude delivery and the editing profile remain unverified in this checkout. Treat missing author evidence as unknown.

## Planning and decisions

The [clny-skills project board](https://github.com/users/jeffdeville/projects/9) tracks work for this repository. Use GitHub Issues for a work item's agreed outcome, remaining work, next owner and completion evidence. Use GitHub Projects to see status across those issues and PRs. Record a dated agreement or exact criteria revision before handoff. Record evidence on its issue, verify the write, and update the board when authorized. A merged PR can finish one slice while the parent issue stays open. Link lasting decisions from the affected guide to a repository ADR when the decision warrants one. [Planning record contract](../../skills/clny-configure/references/planning-records.md)

## Charter progress

Initial scan complete. The owner is confirming the suite's responsibilities and ambition. The first charter marker and version milestone follow the [charter procedure](../../skills/clny-configure/references/repository-charter.md).
