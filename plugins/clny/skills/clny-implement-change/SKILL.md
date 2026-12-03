---
name: clny-implement-change
description: >-
  Implement an authorized change or slice, verify its outcome, prepare its PR, obtain independent review, and reconcile its tracking records. Use for direct edits with settled intent or a handoff from implementation planning. Change workflow, step 4.
metadata:
  version: "0.10.0"
  status: draft
---

# Implement a change

**Where this fits.** Change workflow, step 4 of 5. Start from the request, issue or accepted plan. A small, clear edit can start here directly. A request to review an existing change goes straight to `clny-review-changes`.

1. **Pick up the slice.** Compare the project charter marker with the installed version using [the suite changelog](../clny-configure/references/changelog.md#when-versions-differ). Read the accepted criteria, parent outcome, applicable project guidance and current checkout. Use the [author handoff](../clny-configure/references/guidance-tracing.md#implementation-handoff) where configured. Resolve material gaps through the [routing guidance](../clny-find-requirements/references/intent-contract.md#choose-the-smallest-useful-next-step).
2. **Implement and verify.** Make one reviewable increment. Exercise the changed behavior through its normal entry point, including applicable failure cases. Update affected explanations. Record what each check demonstrated and what remains unverified.
3. **Prepare the handoff.** For a PR, draft the [concise, visual description](references/pr-descriptions.md) against the actual change. Give the independent reviewer the criteria, comparison and evidence, including the draft. For direct edits, check for hard-to-reverse choices, silent failures and added coordination before choosing review depth. Follow up any such trigger through the review skill. An explicitly low-risk direct edit outside a PR may use the project's approved lightweight review path.
4. **Run independent review.** Invoke [clny-review-changes](../clny-review-changes/SKILL.md) in a fresh reviewer context for each planned increment or PR. For a proposed material redesign apply the [human decision boundary](../clny-find-requirements/references/intent-contract.md) and wait before dependent work. Repair authorized findings, repeat affected checks, update the draft, and return the revised comparison to the reviewer. Obtain a passing verdict on the final revision before marking ready. If independent review is unavailable or a decision remains open, report the pending handoff. Where the project uses the [local push gate](../clny-review-changes/references/local-review-gate.md), the reviewer records the required receipt before push.
5. **Reconcile and hand over.** Open or update the PR within the authorized delivery scope. Before marking it ready, follow the project's [tracking contract](../clny-configure/references/planning-records.md). Verify authorized updates to the slice, parent and board. Record the evidence, PR link, remaining outcome, next action and owner. If an update needs access or authority, give the destination and exact pending update. When a later merge changes the disposition, identify who will reconcile it and when. For a large initiative, verify the independent whole-feature verdict and integrated evidence for the result to land before the first merge to main, including when handed a passing lower PR. Keep merge readiness pending if only the slice passed. If performing an authorized merge, verify it and reconcile then. Mark the parent complete only when its own criteria are met.
