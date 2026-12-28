# Test a workflow on bugs this project really had

Comparing workflows on small invented projects has told us little, because every approach usually passes. These cases come from CLNY's own history. Each one starts just before a repair, and the tests that arrived with the repair stay hidden until grading.

For example, `held-branch-leak` gives an agent the work map as it was on December 18, 2026, when it could show the title of a branch that depended on withheld work. The agent sees a bug report. The grader then runs the test that came with the actual repair.

| Set | What the agent gets | Cases | Use it to compare |
| --- | --- | --- | --- |
| Tasks | One bug report with the expected behavior | 9 | Ways of making a bounded change |
| Outcome | A promise to restore, without the list of known gaps | 1, hiding 9 known gaps | Ways of running a larger outcome |
| Rounds | A real pull request at a point where a later commit repaired a defect | 8, from 7 pull requests | Ways of reviewing |

On December 28, 2026, every hidden test in the 10 tasks and outcomes failed before its repair and passed after it. No agent has attempted them yet, so their difficulty is unknown.

## Use a case

Run these from the repository root with full Git history. `fetch` gets the pull request revisions that never landed on main as separate commits.

```sh
uv run --no-project python evals/past-defects/bank.py fetch
uv run --no-project python evals/past-defects/bank.py check
uv run --no-project python evals/past-defects/bank.py task held-branch-leak /tmp/trial-1
uv run --no-project python evals/past-defects/bank.py grade held-branch-leak /tmp/trial-1
uv run --no-project python evals/past-defects/bank.py plugin /tmp/clny-trial
uv run --no-project python evals/past-defects/bank.py review work-map /tmp/review-1
uv run --no-project python evals/past-defects/bank.py answer work-map
```

`task` writes a new one-commit project with the report in `TASK.md`. It removes CLNY's instructions, so an arm without CLNY is really without it. `grade` copies only code under `skills/` into the original tree and runs the hidden tests there. `plugin` writes the 0.24.0 skills for a trial that uses CLNY. `review` writes the pull request as three commits tagged `base`, `previous` and `head`, and prints a neutral purpose to give the reviewer. `answer` prints the repair that came next and is for the grader only. [cases.json](cases.json) holds every report, revision and hidden test name.

## Keep the answers out of the CLNY plugin

The code under test is part of CLNY, so an installed copy contains the repairs. Never use the normal plugin in a trial. `plugin` leaves out the three skills that hold the repaired code for the nine tasks and most rounds. Use `plugin DIR full` only for the outcome, whose code has never shipped. Start each participant without the user's own plugins.

## Limits

- **The answers are public.** They are in this repository's history and pull requests. Deny participants web access, keep this checkout out of their reach and discard any run whose transcript shows it looked.
- **One project.** The code is Python with some JavaScript, written mostly by agents. A result here is a reason to try something elsewhere, not proof that it generalizes.
- **Hidden tests cover the known gap.** They cannot see a new bug or poor code. Pair them with an independent review.
- **No project guidance.** Removing CLNY's instructions also removes the guidance its workflows would normally read. The cases show CLNY in a project that has not been configured.
- **A task's report must be enough to pass.** Before a comparison, have someone who has not seen the repair check that a correct solution written differently would pass. Correct or drop a case that fails this, before any arm runs.
- **Known defects are a lower bound.** The review rounds list what the next repair fixed. Reviewers may find real problems nobody recorded.
