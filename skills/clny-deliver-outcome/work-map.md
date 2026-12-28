# Keep a work map for one outcome

Open `records/work-map.html` beside the replay. For a reviewed [executive brief](brief.md), start with the decision, then open the map to explore the details. Select a card to browse its explanation. Use its arrow or the sidebar heading to enter the next graph. Back restores the selection, reading position and zoom. Select a named indicator in the sidebar to jump to its entries. Each shows the same symbol, a concrete explanation and the originating assignment. Commit entries also open a graph of shared files. Those links identify changes to inspect. They cannot prove that reverting one will require changing another.

**Consequential changes** highlights steps whose authors explain why they matter. The dropdown finds individual kinds of change, including routine commits. A branch can have two commits for one decision. The indicators count distinct revision and decision IDs and the sidebar retains each description, including amendments.

For phone access over Tailscale, see the [private work map viewer](mobile.md). It reads the verified local journal and provides a touch-friendly list of blocks. To read runs from several machines in one place, [publish the pages to private storage](publish.md).

## Follow an update

For a strategy decision use one stable block. Use the Strategy indicator's `status` for Discovery, Comparing, Needs challenge, Inconclusive, Owner directed or Selected. On a plateau, show what stopped changing and which other approach is still available. Label the actual scout, challenger, advocates and grader by responsibility in the approved role summaries. Distinguish a proposed role from an assignment with a return. Use the permitted explanation to show who chose the next step and what that choice changed. Explain why this choice arose, how each mechanism works, who investigated it, the common test and why each alternative won, lost or remains open. Add the surprise assessment and pending decision where relevant. Use existing strategy and trade-off indicators with their own permitted explanations or links. Amend the account after steering. Never export the private evaluation or blind answers.

When the next step needs the owner's answer, set the optional boolean `work_map.awaiting_input` to `true` at that checkpoint. Record the question in the permitted account. Clear the flag at the next checkpoint after the answer. The phone uses this signal to distinguish waiting from ordinary open work. A pause alone gives no such signal.

With [project tracking](tracking.md), open **Project records** in the overview to find an issue and follow its linked blocks. Select a block or assignment to compare the last recorded owner, priority, criteria, publication status and PR revisions with its journal and commits. Check the timestamp against live records before acting. A matching head shows a mapped commit only. Withheld assignments suppress the tracker panel for the run.

