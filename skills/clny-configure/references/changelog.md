# Suite changelog

The clny skills share one version, carried in every skill's frontmatter. A configured repository records the version it last satisfied in its charter marker. This file ships with the installed skills so that a repository's version can be compared with the installed one.

## When versions differ

Compare the recorded version with the installed suite before applying migration instructions.

- **Versions match.** Continue the requested workflow with the existing project guidance.
- **Repository version is newer.** Report both versions. The older installation lacks the intervening release criteria and blocking decisions. Preserve the charter and suggest updating the installed suite. Continue work independent of those unknown requirements.
- **Repository version is older.** Read every intervening entry from the installed package. Compare each criterion with this project’s adopted components, pins and local exceptions. Report the recorded and installed versions, relevant change, blocking status and the action for this project. Offer `clny-configure` when adoption needs attention. When the entries require no action here, say so and continue. Apply blocking criteria only to the affected work. Preserve the marker until authorized configuration verifies the criteria.
- **Marker present without a version.** First configuration is unfinished. Within configuration scope, resume from the saved decisions and assess the release criteria.

Surface any **Viewer update** instructions separately for hosts serving private work maps, even when the release requires no project action. Offer [clny-update-viewer](../../clny-update-viewer/SKILL.md) once from the newest installed release. Only update a host on request. Repository markers track project guidance independently of the viewer.

`clny-configure` brings a repository up to date by checking each intervening entry's acceptance criteria against the repository, interviewing the owner only on criteria that fail, and recording the new version when all are met.

## Writing an entry

Every release adds one entry, newest first: the version and date, what changed, whether it is blocking, and acceptance criteria. Criteria are statements about a configured repository that an agent can check and, where they fail, turn into interview questions. A release that asks nothing of configured repositories says so.

For a viewer change, include a separate line beginning ``Viewer update: Run `clny-update-viewer` `` with affected hosts, the reason and how to verify the result.

## 0.25.0 — 2026-12-28

