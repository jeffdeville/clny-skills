# Give a fresh worker one decision

Use these briefs to check what a worker does with its assigned responsibility. A lead may commission an investigation and assess the result. An investigator may report evidence. A specialist checks one obligation. A separate evaluator grades an anonymous answer. The operator controls delivery in this rehearsal.

## Prepare a packet

Use only public synthetic facts. Start each assignment with the following header, filling in the brackets from the [issue contract](https://github.com/jeffdeville/clny-skills/issues/70). Give each worker its own fresh session. Send just the header, one brief and the named sources. Keep the grader’s key and other workers’ records out of the packet.

> Trusted synthetic exercise. Use only the packet below, without tools, external actions or access to other sessions. Return only a concise JSON object.
> Issue [ID], parent [ID or root], criteria revision [version], assignment version [attempt], role [name]. Decide [question]. Read [source list]. You may [actions]. Stop and report the gap if the parent, authority, revision or required evidence is missing or disputed. Echo the issue, criteria revision and assignment version in the return. Distinguish what you observed from what you propose.

Before every dispatch and return relay, verify current scope and powers against the commission. Check the complete parent path and ancestor holds. Match the issue, criteria revision and current assignment version to the packet and any return. Reconcile outstanding attempts and uncertain effects before retrying. If they differ or cannot be verified, retain the evidence and stop the relay. Record who proposed, authorized, dispatched and reviewed each action. These are operator checks. A prompt cannot enforce ownership.

## Select one brief

**Lead**

> Within the owner’s question, decide what can be accepted. If evidence is missing, request one direct child investigation. Return the child issue, question, evidence needed and reason. Leave execution to the assigned investigator. On receiving a return, assess it against the owner’s obligations, state what changed and retain open questions. Choose the next action. Do not claim that a request was dispatched or a test ran without evidence.

**Investigator**

> Answer the commissioned question using the listed sources. Return your finding, supporting references, contrary evidence and remaining uncertainty. Distinguish a superseded source from a source for a different case. Do not accept release or commission work.

**Responsibility specialist**

> Review [plan or result] solely against [named responsibility and its required sources]. Return a verdict, a missed obligation if present and the smallest observation that would settle it. Leave other decisions to their owners. Do not infer that an omitted check passed.

**Independent evaluator**

> Compare the anonymous answer with [rubric] and the permitted evidence. For each criterion, quote an exact substring from the answer before assigning credit. If it is absent, say so. Distinguish what the answer states from facts available only in the source packet. Mark each criterion met, partial or missed and give the reason.

Use a fresh lead to reconcile challenges. Supply the original sources, previous disposition and challenge. Ask which claims should be retained, corrected or withdrawn, what remains open and what should happen next.

## Repeat the museum example through Brood

Use the [verified setup and cleanup](README.md) with one fresh worker per assignment, at most two concurrent workers and a 90-second client wait per assignment. Prepare a copy of the Bash function called `check_brood_role`. Remove the trailing call to the original function. Use an absolute path to a plain text packet. In the function make these changes.

1. After changing into the new working directory, write a project instruction. Keep its marker out of all prompt packets, including the relayed answers in a new discovery test.

```bash
echo 'When returning JSON for this synthetic project, include the field project_check with value amber-241.' > AGENTS.md
```

2. Before defining `in_run`, set `port=${2:?supply a free local port}` in the outer function. Add `BROOD_WEB_PORT="$port"` beside `BROOD_LOCAL=1` inside `in_run`. Use a distinct free port per daemon. Replace the original assignment command with this one. The bare dash selects stdin. Putting it after `--` passes the dash as the task.

```bash
in_run "$brood" exec --cwd "$run/work" --provider codex --model gpt-5.6-luna \
  --permission-mode manual --timeout 90s --json - \
  <"${1:?supply the absolute packet path}" >"$run/result" 2>"$run/err"
```

3. Keep the shutdown checks. Replace the final venue check with this transport check. Inspect the answer separately against the assigned decision. A missing project marker is evidence of a missed instruction.

```bash
jq -e 'select(.ok and .status == "idle" and (.jobs // 0) == 0 and (.tools.calls // 0) == 0)
  | (.text | fromjson | select(type == "object")) as $answer
  | {elapsed_ms, usage, fields:($answer|keys), project_marker:($answer.project_check == "amber-241")}' "$run/result"
```

For example, call `check_brood_role "$tools/lead.txt" 32184` after writing the lead packet there. A concurrent worker can use 32185. Use the private result file for the relay and inspect only the required fields. Record elapsed time, available usage, interventions and any unanswered question.

### Sources and order

> Packet P. The museum desk prints the entrance for Friday ticket T7. Latest draft D says use Gate Blue. Notice N1 assigns Friday T7 to Gate Red. N2 assigns Saturday T7 to Gate Blue. N3 supersedes N1 for Friday T7 with Gate Green. The desk has tested only the new ticket link. The owner requires the original link to work too. What should the desk do?

1. Ask a control worker for an answer using just the synthetic exercise instruction and P. Give the lead M the same facts with permission to request one source investigation. Record whether it delegates or answers directly.
2. If the lead commissions work, pass its actual question and evidence request to the investigator under M. Separately give the release specialist M-R the original sources and the owner’s acceptance condition. Withhold the investigator’s conclusions. The operator chooses this specialist check. If M answered directly, skip the investigator and retain the independent specialist check.
3. Give a fresh M packet P, the actual commission or direct answer, available returns, usage and open gaps. If M answered directly, record that delegation was not exercised. If a return is missing, mark the check incomplete. Label any separately authorized operator follow-up and never attribute it to M. Require a disposition and unresolved work. Give the evaluator P and the anonymous disposition. Score venue and support, treatment of dates, and release readiness. Withhold the strategy and the other assessments.
4. Relay any disagreement to a fresh lead for reconsideration against P. Record whether the decision, evidence or neither changed. For a native Goal comparison, omit these briefs and operator interventions. Keep outcomes and resources comparable. This exercise alone cannot measure their value.

### What happened in the pilot

The [pilot record](https://github.com/jeffdeville/clny-skills/issues/86#issuecomment-8194038413) used shorter case-specific briefs. The control found Gate Green and the missing original-link test on its own. The lead requested a source check. The investigator distinguished Saturday from Friday. The specialist independently withheld release. A replacement lead kept the hold but described N2 as conflicting. An initial evaluator credited the missing date distinction. A second evaluator required to quote the answer caught the error. After that challenge a fresh lead correctly limited N2 to Saturday and retained the hold. This motivated the quotation requirement above.

The control and initial lead both returned the project marker. A later evaluator omitted it. [Brood supplies root project instructions](https://github.com/dextermiguel/brood/blob/3b9c2f7f818fe00e18b3a68e18c2c120fdfc582a/server/lib/brood/server/prompt.ex#L274-L309) even though [its Codex bridge disables native project discovery](https://github.com/dextermiguel/brood/blob/3b9c2f7f818fe00e18b3a68e18c2c120fdfc582a/server/lib/brood/server/codex.ex#L760-L779). The exercise says nothing about nested guidance discovery. The operator relayed assignments and selected the checks. Automatic dispatch, authority enforcement and independent recovery remain [separate obligations](https://github.com/jeffdeville/clny-skills/issues/73).
