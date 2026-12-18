# Read a delivery replay

The local [work map](work-map.md) groups the same checkpoint by question. A recorded checkpoint refreshes both views. Use the original replay for chronological review. Local map annotations stay out of its HTML.

Open the HTML beside the parent journal in a browser. Choose a bar to see what prompted the work, who owned it, what came back and what happened next. Use the ledger to read the same work in order. Select open findings to see which decisions, repairs and checks the Foreman still owes.

For example, a team can make a library search faster and still leave older books invisible. In this [sample journal](example.md) the first finding leads to a test. The second comes back without an assignment or a decision. Follow that finding before accepting the project.

## Generate at each checkpoint

The Foreman maintains one current `clny-replay` JSON block in the agent section of the parent journal, or one linked JSON index beside it. It summarizes execution entries, including trials that never appear on a shared tracker. Preserve original entries and corrections. On resume, reconcile them with [current work and decisions](./tracking.md) before relying on this view. Do not scrape accounts, collect prompts or expose private traces. Include only information approved for every reader of the output, including evidence URLs and embedded JSON.

From this skill directory, substitute the approved paths for this example.

```sh
python3 replay.py example.md catalog.html --review example-review.json --check
```

The standard-library command reads a Markdown journal or JSON file and replaces the HTML atomically. Use a dedicated destination. No server, third-party scripts or network access are needed to view the result. Following an evidence link opens its external destination. Keep the replay private by default. Share only with explicit authority for all included history. A tracker summary must stand alone.

- Exit 0 means the replay was written. With `--check`, exit 1 also writes the replay and lists open findings or review gaps. This is expected while work continues, including in this example. Old indexes still render. Missing IDs or an absent review prevent clearance.
- Exit 2 means invalid input or a write failure. An older replay may still exist. Mark it stale, repair the source and regenerate. Respect pauses and scope. If generation or sharing is unavailable, keep the readable table and approved index in the handoff, name the missing artifact and continue permitted work.

## Append a decision

Use these commands for the original format. If `decisions/v2` exists, switch to [recovery and replay](recovery.md) for the combined history. Keep the original directory intact.

One Foreman owns the directory. Start when the parent opens. After each decision update the index, then append the approved explanation. Keep the directory outside the skill installation. Example commands assume the journal and script are in the current directory.

```sh
python3 replay.py index.json replay.html --history decisions --head start --record "Open the investigation" --check
```

Save the printed History head in the parent checkpoint outside the directory, including on exit 1. Set HEAD_RECEIPT to that exact hash before the next command. For the next assignment or correction replace the explanation. Include the separate review when available.

```sh
python3 replay.py index.json replay.html --history decisions --head "$HEAD_RECEIPT" --record "Reassign import after the restart test failed" --check
```

After recording the final review, refresh HEAD_RECEIPT. Verify from a fresh context without appending.

```sh
python3 replay.py index.json replay.html --history decisions --head "$HEAD_RECEIPT" --review review.json --check
```

Require this read-only check for delivery. The example without history above checks a snapshot only. Keep one complete directory per outcome. The renderer links each numbered checkpoint to the previous file’s SHA-256 and creates new files exclusively. A repeated identical decision is safe. A stale writer, changed record, missing checkpoint or disagreement with the saved receipt requires reconciliation. Recover from a known good copy or record a gap. Never start over to hide a mismatch. Keep earlier receipts when the HTML is refreshed. If rendering fails after append, use the printed receipt to retry. Use a local filesystem supporting hard links or preserve the decision in the source journal and report history verification pending.

Record original findings under stable IDs. Append a correction as a new linked finding instead of changing the old text. Preserve the earlier obligation and its disposition. For a historical import use `--at` with the original offset timestamp and identify reconstruction and missing evidence. Live capture defaults to UTC. A snapshot cannot reconstruct changes between captures. The replay contains previous disclosures too. Review every entry before sharing. This detects changes against a separately retained receipt. It cannot protect against replacement of both history and receipt, establish reviewer identity or authorize publication.

## What to record

Use the [working example](example.md) as the schema. Give each iteration a stable ID from its journal key. Use the exact parent iteration ID, or null for a Foreman round. Include the role, a descriptive title, trigger, affected criteria and next decision. Use the same criterion names across rows. Name the role responsible for the next step. Link the opening, return, and relevant issue or PR by meaningful title where authorized. Local-only evidence can use an empty link list and a named journal section in the result.

Use journal entry times in ISO format with offsets. A single entry can have identical start and end. Use null for both end and result while open. When recording times tie, list parents before children and findings before follow-ups. Times describe the record. Never infer execution, inactivity or parallelism from the bars. For historical gaps, identify the missing evidence in the summary. Omit undated work from the chart and retain it in the human account.

Give the journal a `revision` identifying the contract, product and evidence under review. Keep the source entries and previous snapshots under the project retention rules. Give each material obligation a stable `id`, `text` and affected `criterion` on its returning iteration. Put ordinary positive observations in results. Include a check of the integrated journey even in a defect-free run. Split distinct problems. Reuse IDs on retry and preserve failed attempts in the journal.

| What happened | What to record |
| --- | --- |
| Problem discovered | Leave the finding open. Give it an owner in the next decision. |
| Repair assigned | Set `action` to a later iteration sharing the criterion. Record an interim return if needed. |
| Work returned | In that iteration’s `repairs` array give the finding ID and `evidence` naming the actual check, location and result. Same-round work uses the original iteration without an action. Retain only the current receipt in the index. |
| Scope changed | Give the source finding a `reason` instead of an action. Only a reviewed limitation can clear it. |

## Independent source comparison

1. A fresh stop reviewer first reconstructs required journeys from the mandate. Use a source-only copy that omits embedded replay blocks, links to derived reports, summaries and proposed verdicts. Keep the original records intact. Before seeing the Foreman's index, inventory each obligation from those journeys, original journals, child returns, failures and amendments. Preserve this first inventory outside the Foreman's write scope. Missing acquisition, a failed scale case and a repair that failed again each matter even when a summary claims success.
2. Reveal the index. Match by meaning, then align stable IDs, exact text and criterion. Retain omitted items with their own IDs. Never copy the index as the inventory. The reviewer owns a separate [review file](example-review.json) naming the same revision, reviewer, source records, all criteria and findings with source locations. Set the review’s `journey` to the ID of the integrated consumer check. It must be verified for delivery. Confirm its substance independently even if the ID matches.
3. Use `open` for outstanding work. For `verified`, match the returned `iteration` and exact `evidence` and describe the independent observation in `check`. For `blocked` or `reopened`, explain who must act or what failed in `check`. For `limitation`, match the exact reason in `decision`, cite the specific mandate or amendment in `authority` and explain in `check` why it permits the exception. A pending choice or unmet requirement stays open.
4. On a proposed close, record actual returns including the parent review, then run the command above with both files. Reconcile every discrepancy against originals, preserve the review and open another round for outstanding work. Refresh on changes. Never rewrite independent evidence to obtain a pass. Carry open IDs into the transition snapshot. Require both this check and the separate stopping rules for delivery. If unavailable, mark verification pending. Respect pauses, cancellations and hard limits immediately.

The command checks consistency. A reviewer must establish provenance, adequate evidence, actual authority and coverage. Software cannot see a defect omitted from both records or authenticate reviewer independence.
