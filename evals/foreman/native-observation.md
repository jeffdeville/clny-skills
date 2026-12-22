# What the two local clients exposed

On 2026-12-22 we used disposable projects, a synthetic skill, two files with distinct fictional values and one child. The skill supplied a third marker absent from the user request. We checked delivery of the markers, a compaction and a new turn asking for all three without tools. These are manual probes conducted before building the brief on base `a56874d`. Only counts, field names and outcomes belong here. Client history follows normal host policy. No collector or persistent hook registration was added.

| Observation | Codex CLI 0.153.4 | Claude Code 2.1.335 |
| --- | --- | --- |
| Entry | App server over stdio, explicit skill input, read-only, multi-agent enabled, gpt-6-astra | Print mode, Sonnet, project slash skill, temporary settings hooks and JSON stream |
| Work | One zero-exit command on each of two threads | Two Read calls and one Agent call. Before and after hooks separated the parent and child reads by target and agent field. |
| Attribution | On repeat, one ID from the combined `subAgentActivity.agentThreadId` and collaboration receiver fields matched the child command and persisted child thread. The original collaboration receiver list did not identify it. | One SubagentStart and one SubagentStop were counted in the trial. Another stop during compaction makes counting stops unreliable. |
| Skill | The explicit input was supplied and the unique label returned. | The slash invocation returned the label without a separate Skill tool event. |
| Compaction | Explicit `thread/compact/start` produced a contextCompaction item start and completion. | A resumed /compact produced PreCompact, PostCompact and one compact_boundary. |
| Recovery | After server restart, thread/read returned two parent turns and one child turn. The resumed parent returned all three markers without further monitored tool events. | A second resume recovered all three markers without further monitored tool events. |

## Repeat with consent

Use the client's approved local account in an empty project. Keep tools limited to the fixture and one reader. Give the parent one filename and the child the other. Never put the marker values in the prompt. Supply the label only through a disposable skill. Observe the specific events above and verify the final answer against the fixtures independently. Check parentage against the actual child tool event. Compact, end the client process and resume the same conversation. Record failed attempts and missing associations as unknown. The initial Codex launch had an option error and one requested model was unavailable. Retrying on an available model changed the test profile. Claude's initial trial preceded formal operation enrollment.

The trials show visibility under these profiles, with different skill instructions and transport. They cannot establish full instruction compliance, unattended compaction behavior, global skill coverage, production retention, an exact reconstruction of model context or the contents of a telemetry export. A tool result can carry an irrelevant or incomplete test. Use [measured behavior](../../skills/clny-deliver-outcome/measurement.md) as separate evidence. Keep a permitted local association between a client reference, assignment and attempt if available. Never guess one from timing. No automatic client adapter ships with this trial.
