# Does Evaluate Guardrails improve on Configure alone?

Protocol frozen before any arm ran. Results are added below without changing it. The question and thresholds come from [Experiment 3: clny-evaluate-guardrails skill for layered guardrail audits and creative verification oracles](https://github.com/jeffdeville/clny-skills/issues/52).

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
