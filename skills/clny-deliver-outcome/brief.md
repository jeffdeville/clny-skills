# Explain the outcome before opening the graph

Open the verified work map beside the replay. A current executive brief opens first on desktop and in the private phone viewer. Select a claim to check its evidence or **Discuss this** to prepare a question for [Discuss Work](../clny-discuss-work/README.md). Existing maps without a brief still open normally.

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
  "promise": "Visitors find Room 4 from either entrance.",
  "change": "The east route passed. The west preview was fixed.",
  "risk": "The physical west sign still directs guests to Room 3.",
  "owner": "Venue lead",
  "next": "Refresh the west sign and walk both routes again.",
  "decision": "Hold the opening.",
  "claims": [{"block": "walk", "text": "One of two entrances passed."}],
  "review": {"by": "Independent observer", "verdict": "disputed", "challenge": "The preview missed the sign guests actually see."}
}
```

After independent comparison, with all edits and any separate replay inventory in place, calculate the digest from the proposed records.

```sh
uv run --offline --no-project python -B brief.py "$RECORDS"
```

Put the printed digest in `work_map.brief.binding`. Save the normal [verified checkpoint](work-map.md#generate-and-recover) and check the rendered result. The digest covers the assessed journal including the wording, review and local source fingerprints. It excludes itself, history and mutable recovery controls. The writer separately applies current holds. The digest detects changed inputs. It cannot authenticate a reviewer, confirm independence, detect an unrecorded change or evaluate prose. Keep the [independent replay comparison](replay.md#independent-source-comparison) and stop decision separate. The reporting process requires an active Foreman. There is no background summarizer.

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
