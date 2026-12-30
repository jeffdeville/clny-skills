# Follow a GitHub project from a local file

An owner changes a decision near the beginning of a 52-comment discussion. The last page still looks familiar. On the next successful refresh the map hides the old conclusion and marks the issue and dependent conclusions for review. A sibling with independent evidence can stay visible. If GitHub cannot supply the whole discussion, the command keeps the previous page and its original deadline.

This [command](../../scripts/issue_map.py) builds one [offline HTML page](../../scripts/issue_map.html) from public issues in one repository. It works without a Foreman. It reads GitHub and replaces a local file. It never updates a ticket, starts an agent or uploads the page.

## Prepare the review

Use an authenticated GitHub CLI and uv from the repository root. Choose a public project within your disclosure agreement. Work in a trusted private directory with a single writer and a dedicated output file. The example assumes a parentless root 10 with children 11 and 12 and no other descendants. Substitute your repository, root and **every** descendant, including closed work.

```sh
umask 077
work="$HOME/.local/share/colony/owner-repo-10"
mkdir -p "$work"
uv run --no-project python -m scripts.issue_map inspect owner/repo 10 11 12 > "$work/observation.json"
```

Choose a durable private location outside any checkout. Use a distinct directory per project and root. After restarting, set `work` to the same directory. Keep an access-controlled backup of reviewed summaries. GitHub alone cannot reconstruct them. Use a fresh filename for each observation. Shell redirection overwrites an existing file even if the read fails. Keep the previous review separately. The [discussion reader](github-threads.md) checks the complete inventory twice. The map also checks that GitHub lists each child under exactly its own parent and that every path leads to this root.

After a successful read, copy the observation to a new private file named `review.json` in that same directory outside the checkout. Each issue has two fingerprints and a blank `summary`. The source fingerprint covers the full thread and its relationships. The scope fingerprint covers that issue, its ancestors and its descendants. Neither indicates approval. A trusted reviewer must read the actual sources, verify that another inspection still matches, and approve each piece of display text and each destination. Never copy fresh fingerprints onto old prose to remove a warning.

Replace an issue’s null summary with an object like this. Use the cited issue’s exact `scope` from that same inspection for each issue link. The strings below illustrate the format.

```json
{
  "title": "Recover an interrupted import",
  "stage": "In progress",
  "finding": "A restart now skips files the importer has already saved.",
  "example": "After a restart, three saved files stayed in place and the fourth finished.",
  "decision": "The project lead chose to keep completed files after the retry test.",
  "limit": "The test used local files. A remote upload might still finish twice.",
  "role": "Import lead",
  "next": "Verify one interrupted remote upload before enabling retries.",
  "reading": [
    {"label": "Lead decision", "url": "https://github.com/owner/repo/issues/11#issuecomment-123", "scope": "paste the scope for issue 11 here"},
    {"label": "Import change", "url": "https://github.com/owner/repo/pull/25"}
  ]
}
```

- Use `role` for whoever acts next. Name the decision-maker separately. Preserve alternatives, objections, manual help and any change of scope. Say what a test simulated. State when evidence is missing. Only `example` and `decision` are optional inside a summary. Leave the whole summary null until reviewed.
- Choose a reviewed stage from [the status key](../../scripts/issue_map.html). For example, `Complete` means the task’s own outcome was checked. `Integrated` identifies a prototype on a testing branch. Closing an issue alone establishes neither. Use `On hold` for an owner pause with a link to the decision.
- Include at least one labelled link. Cite all other issues the conclusion depends on, including a sibling whose work influenced the decision. Comment IDs must occur in that thread. Issue links can also point at a heading. Same-repository PRs, commits, job links and files at a full commit SHA need only a label and URL. Reviewers must check those destinations, heading anchors, authorship, test results and release state manually. Recheck them on refresh. GitHub thread fingerprints cannot detect a changed PR or a change that exists only on a project board.
- Treat the entire review as sensitive. The page contains issue numbers, hierarchy, states, times, destinations and approved summaries, even when collapsed. It omits raw discussion text and unapproved titles. It cannot detect a secret a reviewer puts in an approved field.

### Keep a task recognizable during review

Each private issue entry may include `"review_task": {"title": "Recover an interrupted import", "reviewer": "Import review lead"}` beside `summary`. The object accepts `title`, `reviewer`, or both and requires at least one field. Every supplied value must be a nonblank string. Empty objects and extra fields are rejected. For an independently known reviewer with no approved task label, use `"review_task": {"reviewer": "Import review lead"}`. The task uses its issue number and displays the supplied reviewer. Validation applies even when the summary is current. Existing files need no changes.

