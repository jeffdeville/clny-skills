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
- Requested comparisons, baseline, substitution authority, budget, likely failures and evidence of usefulness where relevant.
- Consequential uncertainty, its dependent work, and the next authorized action.
- Canonical location and revision or source snapshot, decision status, and provenance sufficient for a fresh recipient.

Preserve 'I do not care' as delegation. An implementation convenience does not become a product promise. Keep conditional preferences conditional. A firm requirement may have uncertain feasibility; a verified capability need not be required. Do not erase a required outcome because it is expensive, or ask the owner to re-decide settled engineering discretion.

Distinguish observed facts, source inspection, reports, inferences, proposals, and decisions. Reading a test does not mean running it. Existing behavior is not automatically intended behavior. Product agreement, verified implementation, deployment, and customer recovery are different claims.

During exploration the record may live in chat. Before a fresh-agent handoff, persist it in an accessible, appropriate project location within authorization, or point to an already adequate canonical document. Check ignore rules and recipient access. If persistence is forbidden, label the chat proposal and identify the handoff limitation. Do not force a new file for a review that can cite adequate existing requirements. Reconcile revised intent before relying on older acceptance criteria.

At any stage, bring a proposed change that materially alters how the agreed feature works, what it guarantees, or what it costs to operate to the human before starting dependent work. Explain the choice, credible alternative, evidence and tradeoff, and record the human’s decision. A review finding can justify requesting that work. Permission to implement the original design does not authorize a major redesign. Routine implementation choices within the agreed scope remain delegated.

### Preserve requested comparisons

Read the project, the request and the latest dated agreement before asking questions. Keep the outcome and each requested test in that agreement, even when a clear request skips the interview. Use the owner's words to distinguish three requests that can coexist.

| Request | What the lead owes |
| --- | --- |
| Try A | Check A against current behavior unless the owner names another baseline. |
| Compare A and B | Keep both candidates and the requested baseline under comparable conditions. |
| Find other approaches | Seek alternatives beyond those already named. |

Separate an idea offered for context from a request to test it or a requirement to use it. Keep the named decision maker and the limits of their permission. Keep required methods, reviewers and staffing binding. Label optional suggestions as such. An agent’s preference alone should not force an owner decision. Obtain permission before new spending, data access or any expansion of authority. Record permitted substitutions and who can approve them. Only the owner can drop or replace a requested comparison unless they explicitly delegated that choice. A preference, cost or feasibility problem may block a test. Keep it open until the authorized person decides. If the choice is unclear and consequential, show what would change in one concrete case and ask. Permission to explore, test, adopt and release are separate.

At handoff, resumption and before choosing, the responsible lead checks each name against the source agreement and dated corrections. Show its status with evidence, a blocker or the decision authorizing a change. Carry the remaining obligations forward. An independent scout can explore without preferred solutions. Its brief never replaces the lead's full agreement.

### Check whether clarification helped

At intake or a material correction the responsible lead checks for consequential uncertainty and requested comparisons before deciding whether to ask anything. The intended benefit is a decision the next lead can recover without repeating questions or losing a requested test. Use the existing authorized private record. For a settled direct edit one line can point to existing evidence. Reuse shared facts rather than repeating them. If recording is forbidden, report the gap within disclosure limits. Keep interviews private.

- At assignment, link project, session, request and goal revision, issue path, assignment, feature and rule version. Record the trigger, task type, difficulty, risk and reasons, policy, permissions, available models, resources and starting evidence. Declare a follow-up window for rework and defects, who will check it and when. Mark it open until checked. If no window is authorized, record that gap.
- For each attempt link its stable ID, role, intended and observed executor, provider, client, model and versions, effort settings, tools available and actually used, guidance and billing route. Separate active, elapsed, queued and waiting time, overlap, retries, cached and uncached input, output and actual charges. Account for observation overhead separately and reconcile provider reports where available. Label estimates, including unmeasured time savings. Subscription cost is unknown unless observed. Keep details private under project retention and deletion rules. Exclude credentials and raw prompts. Share only authorized summaries with opaque references across projects.
- Link findings to the decision, code revision, PR, verification and later outcome or reason no change was made. Track who first raised the finding, exceptions, owner intervention, false alarms, duplicates, reversals, defects and rework. Record eligibility for clarification and comparison preservation separately as eligible, inapplicable or unknown, with reasons. A clear request can still require comparison tracking.
- Record actual use and why. Distinguish disabled, bypassed, blocked, attempted, failed, interrupted and completed. Note manual steps, questions asked or missed, ambiguities settled and scope changes before or after work began. Separate owner effort from waiting. Mark missing references, time or cost unknown.
- At handoff, correction, closeout and the agreed follow-up, check the original request for omissions, verified benefits, later corrections and avoidable rework. Record when checked and what remains open. Reuse each event’s stable reference across reviews and retries. Count the same question, omission or shared cost once.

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
