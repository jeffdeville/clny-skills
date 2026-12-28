# What we have tried, and what came of it

Read this before proposing a change to CLNY based on outside research. It records ideas that failed as well as ones that worked, so nobody pays for the same lesson twice. The [open experiments](https://github.com/jeffdeville/clny-skills/issues?q=is%3Aissue%20Experiment) hold current plans.

## Results

| Idea | Result | What would reopen it |
| --- | --- | --- |
| [A skill that audits guardrails and invents new checks](https://github.com/jeffdeville/clny-skills/issues/52) | **Rejected, December 28, 2026.** It caught 20 of 36 planted defects. A plain request also caught 20 and Configure alone caught 19. All 15 defects that everyone missed broke a promise nobody had chosen to check. [Full record](evaluate-guardrails/README.md) | A test on projects whose promises are vague or missing. The three test projects stated theirs plainly. |
| [Review lanes that decide how closely a person reads](https://github.com/jeffdeville/clny-skills/issues/51) | **Rejected, December 28, 2026.** Changes to code that agent hooks run could get past the lock in six ways. Lanes asked a person to read 387 lines and ordinary review asked for 364. Nobody was timed. [Record and evidence](https://github.com/jeffdeville/clny-skills/pull/63) · [Rejected draft](https://github.com/jeffdeville/clny-skills/pull/57) | A product repository where past changes would have been spread across the lanes. See the replay below. |
| [A drill that breaks each guardrail to see if it notices](https://github.com/jeffdeville/clny-skills/issues/53) | **Passed its first test, not adopted.** The drill, with agents asked to get past specific rules, found three real gaps in this repository that a careful read missed. One came from those agents and not the drill. Nothing extra turned up in a small invented project. [Draft and record](https://github.com/jeffdeville/clny-skills/pull/56) | Already open. It needs a real outside project and a comparison with a plain request. |
| [Removing CLNY steps that cost more than they catch](https://github.com/jeffdeville/clny-skills/issues/54) | Not run. | |
| [A second reviewer from another vendor, and shorter follow-up reviews](https://github.com/jeffdeville/clny-skills/issues/55) | Not run. | |

### Lanes on this repository's own history

On December 28, 2026 we ran the draft lane script from [the review lanes pull request](https://github.com/jeffdeville/clny-skills/pull/57) at `c65e9be` over 35 merged changes. We used a generous policy that listed `docs/**`, `evals/**`, `README.md` and `CONTRIBUTING.md` as needing no close reading. **34 of the 35 changes went to the line-by-line lane**, including 26,506 of 26,509 added lines. The only exception was a three-line fix to an install command. Nearly every file here instructs agents, so lanes cannot save reading in this repository. That says nothing about an ordinary product.

## What went wrong with the tests themselves

- **Everyone passed.** Both arms passed all 24 checks in the older [Encore comparison](foreman/encore/README.md), both controls without the skills passed the [merger comparison](https://github.com/jeffdeville/clny-skills/tree/7f8c821a79f2c52aa792a485c05d94d1393d25e9/evals/merger-baseline), and lanes ended four defects to four. Leave room for a better result. [Past bugs](past-defects/README.md) are a place to start.
- **The target was out of reach.** Evaluate Guardrails needed one more point on a five-point scale where the baseline already scored 4.58. Work out the best possible score before freezing a threshold.
- **No plain request.** Without that arm we would have credited a skill with what the model does anyway.
- **One run each.** Differences of one defect are noise. Repeat runs and set the tolerance first.
- **The answers were within reach.** Our first plan for testing CLNY on its own past bugs would have installed a plugin containing the repairs. An independent reviewer caught it before any run. Check what each participant can open.
- **The baseline was given the idea.** Shared instructions for the guardrail audit contained much of the skill being tested.

## What the outside research supports

Checked against the original pages on December 28, 2026. “Practice” means that someone reports doing it, without a comparison.

| Claim | What the source shows |
| --- | --- |
| Shorter follow-up reviews stop endless loops | **Measured at one company.** [Anthropic](https://claude.dev/blog/solving-code-review-at-anthropic/) found 59% of late comments were on code present since the first pass. Pull requests needing five or more rounds fell from 8.9% to 1.5%. Four changes shipped together, so the round limit has no separate result. |
| Extra harness steps cost 23% to 89% more | **Measured on a toy support desk, not coding.** In [Anthropic's study](https://claude.dev/blog/unhobbling-agent-harnesses/) the 89% came from a reviewer on every tool call. |
| Harness steps should be removed one at a time | **Reported from practice.** [Anthropic](https://www.anthropic.com/research/harness-design-long-running-apps) cut many at once, could not tell which mattered and went back to single removals. |
| Long skills help less | **Measured across 87 tasks.** In [SkillsBench](https://arxiv.org/abs/2602.12670) comprehensive skills gained 0.7 points and standard ones 21.5. Thirteen tasks got worse with skills. |
| Context files raise cost | **Measured on older models.** [This study](https://arxiv.org/abs/2602.11988) found no significant change in success and over 20% more cost. |
| A reviewer from another vendor finds different defects | **Early and mixed.** In [one unreviewed study](https://arxiv.org/abs/2610.01471) a single review by another vendor's model was no better than a fresh review by the same model. In its first run, one of each found 56.7% of planted errors, against 42.7% for two of the same. That was not clearly better than two reviews by the other vendor's best model. |
| Sorting changes by path saves review time | **A proposal.** [Pant](https://utsabpant.com/blog/how-much-human-review-is-enough) gives no measured saving. [Anthropic](https://claude.dev/blog/our-prs-doubled-every-45-days/) first tried a rule tree that included risky files, and it flagged too many safe changes. |
| Guardrails can be silently broken | **Practice, with concrete cases.** See [Pant's policy tests](https://utsabpant.com/blog/policy-as-code-for-coding-agents) and [one factory's incident log](https://github.com/coleam00/ai-software-factory/blob/main/docs/incidents.md). |

## Add a result

Add or update one row in Results when an experiment ends, whatever the outcome. Say what was compared, the numbers, and what new evidence would justify another try. Link the full record. If the test was flawed, add that to the list above. Never change a threshold after seeing results. Record a new experiment instead.