Approve this neutral label and standing reviewer responsibility separately for display while the summary is withheld, including a null summary. Never infer them from raw GitHub fields or an old summary. Carry them forward only for the same project, root and issue. Remove or update them when the task or responsibility changes. They make no live assignment or permission claim.

Attention views use the approved label in navigation and the heading, show the review reason and badge, and display the independently supplied reviewer or `Next reviewer unknown`. Without a label, the issue number identifies the task. Current summaries keep their existing display and omit this separate metadata. Withheld summary content stays out of the entire HTML payload. Include these independently approved fields in the disclosure review.

## Choose an exact status

| Review value | Reader sees |
| --- | --- |
| `In progress` | In progress |
| `Complete` | Done |
| `Integrated` | Prototype |
| `Reported` | Findings available |
| `Readiness withheld` | Not ready |
| `Failed check` | Check failed |
| `On hold` | Paused by owner |
| `Waiting` | Waiting to start |
| `Deferred` | Deferred |
| `Stopped` | Trial stopped |
| `Decision` | Decision needed |
| `Historical` | Earlier result |

Use the left column exactly. An unrecognized value on a current summary stops the refresh.

## Check indirect evidence

Suppose the parent relies on a child that cites a second branch. If that citation disappears, the parent’s old conclusion still needs review. After filling in the proposed summaries and links, run

```sh
uv run --no-project python -m scripts.issue_map dependencies "$work/review.json"
```

For each issue, this lists the other branches cited by its own summary, its descendants or further linked branches. This command checks the discussion again. It stops if the supplied source or scope fingerprints differ from that new observation. Verify each printed fingerprint matches the inspection you reviewed. Check the cited material before copying the corresponding object into that issue’s `dependencies` field alongside `source`, `scope` and `summary`. For example, if 11 cites 12, the entry for 11 includes `{"12": "scope of 12"}`. An empty object means no extra branches. A null fingerprint means a reference is outside the inventory and cannot be approved. Review changed citations and removed dependencies too. The command cannot discover implicit dependencies in prose or grant approval.

## Refresh and read

```sh
uv run --no-project python -m scripts.issue_map refresh "$work/review.json" "$work/map.html"
```

Open `map.html` locally with JavaScript enabled. Use the disclosure buttons to open branches. Select a title for the evidence and next owner. Arrow keys move within the list and open or close branches. The link to the current issue uses its number in this file. The viewer uses session storage when available to remember expansion and focus. A hosted viewer may restrict storage and file links.

A successful refresh replaces the page and prints how many issues need review. A changed source, new comment or changed relationship can hide multiple summaries. Check each affected conclusion separately, including rollups and cross-references. Reviewing only the changed child leaves the old parent conclusion hidden. If a child was added or removed, inspect the revised inventory before refreshing.

To renew approvals, run `inspect` again into a new file. Compare it with the saved review, read the changed sources and check each affected claim. Use a separate candidate review. For each renewed summary use the reviewed `source` and `scope` pair and check the `scope` on each issue link. Leave pending summaries null. Rerun `dependencies` and review each affected set before updating it. Try the candidate against a separate output and preserve the previous review until the new page checks out.

On failure, check the exit status and keep the last successful file. An old file cannot know why it was not replaced. It shows the last GitHub check and a 15-minute refresh deadline, then warns readers to check GitHub. This deadline is a reminder. Schedule updates and verify publication separately.

## Why this approach

The [testing viewer](https://github.com/jeffdeville/clny-skills/blob/32069c1829c9324cfaa98f4047efb5f68693c3fa/evals/brood/viewer.md) supplied navigation and status explanations. Its fixed inventory, first-page query and comment headings could omit evidence or expose unapproved text. This version trades extra review after routine activity for clear limits on what appears. Reconsider that tradeoff if a reviewer can reliably identify amendments without reviewing the whole discussion.

Run `uv run --no-project python -m unittest evals.foreman.test_issue_map evals.foreman.test_github_threads`. Separately check mobile and desktop navigation, a direct link after reload, and the deadline after returning to the page. Ask a new reader to find what shipped, contrary evidence, the decision and the next owner. Record their time and mistakes separately from browser checks.
