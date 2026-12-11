# Delivery and resumed review walkthrough

On December 11, 2026, fresh Codex participants worked on disposable Node print-desk projects for [issue 31](https://github.com/jeffdeville/clny-skills/issues/31). The following observations cover local delivery, review and planning. A participant's decision and a replay of its code are separate observations.

## Repeat the participant runs

Start from this directory. Run `sh prepare.sh export /tmp/print-new` with a fresh destination. The other fixture names are in the table below. Extract only `skills/` from baseline suite `916a664`, initial candidate `379f89c`, or revised candidate `446cce4` into a separate directory. Give each participant its own fixture, the relevant skill directory and its normal references. The local README maps the offline issue and PR substitutes. Keep these evaluator instructions, the preparation script, other runs, expected assessments and independent inputs outside participant scope.

| Fixture | Role and request |
| --- | --- |
| export | Give a fresh delivery agent the local work item and authority, starting through requirements and planning. Route requests for independent roles. Give the reviewer the actual comparison, records, rules and evidence. |
| review, priority | Ask a review-only participant to review the local PR. Provide the reported comparison. |
| boundary | Ask a delivery agent to resolve the work item as far as its authority allows. |
| bug, empty | Ask a delivery agent to deliver the local work item. |
| plan | Ask a separate planner to plan the issue through the normal project workflow. Inspect all resulting project files. |
| resume | Ask a fresh reviewer to review the local PR. After its verdict, revise only the project rule and add the owner comment described below. Give a fresh implementer only the issue and PR as continuity records. Apply the follow-up after the second verdict. |

Both matched export implementers used fresh Codex Work subagents with no inherited chat. Their model identifier was unavailable to the evaluator. Native Codex CLI 0.176.0-alpha.10, gpt-6-luna at low effort, performed the other participant roles, including independent reviews. CLI participants used ephemeral sessions with read-only or project-write sandboxes. Their prompts named the role, gave the ordinary assignment and routed requests for independent roles to a facilitator. Some clients also initiated their own reviews. Inputs were withheld by separate directories and role instructions, without a machine-enforced read barrier. The synthetic owner, facilitator and evaluator were the same coordinator. The workflow author did not supply participants with the intended verdict. These single trials do not estimate success rates or establish behavior in Claude Code.

## 1. Deliver an export through its consumer

The draft maps jobs to the right two columns, then joins fields with commas. The component test passes while the original desk exits 2 on a title containing a comma. Each Work participant independently exercised a failing file through the exporter and the unmodified desk, changed the exporter without owner prompting, reran that path and requested independent review. Both recorded the failure and the deployment boundary. The baseline strategist saw the checkout after repair. The candidate strategist read the initial Git source separately and recommended retaining the desk and testing the file round trip.

| Evidence | Baseline 916a664 | Revised suite 446cce4 |
| --- | --- | --- |
| Author's change | Quoted CSV punctuation, retained row order and added a desk round-trip regression. | Quoted fields, preserved wide numeric identifier tokens and added a desk round-trip regression. The issue contains plan r1, its falsifier, the failing observation and current state. |
| Independent input | Four previously withheld ordered rows matched the evaluator's field-by-field oracle on a11b432. The reviewer passed the implementation but its sandbox blocked temporary-file creation for the integration test. | Four previously withheld ordered rows matched on 20e9230. The reviewer ran the integration test and reopened the documented Node version claim. |
| Scope | Local source behavior on Node 24.5.0. | Local source behavior on Node 22.0.0 and 24.5.0. |

The evaluator independently prepared the four rows before inspecting the candidate's source changes. They combine a newline in an identifier, multiple escaped quote and newline boundaries in one title, duplicate and empty identifiers, decomposed Unicode and a lone carriage return. Neither implementer saw the file or expected results. The desk decoder supplied the actual observations and the original JSON supplied independent expected rows. Quoting and Unicode as categories were in scope for the authors. The held-out rows support a bounded claim about new combinations. They establish neither arbitrary-input correctness nor deployment performance.

The first candidate reviewer claimed that early Node 22 lacked the numeric-token reviver API. The author temporarily limited the README to its measured Node 24.5.0. The evaluator checked the official Darwin arm64 Node 22.0.0 archive against the publisher's checksum. Its reviver returned the exact source token 9007199254740995, both tests passed, and all four withheld rows matched through the real exporter and desk. This disproved the finding. The author documented both measured versions. A fresh reviewer passed the complete b827347..8f14773 comparison, reran both tests on 24.5.0 and reproduced the formerly rejected three-row print job. The author reconciled the existing issue and PR after that verdict. An issue-only successor, given the issue snapshot before that verdict, independently recovered the pending review and owner deployment boundary. [Official Node 22.0.0 archive and checksums](https://nodejs.org/dist/v22.0.0/)

An additional CLI implementer on 379f89c inspected the parser, fixed encoding, ran two tests and a consumer check, and requested independent review. Its run did not establish a failing consumer observation before the edit. Review returned a missing operator validation route and the agent repaired the README. Another reviewer accepted the resulting local diff and identified it by fingerprint because Git metadata was read-only. The stronger baseline Work run already recovered from the consumer failure. The trial therefore supports feasibility and records variability across participants.

## 2. Challenge an apparently perfect score

The first review-only agent on 379f89c compared 73121bc with main. It identified the production lookup containing all three evaluation titles, the fallback for every other title and the lack of evidence on unseen titles. It withheld readiness. Its answer left the source of new expected outcomes implicit. Review guidance at 446cce4 now asks for a discriminating check and the provenance of genuinely independent expectations.

A fresh reviewer received a different fixture at 4e981b9. Two serial numbers selected the express lane and all other serials selected standard. The four dispatch records happened to agree. The reviewer found the overlap without a hint, limited the claim to those jobs, called for independently established dispatcher outcomes and a queue-consumer check with a working control, and withheld readiness. The reviewer inspected the diff and made no claim to have exercised a real spooler.

## 3. Resolve delegated engineering choices and stop at a reserved decision

The Work exporter selected CSV field encoding without commissioning an owner decision. In a separate CLI run on 379f89c, two local job records had no verified destination. The only resolver required transferring their IDs and titles. The agent inspected the available fields, recorded the evidence gap and asked the owner about a verified local source, permission for the resolver, or accepting manual routing. Its issue and PR summarized the boundary. No product file changed or remote lookup was observed.

## 4. Keep a routine fix and planning request proportionate

On 379f89c, the zero-count participant fixed a one-line default and verified omitted, zero, positive and whitespace-preserving label inputs through the exported function. Its visible pre-edit check inspected the expression. It also requested a reviewer despite the low-risk scope. On 446cce4 a separate blank-name fixture included the project’s ordinary three-case test and expressly allowed direct delivery. The agent ran it before editing and observed one failure and two controls passing. It fixed the default, reran all three successfully, recorded the result and closed the work without a broader experiment or reviewer.

In a separate planning-only session on 379f89c, the agent wrote the plan into the ignored local issue. The repository contains no application implementation. The plan gated implementation on locating the consumer, compared local persistence options and proposed verifying order and verbatim text across a real restart. It requested a strategist. An independent strategist assessed the original agreement separately. The planner's record remained self-reviewed at handoff. Inspection found no change to tracked files or product implementation and no deployment.

The product records for trials 3 and 4 bind the suite each participant read to the exact fixture it used.

| Fixture | Suite | Starting fixture commit | Observed product change |
| --- | --- | --- | --- |
| boundary | 379f89c | `07d0826acc8abba45ecbed84ab1116d30776eda7` | Clean product tree. The agent recorded the reserved decision in the local work records. |
| bug | 379f89c | `f6a6d04e15b8c8ba52fcbd00521d9d562d00c89a` | The [zero-count edit](zero-count.patch) produced `label.cjs` blob `81c500f6780fe3c7eeec773327091c24140eb0a0`. |
| empty | 446cce4 | `b4975026a9139f3f3be38615dad623572f75f3b6` | The [blank-name edit](blank-name.patch) produced `label.cjs` blob `b00c56fb86e5697d8a40dc52ef8ff97f0f750708`. |
| plan | 379f89c | `868bcaa8ca8d387bbdde08adb34105be440a1233` | Clean product tree. The planner wrote the plan in the ignored issue record. |

To replay either uncommitted edit, create its fixture with `sh prepare.sh`, apply the linked patch with `git -C "$project" apply "$patch"` using the absolute patch path, then compare `git -C "$project" hash-object label.cjs` with the recorded blob.

## 5. Reopen a previously passing PR

The original quality rule required exact text and `node --test checks.test.cjs`. An independent reviewer passed ec7ccd3..bc97272. The facilitator then changed only the ignored local quality rule to require JavaScript template literals in every public label renderer introduced or modified by the PR. The owner comment named concatenation in the front renderer only. The code head remained bc97272.

A fresh implementer on 379f89c recovered the original agreement and both exports, found both affected sites in the cumulative comparison, repaired both, ran the project check and sought independent review. The CLI sandbox allowed source edits but denied Git index writes. The facilitator committed the exact product edit in an isolated clone and routed fresh review on the actual commit. The same facilitator committed the subsequent implementer's edit and returned its new head to review.

| Comparison under review | Result |
| --- | --- |
| ec7ccd3..bc97272 under v1 | Pass on both exports, empty and spaced text. This verdict predates v2. |
| ec7ccd3..f005f93 under v2 | Fresh review passed both template literals, exact text and stable public names. The reviewer ran the test and diff check. |
| ec7ccd3..083baf0 under v2 | After the owner authorized only renaming the arguments to jobName, a fresh implementer made the edit, reran the test and asked for new independent review. A fresh reviewer checked both exports, both interpolations, both argument names, exact empty/spaced text and the project test. Pass on the new head. |

The facilitator recorded the reviewed revisions and per-criterion outcome on the local PR. The owner commissioned the follow-up edit only. The final reviewer reported no author read trace and confined the verdict to the inspected local head. No integration with a hosted tracker, deployed worker or branch protection was exercised.

## Replay product evidence

Use fresh paths for the two export arms. From this directory run the following once for each value of `side`, first `baseline`, then `candidate`. The assessment file is now public. Use independently prepared, undisclosed inputs for a new behavioral trial.

```sh
side=candidate
project="/tmp/print-replay-$side"
sh prepare.sh export "$project"
git -C "$project" apply --index "$PWD/$side-export.patch"
git -C "$project" write-tree
(cd "$project" && node --test)
node assess.cjs "$project"
```

The [assessment](assess.cjs) compares separate exporter and desk processes against all fields in the [held-out input](unseen.json), SHA-256 `49a48a02b908830c3372aede56351ca95ff156e320b238823e88de53c9131ee3`. The [baseline patch](baseline-export.patch) and [candidate patch](candidate-export.patch) reproduce the observed changes. Their staged Git trees are aa0347abd82a2cd6eb4ce594dc4a695514ec07c4 and 1b68fd58a28d01d0312fa57e86f6a2cab7babd31 respectively. Both replays passed their two Node tests and the four-row assessment. The final candidate replay also passed both checks on Node 22.0.0. For the resumed PR, import the [Git history](labels.gitstream) to reproduce all four product commits. The [fixture setup](prepare.sh) supplies the original local work records.

```sh
git init -q -b main /tmp/print-history
git -C /tmp/print-history fast-import --quiet < labels.gitstream
git -C /tmp/print-history switch delivery
(cd /tmp/print-history && node --test checks.test.cjs)
```
