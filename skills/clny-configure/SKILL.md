---
name: clny-configure
description: >-
  Use when establishing, auditing, or maintaining a repository's guidance hierarchy, including the charter of what the repository is responsible for, its entry point, architecture rules, component guides, and validation instructions, or reconciling that guidance with a proposed or completed change. Controls which projects are visible in the private mobile viewer. Interviews the owner about the repository's standing responsibilities. Not for interviews about a specific change, implementation task decomposition, or changing application behavior. Repository workflow: rerun across the project or investigate a named guidance gap; the change workflow reads what it maintains.
metadata:
  version: "0.25.0"
  status: "draft"
---

# Configure

**Where this fits.** Repository workflow, separate from the change workflow. Run it at any time to reassess the project, or name a topic to revisit with the owner. Planning and review read the guidance it maintains and send charter and guidance findings back here.

Apply [Write for humans](../clny-write-for-humans/SKILL.md) before presenting or updating anything intended for people.

Make repository guidance discoverable, coherent, and trustworthy for a fresh planner or implementer. Produce a maintained map of authoritative explanations, not a duplicate manual or a README in every directory.

## Start from the repository's responsibilities

Read the project entry points and [charter procedure](references/repository-charter.md). Plain Configure starts a full scan, including on an equal-version, completed charter. Reassess the audience, operating conditions, responsibilities, ambition and relevant concerns against current evidence. Bring forward settled answers. Investigate omissions and follow up on changed assumptions and deferral triggers. An adequate project can finish without questions or guidance edits.

A request such as “observability is poorly specified” starts a focused interview. Trace the affected user and operator paths, consult relevant domain guidance and summarize existing decisions, observed practice and the gaps. Ask what the owner wants to change and follow the answer through its consequences. Save each decision and the next open question so the owner can pause and resume. Finish at the requested scope. A focused pass preserves the whole-charter review date and suite version.

A missing, unfinished, or outdated charter does not widen a narrower request. When maintaining guidance with a change, or auditing, report the charter's state as a gap and continue the requested work.

The architecture, component, and validation topics below are what software responsibilities usually need. Apply the charter's concerns to other kinds of work in that work's own terms; do not force software headings onto them or skip a responsibility because it is not code.

## Run versioned migrations

On an authorized upgrade, perform the full scan with the updated skill and reuse its findings for any overlapping entry. During first configuration or upgrade, locate the project-owned charter and read this installed skill's version. Resolve ambiguous, duplicate or malformed markers before dispatch. Preserve a newer project marker and report the older installation. For a missing marker or legitimately absent version (including interrupted first setup), use `--first-setup`. For an older numeric version use `--project-version OLD`. Equal versions require no migration work. Keep audit-only and ordinary change workflows within their original scope.

Run the installed [selector](scripts/select_migrations.py) with Python 3, the selected argument above and `--installed-version INSTALLED`. Use the script from this skill's directory. A successful empty list means no entries are due. An unavailable helper, unreadable inventory or error leaves migration pending. For each returned path in order, read the entry, inspect its project applicability and follow its procedure within existing authority. Verify edits and record the result or evidence of inapplicability in the configuration handoff. When the changelog describes the same work, use that verified result once. Continue checking other applicable release criteria.

On interruption, error or a required edit that cannot be verified, leave the last satisfied version intact (absent on first setup), report the entry and remaining work, and resume from the project's observed state. Recheck already-applied effects before writing on retry. Reread the marker before updating it, reconcile concurrent changes, and record the installed version only after all applicable entries and ordinary charter and release criteria are satisfied. See the [entry convention](migrations/README.md).

## Choose the scope

- **Map and establish:** inventory existing guidance and representative implementation paths; connect useful material and fill consequential gaps.
- **Revisit a topic:** investigate the named standing expectation and interview the owner within that scope.
- **Maintain with a change:** trace a proposed or completed change to the explanations, constraints, procedures, and navigation it affects. Keep unrelated documentation out of scope.
- **Audit only:** report findings and concrete corrections without writing files.