Blocking: no. Projects can opt into review lanes. A `review-lanes.yaml` lists which paths can rely on automated checks and which need a person to read every line. Once adopted, no policy can exempt changes to recognized agent instructions, hooks, CI workflows, the charter or the policy itself from the full read. Hook commands that name a module, a directory or a task runner instead of a script path are among the gaps. Projects list anything the [built-in locks](../../clny-review-changes/references/review-lanes.md#choose-the-lanes-with-configure) miss. Review Changes reports the lane and Deliver Outcome holds a Lane 3 integration until the approval records a line-by-line review. The [first trial](https://github.com/jeffdeville/clny-skills/blob/main/evals/review-lanes/README.md) was a two-agent pilot. It did not reduce the lines requested of a person, and nobody has been timed, so lanes stay optional.

Viewer update: Run `clny-update-viewer` on each Mac hosting work maps before recording a line-by-line approval. An older viewer copy rejects the new decision field and shows the run as unavailable. Check that a run with such an approval opens from the existing bookmark.

Acceptance: No project action. Projects without `review-lanes.yaml` keep their current review and proposal digests. To adopt lanes, ask Configure and review the [lane choices](../../clny-review-changes/references/review-lanes.md#choose-the-lanes-with-configure) with the owner. Continue existing adopted runs with their pinned writer. Manual installations need `clny-review-changes` beside `clny-deliver-outcome`.

## 0.24.1 — 2026-12-28

Blocking: no. Corrects the publishing instructions for Codex. Request escalated permissions for checkpoint commands instead of restricting Codex's network to the storage, which also blocked ordinary commands. The guide now says that a failed upload does not change the exit code and that cloud sessions may publish the run title instead of the chat title. [Set up publishing](../../clny-deliver-outcome/publish.md#codex)

Acceptance: No project action. Adopted runs continue with their pinned writer.

## 0.24.0 — 2026-12-28

Blocking: no. A run can publish its pages to your own S3-compatible storage. With an address and a write-only key in its environment, each checkpoint uploads the complete work map and any new or changed HTML report. A static front page, deployed by the clny-skills release process, lists every run and its maps and reports by time. With no address set, nothing changes. [Set up publishing](../../clny-deliver-outcome/publish.md)

The published map includes work that the local map withholds. Set an address only where every project may publish everything to that storage.

Viewer update: Run `clny-update-viewer` only if you want the installed copy to match this release. The private viewer shows the same information as in 0.21.1. After an update, check that your existing bookmark still opens a run.

Acceptance: No project action. Existing journals, permissions, bookmarks and local maps keep working without changes. Continue adopted runs with their pinned writer. Those runs never publish. Runs started with this release do.

## 0.21.1 — 2026-12-28

Blocking: no. The private viewer keeps showing projects after a Mac restarts with a different disk number. A large run no longer holds up the run list. It shows **Checking** while the viewer verifies it in the background. Checking operation status reads each evidence file once instead of once for every path through its dependencies. The page now separates a run it could not verify from a lost connection. The viewer can also display individually approved interactive HTML reports from a registered work map. A new checkpoint requires a new report approval.

Viewer update: Run `clny-update-viewer` on each Mac hosting work maps after updating the skills. Projects hidden since a restart return without being enabled again. A run that recorded checkpoints while hidden can show Unavailable until its next checkpoint, because its registration was not updated. Check that the project list matches your Configure settings, that a large run opens and that a reviewed [interactive report](../../clny-deliver-outcome/mobile.md#read-an-interactive-report) displays. If the installed viewer came from an unreleased branch, compare its files first because the update replaces them.

Acceptance: No project action. Existing permissions, registrations, bookmarks and journals keep working without changes. Approve each report separately on the host. Continue adopted runs with their pinned writer.

## 0.21.0 — 2026-12-27

Blocking: no. Deliver Outcome extends the executive brief with optional owner mandate, reversibility status, unanchored judgment forks, blast-radius ranked blind spots and folded routine step counts on desktop and phone. While any judgment fork is unresolved, viewers withhold the agent's choice, rationale and top-level recommendation until the reader weighs in or explicitly reveals them. Discuss Work resolves claims, judgment forks and blind spots.

Viewer update: Run `clny-update-viewer` on each Mac hosting work maps after updating the skills. The login viewer keeps a separate copy. Refresh it to render judgment forks, blind-spot ledgers and their Discuss this links. Check your existing private bookmark against a reviewed run. Foreground viewers need a restart with their original settings.

Acceptance: No project action. Existing adopted runs, executive briefs and mobile bookmarks keep working without changes. Use the new brief fields only with compatible readers and writers. Keep existing configuration and mobile access choices.

## 0.20.1 — 2026-12-23

Blocking: no. Deliver Outcome adds a reviewed executive brief, local measurement receipts and claim links on desktop and phone. Discuss Work traces a claim to the recorded assignments. A correction can require a fresh account at each affected level.

Viewer update: Run `clny-update-viewer` on each Mac hosting work maps after updating the skills. The login viewer keeps a separate copy. Refresh it to see executive briefs and claim links. Check your existing private bookmark against a reviewed run. Foreground viewers need a restart with their original settings.

Acceptance: No project action. Continue existing adopted runs with their pinned writer and original receipts. Use new fields only with compatible readers and writers. Manual linked installs need the new clny-discuss-work and clny-update-viewer directories. Keep existing configuration and mobile access choices.

## 0.20.0 — 2026-12-20

Blocking: no. Evaluate Strategies compares alternatives, and Deliver Outcome supports nested investigations with one coordinator. Deliver Outcome pins the workflow at adoption. Supervised comparisons require independent discovery and challenge returns, assigned advocates and a matching grader report. A fresh challenge precedes expanded discovery. Evaluate Strategies distinguishes owner direction from comparative grades.

Acceptance: No project action. Keep existing journals with their pinned installations. For a question that needs the new rules, follow the [fresh-run policy](../../clny-deliver-outcome/recovery.md#when-the-workflow-changes) with authorization. Adopt new research with supervision. Use `--adopt --fixed` only for fixed tasks. Manual installations need all nine sibling skills.

## 0.19.0 — 2026-12-19

Blocking: no. Evaluate Strategies compares alternatives before a consequential commitment. Deliver Outcome can retain the comparison, owner direction and unresolved alternatives in the same supervised journal.

Acceptance: No project action. Manual installs need the new sibling directory alongside the existing skills. Existing journals remain readable. Use the [new comparison format](../../clny-deliver-outcome/evaluation.md) only with a compatible writer.

## 0.18.0 — 2026-12-19

Blocking: no. Deliver Outcome can delegate bounded research decisions, discover alternatives and check strategic priorities across recoveries. The coordinator keeps sole write authority.

Acceptance: No project action. Older journals retain their existing control format. New supervised runs need a compatible writer, a parent decision and an allowance before dispatch. See [local supervision](../../clny-deliver-outcome/supervision.md).

## 0.17.0 — 2026-12-18

Blocking: no. Deliver Outcome can register a local journal wherever its project keeps it. A private registration service adds the run to the phone viewer and follows subsequent checkpoints without copying the journal.

Acceptance: No project migration. Existing managed runs and links keep working. Upgrade the viewer and checkpoint tools together. Reinstall any macOS login service to refresh its copy. Check the [project permission and journal location](../../clny-deliver-outcome/mobile.md#register-a-journal-in-place), verify a checkpoint on the phone and check that disabling the project withdraws its links. Existing private journals stay private unless deliberately enrolled.

## 0.16.0 — 2026-12-18

Blocking: no. Configure controls which projects appear on this machine’s private Tailscale home screen. Deliver Outcome automatically registers eligible new runs at a checkpoint. Readers can follow reports to evidence and prepare questions to paste into chat.

Acceptance: No project migration. Existing journals and offline work maps continue to work. Before opting in, confirm permission to show the selected records on the owner's devices and follow the [private viewer checks](../../clny-deliver-outcome/mobile.md). Stop older viewers before relying on Configure. Verify project grouping, switching and revocation with permitted records. Stop the viewer to remove the route. An optional macOS login service requires separate authorization per machine. Verify startup, removal and the phone address. Reinstall it to update the copied viewer.

## 0.15.0 — 2026-12-18

Blocking: no. The local work map highlights recent reports, links assignments to their blocks and prepares questions with source references. Review an exact Git proposal and competing branches before deciding. Record result and code decisions separately from delegated merge authority.

Configure now identifies where work and decisions live, which milestones to publish and how to retain execution records. Deliver Outcome checks those sources on resume. Local maps can link project snapshots to assignments and PRs.

Acceptance: For delegated work verify the project's tracking, publication, recovery and retention rules on configuration or upgrade. Existing journals remain readable. Refresh maps from verified receipts. Before adding block decisions, retire older writers and keep a compatible reader and the prior receipts. Preserve project permissions and pins. Automated execution needs an explicitly authorized project destination with conditional integration and receipt lookup. Review remains usable without it.

## 0.14.1 — 2026-12-18

Blocking: no. Work maps omit evidence copied from status-only returns. Shared handoffs use permitted conclusions. Delegated changes wait for required parent confirmation. Configure checks local authority, evidence permissions and recovery guidance. Project rehearsals require an explicit request during setup or upgrade.

Acceptance: No project action. Before relying on a previously generated map, [refresh it against the verified receipt](../../clny-deliver-outcome/work-map.md#generate-and-recover). Review prior copies separately. Existing journals and chronological replays retain their contents. Keep current project pins and permissions.

## 0.14.0 — 2026-12-17

Blocking: no. Local outcome checkpoints generate a per-run work map. A card links each indicator to an explanation and the assignment behind it.

Acceptance: No project action. Existing histories retain their receipts. Use one local directory per run. Before adding annotations to an existing journal, retire earlier writers and rehearse the [map update](../../clny-deliver-outcome/work-map.md#generate-and-recover) on a copy. Older tools can discard the new fields.

## 0.13.0 — 2026-12-16

Blocking: no. On resumption the Foreman checks a local decision history and reconstructs assignments. An owner can opt into a linked journal that records claims and verified returns. A pending claim requires reconciliation before another attempt on the same assignment.

Acceptance: No project action. Existing journals remain readable. Before opting in, follow [recovery on a copy](../../clny-deliver-outcome/recovery.md) and retire earlier writers. Older versions cannot extend an adopted journal.

## 0.12.0 — 2026-12-15

Blocking: no. The shared clny-write-for-humans skill revises documents on demand and puts the human explanation first in issues and pull requests. The Foreman derives an offline replay from the journal index and checks for findings missing follow-up. The journal remains authoritative. Existing approval and publication boundaries stay in force.

Acceptance: No project action. For manual installations, link or copy the new skill alongside its siblings.

## 0.11.0 — 2026-12-14

Blocking: no. The experimental clny-deliver-outcome workflow coordinates independent investigations and changes, checks guidance at each scope, and keeps linked journals for resumption. The Foreman records independent criterion challenges, reconciles replies against actual effects and requires independent stop review. Existing change steps retain their authority.

Acceptance: No project action. For a manual installation, link or copy the new skill alongside its siblings to try it.

## 0.10.9 — 2026-12-11

Blocking: no. Delivery planning identifies the consumer outcome and evidence that could overturn the starting approach. Feature implementers diagnose failed outcomes and retest within their authority. Independent review examines case provenance and operating conditions. Resuming a PR after a guidance change reopens affected conclusions across the diff, and a new head requires a fresh verdict.

Acceptance: No project action.

## 0.10.8 — 2026-12-11

Blocking: no.

Acceptance: No project action.

Authors and reviewers check complete functions for a single level of abstraction and give ambiguous local names the domain role needed to distinguish them.

## 0.10.7 — 2026-12-11

Blocking: no. Plain Configure reassesses project expectations even at the current version. A named weakness starts an investigation and owner interview within that topic.

Acceptance: During authorized configuration verify the [project expectations migration](../migrations/0.10.7-project-expectations.md). First setup uses the ordinary full scan. Keep the prior marker until migration, charter and release criteria are satisfied.

## 0.10.6 — 2026-12-08

Blocking: no. Plans justify ownership and revisit it before copying a pattern for another consumer. Authors and reviewers check touched source modules for accurate, distinct responsibilities in one sentence of at most 200 characters. Test modules are exempt.

PR authors link each diagram’s key decisions to exact code or test lines. Reviewers verify coverage, commit and meaning at the current PR head.

Acceptance: No project action. Apply the checks to touched source modules and PR diagrams.

## 0.10.5 — 2026-12-04

Blocking: no. Authors keep each decision and its rationale in one authoritative home and link there from other affected guides.

Acceptance: No project action. Apply the guidance when writing or revising a decision.

## 0.10.4 — 2026-12-04

Blocking: no. ADR authors ground the scope of a decision in its rationale and preserve explicit owner choices.

Acceptance: During authorized configuration, use the verified result of the [ADR rationale migration](../migrations/0.10.4-adr-rationale.md). Account for records and owner questions in the project's existing handoff. First setup also selects this entry.

## 0.10.3 — 2026-12-04

Blocking: no. Configure discovers versioned migration entries during first setup and upgrades. Authors declare which entries apply on first setup. An interrupted migration keeps the project's last satisfied suite version.

Acceptance: No project action for the selector itself. During authorized configuration, verify the selected entries and other applicable release criteria before advancing the project marker.

## 0.10.2 — 2026-12-04

Blocking: no. Change workflows initiate a short independent investigation when they see committed work discarded or substantially redone. Saved plans number material revisions and preserve their reasoning. Review follows recurring findings across commits and checks ADR and boundary changes against actual callers. Planning traces material changes to agreed requirements and review explains additive simplifications using its existing comparison.

Acceptance: No project action. The workflows use the existing planning-record mapping, approval and write authority.

## 0.10.1 — 2026-12-04

Blocking: no. Implementation and review apply terminology and test-clarity checks across projects. Authors explain unfamiliar terms and write changed tests so a reader can identify the scenario, action and outcome.

Acceptance: No configuration change is required. The checks travel with the workflows and apply to the code and tests in the change under consideration.

## 0.10.0 — 2026-12-03

Blocking: no. The six workflows ship together through a Git marketplace. The direct implementation workflow now checks the project marker. All entry points use the installed changelog to distinguish applicable migration advice from optional components the project never adopted.

Acceptance: No project action for already configured guidance. Users who want automatic skill updates can move a linked or copied installation to the marketplace once. Preserve custom copies, scoped pins, project overrides and the project marker during that transition.

## 0.9.2 — 2026-12-03 (proposed)

Blocking: no. Requirements hand off objectives to an independent implementation strategist. Planning reconciles alternatives in the original chat and uses visuals where they clarify a decision.

Acceptance: no project action when the existing engineering map identifies the planning destination, charter ambition and applicable decisions. Projects with local planning templates that require a visual for every change or send requirements straight to implementation should review those overrides.

## 0.9.1 — 2026-12-02 (proposed)

Blocking: no. Requirements planning surfaces narrower promises. Planning orders decisions and defaults to a single draft PR for large initiatives. Review compares feature costs and major design changes return to the human before rework.

Acceptance: trace a large initiative from reviewable increments to independent review of the integrated result before the first main merge. Locate the affected responsibility’s ambition and the work record or ADR for a material tradeoff. Projects retain their existing tools and publication authority.

## 0.9.0 — 2026-12-01 (draft)

Blocking: no. The new `clny-implement-change` skill owns coding, PR preparation and tracker updates. Independent review remains a separate skill.

Acceptance: link or copy the new skill alongside the existing five when adopting this release. Walk a settled slice from implementation through independent review and verify the parent records any remaining work. Existing tracker and publishing permissions still apply.

## 0.8.3 — 2026-12-01 (proposed)

Blocking: no. Configure and review use the shared README.md and AGENTS.md convention at repository and subsystem boundaries. Existing guides can remain authoritative behind these entry points.

Acceptance: for an affected subsystem, a human can follow the README to use and verification, and a contributor can follow AGENTS.md to ownership, invariants and relevant checks. Ordinary directories inherit their subsystem guidance.

## 0.8.2 — 2026-11-29 (draft)

Blocking: no. Configure routes direct and planned edits through a local author handoff; reviewers can look up the covered revisions from the PR comparison. The recorder uses the tool's working directory to select the project. Author handoffs preserve exact Git filenames. Updated Elixir coverage checks propagate failures from both Mix commands, and the optional Boundary ratchet accepts a committed baseline update.

Acceptance: check the [post-configure routes](guidance-tracing.md#after-configure) and document client profiles with missing native evidence. Projects pinning the recorder, coverage asset or Boundary ratchet compare the revised content and record their choice. Preserve local data and host trust decisions on upgrade.

## 0.8.1 — 2026-11-29 (draft)

Blocking: no. Projects already marked 0.8.0 must check the [component coverage procedure](component-coverage.md) during this upgrade. Compare the existing engineering map with material first-party responsibilities. Fill missing entries with adopted shared guidance, adequate local guidance, an intentional exception or an owned gap. Keep the resulting map reachable from the normal editor and reviewer instructions.

Acceptance: each material responsibility has a recorded disposition. For scopes already using naming or behavior verification, compare the revised guide with the recorded pin and local exceptions. Record the decision to update or retain that pin. A project relying on local or non-software guides can satisfy the migration with its existing selections. Advance the charter marker after confirming coverage and the applicable review route.

## 0.8.0 — 2026-11-29 (draft)

Blocking: no. CLNY ships the shared component catalog with configure. Requirements, planning and review accept tracker-native references and dated agreements, and scope decisions and ADRs through the project's engineering map. Review also checks changed advisory callers and the discoverable owner and closure condition for partial features, carrying forward the proposed 0.6.1 review changes. Existing repository-only plans and optional commit review receipts remain supported.

**Project migration.** On first configuration or upgrade to 0.8.0, run the [component coverage procedure](component-coverage.md) against the shipped catalog. Start with the project’s existing engineering map and prior guide selections. Account for each material first-party responsibility with an adopted shared guide, adequate local guidance, an intentional exception or a recorded gap. Save the result in the project’s engineering map and link it from the normal editor instructions for both clients. Reuse existing entries after checking that they still cover the responsibility. A project can rely entirely on local guidance when the map explains its coverage.

For example, an iOS target can point to the pinned Swift guide, public wire formats to the naming guide, and Python importers to the Python guide plus a local compatibility ADR. An editor changing the wire format follows the mapped scopes for the writer and its consumers. Review checks the affected scopes again from the diff. A newly encountered responsibility goes back to configure for a map update.

Acceptance: the project has a recorded disposition for each material responsibility. Each adopted component has a resolvable source and local exceptions where applicable. Direct work and independent review can reach the same revision. The project names where tracked outcomes, evidence, next ownership and lasting decisions live. No inherited vendor or new external data flow becomes mandatory on upgrade.

## 0.7.0 — 2026-11-29 (draft)

Blocking: no. Configure maps first-party responsibilities to shared and local guidance, surfaces material uncovered areas, and configures local guidance-read hooks for supported clients. Review uses available trace evidence alongside actual decisions.

Acceptance: the project can locate the applicable guide and local exception for its material components, find a concrete disposition for substantial gaps, and identify which configured client has demonstrated a registered read or remains unverified.

## 0.6.0 — 2026-11-27

Blocking: no. Established intent can go directly to the appropriate stage. Small edits can use a project's lightweight route. A repository can opt into an exact-commit local review receipt.

Acceptance: existing repositories have no required configuration change. For a repository adopting the optional gate, demonstrate a permitted documentation edit, a sensitive change blocked before review, and a new head blocked after its predecessor passed.

## 0.5.0 — 2026-11-20

Blocking: no.

Configuration, implementation planning, and final PR review now apply the [two reader questions](../../clny-find-requirements/references/intent-contract.md#guidance-for-human-oversight-and-editing). Implementation plans include an executable level of detail for agents and an accessible, compressed human brief with a visual.

A configured repository satisfies this update when its existing or revised guidance lets a human judge a consequential change and lets an editor locate the applicable constraints and verification route. One document can serve both readers. Assess the current routes before proposing new material. Apply the planning and review criteria on subsequent work.

## 0.4.0 — 2026-11-20

Blocking: no.

Configure now checks the interview deliverables against owner decisions and repository evidence at closeout. Independent review examines fidelity to those sources. A reader rehearsal is optional when a real task exercises a consequential change.

A configured repository satisfies this update when its scoped guidance meets the [interview deliverable criteria](contract-and-rubric.md#interview-deliverables-and-acceptance-criteria) and each expected guidance file is reachable from its contributor entry point. Assess existing evidence first, repair factual or navigation gaps within scope, and interview only on unresolved owner decisions. The owning component-map row may carry a practice's standing while a guide is missing, as provided in the charter.

## 0.3.1 — 2026-11-20

Blocking: no.

Changed:

- The charter interview runs to completion. After each answer the skill records it and asks the next question in the same reply.

This release asks nothing of configured repositories. Record 0.3.1 once the 0.3.0 criteria are met.

## 0.3.0 — 2026-11-19

Blocking: no.

Changed:

- Guidance starts from a repository charter: responsibilities stated as business functions, an ambition level for each, a set of concerns, and recorded decisions.
- A scan produces a skeleton tracing every meaningful path to a responsibility.
- Written rules are treated as binding; observed practices carry a standing of endorsed, tolerated, or unexamined.
- The suite has one version and this changelog.
- Three skills were renamed: `clny-revise-guidance` to `clny-configure`, `clny-interview-owner` to `clny-plan-requirements`, and `clny-infer-intent` to `clny-find-requirements`.
- Every skill states its workflow and position.

A configured repository satisfies this version when:

- Its engineering entry point, or the charter document linked from root instructions, carries a charter marker with a whole-charter review date and each responsibility's interview state. Record the satisfied version after verifying these criteria.
- Every responsibility is stated as a business function, and the owner has confirmed the list.
- The component map accounts for every part of the repository, traces it to a responsibility or records the owner's ruling, and says whether a guide exists for it.
- Each responsibility has an ambition level the owner chose.
- Each concern in the charter reference has a recorded state for each responsibility, directly or by inheriting a recorded repository default.
- Practices that bear on a concern are marked endorsed, tolerated, or unexamined in the guide beside the code they belong to.
- Repository guidance refers to the skills by their current names.

## Earlier versions

Repositories guided before 0.3.0 have no marker. Treat them as unconfigured; their existing guidance is evidence for the first charter.
