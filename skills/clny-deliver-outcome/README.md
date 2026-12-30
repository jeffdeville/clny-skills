# Deliver an outcome · experimental

Use this optional workflow when you want Colony to decide which investigations and changes will achieve a business result. It coordinates the existing [change workflow](../clny-plan-requirements/README.md). Routine edits and reviews keep their current route.

At substantial kickoff and consequential forks the Foreman [compares strategies](../clny-evaluate-strategies/README.md). If the options are unclear, start with [strategy discovery](discover.md). A [child Foreman](investigate.md) can decide which evidence to seek next, change course or stop within an agreed allowance. A reader checking one receipt needs only a task. [Strategic reviews](oversight.md) compare continued work against competing uses of the same effort. [Local supervision records](supervision.md) make these decisions recoverable across interruptions.

Start with the [executive brief](brief.md) to weigh unanchored judgment forks, inspect blind spots and see what changed, what remains disputed and who acts next. Select **Discuss this** to [ask about a claim, fork or blind spot](../clny-discuss-work/README.md). A [local check](measurement.md) can preserve a failed attempt alongside its repair.

For the hosted phone view, [update the viewer](../clny-update-viewer/README.md) on each serving Mac when the release notes call for it. Existing bookmarks stay the same. To add a trusted HTML explorer, [approve the report](mobile.md#read-an-interactive-report) separately for its exact checkpoint.

To read every run in one place, from any computer or phone, [publish the pages to your own storage](publish.md). Each checkpoint uploads the complete map and any new or changed HTML report. The optional [Codex publishing guard](publish.md#guard-checkpoints) catches a missed permission request before saving. A storage outage leaves local work safe.

```mermaid
flowchart LR
    Start[Checkpoint or refresh] --> Guard{Guard detects sandbox?}
    Guard -->|Yes| Ask[Nothing saved. Request escalation]
    Guard -->|No| Local[Save locally and retain receipt]
    Local --> Upload{Upload confirmed?}
    Upload -->|Yes| Done[Pages current]
    Upload -->|No| Retry[Check status on recovery]
    Retry -->|Approved refresh or next checkpoint| Start
```

**If work stops**, resume with the pinned workflow. If the research rules change, [keep the old run intact](recovery.md#when-the-workflow-changes). An authorized successor can carry the evidence into a fresh investigation. The prior team's recommended next step remains open to challenge.

Try this with a disposable project and synthetic records.

> Run clny-deliver-outcome. Choose and implement a way to make library catalog search faster without losing relevant books. You may run local trials and publish to our test issues. Leave changes in draft PRs. Use only our test repository and local tools. No merges.

The parent issue shows the objective, current evidence and who acts next. Two workers might compare indexes and check relevance over a dozen trials. The private journal keeps each attempt. If a faster index hides older books, the coordinator updates the issue with that blocker, the evidence and the next owner. [Tracking](./tracking.md) explains when to use a separate work item and how to verify an update. If you ask only for a recommendation, the work stops at the decision. When you also authorize implementation, Colony compares the actual experience before and after.

```mermaid
flowchart TD
    A[Check current tracker, decisions, journal and Git] --> W{Ownership and effects clear?}
    W -->|No| X[Hold affected work and reconcile receipts]
    X --> A
    W -->|Yes| Pin{New work or same pinned workflow?}
    Pin -->|Yes| B[Check visibility and open or resume the journal]
    Pin -->|No| Stop[Keep old run intact and reconcile]
    Stop -->|Authorized transfer of open question| B
    B --> CompareRequests[Reconcile the requested comparisons and dated corrections]
    CompareRequests --> C[Challenge each criterion and check guidance]
    C -->|Standing rule missing| D[Focused Configure]
    D --> C
    C -->|Ready| Fork{Consequential choice?}
    Fork -->|Yes| Compare[Require discovery, challenge and a shared trial]
    Compare --> Scope{Who chooses the next action?}
    Fork -->|No| Scope
    Scope -->|Defined task| E[Open child iteration]
    Scope -->|Independent question| Lead[Authorize a narrower lead and allowance]
    Lead --> Options{Known approaches?}
    Options -->|No| Scout[Discover credible alternatives]
    Scout --> Choice[Child lead chooses a comparison]
    Options -->|Yes| Choice
    Choice --> E
    E --> F[Investigate or implement and review]
    F --> G[Record child return in the private journal]
    G --> Check[Independently challenge material returns and combined direction]
    Check --> Account[Update each affected parent and the executive brief]
    Account --> Decide{What can change the outcome?}
    Decide -->|Local follow-up within allowance| Choice
    Decide -->|Broken premise or renewal| C
    Account --> T{Material milestone?}
    T -->|Yes| U[Reconcile tracker and verify required updates before readiness]
    T -->|No| R[Append decision and preserve prior owner]
    U --> R
    R --> J[Refresh the local map and replay and account for findings]
    J -->|Approved phone access| Reg[Register the journal location at the checkpoint]
    Reg --> K
    Reg -->|Separate owner approval| HTML[Review and bind one interactive report to the checkpoint]
    HTML --> K
    J -->|Private run| L[Locate a report and ask about the code]
    K{Reading on a phone?}
    K -->|Yes, with private access| S{Start at macOS login?}
    S -->|Explicit install| Mac[Verify the login item and private URL on each Mac]
    S -->|No| Z[Start a foreground viewer]
    Mac --> Y[Choose a project and run to read its verified snapshot]
    Z --> Y
    K -->|No| L
    Y --> L
    L --> M{Review a change?}
    M -->|Yes| N[Preview exact scope and conflicts]
    N --> O{Separate authority and current checks?}
    O -->|No| P[Hold integration for discussion]
    O -->|Yes| Q[Delegate and verify the receipt]
    J --> V[Independent reader inventories original failures]
    V -->|Missing or unsupported repair| E
    V -->|Reconciled| H[Test the journey and challenge stopping]
    H -->|More work warranted| A
    H -->|Verified stop reason| I[Record verdict and checkpoint]
```

## Browse the work

Keep each run in its own approved directory. The [registration service](mobile.md#register-a-journal-in-place) tells the viewer where to read it. No copying or directory search is needed. For access across logins, [install the optional macOS service](mobile.md#run-at-login-on-a-mac) on each approved computer. Bookmark each machine separately. On a phone, open the [private Tailscale viewer](mobile.md) in a browser. Choose a run under a project enabled by Configure. Switch runs from the top menu or return to **All projects**. Inside a run, tap **Latest**, then open a block to read its reports and evidence. Use **Ask about this work** to prepare a question for the existing chat. The viewer leaves the journal and project unchanged.

Open the [work map](work-map.md) generated for this local outcome. With tracking enabled, compare the recorded work references, journal steps and Git evidence. Check the original records for later changes. Select a card to read its explanation while the graph stays in place. Select a marker such as **Trade-off** to see what improved and what it cost. The arrow opens the next graph. **Consequential changes** highlights decisions worth revisiting. The replay still gives the chronological account.

Use **Activity log** to find the latest visible report or an open assignment. Open its block, choose **Ask about this work**, edit the question and copy the draft to the coordinator. The page stays offline. For example, ask why a faster lookup missed older donations. The answer should identify what the code did and whether the evidence explains the misses.

Expand **Review scope** on a block. Ask for a **Git preview** to see what else would land and which branches conflict. A result decision can accept a discovery without approving code. A code approval applies to an exact proposal. [Integration](integration.md) requires separate delegation, current checks and a destination that can enforce the decision. The map only prepares requests.

[Status-only assignments](work-map.md#what-status-only-protects) keep their repair details out of the local map, including when another card links to them. The full replay retains its original evidence. Check the intended audience before recording or sharing either view.

```mermaid
flowchart LR
    C[Checkpoint] --> L[Local map]
    L --> Q{Storage address set?}
    Q -->|No| X[Done]
    Q -->|Yes| U[Upload the complete map and new reports]
    U -->|Sent| F[Front page lists the run]
    U -->|Failed| K[Report it and keep working]
    K -->|Next checkpoint| U
```

## See what happened

Start with the [human summary](../clny-write-for-humans/README.md) on the parent item. With access to the execution history, open the [interactive replay](replay.md) beside the journal. Select a child to see why it started, which promise it tested and what the Foreman did with its findings. The opening shows outstanding findings and gaps in the review. An assignment stays open until the team returns evidence and an independent reader verifies the result. Open **Decision history** to follow earlier assignments and repairs, including work that changed hands. Select a finding’s iteration to see the original problem, repair and check. Its bars span journal entries, so they cannot tell you how long an agent spent working.

Read the [journal examples](journal.md) to see what appears at each checkpoint. Expand the technical details to resume from another context. The [instructions](SKILL.md) guide an active agent. They install no scheduler or background service.

## After an interruption

Ask the next Foreman to check the latest tracker, owner instructions and Git changes against the checkpoint before resuming. A hold takes effect immediately. Before acting on a request to resume in a comment or chat, verify the author and their authority. [Local recovery](recovery.md) reconstructs open work and previous returns when the skill runs. It can show what the catalog reviewer found even if the chat is gone. A role name alone tells you nothing about whether the old worker is still running.

With the optional claim journal, a replacement sees a pending import even when the first worker lost the reply. It checks the destination before deciding what happened. An older journal opens for inspection until you explicitly authorize adoption.

A replacement reads the [checkpoint](journal.md#replacement-checkpoint) and reconciles actual work. For example, if you answer “Use the public catalog,” the coordinator records that choice, starts the authorized import and checks its receipt. Repeating your answer should reuse the import. Ask “What is an index?” and the choice stays open if it was pending.

Inspect the [criterion notebooks and stopping rules](foreman.md) to see why work continues. A missing collection keeps the search result open even after a fast benchmark. A fresh reviewer looks for overlooked journeys before acceptance. For a plan alone, the process ends with the reviewed plan.
