# Read a delivery replay

Open the HTML beside the parent journal in a browser. Choose a bar to see what prompted the work, who owned it, what came back and what happened next. Use the ledger to read the same work in order. Select findings without follow-up to see which decisions the Foreman still owes.

For example, a team can make a library search faster and still leave older books invisible. In this [sample journal](example.md) the first finding leads to a test. The second comes back without an assignment or a decision. Follow that finding before accepting the project.

## Generate at each checkpoint

The Foreman maintains one current `clny-replay` JSON block in the agent section of the parent journal, or one linked JSON index beside it. It summarizes published entries. Keep the original posts, including corrections, authoritative. Derive records from observed work and reconcile them on resume. Do not scrape accounts, collect prompts or expose private traces. Include only information approved for every reader of the output, including evidence URLs and embedded JSON.

From this skill directory, substitute the approved paths for this example.

```sh
python3 replay.py example.md catalog.html --check
```

The standard-library command reads a Markdown journal or JSON file and replaces the HTML atomically. Use a dedicated destination. No server, third-party scripts or network access are needed to view the result. Following an evidence link opens its external destination. A GitHub issue can link to a downloadable file in a draft branch. Confirm access and tell readers to download and open it. The opening summary must still stand alone.

- Exit 0 means the replay was written. With `--check`, exit 1 also writes the replay and lists returned findings lacking a decision. Reconcile them before declaring completion.
- Exit 2 means invalid input or a write failure. An older replay may still exist. Mark it stale, repair the source and regenerate. Respect pauses and scope. If generation or sharing is unavailable, keep the readable table and approved index in the handoff, name the missing artifact and continue permitted work.

## What to record

Use the [working example](example.md) as the schema. Give each iteration a stable ID from its journal key. Use the exact parent iteration ID, or null for a Foreman round. Include the role, a descriptive title, trigger, affected criteria and next decision. Use the same criterion names across rows. Name the role responsible for the next step. Link the opening, return, and relevant issue or PR by meaningful title where authorized. Local-only evidence can use an empty link list and a named journal section in the result.

Use posted ISO timestamps with offsets. A single post can have identical start and end. Use null for both end and result while open. When posting times tie, list parents before children and findings before follow-ups. Times describe the record. Never infer execution, inactivity or parallelism from the bars. For historical gaps, identify the missing evidence in the summary. Omit undated work from the chart and retain it in the human account.

Every returned decision, defect, omission or other material finding gets its own text. If a row covers multiple criteria, include a matching `criterion` per finding. Only report findings on returned iterations. For each, record one of these outcomes.

| Record | Meaning |
| --- | --- |
| `action` with another iteration ID | The Foreman actually assigned work. Follow the link to see the responsible role and outcome. |
| `reason` with a decision and supporting evidence | Review resolved it, the owner explicitly changed scope or an evidenced limit prevents action. Keep blocked criteria open. |
| Neither | The finding still needs a decision. A proposed experiment in prose does not count as an assignment. |

An action must refer to real follow-up sharing a criterion. If work begins before a child's final return, record the interim return as its own iteration. When a single finding needs several assignments, record each obligation separately. Keep open assignments in the checkpoint. A recorded assignment does not prove a repair. A zero count cannot detect omitted findings, judge explanations or certify delivery. Reconcile the replay against the original promise and independent evidence.
