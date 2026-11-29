# Suite changelog

The five clny skills share one version, carried in every skill's frontmatter. A configured repository records the version it last satisfied in its charter marker. This file ships with the installed skills so that a repository's version can be compared with the installed one.

## When versions differ

Compare the recorded version with the installed suite before applying migration instructions.

- **Repository version is newer.** Report both versions. The older installation lacks the intervening release criteria and blocking decisions. Preserve the charter and suggest updating the installed suite. Continue work independent of those unknown requirements.
- **Repository version is older.** Summarize the intervening entries and offer `clny-configure` to bring the repository up to date. Continue the request unless an intervening entry is blocking.
- **Marker present without a version.** First configuration is unfinished. Within configuration scope, resume from the saved decisions and assess the release criteria.

`clny-configure` brings a repository up to date by checking each intervening entry's acceptance criteria against the repository, interviewing the owner only on criteria that fail, and recording the new version when all are met.

## Writing an entry

Every release adds one entry, newest first: the version and date, what changed, whether it is blocking, and acceptance criteria. Criteria are statements about a configured repository that an agent can check and, where they fail, turn into interview questions. A release that asks nothing of configured repositories says so.

## 0.8.0 — 2026-11-29 (draft)

Blocking: no. CLNY ships the shared component catalog with configure. Requirements, planning and review accept tracker-native references and dated agreements, and scope decisions and ADRs through the project's engineering map. Review also checks changed advisory callers and the discoverable owner and closure condition for partial features, carrying forward the proposed 0.6.1 review changes. Existing repository-only plans and optional commit review receipts remain supported.

Acceptance: each adopted component has a resolvable source and local exceptions. Direct work and independent review can reach the same revision. The project names where tracked outcomes, evidence, next ownership and lasting decisions live. No inherited vendor or new external data flow becomes mandatory on upgrade.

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