Honor the requested mode and repository boundaries. A charter decision to adopt a practice does not implement it; building it is a new change request for `clny-plan-requirements` or `clny-plan-implementation`. Documentation work does not authorize code changes, architecture policy changes, runtime operations, commits, or publication. Reversible documentation edits within the requested scope do not require repeated approval.

Read root instructions and README first. Locate the existing engineering entry point and scoped instructions. Read [the documentation contract and rubric](references/contract-and-rubric.md). Use concise overviews, ownership maps, focused component explanations, and link/diagram checks. Repositories must not depend on a personal skill installation to understand their own rules.

## Establish a discoverable map

Apply the [README.md and AGENTS.md convention](references/contract-and-rubric.md#readmemd-and-agentsmd) at repository and subsystem boundaries. Use the engineering entry point identified in root `AGENTS.md` or the repository's equivalent agent instructions. Preserve an existing authoritative location. If none exists, choose a tracked location consistent with repository conventions; `docs/engineering/README.md` is a default, not a mandatory path. Link it from root instructions and the root README when appropriate and authorized. Check ignore rules and reader accessibility before claiming the guidance is distributed.

Keep the index mainly a table of contents with purpose, component responsibilities, and when each link applies. Charter decisions appear there as one-line summaries linking to their guides. Include or link root architecture guidance. Link substantive component guides near their owning code and cross-cutting practices where they are already maintained. Include a return route from focused guides. Do not duplicate policies, replace the root setup guide with an index, or introduce empty pages just to satisfy a schema.

Follow enough source, configuration, tests, and existing decisions to understand the relevant ownership and behavior. When establishing the charter, the scan must meet the coverage rule in the charter reference: every part of the repository is accounted for and traced to a responsibility or raised with the owner, using the cheapest reliable evidence rather than reading every file. For narrower work, read what the scope requires and state coverage limits; do not imply every component was audited. Link evidence that helps readers verify consequential claims.

## Select components and surface uncovered work

Apply the [component coverage procedure](references/component-coverage.md) during configuration and reassessment. Configure the language, architecture and other shared components appropriate to each responsibility. Present material uncovered areas with evidence and a concrete recommendation. Set up [automatic guidance-read tracing](references/guidance-tracing.md) as part of the project configuration. Put the [implementation handoff and post-configure checks](references/guidance-tracing.md#implementation-handoff) in the normal project entry point for direct edits and review. Verify the actual client route and report any trust or access gap.

Use the [installed component catalog](references/guides/README.md). For each adopted scope, record the component ID, source revision or pinned snapshot, local decision and check. Make the route explicit in the project’s normal editor entry point for direct implementation and direct review on both clients. An install exposes the catalog without enrolling a project in every guide. An upgrade that adds a service, data transfer or material tooling obligation needs a project decision. Preserve the accepted pin until then.

## Map work and decision records

Apply the [planning record contract](references/planning-records.md) during setup, reassessment and focused work on tracking or delegation. Name the authoritative tracker, decision locations, publication rules and retention of execution records. Follow one existing item or template through both entry points. Can a replacement recover the accepted scope, check what changed and tell who may publish the next result? Reuse sufficient policy and resolve only material gaps. This check requires no live write or rehearsal.

Treat “show this project on my phone” or “hide this project” as focused Configure requests. Use the [mobile visibility procedure](../clny-deliver-outcome/mobile.md#choose-visible-projects-with-clny-configure) and verify the result. Keep projects hidden by default. Only enable with explicit authority for the project, its display name, storage and audience. Respect private-register and export restrictions. Routine setup, upgrades and audits grant no access. For approved runs, return the current grant to the local coordinator. Check the exact journal before [enrolling an existing run in place](../clny-deliver-outcome/mobile.md#register-a-journal-in-place). Never scan for journals. Never check machine permissions or identifiers into the repository.

## Offer review lanes

When the owner reports skimmed reviews, agents author most changes or a named request asks for it, offer [review lanes](../clny-review-changes/references/review-lanes.md#choose-the-lanes-with-configure) under the Change and Exposure concerns. Adoption is the owner's decision. Draft the paths from the scan, then confirm what cannot be undone, who may approve Lane 3 and who audits Lane 1. Ask where the charter, holdout answers, prompts and the scripts behind agent hooks, Git hooks and CI live, and list any the built-in locks miss. Record a decline like any other charter decision. On reassessment, check that listed paths still exist and that new auth, billing, migration, route or agent instruction paths are covered.

## Preserve authority while reconciling facts

Separate current implementation, approved architectural intent, known deviations, and proposed changes. Existing code establishes what happens, not automatically what should happen. A design proposal or historical plan is not approved guidance merely because it is detailed.

Correct inaccurate descriptions using evidence. When implementation violates an approved rule, document the observed deviation and link its evidence without weakening the rule or silently blessing an exception. If authoritative sources conflict, investigate their scope, dates, and decision provenance. Ask for a decision only when the conflict remains material; complete unaffected curation first. Do not invent owners or approval history.

Keep required constraints, recommendations, conditional preferences, and delegated choices distinguishable. Preserve rationale that helps a future engineer apply a rule. Avoid turning a convenient local pattern into a universal architectural mandate.

## Establish and reassess project decisions

Read [project decisions and revalidation](references/project-decisions.md) when establishing reflection triggers or assessing overdue, challenged, or change-sensitive project guidance. Keep concrete triggers project-owned and discoverable through the engineering map. Distinguish observed patterns from justified conventions. Assess relevant changes since last validation; following a rule does not renew its evidence. Preserve mandatory constraints while unresolved and propose corrections within authority.

## Maintain explanations with the change

Apply [the shared documentation obligation](../clny-find-requirements/references/intent-contract.md). Explicitly inspect inline comments and docstrings as well as guides. A change cannot be considered ready with inaccurate or materially incomplete affected explanations. ADRs supplement the maintained current account; they do not replace it.


For each affected behavior or boundary, identify the authoritative guide and the incoming links that help readers find it. Update component responsibilities, interfaces, invariants, error/recovery behavior, development procedures, and validation guidance where the change makes them inaccurate. Revisit the parent map when ownership or flow changes. A change that adds a responsibility or contradicts a recorded charter decision is a guidance finding: reconcile that responsibility with the owner rather than documenting it as settled. A folder edit does not by itself require a documentation edit; explain no-impact conclusions briefly.

For proposed changes, label documentation proposals and planned behavior. For completed changes, describe what the source establishes and distinguish deployment or runtime claims that remain unverified. Preserve historical decisions as history while updating the current authoritative account and repairing navigation.

Document missing validation as a specific gap: which behavior cannot yet be demonstrated, what prerequisite or procedure is missing, and where that procedure belongs. Discover commands from project guidance and configuration rather than inventing them. Running a documented check requires the same environment and authority as running it directly; prefer safe targeted checks and respect repository restrictions.

## Verify and hand off

At apparent interview completion, apply the [deliverables and acceptance criteria](references/contract-and-rubric.md#interview-deliverables-and-acceptance-criteria). Compare each deliverable with owner decisions and evidence, repair gaps within scope, and recheck before declaring completion. Use the [root reachability check](references/contract-and-rubric.md#check-root-reachability) with an independently assembled set of expected guidance files. Review the scoped result against the rubric. Check relative paths, heading anchors, incoming links after moves, and consistency of diagrams with the described flow. Render changed diagrams when tooling is available; state when rendering remains unverified. Distinguish commands inspected from commands run and record actual results.

When independent review is warranted, ask a fresh reviewer to compare the scoped guidance with the owner's answers and repository evidence. Focus on consequential omissions, unsupported approvals, and decisions whose meaning changed. Resolve findings against those sources and identify self-review when independence was unavailable.

When delegated work is in scope, [check the project’s delegation rules](references/contract-and-rubric.md#check-delegated-work) against its existing guidance. Resolve missing standing decisions within scope. A project rehearsal requires an explicit request during setup or upgrade. Ordinary configuration, audits and referrals from Deliver Outcome do not start one.

Return the canonical entry point, the charter state with any responsibilities not yet complete and concerns still open, what was established or changed, material discrepancies, validation performed, and remaining gaps. For an audit, return a prioritized set of corrections with locations. For implementation planning, provide applicable source links and documentation/validation obligations; the planner owns delivery increments and assignments. Routine implementers can apply the same maintenance rubric without a separate curation pass.
