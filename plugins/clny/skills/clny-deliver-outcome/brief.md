# Explain the outcome before opening the graph

Open the verified work map beside the replay. A current executive brief opens first on desktop and in the private phone viewer. Select a claim, judgment fork or blind spot to check its evidence, or **Discuss this** to prepare a question for [Discuss Work](../clny-discuss-work/README.md). Existing maps without a brief still open normally.

> **Hold the opening.** One of two entrances still sends guests to Room 3. The preview shows Room 4, but a walk past the west door contradicted it. The venue lead will refresh that sign and walk both routes before opening.

A test can pass while the promise fails. Here the demo uses a simulated objection. A real Foreman needs evidence from the actual consumer.

## At each decision that matters

1. **Set the measure before the result.** State whose experience matters, the baseline, threshold, revision and cheapest check that could disprove success. Record both what a component check covers and where to test the combined result. Prefer a count with a denominator or an observed failure over a confidence score. Keep genuine judgment explicit. A tool invocation, loaded skill, number of agents or resumed session proves little about the outcome.
2. **Challenge before writing the account.** Give an independent context the mandate, project limits, disproof test and original evidence first. Withhold the proposed conclusion. Ask which child met its assignment, whether the combined result meets this level's promise, and whether the direction still serves the parent. Record its first answer, then compare the proposed account. Preserve material disagreement, the strongest contrary observation, missing evidence and what could settle it. A disputed result can be reported immediately. It cannot establish success.
3. **Limit the review to decisions it can change.** Reuse a current independent assessment and batch related low-risk checks. Reopen affected judgments on changed evidence or direction. Keep a speculative edge case with its reason and revisit trigger. Extend work only for a credible threat to the promise, agreed threshold or standing requirement, within the mandate. Escalate a new cost, requirement or ongoing rule. Never let a reviewer silently widen the contract.
4. **Update each affected parent.** The commissioning Foreman compares the returns with its original objective. Update its own result or open next step, affected map step and example. Explain the consequence in that parent’s terms. Pass the revised evidence, unresolved objection and decision to the next lead. Continue to the root even when the code change is several levels down. Keep old returns in history and append corrections. On a changed child return, update each affected parent step or leave it suppressed as needing review. For an independently rechecked unchanged account, set its `reviewed` field to the new review reference. Rebinding the root alone cannot clear a stale step. At the root write a standalone account, normally under 120 words plus evidence links. Keep the owner’s decision and next actor visible. Say explicitly when no decision is needed. Use the [measurement receipt](measurement.md) for repeatable local checks.
5. **Learn from delayed failures.** Keep an authorized minimal case with its original expectation, revision, affected assignment, attempt, observed result and evidence reference. Reproduce the miss on the old path, try the correction on the same case and keep both returns. Check the whole journey before claiming improvement. Compare later ordinary runs with the prediction. A simulation establishes a regression example only. When the same gap recurs or the project's threshold needs changing, invoke [Configure](../clny-configure/SKILL.md) on that topic. Present impact, cost and a condition for reversal. Obtain the owner's explicit decision before adopting a lasting rule.

## Save one account

Use the existing journal writer. Author only audience-safe text. Add this optional object under `work_map.brief` in `index.json`. Use one to five claims, each pointing to a distinct authored step ID. Link each local observation through the step's existing source and digest. The review names a permitted responsibility and records the independent conclusion about the underlying work. Omit it when pending. Keep the actual reviewer evidence in the permitted journal.

