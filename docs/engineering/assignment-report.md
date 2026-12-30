# Check what happened to a supervised assignment

Use this local report to find work that never started, a reply that still needs a decision, or a decision that failed verification. One maintainer records the events in a private file outside the repository. The command reads that file without changing it.

```sh
uv run --no-project python scripts/colony_evidence.py /path/to/private/events.jsonl
```

## Try one example

Put these two lines in a temporary file. The first records why a review should happen. The second records why it could not start.

```jsonl
{"v":1,"project":"demo","run":"day1","seq":1,"event":"e1","assignment":"r1","kind":"opportunity","issue_path":[65,68,83],"feature":"review","rule":"review-v1","reason":"new change","context":"supervised","eligible":true}
{"v":1,"project":"demo","run":"day1","seq":2,"event":"e2","assignment":"r1","kind":"skip","disposition":"blocked","reason":"reviewer unavailable"}
```

With only the first line, expect `pending` and zero attempts. Add the second and expect `blocked`. An eligible opportunity that stays pending after its deadline warrants investigation. Check the original issue and independent runner receipts. This file cannot tell you about an omitted first entry, a missing final entry or a deadline on its own.

## Record one line per event

Use newline-terminated UTF-8 JSON. Keep the private file and the output under the project's access and retention rules. Use opaque IDs and short reasons. Keep prompts, secrets, transcripts and personal data out. The report uses a stable hash of project, run and assignment as a lookup aid. Someone who knows those values can reproduce it. Keep the report private.

Each line needs the seven common fields shown above through `kind`. Start `seq` at 1 for each project and run and advance by one. Runs may interleave. Give each new event its own ID within the run. Use nonblank strings for text and identifiers. Use exactly the additional fields below.

| Event | Fields and meaning |
| --- | --- |
| opportunity | Record before dispatch. Give the root-to-leaf `issue_path` as distinct positive issue numbers, `feature`, versioned `rule`, `reason`, `context` and `eligible` (true, false or null for unknown). |
| skip | For eligible work only, before any start, record `disposition` (blocked, bypassed or disabled) and `reason`. Record at most one skip. |
| start | Record actual starts even if the opportunity was skipped, ineligible or uncertain. Give a run-wide unique `attempt`, the `role` and `intended` provider, client and model as one string. |
| return | Give the same `attempt`, `observed` provider, client and model or null, `status` (completed, failed, interrupted or stale), and `manual` (true if a person relayed the result). Include `input` for uncached tokens, `cached`, `output`, `duration_ms` and `charge_micros` in millionths of a US dollar. Each measurement is a nonnegative integer or null when unavailable. |
| late_return | After an interrupted return, record the final receipt using the same fields as a return. Its status must be completed, failed or stale. |
| decision | Link to the returned `attempt`. Give the parent's `choice` (accept, redirect, defer, stop or continue), `reason` and `revision` of the work it considered. Only a completed attempt can be accepted. |
| verify | Give the `decision` event ID, the same `revision` and a `result` (confirmed, refuted or inconclusive). |

## When a reply arrives late

Suppose the connection drops during attempt A. Record an interrupted return if you observed that interruption. Record **final measurements only**, even when you know how much time or money had accrued at disconnection. For example, if the connection dropped after 10 ms but the final duration is unknown, record `duration_ms` as null. Keep partial estimates outside this file. The reader cannot distinguish a partial number from a final one. A missing reply alone cannot tell you whether the worker stopped. Check the runner before authorizing a retry.

1. If you retry after a return, give attempt B a new ID on the same assignment.
2. If A’s final receipt arrives later, append a `late_return` for A. The report fills gaps in either receipt and counts A once. If either reply needed a manual relay, A counts as manual. Previously recorded measurements and provider identity must agree wherever both are known.
3. Decide what to do with A’s new result. Decisions about its interruption stay in the history. They cannot settle a later completion. B still determines the assignment’s headline.

If billing arrives after a completed reply, append the same receipt kind, attempt and status with a new event ID and sequence number. Fill in the missing charge. Do the same for a manual redelivery, setting `manual` to true. Previously known values cannot change. The report counts one return and preserves any decision. Replaying an event with its original ID requires all fields to match.

This version handles sequential attempts. It cannot describe a second start before the first attempt has a recorded return or a blocked retry after an earlier start. Keep those observations in the independent supervision record and mark the report incomplete for that assignment. Never invent an interruption to make a retry fit.

A conflicting replay, gap in the sequence or malformed record stops the report with exit code 2 and no partial output. The error identifies the line when known. Reconcile it with the original evidence before trusting totals.

## Read the result

Assignments appear in order of their first opportunity. To match a `ref`, take the first 16 lowercase hex digits of the SHA-256 of the ASCII bytes of `json.dumps([project, run, assignment], ensure_ascii=True, separators=(",", ":"))` in Python.

The report keeps the original eligibility and any `prior_skip` alongside actual starts. A blocked review can resume on the same assignment. For work that started despite a restriction, investigate the reason separately. This report records what happened without granting permission.

Read `history` in start order. It keeps each attempt’s statuses and decisions, including the status at each decision and its verification results. Append a new decision when a deferral ends. Append another verification of the same decision and revision if a later defect changes the result. A change of revision needs a new decision. The headline shows the latest start, its latest applicable decision and that decision’s latest result.

A verified assignment can have a **refuted** result. Read both fields. Earlier attempts still contribute to counts and usage. For each measurement, `known` sums recorded values and `missing` counts attempts without that value, including unanswered starts. Zero known charges with missing measurements leaves total cost unknown.

This command does not start workers, authenticate providers, grant merge permission or estimate the benefit of a feature. Keep the receipts for those decisions separately.
