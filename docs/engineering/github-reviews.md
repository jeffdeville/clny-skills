# Who reviewed this pull request?

Open **Actions → GitHub review activity** and choose the latest run for the PR. The summary separates outstanding requests, reviews and drafts, open conversations and the history of requests and removals. Open **observe** to see the observation time and the commit GitHub records for each review. If GitHub no longer identifies a commit, the report says so. When main lacks the reader, **availability** explains why **observe** was skipped. A successful availability check only confirms the lookup ran. No activity report gives permission to merge.

For example, a reviewer can approve an early commit and receive another request after a fix. Both entries matter. A comment in the general PR discussion never counts as a review. GitHub can list replies on code as commented reviews, including replies from the author. A removed request leaves no evidence by itself that the reviewer finished. An outdated inline discussion can remain open.

## Refresh the observation

The [workflow](../../.github/workflows/review-activity.yml) reads a public PR on GitHub when it opens against main, changes revision, receives or loses a request, or a review changes. It uses read permissions and checks out the reader from main. Its first run before the reader lands can only report that the reader is absent. Treat event summaries as advisory. A proposed workflow can change how a job runs.

A new base commit, a thread resolution or a missed event can leave an older summary behind. From Actions, run the workflow on main with the PR number. For a separate check from a trusted checkout with the GitHub CLI signed in, use the following command.

```sh
uv run --no-project python -m scripts.github_reviews OWNER/REPO 123
```

Add `--json` for the project, PR and commit references, visible request events, current requests, review IDs, links, authors, reported states and thread resolution flags. Treat reviewer identities as project data. Keep local exports private. The reader requests no review bodies and makes no GitHub writes.

The [reader](../../scripts/github_reviews.py) compares two full reads with up to 200 pages per list. It keeps the timeline unfiltered. GitHub reports `filteredCount` after cursor filtering and `pageCount` after page slicing. The reader validates those counts on every page in both reads and compares the page evidence before retaining request events.

Exit 0 means both reads matched and the expected visible population was collected. JSON reports `visibleComplete` and the initial `filteredCount`, which is the expected visible population. `visibleCount` counts collected timeline entries before event filtering. `retainedCount` counts retained request events. `totalCount` is GitHub's overall count. Any gap between collected and overall counts keeps `complete=false`. The summary warns of incomplete request history and shows actual, expected visible and overall counts, including on exit 0. Missing contents are unknown.

Callers must no longer interpret exit 0 as complete request history. A matching collection of seven visible entries out of eight overall now exits 0 with `visibleComplete=true` and `complete=false`. Exit 2 means the visible collection is short. The other lists remain available. A red **observe** job can still have a partial report. Exit 1 means no usable report because evidence is malformed, contradictory, changed or inaccessible. Errors in other lists still exit 1. Refresh if the discussion changed during collection. Check repository access and spelling if the failure persists. This reader needs a visible target branch, so it cannot report on a deleted target. Matching reads still cannot detect every omitted event. Provider reviews remain separate mandatory checks. No exit code authorizes a merge.

## What still needs verification

A GitHub actor identifies who posted a review. One App can represent several specialists. The project must separately establish who was expected, which provider actually ran each assignment and whether the reviewer saw the correct comparison. A review of the current head can predate a change to the target or requirements. [Check the comparison](review-comparison.md) and preserve the separate provider and owner checks. Neither this command nor its Actions summary enforces them.

The [tests](../../evals/foreman/test_github_reviews.py) cover repeated requests, omitted events, outdated conversations, inaccessible records and a changed base at the same head.
