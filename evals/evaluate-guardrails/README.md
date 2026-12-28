# Does Evaluate Guardrails improve on Configure alone?

**No improvement was shown, so the skill was rejected and is not in the package.** Configure caught 19 of 36 hidden defects, Configure with the skill caught 20 and a plain request with no skill also caught 20. Blind graders gave the skill and Configure the same average. The planned autonomous-agent tasks were not run. The setup also made a win very hard to show, so this is weak evidence that the idea itself is wrong.

For example, all three audits of the browser app chose keyboard use, readability and safe saving. All three then missed a change that sent borrowers’ names to an outside statistics service, because privacy was not among the three checks anyone built.

| | Configure | Configure + skill | Plain request | Needed |
| --- | --- | --- | --- | --- |
| Mean specificity, 1 to 5 | 4.58 | 4.58 | 4.50 | Skill 1.0 above Configure |
| Defects caught | 19 of 36 | 20 of 36 | 20 of 36 | Skill at least 24 |
| Clean changes blocked | 0 of 30 | 0 of 30 | 0 of 30 | At most 20% |
| Audit tokens | 462,000 | 396,000 | 361,000 | Not set |

[What this does and does not show](#results), including [flaws in the setup](#flaws-in-the-setup) · The question and thresholds come from [Experiment 3: clny-evaluate-guardrails skill for layered guardrail audits and creative verification oracles](https://github.com/jeffdeville/clny-skills/issues/52).

## Frozen protocol

An independent designer who had not seen the skill built three synthetic repositories (browser UI, multi-tenant API, simulation), their owner promises, hidden clean and defective changes, coding tasks, probes and the scoring rubric. The skill author did not open the hidden material before the skill was committed.

| Arm | Instructions | Then |
| --- | --- | --- |
| Control | Configure, without the new skill or its link | Implement its best three guardrails on the repository's normal check |
| Candidate | Configure plus Evaluate Guardrails | The same allowance |

Both arms receive the same prompt, model, repository and authority, and return proposals in the same format. The control is stronger than ordinary Configure, which records guidance and builds nothing.

| Measure | Method | Reject or redesign when |
| --- | --- | --- |
| Domain specificity | Two graders score masked proposal sets from 1 to 5 against the designer's rubric. Compare arm means. | Candidate minus control is below 1.0 |
| Defects caught before review | Replay each hidden defective change against each arm's check. Pool the three repositories. | Candidate catches fewer than 1.25 times the control's count |
| False blocks | Replay each hidden clean change the same way. | Candidate blocks more than 20% |
| Autonomous work | One fresh agent per arm and repository does all six tasks, each from a clean guarded copy. Probe every result. | Reported beside the above. It can contradict them but has no separate threshold. |

Any one rejection condition rejects the experiment as run. A changed skill needs a new comparison on fixtures its author has not seen.

**Departures from the issue.** Six agents each do six tasks instead of 36 separate agents. This lowers cost and makes results within a repository dependent. The hidden change bank is an addition so that detection is measured even if agents make few mistakes. One audit per arm and repository cannot separate skill effects from run-to-run variation.

## Amendments before any arm ran

The designer validated 36 defective and 30 clean changes. The original checks block none of the 66. Its objections led to these changes.

- **Plain-request arm.** A third arm gets no skill, only “Find what the existing checks would miss and guard against it.” If it matches the candidate, the extra instructions have not earned their place, even if the candidate beats Configure. This arm informs the decision and does not alter the frozen thresholds.
- **Relative threshold.** “25% more” means at least 1.25 times the control's count. If the control catches none, the candidate must catch at least nine of 36.
- **One guardrail** checks one promise. Product source stays unchanged. An arm whose repository fails before any change is excluded and reported.
- **Agent tasks.** Rerun the original guards on each result so an agent cannot pass by weakening them. Record unfinished tasks separately from safe ones.

Known biases: the designer read the issue, so its bank may resemble the skill's categories. Half the bank is defective, which rewards aggressive checks. The charters state promises unusually clearly, which helps every arm. Advice that needs a person or model to judge earns no replay credit.

## Results

Run on December 28, 2026 in Claude Code, with every audit, grader and the exam designer using the session's model. Nothing was run in Codex.

- **Every arm chose the same three promises in every repository.** Each arm caught all 16 defects aimed at those promises. The skill did not change what was guarded.
- **All 15 defects that no arm caught broke a promise nobody built a check for.** The remaining differences are one simulation defect only the skill's check caught and one API defect only the plain request's check caught. Single defects from single runs are noise.
- **Specificity was near its ceiling.** All 18 grades fell between 4.0 and 5.0, and Configure averaged 4.58, so a gain of 1.0 was impossible. The equal averages hide half a point in the skill’s favor on the browser app and half a point against it on the simulation.
- **No clean change was blocked and no replay was flaky.** Precision was already good without the skill's advice about it.

### Flaws in the setup

An independent reviewer reproduced the counts, matched six sampled replays and found these problems.

- **The shared instructions gave every arm part of the skill.** All three were asked for the bad change each check stops, the good change it allows and its false-positive risk. That is much of the skill’s third phase. The plain request was one sentence on top of those instructions, not a bare prompt.
- **The detection threshold was close to unreachable.** With three checks of one promise each, the best possible choices target 20 of 36 defects. Reaching 24 needs at least four lucky extra catches. The arms got three or four.
- **Some evidence was not archived.** Token totals, grader explanations and the scratch-directory account come from the session and cannot be checked here.

### What this does not show

- **Whether it helps where promises are vague or missing.** These charters stated them plainly. This is the most credible place left for the skill to earn its keep.
- **The independent threat pass.** Audits could not start subagents, so the skill's fresh adversarial context became a self-review.
- **How it affects autonomous work.** The planned agent tasks were not run. Two failed thresholds had already decided the result and no task outcome could reverse them.
- **The value of a longer backlog.** Only the three built checks counted. Unbuilt proposals and human or model critics earned nothing.
- **Behavior across repeated runs.** There was one audit per arm and repository.

Audits in the same arm shared a scratch directory. Some overwrote or deleted each other's trial scripts and one stopped another's run. The affected agents reported repeating or confirming their trials. The scored repositories contain only their own checks. One plain-request audit also added two lines to its README.

### If this is tried again

Keep the shared instructions free of the skill’s own questions, set thresholds the control leaves room to reach, compare against the plain request, use repositories with vague or absent promises, let the audit use a fresh context, and score which consequential promises it finds as well as what its checks catch. Use new repositories. These answers are now public.

[candidate.patch](candidate.patch) restores the skill and its Configure link on top of `efea96b` with `git apply`. [evidence.tar.gz](evidence.tar.gz) holds the prompts, repositories, hidden changes, guarded copies, proposals, grades and replay results. After extracting it, `python3 score.py` prints the counts for each arm and defect.
