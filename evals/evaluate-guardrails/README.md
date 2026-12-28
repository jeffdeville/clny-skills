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
