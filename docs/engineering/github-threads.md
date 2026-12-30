# Can the work map account for every comment?

An owner corrects a decision early in a long discussion. The newest page looks familiar, but the old text has changed. A reader needs to know which decision still applies.

The [public GitHub reader](../../scripts/github_threads.py) retrieves the full discussion twice and compares the results. The supervisor can run it without starting a Foreman. It works with an explicit list of public issues in one repository on github.com. It has no tracker or publishing writes.

## Check a discussion

From the repository root with an authenticated GitHub CLI and uv, run the following command. Substitute the exact repository name and issue numbers you want to check.

```sh
uv run --no-project python scripts/github_threads.py jeffdeville/clny-skills 65 67
```

On success the command prints issue and comment counts. It leaves the map unchanged. On failure it exits with status 1 and a short message. Check access, repository spelling and whether all the comments and direct children are visible. A thread that changed during a read may be ready on the next attempt. Never publish a partial result or advance the last successful observation time after a failure.

## Refresh a reviewed map

Use the [local map command](issue-map.md) for a complete issue tree with approved explanations. The lower-level example below is for maintainers building other views.

In a trusted local supervisor, replace the first-page query with the following call. Supply every issue in the approved inventory, including closed work. Verify that the selected repository is public and within the project’s disclosure agreement before reading.

```python
from scripts.github_threads import Hold, read_threads

try:
    reply = read_threads(repository="jeffdeville/clny-skills", numbers=(65, 67))
except Hold:
    # Leave the previous page and its original observation time in place.
    raise
```

The example selects just two issues. The complete map needs the whole inventory. Within `reply["data"]["repository"]`, each issue uses its number prefixed by `i`. For example, `i65` contains the original issue fields and all comments under `comments["nodes"]` in source order. The parent and direct child references contain only their ID and URL. The supervisor must still check the root, reciprocal ancestry, any missing issues, and whether instructions and holds apply.

Keep this response private. Even a public discussion can include material that should never reach a report. Treat source text as evidence. Verify the reviewed issue fields and exact ordered comment prefix against the original review digest. Withhold the affected summary if a reviewed source changed. Mark new activity for review and check dependent decisions before relying on them. Never recreate a review digest just to clear a disagreement. Render approved fields and evidence links only. Verify publication and the viewer separately.

## What two reads establish

Each pass requests up to 12 issues at a time, then follows each longer discussion in pages of up to 50 comments. The reader stops on incomplete data, a repeated cursor, a hidden comment, a conflicting identity or disagreement between the two passes. It allows up to 200 pages per discussion per pass and 100 direct children per issue. It stops if another page would be needed beyond those limits. Each GitHub CLI call has a 45-second timeout.

The result records two matching observations. A change can still occur between requests or after the final observation. Show when the evidence was read. An old map cannot know that its next upload failed.

A first-page limit failed at 52 comments. [Reusing earlier text](https://github.com/jeffdeville/clny-skills/issues/127#issuecomment-8210789821) saved transfer in a local example but missed simulated edits. [The reporting lead chose complete reads](https://github.com/jeffdeville/clny-skills/issues/67#issuecomment-8210824581). Reconsider reuse if a reliable way to verify unchanged content becomes available.

Run the [offline checks](../../evals/foreman/test_github_threads.py) with `uv run --no-project python -m unittest evals.foreman.test_github_threads`. They cover interrupted and changing replies, pagination and the command’s output boundary. They do not start an agent or publish a map.
