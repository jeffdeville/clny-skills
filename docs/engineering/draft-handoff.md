# Recover a draft PR and its review requests

A supervisor who lost a reply needs to know whether a draft exists and who already started reviewing it. [Two approvals on the same visible commit](https://github.com/jeffdeville/clny-skills/issues/98#issuecomment-8223190119) covered different comparisons. A check can also be queued before any worker starts. [The research decision](https://github.com/jeffdeville/clny-skills/issues/150#issuecomment-8224117814) keeps GitHub responsible for the PR and the project responsible for verified launch evidence.

Use [handoff_draft](../../scripts/draft_handoff.py) for **one supervised round**. It records intent before a call and checks for independent evidence after it. The result names the PR and verified launches. Review findings, App updates, replies, project checks, owner decisions and merging remain separate.

## Supply a trusted project adapter

Use Python 3.10 or later on a local POSIX filesystem with working directory locks. From a trusted installation, prepare one canonical private directory per project outside the checkout and worker access. Use absolute resolved paths, directory mode 0700 and a trusted owner. All cooperating supervisors must use the same store, checkout and publication process. Keep the records private through reconciliation. A second or restored store cannot see newer claims.

Call `provision(directory=private, checkout=checkout, project=project)` once on the new empty directory. Keep provisioning out of the restart path. On every supervised run, including after interruption, call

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

## When a reply disappears

The project directory lock excludes cooperating handoffs without waiting. Separate SQLite commits record the creation claim and each role claim before crossing the boundary. No database transaction spans network work. Keep owner controls independent of the handoff lock. The adapter must serialize local withdrawal with dispatch and account for work already in flight. Remote changes can still arrive after a check.

A new attempt ID cannot reopen a role, even after settlement. A matching draft or runner receipt can recover a lost reply. Absence after a claim stays uncertain, including a crash just before the call. Inspect the original caller, GitHub and runner records. Never clear a claim to retry. Missing storage, power loss or suspected corruption requires independent reconciliation.

A changed comparison, roster or round stops this path. Preserve the old record and reconcile outstanding work manually. A replacement requires fresh authority and a fresh review of the exact comparison. This helper has no replacement or retry command. Use the supervised manual path for repairs and for PRs with prior review history. Prefer that simpler path if maintaining the adapter costs more effort than the handoff saves.

Run `uv run --no-project python -m unittest evals.foreman.test_draft_handoff` at the repository root. The tests count simulated effects across interrupted and concurrent calls. Live recovery and reviewer identity require separate project evidence.