```json
{
  "mandate": "Ensure guests reach Room 4 reliably from both entrances before opening.",
  "reversibility": {"status": "revertible", "note": "Only sign copy and preview assets changed; no guest-facing release yet."},
  "promise": "Visitors find Room 4 from either entrance.",
  "change": "The east route passed. The west preview was fixed.",
  "risk": "The physical west sign still directs guests to Room 3.",
  "owner": "Venue lead",
  "next": "Refresh the west sign and walk both routes again.",
  "decision": "Hold the opening.",
  "forks": [{
    "id": "west-sign-fix",
    "block": "walk",
    "question": "How should we handle the mismatched west entrance sign before doors open?",
    "context": "The digital preview matches Room 4, while the physical corridor sign still points to Room 3.",
    "option_a": "Hold the opening until the printed sign is replaced and both routes are walked again.",
    "option_b": "Open on schedule with temporary staff directing guests at the west corridor while the sign prints.",
    "flip_condition": "Opening delay costs more than staffing the west door for one morning.",
    "rework_cost": "10 minutes to station a host or 1 hour to reprint and mount the sign.",
    "agent_choice": "A",
    "agent_rationale": "Holding avoids stranding unescorted guests if the door host steps away."
  }],
  "blind_spots": [{
    "block": "walk",
    "kind": "substitute",
    "blast_radius": "high",
    "gap": "Digital preview passed, but physical signage at the west entrance was not verified in the automated check.",
    "cheapest_check": "Walk the west corridor after mounting the replacement sign."
  }],
  "folded_count": 3,
  "claims": [{"block": "walk", "text": "One of two entrances passed."}],
  "review": {"by": "Independent observer", "verdict": "disputed", "challenge": "The preview missed the sign guests actually see."}
}
```

### Optional catch-up fields for long runs

When a run involved unapproved trade-offs, substitutes or many routine steps, add these optional fields to `work_map.brief` so the owner can form an independent view before seeing the agent's recommendation:

- **`mandate`** — One concise statement of the original objective and limits, displayed at the top of the brief.
- **`reversibility`** — Object with `status` (`revertible`, `flagged` or `irreversible_present`) and a one-line `note`.
- **`forks`** — One to four unanchored judgment forks, each with a unique `id`, authored `block`, `question`, neutral 1–2 sentence `context`, symmetric `option_a` and `option_b` (roughly 20–30 words each, without hinting which option the run implemented), `flip_condition`, `rework_cost`, `agent_choice` (`A` or `B`) and `agent_rationale`. While a fork is unresolved, desktop and phone viewers withhold `agent_choice`, `agent_rationale`, `flip_condition`, `rework_cost` and the top-level recommendation and review verdict until the reader weighs in or explicitly reveals them. Set `work_map.awaiting_input` to `true` when the Foreman is waiting on the owner's fork decisions before proceeding.
- **`blind_spots`** — One to five remaining gaps ordered by `blast_radius` (`high`, `medium` or `low`), each with an authored `block`, `kind` (`unverified`, `substitute`, `unresolved_disagreement`, `irreversible` or `low_confidence`), `gap` and `cheapest_check`.
- **`folded_count`** — Non-negative count of routine verified steps folded out of the brief (still inspectable in the work map).

After independent comparison, with all edits and any separate replay inventory in place, calculate the digest from the proposed records.

```sh
uv run --offline --no-project python -B brief.py "$RECORDS"
```

Put the printed digest in `work_map.brief.binding`. Save the normal [verified checkpoint](work-map.md#generate-and-recover) and check the rendered result. The digest covers the assessed journal including the wording, forks, blind spots, review and local source fingerprints. It excludes itself, history and mutable recovery controls. The writer separately applies current holds. The digest detects changed inputs. It cannot authenticate a reviewer, confirm independence, detect an unrecorded change or evaluate prose. Keep the [independent replay comparison](replay.md#independent-source-comparison) and stop decision separate. The reporting process requires an active Foreman. There is no background summarizer.

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Current: Review and bind the account
    Current --> Pending: Evidence or wording changes
    Current --> Restricted: Hold or withdrawal of access
    Pending --> Restricted: Hold
    Restricted --> Pending: Reconcile and check access
    Pending --> Pending: Independent comparison missing
```

Only `supported` and `disputed` are valid verdicts. Either can be current. A stale binding or missing grouping suppresses the brief. Withheld work suppresses it entirely. Stale or held descendants also limit ancestor accounts on these maps. Review surviving text for copied material. A saved HTML file reflects its own checkpoint and cannot revoke an earlier copy. Use the latest verified head when answering. Preserve old writers and journals under the [pinned workflow rules](recovery.md#when-the-workflow-changes).
