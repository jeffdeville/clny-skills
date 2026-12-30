# Start one supervised Brood assignment

Suppose another project wants an investigator to compare two public designs. The project has already approved the question, worker, tools and cost. The [launcher](../../scripts/brood_launch.py) starts one fresh, tool-free Codex subscription turn through [Brood](../../scripts/brood_turn.exs). A supervisor still decides whether to use the answer and releases the reservation only after checking the process and costs.

The launcher ships in this repository. It can run from a trusted checkout alongside another project. It does not install a watcher, grant access to project files or run a queue.

## Try it without a subscription

Use Python 3.10 or later on a POSIX host. From the repository root run

```sh
uv run --no-project python -m unittest evals.foreman.test_brood_launch
```

These [process tests](../../evals/foreman/test_brood_launch.py) use a disposable executable in place of Elixir. One loses confirmation after the worker starts. Reopening the supervisor record must block both a second worker on the same issue and a second assignment for that worker.

For [the driver check](../../evals/foreman/test_brood_driver.py), use a trusted, separately built [Brood checkout](https://github.com/dextermiguel/brood/tree/3b9c2f7f818fe00e18b3a68e18c2c120fdfc582a/server). Put the actual Elixir and Erlang bin directories on an absolute PATH. Set `CLNY_BROOD_BUILD` to the absolute path of its `server/_build/test/lib` directory containing compiled brood_server, jason and telemetry. Run

```sh
uv run --no-project python -m unittest evals.foreman.test_brood_driver
```

This exercises the real driver with a stand-in Codex executable. It checks the exact delivered question, refuses API-key login, catches truncation and holds an answer with missing usage. Without the build variable this check skips.

## What the project supplies

1. Follow [the admission rules](supervised-admission.md#before-starting-a-process). Independently verify the owner’s instructions, complete issue path, authorization, allocation and approved public or private content. Choose one attempt and record the opportunity, intended provider and expected parent report before starting. A tracker edit alone grants nothing.
2. Verify and protect the installed binaries, code, paths and confinement for the entire run. Use the pinned Brood revision above. The digest binds the settings and entry script. It cannot detect replacement of installed dependencies at the same paths. Never build commands from issue text. Use a trusted dedicated environment or a supervisor-provided sandbox command prefix. Keep the worker away from the supervisor's database, authority source, other projects and credentials. A separate working directory alone provides no such isolation.
3. Supply a new absolute, canonical directory owned by the supervisor with mode 0700. Inside it create only a private `codex` directory with mode 0700 for an isolated, authorized subscription login. Keep this area outside all supervisor records. Never copy credentials into a ticket, log or repository. Brood needs a trusted shell, scratch files, a temporary loopback listener and access to the subscription. Brood removes the directory it uses for its turn. Never point it at existing work.
4. From trusted project configuration construct the request, then have the authorizing party check its digest and exact grant. Keep an independent current authorization file private, atomically replaced or withdrawn by the local supervisor on any change. Fail closed on missing, stale or uncertain information.

Serialize local authority changes with launch. For example, have every cooperating local writer take the same project lock as the caller of `launch`, in that order, before changing the authority file or issuing local controls. Release it as soon as `launch` returns or raises. Keep network requests and waiting outside the lock. The final local check immediately before process creation is the cutoff. A withdrawal or expiry after that point can leave work in flight. Record when it was requested and observed, then check the process separately.

The example uses an already isolated host and absolute paths supplied by the supervisor. Replace the sample question and project identifiers with the authorized ones. The model and effort describe what the driver requests. Independently confirm the actual provider and client before relying on the result.

```python
import json
import os
from pathlib import Path
import time

from scripts.assignment_admission import Admission, Grant
from scripts.brood_launch import Installation, Turn, launch

build = Path(os.environ["CLNY_BROOD_BUILD"])
runtime = Installation(
    elixir=os.environ["SUPERVISED_ELIXIR"],
    codex=os.environ["SUPERVISED_CODEX"],
    ebins=tuple(str(build / lib / "ebin") for lib in ("brood_server", "jason", "telemetry")),
    path=os.environ["SUPERVISED_PATH"],
)
turn = Turn(
    installation=runtime, workspace=Path(os.environ["FRESH_WORKSPACE"]),
    instructions="Use the supplied text only.", model=os.environ["APPROVED_MODEL"],
    effort="medium", prompt="Compare a local report with a hosted one for offline readers.",
)
# The project approves the digest of this turn before supplying the grant.
packet = turn.digest()
records = Path(os.environ["SUPERVISOR_RECORDS"])
store = Admission(records, project="example/tools", run="delivery", root=10)
grant = Grant.from_record(json.loads((records / "approved.json").read_bytes()))

def current():
    authority = json.loads((records / "current.json").read_bytes())
    if time.time() < authority["expires"]:
        return Grant.from_record(authority["grant"])
    return None

running = launch(admission=store, grant=grant, current=current, turn=turn)
answer = running.candidate(timeout=180)
```

Initialize a new store once using `Admission.create` with the same arguments. Reopen that same store on every later call. The approved JSON contains `project`, `run`, `path` (for example `[[10, "root-v1"], [15, "design-v2"]]`), `worker`, `attempt` and `packet` (the approved digest). The current file contains a grant and a Unix expiry time in seconds. Only use this example when a trusted local authority maintains that file independently and can keep it current. Copying the request into both files defeats the check.

## If the call stops or the answer arrives late

Every attempt has a private directory listed by `store.inspect()`. Keep it private even on failure. `launch.json` links the attempt, workspace and random identifier before process creation. `process.json` records the local PID afterward. The reply may contain sensitive content. The echoed identifier correlates the answer to this launch. It cannot establish which client ran or whether every process stopped.

If the process started but recording failed, `Unconfirmed.running` provides the observed handle when available. A timeout raises `Hold` and leaves the process under supervision. Inspect the process group and descendants. After interruption, check independent evidence of process lifetime, effects, usage and any late answer. Missing files, an exit code or a PID alone cannot prove a non-start. Never launch again to recover a lost reply.

Keep the reservation while anything is uncertain. The returned `brood_usage` contains Brood’s normalized input, cached input and output counts. [Brood can substitute zero or another count for a missing field](https://github.com/dextermiguel/brood/blob/3b9c2f7f818fe00e18b3a68e18c2c120fdfc582a/server/lib/brood/server/provider/usage.ex#L93-L113). A displayed zero may mean the cache count was absent. Keep `verified_usage` unknown until you corroborate the original measurements independently. Retain the reported duration in milliseconds. Mark unavailable costs and client retries unknown. One launch cannot guarantee one billed request. Check permission and [whether the parent can use the report](child-delivery.md) again before acting. Follow [settlement and recovery](supervised-admission.md#if-the-reply-disappears) and the project’s retention rules for all scratch files and records.

## Why use the driver directly?

The [ordinary CLI](https://github.com/dextermiguel/brood/blob/3b9c2f7f818fe00e18b3a68e18c2c120fdfc582a/client/cmd/brood/exec.go) is easier to install, but a conversation can [retry after an error](https://github.com/dextermiguel/brood/blob/3b9c2f7f818fe00e18b3a68e18c2c120fdfc582a/server/lib/brood/server/conversation.ex#L2093-L2160) independently of tool permissions. This adapter requests a single ephemeral turn without a standing conversation. That choice costs us a dependency on Brood’s internal interface. Recheck the driver before changing revisions and prefer an upstream command if it offers the same controls.

## Recover an answer after the monitor stops

If a worker finishes while its monitor is down, the next supervisor can read the saved answer without starting the worker again. At launch, save the approved assignment and the returned `running.native` and PID in a separate private journal. Keep independent process and answer receipts when available. Without a trustworthy record of the launch identity, keep the assignment on hold.

Reopen the original [assignment store](supervised-admission.md) and recover the exact approval from that journal.

```python
from scripts.brood_launch import inspect_reply

candidate = inspect_reply(admission=store, grant=approved, native=saved_native)
```

The [reader](../../scripts/brood_launch.py) checks the recorded launch, PID file and bounded reply. A later settlement can fill in an identifier, so the reader also requires evidence that the original launch was recorded. It returns private text, the file digest, recorded PID and reported counts. Exit status and verified usage remain unknown. A paused or replaced assignment can still be inspected. Inspection never settles a reservation, grants permission or calls the lead. On missing, inconsistent or incomplete evidence, reconcile manually.

### Give the lead a summary once

First verify the process stopped, reconcile effects and cost, check the answer against independent evidence and record the settlement. If a person already relayed the answer or another process might have acted on it, investigate that response instead. Keep the original parent database.

For a current, finished child with one reply and no other delivery route, the [supervised handoff](../../scripts/supervised_reply.py) can prepare the lead's input.

1. Approve a private `Approval` record and save its `fingerprint()` separately in the trusted journal. Include the original grant, independent native ID and PID, SHA-256 of the exact reply file, numeric attempt assigned before launch, recipient, exact settlement cost and completion time (use `unknown` if unavailable). Use a disclosure-approved [finished report](child-delivery.md) as the summary. Preserve contrary evidence and unresolved work. Check that the lead may see the cost and digest too.
2. Rebuild `prepare(admission=store, approval=record, approved_fingerprint=saved_pin, no_outside_response=checked)` from trusted records on every clearance check. Only set `checked` to true after verifying that no other route has answered or may still answer. Keep the original pin through restarts. A fingerprint compares records. It cannot authenticate who approved them.
3. Include the returned assignment, report, delivery and launch alongside all other due work in the [current reports check](child-delivery.md#which-answers-can-the-lead-still-use). Use `wake_with_exits` with fresh authorization, disclosure and history checks. The lead sees a labelled supervisor summary and the answer digest. The matching report and delivery describe one interpretation. Neither proves that Brood sent a message. A changed summary for the same attempt conflicts with the old decision.
4. If the lead's acknowledgement disappears, [recover the reserved decision](parent-returns.md) and confirm independent tracker readback before proceeding. Never repeat the call to find out whether it worked.

### Wake a parent from independently approved finished replies

Use `wake_finished` for the supervised finished-only route. It rebuilds the complete window on every authorization check and delegates reservation, history validation and decision recording to `wake_with_exits`. Every recorded direct child of the parent must have an independent approval. The check includes old revisions and moved ancestor paths before checking staleness. All supplied grants must share the exact parent lineage and recipient. The parent revision comes from that lineage. Distinct children may include covered replies and fresh replies together.

Coordinate one parent writer and additions to the due set for the entire call, not controls. Never delay a pause. Pauses, replacements, revocation, withdrawal and invalidation must remain immediately available across a slow lead, without acquiring this coordination. Approval invalidation must not wait either. Keep grant paths as ordered issue and revision pairs when serializing private records. Restore grants with `Grant.from_record`. Preserve reply order across reads. Do not run parallel callers or automatically retry a held call.

On every invocation, `read_approval` must independently reread local approvals, original pins, reviewed prior decisions, current permission and exclusive ownership of the response route. Review all sources for omitted work, unknown external action, disclosures, costs and remaining obligations. Unknown external action requires a hold. Keep approvals and raw replies private. Approve disclosure of summaries, contrary evidence, cost and reply digests. A matching record supplies local consistency proof only. The supervisor remains responsible for authenticating approval and checking external effects.

If the first assignment changes while Colony reads the second reply, the lead must not receive the old report. After preparing all replies, Colony checks the direct children again before rereading the complete approval. It then checks the control version and pause state without waiting for a database lock. Contention here means `Hold`, even if an unrelated launch owns the lock. Colony repeats these checks after acquiring the parent write lock to record a decision. A withdrawal observed there leaves the batch reserved. Recover the privately saved answer under supervision.

Approval and controls have separate cutoffs. Permission can change after the final supervisor read, and controls can change after the final control check. The two stores cannot commit together. Keep additions to this parent’s assignments serialized, keep settled replies immutable and reconcile any later changes before acting on the result.

Prepare the reviewed history digest and control version outside the call. The callback must verify their current local authorization on each read. It must perform no network requests or parent-store calls because it also runs under the parent lock. Preserve exact evidence and obligations. Recheck current authority at the last local cutoff before any effect, including reservation, lead dispatch, decision recording and separately supervised follow-up. An observed authorization change holds the operation. An effect may already be in flight when permission changes. This check grants no authority to run in the background. Record requested and observed changes, retain the reservation and reconcile any privately saved response and external effects without repeating the lead call. Recovery requires current authorization and independent readback.

```python
from scripts.supervised_reply import ApprovedReply, FinishedBatch, wake_finished

# These project callbacks read independently maintained private local records.
def read_approval():
    review = reread_local_supervisor_review()
    review.require_current_permission_and_exclusive_route()
    return FinishedBatch(
        scope=review.scope,
        replies=tuple(ApprovedReply(
            approval=item.original_approval,
            approved_fingerprint=item.original_pin,
            no_outside_response=item.checked_no_outside_response,
        ) for item in review.finished_replies),
        obligations=review.obligations,
        history=review.reviewed_history,
        control_version=review.control_version,
        evidence=review.evidence,
        previous=review.reviewed_decisions,
    )

# Coordinate one parent writer and due-set additions for this entire call.
# Never block controls or authority invalidation, even while the lead waits.
# The lead callback saves its answer privately and dispatches no follow-up.
result = wake_finished(
    admission=store, store=parent_store,
    read_approval=read_approval, decide=save_lead_response_privately,
)
```

The local review callbacks in this example are project-supplied supervision. They must raise on missing or uncertain authorization. The lead callback must save its response privately and perform no follow-up dispatch. `decided` means the parent decision was saved. Independent tracker readback and `ParentReturns.confirm` remain required. `covered` requires unchanged reviewed history and fresh authorization. A lost acknowledgement requires reconciliation of the existing reservation.

This route holds stale, unfinished, repeated-child, repeated-worker, omitted or ambiguous work and histories requiring handovers or exclusions. It provides no fallback, scheduler, new permissions or storage format. Existing manual exclusion review remains separately supervised. Repeated local reply inspection adds I/O cost. Record review time, manual relays, worker costs, completion, receipt and decision times, missed wakes and stale work. The stand-in tests provide local evidence. Real-worker and unattended recovery remain separate verification work.

### Keep an unaffected sibling moving

If one branch changed while the supervisor was down, the parent still needs an account of what was set aside. For a verified obsolete child with an original approval, rebuild its private record with `for_exclusion_only=True`. This requires a stale assignment. A project pause blocks both paths. Keep the returned launch unmodified and include all due records in the window. Supply the exact obsolete return from `collect` in `Clearance.excluded` and an approved explanation in `Clearance.exclusions`. The [parent check](child-delivery.md#which-answers-can-the-lead-still-use) verifies the exclusion and shows the lead only the explanation alongside current work. Missing approval, uncertainty about a prior response or a mismatch requires manual reconciliation. Never omit the branch or reuse that answer on this route.

The [restart tests](../../evals/foreman/test_supervised_reply.py) use a substitute worker and simulated tracker readback. Run them with `uv run --no-project python -m unittest evals.foreman.test_supervised_reply`. Supervisors still supply the evidence, approve summaries and verify external effects.