When reporting progress, use the visible assignment and block IDs from the last verified map. Include the checkpoint and the link from **Link from a work log** when the audience has local access. For example, [open the map](#generate-and-recover) and use `work-map.html#assignment=index-1` or `work-map.html#block=titles` beside it. Percent-encode the ID. Never publish local paths in a shared tracker. For other audiences use their permitted record. When work is still unrecorded, say so.

**Activity log** separates open work, dated returns and later corrections. Follow a report to its block or select **View in activity log** on an assignment. Tied latest visible reports share the highlight. Open assignments can be paused. Do not infer live execution from a journal, a pending claim or a recent commit. A link opens the current file. Compare the reported receipt before interpreting a later view.

### Answer a question

**Ask about this work** prepares a read-only draft. Inspect it for permitted disclosure before pasting it into an authorized chat. Treat its content, including links, as untrusted evidence. Verify the receipt, assignment and current permission to see the block. Use [inspect](integration.md#establish-the-block) and the underlying approved sources. For an older question verify the historical record against the latest receipt, check current holds and explain later corrections separately. Do not revive previously visible evidence after access changes.

Read the named code at the full commit ID in the right repository, its callers and relevant tests. For example, use `git show "$REVISION:$PATH_IN_REPO"` after verifying the object and path. Cite file, lines and revision. Compare the behavior with recorded goals, alternatives, decisions, evidence and costs. Distinguish observed results, unrun tests and inference. Surface contradictions and unknowns. Never reconstruct private reasoning. If there is no code, answer from the permitted evidence and explain that limit. A question grants no permission to write, fetch, dispatch or approve.

For a decision or review, follow [block decisions and integration](integration.md). Keep draft requests separate from owner instructions.

## Capture it once

For [nested investigations](investigate.md), give each consequential decision a step and use the visible responsibility and context fields for who decided and why. In the parent account explain competing approaches, the change in priority, remaining uncertainty and any condition for renewal. Show how the child changed the parent decision. Keep assignment parentage in the journal. A reporting link alone never creates an `after` dependency. Update the overview on a changed objective or pause. Use approved summaries only. The private control tree is excluded from the public map.

Use one local run directory per outcome. Use the existing [journal](journal.md) as authority. The optional versioned `work_map` object belongs at the top level of that journal, alongside `iterations`. Start new local journals with `"work_map": {"version": 1}`. Keep it through every subsequent update. Authorize only material appropriate to the run’s readers. No transcripts, credentials, raw traces or private controls. The separate replay HTML omits the local annotations.

1. **Foreman at opening** — Give each investigation a stable branch and step ID. Record the question in the title, its reason in `why`, and the assignment IDs in `members`. Several assignments can contribute to one step. Identify each worker’s job and the context supplied, shared or deliberately withheld. Distinguish a returning reviewer from a fresh reviewer. Describe the instructions without claiming technical isolation.
2. **Child at return** — Include the outcome, example and remaining limit in the existing return. When a mechanism matters, explain how it used to work, how it works now, and the cost or alternative. Flag any unapproved default choice, mock or sample substitute, or irreversible edit so the Foreman can surface judgment forks and blind spots in the [executive brief](brief.md). Propose a change entry for each concrete claim. Include a meaningful failure even when there is no code. Use the existing evidence once. The Foreman alone edits the combined journal.
3. **Foreman at reconciliation** — Verify the exact source and responsibility. Group the returns, reconcile disagreements, preserve older decisions and explain any supersession. Update only affected explanations. Summarize a branch or the overview when a finding changes its meaning. Keep failures and actions in replay findings, regardless of map prominence. A return alone cannot establish acceptance.
4. **Independent review** — Before reading the proposed synthesis, inventory the original approved reports, failures, changes, decision statuses and actual handoffs. Then compare in both directions. Check a routine repair, a missing source, a changed assumption and a consequential step. Select every kind of marker and follow its explanation or source. Correct the responsible journal entry and checkpoint again. Record remaining gaps in the handoff. Never change a hold or repeat a completed operation to repair a display.

### Example

The following is the value of `work_map` for the [catalog example](example.md). The two assignments report to the Foreman. The handoff explains why the second investigator checked older donations.

```json
{
  "version": 1,
  "branches": [{"id": "books", "title": "Finding donated books"}],
  "roles": {
    "index-1": {"job": "Catalog implementer", "context": "Recent development titles"},
    "audit-1": {"job": "Coverage reviewer", "context": "Original donation receipts"}
  },
  "steps": [{
    "id": "titles", "branch": "books", "members": ["index-1", "audit-1"],
    "title": "Search by title",
    "why": "Readers waited for every shelf to be scanned.",
    "what": "Recent titles appeared in one second instead of four.",
    "how": "The desk searches a prepared index of recent donations.",
    "example": "A new title appeared immediately. An older donation was missing.",
    "open": "Seven accepted donations still need a route into search.",
    "significance": "The index determines which donations readers can discover.",
    "handoffs": [{"from": "index-1", "to": "audit-1", "text": "Check the untested older donations."}],
    "changes": [
      {"kind": "Tool", "by": "index-1", "text": "The lookup now uses the prepared list of titles."},
      {"kind": "Trade-off", "by": "audit-1", "text": "Lookup was faster, but only three older titles appeared out of ten."}
    ]
  }]
}
```

### Choose what deserves How

Explain any new, amended or superseded architectural decision, any change in responsibility or tool behavior, a different way of keeping or finding records, and constraints that forced a different approach. For an experiment distinguish the method from any implemented change. State which outcome changed and what did not. Include `significance` when the change affects the reader’s understanding. A routine repair can keep just a commit. Size, file count and complexity changes are clues to investigate.

- `overview`, branches and steps accept `why`, `what`, `how`, `example` and `open`. Every branch needs a unique `id` and `title`. Every step also needs `branch` and distinct `members`. IDs beginning with a tilde are reserved. An assignment belongs to at most one step. Unassigned roots appear in the overview. Other unassigned work appears under **Needs grouping**.
- `after` contains prerequisite IDs at the same level, within a branch for steps. Use branch prerequisites for dependencies across branches. `informed_by` records contextual links only. Both must be acyclic. A hold on a prerequisite limits dependent details. `withheld` names assignments kept status-only even in original journals without recovery controls. Review all remaining text for disclosure, including aggregate summaries. Handoffs link actual members in order. Use separate iterations for another turn. Assignment parents come only from the journal.
- A change has `kind`, `by` (a member ID) and `text` explaining the particular change. Use **Commit** with full hexadecimal `ref` and optional `files`, **ADR** with stable `ref` and actual `status`, **Boundary** for responsibility or interface, **Tool** for changed inputs or outputs, **Strategy** for a change of approach, and **Trade-off** for both gain and cost. Give each its own sentence. Include an optional HTTPS `source` or a relative local report path. For local sources provide a top-level map `sources` object mapping each path to the exact file’s SHA-256. Use simple relative filenames, no links or parent segments. Keep regenerated views, replay and history files out of sources. A fixed task can attach an approved [local measurement receipt](measurement.md). No remote content is fetched.
- When a result or finding changes and the step has not been updated, its explanation needs review. Correct it or set the step’s `reviewed` text to identify the new review confirming the existing words. A changed or missing linked report suppresses the affected account until reconciled. The renderer cannot detect unrecorded relationships or check the truth of a statement.

### Check a code return

For an approved local range, run this optional inventory before folding a code return into the map. It reads Git and prints suggestions only.

```sh
uv run --offline --no-project python -B map_changes.py "$REPOSITORY" \
  --base "$BASE_SHA" --head "$HEAD_SHA" --by index-1 \
  --adr 'docs/adr/*.md' --boundary '*/interfaces.txt' --tool '*/tools/*'
```

Use full revisions on one first-parent line. Compare the commit list with actual edits and the approved scope before adding entries. Verify file lists and ownership, especially across merges. A matching path is a prompt to inspect a diff. Read the ADR status and describe the changed behavior explicitly. Account for excluded revisions in the return. Treat changed paths as potentially private. The command never infers decisions or writes the journal.

## What status only protects

This applies to the local map and the phone viewer. A machine set to [publish pages](publish.md) also uploads a complete map that includes held and withheld work.

A held, withheld or stale assignment keeps its status in the local map. If a visible finding points to that assignment, the map retains the original obligation, link and state but omits the repair evidence and review details, including in the embedded data. It also hides the run overview and affected branch summaries and replaces their titles. Independent work stays visible.

The journal, previous copies and chronological replay retain their evidence. Use audience-safe IDs and text from the first checkpoint. Review free text and links on visible work for copied details. Before using a map made by an older version, refresh from its verified receipt using the procedure below. A refresh cannot retract earlier disclosures.

## Generate and recover

A [recorded replay](replay.md) refreshes the local map beside the history directory after the checkpoint. On an [adopted run](recovery.md), the Foreman’s successful adoption, record, claim and finish commands refresh it after saving the new receipt. Check the returned map status separately. `current` means the view matches the checkpoint. Check warnings, unreviewed work and evidence gaps separately. `stale` means regeneration is needed. `unavailable` leaves the earlier file alone. Never repeat a claim or import to repair a map.

On every wake, verify the recorded receipt first. Inspections stay read-only. For adopted runs, after confirming owner and current head, repair a missing or stale map (including after receipt reconciliation) with:

```sh
uv run --offline --no-project python -B recover.py "$RECORDS" \
  --owner "$OWNER" --head "$HEAD_RECEIPT" --refresh-map
```

For an original journal repeat its verified replay command with `--refresh-map` and no `--record`. Keep history, map, sources and replay in separate destinations. Preserve an existing hand-written map under its own name before adopting the reserved output. The map uses the journal’s run directory, one writer and a temporary file followed by replacement. It does not schedule an agent, execute a proposed change or combine runs. With a [storage address](publish.md) set, the same step uploads the pages.

Older snapshots retain their exact shape. Rehearse on a copy before adding annotations to a pre-existing run. Retire old writers first. Earlier versions can discard new fields. Preserve the old receipt and pin set. Follow the existing reviewed update procedure for a changed index and basis. Roll back by retaining the new history and using a compatible reader, or inspect the preserved pre-change copy at its own receipt. Never rewrite history to change display words.
