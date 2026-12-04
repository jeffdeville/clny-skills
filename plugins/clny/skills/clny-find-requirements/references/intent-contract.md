# Shared intent contract

## Choose the smallest useful next step

Answer a question or report read-only research directly. A specific, authorized, low-risk edit with settled intent can go straight to implementation and proportionate verification. Recover disputed existing intent with `clny-find-requirements`. Take unresolved product choices to `clny-plan-requirements`. Use `clny-plan-implementation` when a delivery decision needs planning. Review an existing PR against adequate requirements immediately. Reuse the same agreement as work moves between stages. An unrelated question on the same branch needs no new intent record.

Use this contract across inference, interviews, planning, and review. A small change can fit in a paragraph. Reuse an adequate existing document; do not create a second authority. An intent record may be embedded in the canonical plan. A product contract produced by an interview is one form of this record.

Include only what matters:

- Required observable behavior, scope, preserved behavior, and exclusions.
- Basis for that intent: current documentation, decisions, owner agreement, or explicitly qualified inference.
- Observed behavior and reported symptoms, with source and verification limits when relevant.
- Acceptance scenarios: concrete situations and expected outcomes.
- Firm constraints, conditional preferences with rationale, and delegated engineering choices.
- Consequential uncertainty, its dependent work, and the next authorized action.
- Canonical location and revision or source snapshot, decision status, and provenance sufficient for a fresh recipient.

Preserve 'I do not care' as delegation. An implementation convenience does not become a product promise. Keep conditional preferences conditional. A firm requirement may have uncertain feasibility; a verified capability need not be required. Do not erase a required outcome because it is expensive, or ask the owner to re-decide settled engineering discretion.

Distinguish observed facts, source inspection, reports, inferences, proposals, and decisions. Reading a test does not mean running it. Existing behavior is not automatically intended behavior. Product agreement, verified implementation, deployment, and customer recovery are different claims.

During exploration the record may live in chat. Before a fresh-agent handoff, persist it in an accessible, appropriate project location within authorization, or point to an already adequate canonical document. Check ignore rules and recipient access. If persistence is forbidden, label the chat proposal and identify the handoff limitation. Do not force a new file for a review that can cite adequate existing requirements. Reconcile revised intent before relying on older acceptance criteria.

At any stage, bring a proposed change that materially alters how the agreed feature works, what it guarantees, or what it costs to operate to the human before starting dependent work. Explain the choice, credible alternative, evidence and tradeoff, and record the human’s decision. A review finding can justify requesting that work. Permission to implement the original design does not authorize a major redesign. Routine implementation choices within the agreed scope remain delegated.

### Trace a material requirement change

When the owner materially changes an agreed requirement, name the old promise and its replacement with their authority and revisions. Follow the old promise into guidance, callers and acceptance tests that plausibly depended on it. Explain each affected decision, why it existed, and what the new requirement changes. Identify what can retire, what still serves an independent purpose, and what needs an owner decision. Cite the evidence and carry unresolved dependencies into the revised plan and acceptance checks. Limit the work to the affected promise and plausible dependencies. Do this in the planning step already underway.

## Documentation obligation

Every proposed or completed code change must explicitly review affected codebase documentation, including inline comments/docstrings, component guides, and relevant parent explanations. Identify the locations reviewed. Update inaccurate or materially incomplete explanations alongside the change. ADRs preserve history but do not replace the current account. Mark future behavior as proposed until implemented; do not claim deployment from source inspection.

A change is not ready while affected documentation contradicts or fails to explain required behavior or consequential constraints. If existing documentation is sufficient, record a brief, concrete no-edit rationale. Do not require cosmetic edits, a README per folder, or an unrelated handbook overhaul.

### Guidance for human oversight and editing

Use the shared [README.md and AGENTS.md convention](../../clny-configure/references/contract-and-rubric.md#readmemd-and-agentsmd) when locating or updating these two routes.

For the affected work, answer two questions from the available guidance:

- Can the person overseeing the work explain its purpose, what changes for people relying on it, and the consequential boundary or choice they may need to judge?
- Can an editor find the authoritative constraints, affected components, and checks needed to make and verify this change?

Use the entry points each reader actually starts from. A short README overview and root agent instructions leading to focused guides are a useful default when the jobs differ. In a small repository README.md and AGENTS.md may link to one canonical explanation. Keep shared rules in one authoritative location. Add a human overview or move detailed procedures closer to their owner when an actual reader question is hard to answer. File count and length alone do not establish a gap.
