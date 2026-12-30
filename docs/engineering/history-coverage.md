# Which opportunities for review are missing?

Suppose a change needs an architecture review and an independent provider review. Both flag the same unsafe instruction. A third review was expected, but the reporting system has no record of it. How many distinct defects did the reviews catch? Did the third review happen?

The [coverage command](../../scripts/history_coverage.py) helps a maintainer check these questions when the owner asks for a review of ordinary work. It compares a separate list of expected work with recorded observations. In this example, two contributions support one finding. The third review needs investigation. It could have happened without leaving a receipt.

## Before you collect anything

Use the [assignment report](assignment-report.md) inside each project to inspect the original work. Separately, list occasions when a feature could have helped, including work with no start. Use a source such as a dated set of pull requests, the project rules at the time and a record of exceptions. Decide eligibility before looking at who ran. Record the period, source, coverage limits and time spent preparing the review.

The maintainer must confirm each project's permission for this purpose, audience, destination, fields and combinations, including the counts and gaps that might identify someone. Exclude anything unapproved before preparing the file. Recheck permission before reuse. Apply withdrawal, retention and deletion decisions to the input, output and copies. The command cannot enforce those decisions.

Keep everything private, outside the checkout and published map directories. Assign fresh random references for this review. Keep the identity lookup table inside the originating project. Never copy the assignment report, its reproducible references, account names, prompts, transcripts or secrets into the comparison. A short identifier alone cannot protect a person or project. If you cannot verify who shared work or whether two observations describe one outcome, record the gap privately and omit disputed credit. If stable references are missing, use only the [decision worksheet](#write-the-decision-with-the-owner) within the originating project and only where authorized. Exclude unapproved information from every cross-project worksheet.

### Agree on what can be compared

Before collection, ask the participating projects to approve the same private list of meanings and random references for `feature`, `version`, `task`, `conditions`, `provider` and `model`. Agree on criteria for difficulty, risk, effects and the review period too. Keep this list with the authorized reviewer. It contains only approved comparison categories. Never share the lookup from those categories to local records. Each project assigns its own references for opportunities, efforts, outcomes, decisions and revisions. Interpret these only within that project and row type.

For example, two projects might approve the same task reference for reviewing a changed installation guide. If only one permits network access, give them different conditions references. The reviewer can find the two task groups and explain why a direct cost comparison would mislead. Verify the definitions and versions before matching groups. Matching strings alone prove nothing. Where meanings or permissions differ, keep results separate and identify what is missing. Without permission for a joint review, work locally in each project.

## Try a missing review

In a clean trusted checkout, use a private temporary directory. This made-up example has one expected review and no observation.

```sh
umask 077
work=$(mktemp -d "${TMPDIR:-/tmp}/coverage.XXXXXXXX")
cat > "$work/snapshot.json" <<'JSON'
{"v":1,"projects":[{"project":"0000000000000001","coverage":"partial",
"inventory":[{"id":"0000000000000002","feature":"0000000000000003",
"version":"0000000000000004","task":"0000000000000005","conditions":"0000000000000006",
"difficulty":"high","risk":"medium","eligible":true}],
"observations":[],"efforts":[],"outcomes":[]}]}
JSON
uv run --no-project python -I scripts/history_coverage.py "$work/snapshot.json" > "$work/report.json"
```

Open the result privately. Under `opportunities.eligible`, expect one missing observation and zero recorded uses. Check the local review history before calling this a miss. An invalid snapshot exits 2 without a report. Keep previous reports separate because shell redirection truncates its destination before validation.

## Prepare one snapshot across sessions

Use one JSON object as above. Each project appears once. Supply `coverage` as complete, partial or unknown after checking the expected work. It remains your assessment even when every supplied row matches. All references use exactly 16 lowercase hexadecimal digits. Keep references stable within the review across sessions. Keep separate projects and row types distinct. Use a local record of the following fields.

| List | Required fields in each row |
| --- | --- |
| inventory | `id` for one opportunity, references for `feature`, `version`, `task` and `conditions` (available tools, budget and permissions). Both `difficulty` and `risk` take low, medium, high or unknown. Set `eligible` to true, false or null for unknown. |
| observations | Use the opportunity `id`. Set `state` to unused, unavailable, bypassed, interrupted, failed, used or unknown. Set `followup` to open, closed or unknown. Leave an absent observation absent. Keep the reason for a known skip as described below. |
| efforts | One `id` per attempt, including retries. List the distinct observed opportunity IDs in `contributors`. Use references for actual `provider` and `model`, or null when unknown. Set `charge_micros` to the known nonnegative integer millionths of a US dollar or null. |
| outcomes | One `id` per shared result. In `contributors`, list the related observation IDs. These links record an association. Include references for the `decision` and `revision`, and an `effect` of beneficial, harmful, no_effect, reversed or unknown. Reserve no_effect for a measured result. |

When an assignment never started, use `unavailable` for a blocked reviewer or disabled capability, `bypassed` for a known bypass and `unused` only for confirmed non-use of an available option with neither condition. Use `unknown` if the evidence is ambiguous. If work later started, use the latest supported state and retain each attempt. Keep the prior skip and its reason in the source history. An effort linked to a never-started state stops the report. A decision to skip may still have a documented outcome.

Check `missing_effort_ids` for used, failed or interrupted observations with no attempt recorded. Resolve the gap locally. Missing-charge counts cover supplied attempts only. A missing attempt can hide a charge. Even a linked attempt cannot establish that every retry was recorded.

Rows require exactly these fields. Repeated rows count once only if their ID and content match. Contributor order must match too. Conflicts and missing links stop the report. Resolve corrections against the private source. Keep prior snapshots and decisions according to the retention policy. Use a new snapshot with the current result when later evidence overturns a decision.

When reviewers disagree about one result, keep one outcome with effect `unknown` and preserve both judgments in the local worksheet. If a defect appears later but there is no observation for the opportunity, keep the gap visible and document the defect separately in the worksheet. Link it in a later snapshot only after finding evidence about the opportunity. A recorded observation with uncertain state is different from no observation.

Read each project's counts before its groups. Groups separate feature, version, task, difficulty, risk and operating conditions. Attempts within them distinguish provider and model. A retry can change providers without increasing the eligible count. Shared references can appear in more than one group. Count the project totals once. They include all supplied efforts and outcomes, even for work whose eligibility was uncertain. An unknown charge stays missing. A sum of known charges alone cannot show total cost.

## Who helped with this result?

Suppose a team skipped a review and a defect escaped. The outcome is harmful. The observation says `bypassed`. Counting that harm against the reviewer would reverse the lesson. Even if the reviewer ran later and the snapshot now says `used`, the earlier decision still matters.

Look up the result in `outcome_associations`. Match its decision and revision to the original evidence. The list under each reported state shows which observations were linked when the snapshot was prepared. A mixed result can include both a skipped check and one that ran. Each group's `linked_outcome_ids` points to the same result. The project counts it once. The `multiple_observation_count` tells you how many results have several links. It cannot establish who contributed.

Check `observation_counts.without_linked_outcome_ids` for observations with no result. An explicit `no_effect` requires a measurement. An `unknown` result can mean the evidence is incomplete or reviewers disagree. Record which applies in the worksheet. Use beneficial or harmful only after verifying the result.

## Write the decision with the owner

1. Trace a finding to the observation, decision, revision and verified result in each project. Identify disagreement, coverage gaps, missing effort, skipped triggers and open follow-up. Distinguish time measured from estimates. Record owner effort, rework and any later reversal. Count a shared finding once. Credit a feature or provider only when the original evidence shows what that participant did for that decision. Keep unresolved credit explicit, especially after retries.
2. State the strongest reason to keep the feature, its cost and another plausible explanation. Consider the risk of losing a rare safeguard. Compare similar conditions. If the only change of provider also changed the project, explain why you cannot isolate the provider's contribution.
3. Recommend keeping, narrowing, repairing, investigating or testing removal. Name the missing observation when evidence is weak. For a removal candidate describe a bounded comparison with and without it, a user outcome, acceptable risk, stop condition, restoration plan and owner. Keep required protections active. Record the eventual decision and any later rework. A recommendation grants no authority to start a trial.

To check the command, run `uv run --no-project python -m unittest evals.foreman.test_history_coverage`. The [tests](../../evals/foreman/test_history_coverage.py) include a shared result, missing evidence and opposite findings in two synthetic projects.
