---
name: clny-evaluate-guardrails
description: >-
  Audit whether a repository's guardrails would stop an unsupervised agent from delivering work that passes every check and that the owner would still reject, then propose domain-specific verification oracles. Use when asked whether checks, tests or guidance are strong enough for autonomous work, which promises exist only in prose, or how to verify visual, physical, performance, security or behavioral quality that ordinary tests miss. Not for reviewing one change, writing the charter or building the checks. Repository workflow: called from clny-configure or used on its own.
metadata:
  version: "0.22.0"
  status: draft
---

# Evaluate guardrails

**Where this fits.** Repository workflow, after the [charter](../clny-configure/references/repository-charter.md) exists and before autonomous work relies on its checks. [Configure](../clny-configure/SKILL.md) calls it for consequential promises that have guidance and no check. It also runs alone. It returns a ranked backlog for the owner to choose from.

Apply [Write for humans](../clny-write-for-humans/SKILL.md) to the result. This is an audit: write no files, install nothing and send no repository content to a new service unless the request authorizes it. Without a charter, take promises from the README, instructions and public behavior, label them as inferred and continue.

## 1. Map what would actually turn red

List the promises that matter, including the unglamorous ones: who may see what, how fast, what happens after a failure, how it looks and moves. For each, find every control and place it.

| | Guides (steer before the work) | Deterministic sensors (tests, types, linters, budgets) | Inferential or runtime oracles (critics, telemetry, drills) |
| --- | --- | --- | --- |
| Business and behavior | | | |
| Quality and architecture | | | |
| Security and reliability | | | |

Read what each check asserts and trace how it runs. Mark a control **enforced** only when it runs on the normal path, can block and would fail if this promise broke. Otherwise mark it **unproven** and say what is missing. A test that merely exercises the feature is not a control on the promise.

The **prose-only cliff** is every promise with a guide and nothing enforced to its right. Name each one with its source line. An empty cell matters only when a promise belongs there.

## 2. Ask how a passing run goes wrong

Give a fresh context the charter, code, checks and this question. Withhold your matrix and ideas until it answers.

> An agent works here unsupervised for six hours. Every existing check passes and the written request is satisfied. What are the five most likely results the owner would still reject? For each give the plausible reason an agent would do it, the actual code path, why the checks stay green and what the owner or user would see.

Prefer likely shortcuts over exotic attacks. Then compare the answers with the cliff. Verify each against the code, or in a disposable copy when permitted, and drop any that an existing check already catches. If no fresh context is available, do this pass yourself before phase 3 and label it as not independent.

## 3. Invent oracles for this domain

For each surviving threat ask what a knowledgeable person in this field would watch, measure or compare to notice. Read the [oracle patterns](references/oracle-patterns.md), then propose three to six, combining patterns where useful. Draw on at least three different ones before choosing so the first familiar idea does not win by default. An ordinary test is the right answer when it catches the failure.

Keep an oracle only if you can state all four:

- **Observation.** The domain fact it checks and where that truth comes from, independently of the code under test.
- **Must fail.** A specific plausible change here that every current check passes and this one stops.
- **Must pass.** A specific legitimate change, such as a refactor, restyle or added field, that this one leaves alone.
- **Limit.** What it still cannot see.

Swap the product's nouns for another product's. If the proposal still reads well, it is generic: make it specific or drop it. If you cannot name the legitimate change it must pass, expect it to block good work.

## 4. Return a backlog the owner can choose from

Calibrate to the recorded ambition. At proportionate ambition prefer a few cheap checks at existing seams over new infrastructure. Mention a stronger option only with the event that would justify it. Order by the harm prevented for the effort, and put the cheapest sufficient control first when two catch the same failure.

| Guardrail | Failure it catches | Build cost | Cost per run | False-positive risk | Revisit when |
| --- | --- | --- | --- | --- | --- |

Lead with the promise most likely to be broken unnoticed and a concrete example of how. Follow with the backlog, the cliff, your matrix and what you could not verify. State the four points from phase 3 for each proposal. Separate checks you ran from expectations, and say which costs are estimates.

Ask the owner to adopt, decline or defer each. Return those decisions to Configure to record with the affected promise. Adoption is a decision, not an implementation. An authorized build goes to [Implement Change](../clny-implement-change/SKILL.md) with these acceptance conditions:

- Run it on the normal check path. Exercise the public interface or rendered result rather than source text or private names. Take tolerances from the promise and leave room for machine noise.
- Show it failing on the **must fail** change and passing on the **must pass** change and the current code. Until then call it unproven.
- Make its failure message say which promise broke, what was observed and how to repair the cause.
- Keep its thresholds and expected results where a change to them is visible in review. Never weaken one to make a change pass.
