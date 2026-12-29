# Follow one investigation in a local issue map

Start with the [public issue reader](summaries.md). Use a private working directory. From the repository root, generate a snapshot and open the resulting HTML in a browser. For refreshes, replace the same file only after the new read succeeds, then reload the tab.

```sh
umask 077
out=$(mktemp -d)
uv run --no-project python -m evals.brood.issue_map > "$out/next.html" &&
  mv "$out/next.html" "$out/map.html"
printf '%s\n' "$out/map.html"
```

Repeat the last two commands with the same output directory to refresh. The [renderer](issue_map.py) embeds the filtered data in [the page](tree.html). The page does not fetch updates in the background. No private project, execution journal or credentials belong in this file.

## Find a decision

1. Read the root result, uncertainty and next decision. Check the snapshot time and the date of the evidence. Open the newest verified owner decision to see the scope of integration approval.
2. Expand the execution branch and select the assignment check. Look for the worker’s second card and the resulting change. Open **All reviewed sources** and choose the claim trial. A newer report is linked separately when available. Follow the evidence on GitHub before acting on an earlier review.
3. Use the links above a result to return to an ancestor. Copy **Link to this view** to revisit the selected branch in this local file. Selection and open branches use stable IDs. A moved selection opens under its current parent. A missing selection returns to the root. Without browser storage the URL can still restore the selected path.
4. Tab to an issue. Up and Down move between visible rows. Right opens a branch or visits its first child. Left closes an open branch or moves to its parent. Home and End move to the first and last visible rows. Enter selects a focused issue.

Each row ends with the GitHub issue number. Expand **What each status means** for the labels in this snapshot, or select a task to read its explanation. **Merged for testing** means the code reached the integration branch. **Findings available** means someone reported results and acceptance is still open. **Not ready** identifies a failed requirement. **Paused by owner** requires a verified decision. GitHub records open or closed separately.

For example, select [How Colony checks which GitHub issue an agent may work on (#70)](https://github.com/jeffdeville/clny-skills/issues/70). Follow the contract, the worked example and the two code links from the finding. The page hides those shortcuts when the issue or its scope needs another review.

The reader presents reviewed status alongside observed GitHub state. A waiting or historical report alone cannot establish a hold. The held survey is marked from its verified decision. Read the linked record when scope is uncertain. Incomplete trees can omit unverified paths. Never infer acceptance from closed counts.

## Verify a refresh

Keep the root selected, use Down to focus its first child without selecting it and reload. The first child should retain focus and the root should still supply the detail. A new direct link should take precedence.

Use `uv run --no-project python -m unittest discover -s evals/foreman -p 'test_issue*.py'` for the data, source and rendering checks. For a browser check, open two siblings, collapse one, select a nested issue and reload. Repeat at 360 pixels wide. Replace the snapshot in place with a synthetic move, a reopen and a missing selection. Check the current path, focus, selection count and evidence warning after each reload. Test with storage disabled, an empty root and a missing authority record.

[The first reader check](https://github.com/jeffdeville/clny-skills/issues/75#issuecomment-8194713668) exposed two problems. The earlier view offered numbered sources and could not explain what happened after the native assignment test. This revision uses descriptive headings and updates the reviewed evidence. Later GitHub changes still require a fresh interpretation. The comparison used agents and different interfaces. It does not measure human reading speed.
