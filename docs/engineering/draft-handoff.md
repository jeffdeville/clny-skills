# Recover a draft PR and its review requests

A supervisor who lost a reply needs to know whether a draft exists and who already started reviewing it. [Two approvals on the same visible commit](https://github.com/jeffdeville/clny-skills/issues/98#issuecomment-8223190119) covered different comparisons. A check can also be queued before any worker starts. [The research decision](https://github.com/jeffdeville/clny-skills/issues/150#issuecomment-8224117814) keeps GitHub responsible for the PR and the project responsible for verified launch evidence.

Use [handoff_draft](../../scripts/draft_handoff.py) for the **first supervised round**. After a tested correction, [recheck the same draft](#review-a-correction-on-the-same-draft). It records intent before a call and checks for independent evidence after it. The result names the PR and verified launches. Review findings, App updates, replies, project checks, owner decisions and merging remain separate.

## Supply a trusted project adapter

Use Python 3.10 or later on a local POSIX filesystem with working directory locks. From a trusted installation, prepare one canonical private directory per project outside the checkout and worker access. Use absolute resolved paths, directory mode 0700 and a trusted owner. All cooperating supervisors must use the same store, checkout and publication process. Keep the records private through reconciliation. A second or restored store cannot see newer claims.

Call `provision(directory=private, checkout=checkout, project=project)` once on the new empty directory. Keep provisioning out of the restart path. For the first round and its recovery, call

```python
from scripts.assignment_admission import Hold
from scripts.draft_handoff import handoff_draft

try:
    handoff = handoff_draft(directory=private, checkout=checkout, plan=approved, adapter=project_adapter)
except Hold:
    # The supervisor reconciles any potential effects before proceeding.
    raise
else:
    print(handoff.pr, handoff.next_decision)
```

The project supplies the plan and all five adapter methods. The [local examples](../../evals/foreman/test_draft_handoff.py) simulate them. Never run a candidate checkout as a trusted adapter.

- `authorize` reads independent live authority. Check holds, the clean tested commit, complete diff, main, publication permission, tool origins, authenticated subscriptions and available resources. Verify the approved round, [selected specialists](specialist-briefs.md), applicable guides, criteria and complete author provider list. Resolve provider aliases to verified canonical names. Unknown identity blocks dispatch. Bind the exact intended publication and review packets to the approval. Return the exact authorized plan or stop.
- `observe` verifies both repositories, branch tips, target and [complete comparison](review-comparison.md). Check all matching PRs including closed work and all pages. Only verified absence allows creation. An existing draft needs an explicitly approved number in `adopt_pr`. To recover creation, independently verify provenance, including the original approved sender and publication, before supplying the creation identity. A public marker alone cannot prove who sent it.
- `verified_receipts` checks the entire private runner inventory for this PR, including settled work. Verify each native identity and its exact request. Raise `Hold` on inaccessible or conflicting records, unknown dispatches or missing history. A callback return or App status cannot establish a launch.
- `create_draft` and `request_review` each initiate at most one authorized action. Disable transport retries. Recheck authority at the point of dispatch. Use [admission](supervised-admission.md) for worker and issue reservations and the approved [Brood route](brood-launch.md) for each provider. Protect private inputs. Record attempts, costs and unknowns in the [assignment report](assignment-report.md).

## When reviewers share an issue or worker

By default the handoff claims each role before calling `request_review`. If the first review still occupies the issue, admission can refuse the next launch after its role was claimed. Waiting for each review to settle avoids this conflict among your own reviewers. An unrelated assignment can still take the worker.

To reserve capacity first, pass the same trusted `supervised_dispatch=dispatch` to `handoff_draft` or `recheck_draft` on every call, including recovery. Bind this choice to the approved plan in the supervisor and refuse the default route in the adapter. The store does not record the choice.

- The handoff verifies the draft, receipts and authority before calling `dispatch(request, claim)` in place of `request_review`. Bind the exact request to the approved grant and packet. For the [Codex launcher](brood-launch.md), pass `before_spawn=claim`. For another approved provider, call `claim()` first inside its [reserved spawn callback](supervised-admission.md). Call it once on the same thread before any launch effect. Keep verifying live local authority through launch, including correction permission. The supervisor must enforce this order. Never wait for a worker or contact GitHub inside spawn.
- A busy refusal before reservation leaves the role available. Reconcile both stores and verify settlement before resuming the same plan. A crash after reservation can leave an unresolved attempt even before a role claim. A crash after claiming can leave both records unresolved. Neither permits an automatic retry. Report every verified launch through `verified_receipts`.

## When a reply disappears

The project directory lock excludes cooperating handoffs without waiting. Separate SQLite commits record the creation claim and each role claim before crossing the boundary. No database transaction spans network work. Keep owner controls independent of the handoff lock. The adapter must serialize local withdrawal with dispatch and account for work already in flight. Remote changes can still arrive after a check.

A new attempt ID cannot reopen a role, even after settlement. A matching draft or runner receipt can recover a lost reply. Absence after a claim stays uncertain, including a crash just before the call. Inspect the original caller, GitHub and runner records. Never clear a claim to retry. Missing storage, power loss or suspected corruption requires independent reconciliation.

## Review a correction on the same draft

Suppose two reviewers finish, one asks for a test, and a worker supplies the missing case. The supervisor verifies the correction and approves a fresh round on the same draft. The new specialist can differ from the first. The independent provider must still differ from every author, including the person or agent who fixed the test. Keep all earlier author providers in the new plan and add any new ones.

One store lets the next supervisor see earlier claims before making another request. A separate store per round could overlook an unfinished launch. Checking every prior receipt costs more as rounds accumulate. Prefer manual reconciliation if maintaining a complete inventory takes more effort than coordinating the reviews directly.

**Before the first recheck, upgrade every supervisor using this project store.** The first successful transition changes the local store version from 1 to 2 for the whole project. Existing one-round work remains readable by the new helper. Older helpers refuse the upgraded store. Keep using the same directory and checkout. If an upgrade fails or the history is uncertain, stop and reconcile with the project owner. Never downgrade the version, restore an earlier copy or start a new store to get past a hold.

1. Recover the exact previous plan and every earlier receipt. Verify that the original callers have stopped, their effects are reconciled and every earlier role has a recorded, settled launch. Settlement says nothing about the verdict. Use manual supervision for partial rounds, unknown launches or earlier work missing from the store.
2. Verify the live draft and the clean tested revision. Reselect specialists against the current target. Prepare a new plan with the same project, repository, branch and target, the original PR number in `adopt_pr`, and the next consecutive round number. The comparison must be new to this history. A different round number alone cannot reopen work. Repeating a prior comparison requires manual supervision.
3. Keep a private immutable record linking the previous and proposed plans, exact review packets, original findings, dispositions, corrective changes, checks, outstanding obligations and the authorizing decision. Pass its lowercase SHA-256 digest as `evidence`. The project must implement `authorize_recheck(previous, plan, evidence)`. Return `True` only after independently verifying that record and the live permission to proceed. Recheck both permissions at dispatch. Withhold prior judgments from fresh reviewers until they have recorded their own findings.
4. Call the helper with the same inputs on recovery. Keep returning the complete verified inventory across all rounds for this PR. A missing historical receipt or an unfinished predecessor blocks further requests.

```python
from scripts.draft_handoff import recheck_draft

handoff = recheck_draft(
    directory=private, checkout=checkout, previous=original_plan,
    plan=corrected_plan, evidence=decision_digest, adapter=project_adapter,
)
```

The store commits the transition and its history together before any new request. From then on, use `recheck_draft` for that branch. On interruption, resume the same transition. If a launch reply was lost, a verified receipt can recover it. An unresolved claim stays on hold. The result contains only the new round’s launch receipts. Check each returned review, the disposition of every earlier finding and all [merge requirements](review-comparison.md) separately. Keep each attempt and charge in the private assignment history, including superseded work. A repeated observation of the same launch counts once.

Run `uv run --no-project python -m unittest evals.foreman.test_draft_handoff` at the repository root. The tests count simulated effects across interrupted and concurrent calls. Live recovery and reviewer identity require separate project evidence.
