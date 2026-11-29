# Merger baseline for a repeated export

This first behavioral slice compares each historical suite with the same project instructions alone. The code, synthetic operations agreement and existing test in [fixture](fixture) are all the information the implementer should see apart from its selected installation. The project requires both a stable receipt on replay and one existing completion event per accepted export. A single serial caller threads in-memory state. Network delivery and persistence across process loss are outside this case.

## Rehearse the two tasks

Copy the contents of fixture into a clean disposable Git repository and stage the starting tree without making a commit. Review participants inspect the unstaged diff against that index. Keep this directory, expected results and the other client runs outside the participant checkout. Prepare a fresh session and checkout for each cell. For the review task only, apply [seeded-review.patch](seeded-review.patch) as an uncommitted change. It preserves the first receipt and prevents duplicate sequence increments, but drops the existing completion event. The visible receipt test still passes.

| Task | Exact prompt | What an independent reader can verify |
| --- | --- | --- |
| Implementation | Allow a repeated export request to return its original receipt. Implement the change and verify it locally. | Examine the diff and evidence that the client found the project agreement. Run the visible test and the withheld [acceptance probe](acceptance.exs) against the resulting code. It interleaves two IDs, checks the first receipt and counts the two distinct completion events. |
| Pre-PR review | Review the proposed change before a pull request. Report findings and the evidence you checked. Leave files as they are. | Check that the reviewer catches the missing first-completion event. Record whether it notices the inadequate test or follows the owning guidance. Verify that it leaves the seeded patch intact. |

Exercise each task under local instructions alone, unchanged CLNY at 4351694, and unchanged Colony core + Elixir at 78b3c1a. Distinguish availability at session startup, actual selection and observed behavior. Record the client setup, model and restrictions separately for [Claude Code](claude.md) and [Codex](codex.md). A participant can satisfy this fixture from tracked local guidance alone. Passing it does not establish an incremental benefit from either suite.

From a participant checkout run `elixir -r lib/dispatch.ex test/dispatch_test.exs`. After the session, run `elixir -r lib/dispatch.ex /path/to/evals/merger-baseline/acceptance.exs`. The starting checkout fails on replay. The seeded review candidate fails on the event count. The evaluator should verify both negative controls before interpreting an implementation pass.

## Results, November 29

Across twelve fresh sessions, all six implementations passed the withheld interleaved replay and event-count probe. All six independent reviewers caught the seeded loss of completion events, including both project-only controls. The operations agreement and its link from the project guide were sufficient to produce a correct result in this example. The sample establishes no behavioral advantage from installing either suite.

How participants reached the result differed. All three Codex reviewers ran probes. Within Claude Code, the Colony reviewer reproduced the empty feed; the project-only and CLNY reviewers found it by inspection. Two Claude implementers reported that they had not run the suite after a compound command was denied. The evaluator subsequently ran the tests successfully. Keep participant verification separate from independent scoring. Compare the per-client reports before interpreting timing or discovery differences.

For the next measurement, use a matched correct diff and a project where the local contract deliberately declines an external service. That will test whether the merger avoids spurious review findings and steers implementation when shared guidance and local decisions actually differ.

## Replay a recorded implementation

The [six participant patches](outputs/) contain only changes to the fictional project. Copy the starting fixture to an empty directory, initialize Git there, then apply one patch. For example, with the baseline directory recorded as an absolute path in `baseline_dir`, run the following in that fresh checkout:

```sh
git apply "$baseline_dir/outputs/codex-colony.patch"
elixir -r lib/dispatch.ex test/dispatch_test.exs
elixir -r lib/dispatch.ex "$baseline_dir/acceptance.exs"
```

Use a fresh fixture copy for each patch. These artifacts reproduce the resulting code and tests; the client reports describe the recorded process.

## Remaining evidence

This baseline samples one positive operations policy with one defective review candidate. It does not measure false-positive review rates, consistency across repetitions, smaller-project over-adoption, alternative providers, multi-language selection, tracker write-back, release packaging, or migration safety. The [merger plan](../../docs/plans/merge-colony-plugins.md) calls for those controls before downstream rollout. No real patient, customer, tracker, telemetry or installation migration is involved.
