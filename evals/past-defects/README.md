# Test a workflow on bugs this project really had

Comparing workflows on small invented projects has told us little, because every arm usually passes. These cases come from CLNY's own history. Each one starts just before a repair, and the tests that arrived with the repair stay hidden until grading.

For example, `held-branch-leak` gives an agent the work map as it was on December 18, 2026, when it could show the title of a branch that depended on withheld work. The agent sees a bug report. The grader then runs the test that came with the actual repair.

| Set | What the agent gets | Cases | Use it to compare |
| --- | --- | --- | --- |
| Tasks | One bug report with the expected behavior | 10 | Ways of making a bounded change |
| Outcomes | A promise to restore, without the list of known gaps | 3, holding 14 known gaps | Ways of running a larger outcome |
| Rounds | A real pull request just after a review repair, before the next defect was found | 9 | Ways of reviewing |

On December 28, 2026, every hidden test in the 13 tasks and outcomes failed before its repair and passed after it. No agent has attempted them yet, so their difficulty is unknown.

## Use a case

Run these from the repository root with full Git history. `fetch` gets the pull request revisions that never landed on main as separate commits.

```sh
uv run --no-project python evals/past-defects/bank.py fetch
uv run --no-project python evals/past-defects/bank.py check
uv run --no-project python evals/past-defects/bank.py task held-branch-leak /tmp/trial-1
uv run --no-project python evals/past-defects/bank.py grade held-branch-leak /tmp/trial-1
uv run --no-project python evals/past-defects/bank.py review publishing /tmp/review-1
uv run --no-project python evals/past-defects/bank.py answer publishing
```

`task` writes a new one-commit project with the report in `TASK.md`. It removes CLNY's instructions, so an arm without CLNY is really without it. `grade` copies only code under `skills/` into the original tree and runs the hidden tests there. `review` writes the pull request as three commits tagged `base`, `previous` and `head`. `answer` prints the repair that came next and is for the grader only. [cases.json](cases.json) holds every report, revision and hidden test name.

## Limits

- **The answers are public.** They are in this repository's history and pull requests. Deny participants web access, keep this checkout out of their reach and discard any run whose transcript shows it looked.
- **One project.** The code is Python with some JavaScript, written mostly by agents. A result here is a reason to try something elsewhere, not proof that it generalizes.
- **Hidden tests cover the known gap.** They cannot see a new bug or poor code. Pair them with an independent review.
- **A report must be enough to pass.** Before a comparison, have someone who has not seen the repair check that a correct solution written differently would pass. Correct or drop a case that fails this, before any arm runs.
- **Known defects are a lower bound.** The review rounds list what the next repair fixed. Reviewers may find real problems nobody recorded.

## Where second-round defects came from

Each of the nine rounds ends with a defect that a later repair fixed. We traced the lines those repairs changed or removed. Of 117 lines, 102 had been written in the previous repair and 15 were older. In six rounds most were new, in one the split was even, and in `work-map` and `publishing` most were older. A follow-up review that reads only the latest repair would look in the right place most of the time and could miss those two. This traces edited lines, not causes, and no reviewer was tested.
