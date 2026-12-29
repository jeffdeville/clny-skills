# Resume from local records

On every wake the Foreman checks the journal before selecting work. If a reviewer returned a result yesterday, reuse that evidence. If an import may have completed just before a crash, look for its receipt. Leave that operation on hold until the result is known.

The [helper](recover.py) reconstructs assignments and builds briefings when invoked. It cannot restore a conversation, identify a running process from a role name, start workers, spend money or establish authority. A host must invoke the skill. Follow [Foreman decisions](foreman.md#recover-on-every-wake) for live ownership, pauses, delegated scope and actual effects.

## When the workflow changes

Keep a private copy of the installed package and the independent head receipt for each run. At adoption the helper pins the research instructions and writer logic and records whether the run is supervised. A different pin or an older journal without one cannot be used for new briefs or writes with this helper. The journal, compatible writer and existing claims stay together. This check covers the named workflow files in [writer_pin](recover.py). Continue to verify the full installation and project pins independently.

- **Interruption.** Resume the exact writer, read the current decision and reconcile outstanding effects before dispatch. An installation update alone is no reason to repeat a study.
- **Incompatible change.** Finish eligible work on its original workflow or leave it paused. For a still-open question that needs new rules, request authority for a fresh successor. No live conversion, copied queues, automatic restart or silent fallback to manual research. A fixed task that becomes an investigation follows the same rule.
- **Transfer.** Verify the old owner and head. Stop dispatch, settle claims and outstanding costs and record a final pause. Keep the old journal and work map read-only. In one private handoff, identify old and new runs, receipt, sole writer, objective, explicit decisions, unresolved and closed criteria, contrary evidence, holds, approved sources, amounts spent and reserved, and the remaining shared ceiling. Link evidence to its original revision. Resolve discrepancies before adopting a separate empty journal. No new authority comes from the handoff.
- **Interrupted transfer.** Until the new adoption receipt is verified against that handoff, neither side dispatches. After transfer only the successor writes. Record late returns there against the old operation and receipt. Reconcile with the original evidence, suspend any affected premises and notify dependents. Never count an old return as a new trial or rerun closed work to fill a gap.

Give a fresh scout the user outcome, approved neutral facts and **all** restrictions before showing a preferred route. Independently give the challenger the history including failures. The lead reconciles both before narrowing the field. A successor informed by prior evidence cannot demonstrate how a wholly independent first run would have behaved.

## Inspect on every wake

Follow the [project comparison](tracking.md). For enrolled runs add `--tracker "$OBSERVATION"` to inspection, briefing and claim commands. Read `tracking.holds` and `tracking.blocked`. A missing or expired observation holds the run. An item difference, pause, withdrawal or pending update stops affected work and prerequisites propagate the stop to dependents. A matching completed item remains blocked for new work. Once its assignments are closed and effects verified, dependent work may use the result. A newly observed completion needs reconciliation first. Group unassigned children before dispatch. A held operation that would otherwise be eligible or need reconciliation reads `tracker`. Uncertain claims remain in `pending` for receipt lookup. You can record verified earlier effects and reviewed corrections during an outage. Neither action permits dispatch.

Check the [work map status](work-map.md#generate-and-recover) alongside the journal. After successful verification and within local write authority, refresh a stale map or report the specific problem. A missing map changes no claim, receipt or owner decision. When the [publishing guard](publish.md#guard-checkpoints) is enabled, check `publication` separately. A current local map can still have an outstanding upload.

Use a dedicated local run directory authorized for inspection. It contains `records/` and, if present, `SHA256SUMS` listing approved files relative to that directory. Check the manifest's scope first. The helper reads and verifies every listed file. In `records/` it expects [index.json and decisions/](replay.md#append-a-decision), optional review.json and costs.md, and checkpoint.md with a separate line `History head <64 lowercase hex digits>` for each original receipt. The last such line must match the original history. Keep prompts, private traces, secrets and unapproved files out of the run.

From the skill directory set RECORDS to that records folder. Run the first command before taking over. Use the second for a particular role as needed.

```sh
uv run --offline --no-project python -B recover.py "$RECORDS" --check
uv run --offline --no-project python -B recover.py "$RECORDS" --role "Catalog reviewer"
```

- Compare the head with the independently retained handoff and pass it as `--head "$HEAD_RECEIPT"` when available. Compare assignments, worker status, constraints and remaining budget with the actual sources. A matching hash alone grants no permission.
- Read `open`, the roles' closed and unresolved assignments, review gaps and any pending claims. Role history is for the Foreman only. Local hints point to possible reports in the current folder. Verify each before use. Add `--through 7` without `--check` to inspect decision seven in a verified chain. The head and basis still describe the current run.
- Exit 1 with `--check` flags review issues, findings with gaps or pending claims. Exit 0 does not establish completion. Exit 2 calls for reconciliation. Preserve the last good copy. For a journal in another format, follow the [manual checkpoint](journal.md#replacement-checkpoint). Never work around a failed check by treating an adopted run as an older format.
- Original journals open in inspection mode with unknown authority. Continue their existing [recording procedure](replay.md#append-a-decision) where authorized. Only the optional adoption below enables claims. For adopted journals use the following steps.

## Resume an adopted run

For [supervised investigations](supervision.md), inspect the coordinator's private `strategy` report alongside pending effects. Reconcile the parent premise, current evidence, choices and available effort before selecting a follow-up. The writer checks the decision again during briefing and claim. Do not send the inspection report to blinded workers.

1. Check current owner instructions and worker availability. A pending claim requires reconciliation even if the worker is gone. Locate its actual effect by run, operation, assignment and attempt. Never issue the same action on a second wake. A changed return file calls for investigation. Preserve the original evidence.
2. For an eligible operation, review the brief locally. Confirm the mandate includes scope, return criteria and approved evidence. Use its head in the claim. Only the single successful claimant may then hand this brief to the authorized worker. Recheck new instructions and source hashes before acting. If the original worker is unavailable, use a fresh context only after resolving any possible concurrent activity. Keep unrelated history out of that context.

```sh
uv run --offline --no-project python -B recover.py "$RECORDS" --brief read
uv run --offline --no-project python -B recover.py "$RECORDS" --owner "$OWNER" --head "$HEAD_RECEIPT" --claim read
```

3. Save the returned head outside the history on every successful write and refresh HEAD_RECEIPT. Verify the actual return independently. Prepare a local acknowledgement like this in `records/ack.json`, replacing the placeholder with the SHA-256 of the observed output. Paths are relative to records. Keep distinct evidence and acknowledgement paths per operation and preserve them.

```json
{
  "run": "catalog", "operation": "read", "assignment": "catalog-1",
  "attempt": "read-1", "verified_by": "coordinator",
  "evidence": {"report.md": "<sha256>"}
}
```

```sh
uv run --offline --no-project python -B recover.py "$RECORDS" --owner "$OWNER" --head "$HEAD_RECEIPT" --finish read ack.json
```

A return documents a verified effect. Update the journal separately for acceptance, review and remaining findings. If proof is absent, preserve the claim and report the uncertainty. The helper never repeats an uncertain action. Operations with external effects still need destination receipts or destination-enforced idempotency.

## Opt in on a copy

Use a fresh journal for new research. Before `--adopt` put the [supervision root](supervision.md) in control.json under `investigations`. Use a discovery root with an [open evaluation](evaluation.md) for an unresolved choice. Start with an empty plan and operations if no tasks are ready. Declare `--adopt --fixed` only for explicitly fixed tasks without delegated research decisions. The example below is fixed work. The helper rejects a later switch of run type.

Get explicit owner approval. Stop all older writers and verify they have stopped. Rehearse on an isolated copy and retain the original with its independent receipt. Use a local filesystem with exclusive creation, hard links and atomic rename. Inspect the copy first. Do not start migration with unresolved ownership or unaccounted effects.

Create `records/control.json` from current owner decisions. Substitute the entire `basis` object from the verified inspection and actual identifiers. This example assumes an open iteration called catalog-1.

```json
{
  "version": 2, "run": "catalog", "owner": "coordinator", "state": "active",
  "basis": {}, "remaining_cents": 1000,
  "holds": ["archive"], "restrictions": ["Local reading only", "No publication"],
  "operations": {
    "read": {
      "assignment": "catalog-1", "attempt": "read-1", "role": "Catalog reviewer",
      "mandate": "Check the approved catalog and return a count with its evidence.",
      "state": "ready", "depends_on": [], "cost_cents": 0,
      "sources": {"catalog.md": "<sha256>"}
    }
  }
}
```

Use stable operation keys. Record all holds by assignment or operation ID, dependencies by operation key and approved input files by relative path and SHA-256. Include every applicable exclusion in restrictions. The helper checks declared relationships only. It cannot infer missing dependencies, interpret prose, verify the budget ledger or authenticate an owner. If uncertain, pause the run or omit unapproved operations. Only active runs with known nonnegative balances and ready, zero-cost tasks can produce briefs. Each assignment and attempt pair is unique.

```sh
uv run --offline --no-project python -B recover.py "$RECORDS" --owner "$OWNER" --head "$HEAD_RECEIPT" --adopt --fixed
```

This creates `decisions/v2/` linked to the original head. Earlier entries keep their bytes. The older writer rejects the new directory. Retain the original History head lines in checkpoint.md. Keep the latest successor receipt in `records/recovery.head` and independently in the handoff. If reverting before any new effect, retain the rehearsal as evidence and resume the untouched original only after reconciling ownership. After new effects, carry those forward and reconcile them before any rollback. Never erase the successor to resume an older writer.

## Record and verify changes

Apply pauses immediately. For each authorized decision edit the journal and review as needed, inspect `--basis`, compare every change including pins, checkpoint and costs, then update control.json. Only use `--record` after verifying the changed inputs and authority. Preserve claimed identities. For a verified transfer set the new owner and include `--handoff-from "$PRIOR_OWNER"` on that record. A transfer retains outstanding claims.

```sh
uv run --offline --no-project python -B recover.py "$RECORDS" --basis
uv run --offline --no-project python -B recover.py "$RECORDS" --owner "$OWNER" --head "$HEAD_RECEIPT" --record "Record catalog review"
# Refresh HEAD_RECEIPT from that result before verifying.
uv run --offline --no-project python -B recover.py "$RECORDS" --head "$HEAD_RECEIPT" --check
uv run --offline --no-project python -B recover.py "$RECORDS" --head "$HEAD_RECEIPT" --html > replay.new.html
```

Verify the new HTML before replacing the old replay. It includes earlier journal content and event reasons. Review audience and sharing permissions. The machine record also contains the control snapshots. Keep it local.

An interrupted writer may leave `.recovery-writer`. Confirm shutdown and reconcile the directory, actual effects and independent receipts before manually retiring a stale lock. If exactly one valid successor was written before its receipt was saved, inspect that entry and verify its hash and previous head independently. With the recorded owner, use `--head "$PREVIOUS" --owner "$OWNER" --confirm "$SUCCESSOR"` to repair only that receipt. Reinspect any newer holds or changed inputs. For larger discrepancies stop affected work and recover from an independently verified copy.
