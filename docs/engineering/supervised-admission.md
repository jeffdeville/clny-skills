# What to do when a worker might already have started

If an agent loses the reply to a launch, another attempt could run the same job twice. The [supervised launch helper](../../scripts/assignment_admission.py) reserves both the worker and the GitHub issue before the call. A missing reply keeps both busy. A lead can keep its own issue while other workers take sub-issues.

This is a Python library for a trusted local supervisor. It does not listen to GitHub, run a scheduler or grant permission to apply an answer. See the [executable examples](../../evals/foreman/test_assignment_admission.py).

For a tool-free Codex assignment, [start one supervised Brood turn](brood-launch.md) with the project’s own permission check.

## Before starting a process

1. Establish one cooperating supervisor population for all overlapping issues and workers. Use one private local POSIX directory with a canonical absolute path, mode 0700, outside the repository and worker access. Call `Admission.create` once with the repository, run and root issue. Reopen that exact store with `Admission`. A missing, copied or damaged store requires investigation. A second store cannot see the first one's reservations. Same-user processes and the filesystem must be trusted.
2. Independently verify the current owner mandate, GitHub repository and complete issue path. If a tracker write lost its reply, find the unique matching issue, check its parent, criteria and authorization and reconcile any uncertainty before proceeding. Allocate resources across concurrent commitments. Bind each path revision to its scope, permissions, execution parent and allocation. Issue a unique attempt for one worker and exact packet digest.
3. Pass that `Grant` to `dispatch`. Supply a fast local `current()` that checks a separately maintained, up-to-date source and returns the exact grant or no authorization. Hold on any gap. Never echo the request as verification. The supervisor checks before reservation, again after commit and once more while excluding local control changes through process creation.
4. The `spawn` callback starts at most one process, using fresh isolated state and a unique identity that the runner can corroborate later. Use the supplied private attempt directory for supervisor records. Keep the worker isolated from the store. For Brood, use manual execution with no automatic retries, no reused agent ID and only approved tools. Return the launch identity immediately. Wait for results outside the callback. Never perform network lookups under the lock.

## If the reply disappears

Read `inspect()` after restart. Recover the original assignment with `Grant.from_record(row["grant"])` from the matching attempt. A missing native identity can mean either a crash before launch or a crash after launch. Never replay a consumed attempt. Check independent runner records and verify that the original caller can no longer launch, the worker has stopped and all effects and charges have been reconciled. If uncertain, leave the reservation in place. Timeouts cannot settle it. A busy database can interrupt a second check after reservation but before launch. Treat that case as uncertain until you can prove the callback never ran.

Call `settle` with the exact assignment, verified native identity, outcome (`finished`, `failed`, `cancelled` or `not_started`), evidence and cost. Supply `stopped=True` and `reconciled=True` only after verification. Mark unavailable measurements as unknown. Only a verified non-start can omit the native identity. Use a fresh authorized attempt for any later retry. The library records the supervisor's assertions. It cannot verify them.

## If the owner changes direction

Use `control(expected=version, action=action, requested=utc_time, evidence=authority)` with the version from `inspect()` and action `pause`, `release` or `replace`. Confirm the committed event before reporting success. A conflict or busy database requires checking current state again. Report request time, supervisor observation and runner observation separately.

- A root pause blocks new starts here until an authorized release. Even a pause followed by release invalidates earlier reservations for launch. An already started Brood process may still begin inference. Check the runner separately for that and for actual cancellation. After release, `prior_generation_only` on a stale attempt means its launch generation is older and every path revision still matches locally. Follow [the separate review for reusing an answer](child-delivery.md#reconsider-an-answer-after-a-pause) before relying on it.
- The first reservation fixes each issue revision on its path. Before starting work under a changed branch, pass its `issue` and fresh `revision` to `replace`. When the root changes, immediately pause the old run and confirm the pause before settling late work. Never release that run. Reconcile its assignments and retire it before opening a new run. Flag any results that arrived before local observation against the owner’s request time in the supervisor record. The old branch and descendants become stale. A sibling can continue. Keep accounting for late results and settle their reservations before reassigning their slots.
- Use [the supervised report check](child-delivery.md#which-answers-can-the-lead-still-use) to check current permission again before using any child result. Use the settled event to identify work that was already stale when accounted for. The current stale flag can change even for work completed earlier. Keep later price updates and denied attempts in the supervisor’s private [feature evidence record](https://github.com/jeffdeville/clny-skills/issues/83) keyed by project, run and attempt. An unflagged answer can still be obsolete if the tracker changed elsewhere.

The recovery contract covers process exits. After power loss, storage faults or a reused runner identity, suspend dispatch and reconcile all potentially affected work from independent runner records. A bare process ID can be reused. Pair it with a unique attempt and independently verified process lifetime.

Use a new store for new work with this draft. A store from the earlier draft lacks revision pins. Reconcile it with the original code before retiring it.

Run `uv run --no-project python -m unittest evals.foreman.test_assignment_admission` from the repository root. These checks use local processes and disposable effects. They do not establish unattended Brood recovery.
