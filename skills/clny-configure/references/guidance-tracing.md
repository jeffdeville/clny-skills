# Configure automatic guidance-read tracing

Read tracing is the default evidence source for a configured Git project. Configure sets it up for the clients the project uses, as part of the ordinary configuration change. Users do not select a strategy, invoke a tracing skill, or run a command after a feature. Use native PostToolUse events. If setup lacks access, requires host trust or is blocked by managed policy, report that specific condition and leave the ordinary edit and review routes usable.

1. From the adopted scope map, write `.clny/guidance-files.json` as a JSON object mapping stable guide labels to their readable Markdown paths. Include the engineering map, adopted component guides, and scoped local overrides. Repository-relative paths keep shared configuration portable. A resolved installed guide may need a client-specific path or a pinned accessible copy. Multiple labels may identify different client installations of the same component. The engineering map owns adoption and policy. This file only selects paths for the recorder.
2. Register the installed [trace_guidance.py](../scripts/trace_guidance.py) as a command hook in each configured client. Use a shell-quoted stable interpreter and installed script path accessible in that client's execution environment. Keep machine-specific absolute paths in machine-local configuration. Resolve the script relative to this installed skill when configuring a linked or copied install. Merge the PostToolUse entry with existing hooks, preserve unrelated settings and reuse an identical entry on reconfiguration. A shared user-level hook can serve several repositories because the recorder checks for each project's registry. Follow host trust requirements. [Claude Code hooks](https://code.claude.com/docs/en/hooks) · [Codex hooks](https://developers.openai.com/codex/hooks)
3. In the normal editing and review instructions, tell agents to read applicable registered files with Read or a direct `cat path` where available. A multi-file plain cat is supported. Tracing runs automatically. Other forms of access, injected context, and truncated or partial reads have incomplete evidence. Interpret each record as an observed tool operation naming a registered guide. Some hosts return plain text without an exit status. Where success, range or delivery is unclear, record that limit.
4. Confirm a direct read of one registered guide yields its label in the current worktree's Git metadata under `clny-guidance-traces/`. An unrelated file should add no entry. Repeat this check in the actual implementation and review profiles if they differ. Record the client, trust setup and sandbox profile used. The installed walkthrough observed a Codex event with persisted handler trust and workspace-write access. A read-only review using invocation-scoped trust produced no event. The cause of that difference is unknown. An unavailable hook requires a degraded-coverage finding. Do not claim automatic tracing from configuration text alone.

For example, Claude Code reads project hooks from .claude/settings.json and Codex CLI supports .codex/hooks.json. Substitute the installed command and merge the entry into the host configuration. A typical command is a shell-quoted Python executable followed by the shell-quoted absolute path to the installed recorder.

```json
{"hooks":{"PostToolUse":[{"hooks":[{"type":"command","command":"COMMAND"}]}]}}
```

The recorder writes local JSON lines grouped by a hash of the host session ID. Each line contains the time, tool and matched guide labels. No file contents, raw command, chat or access token is retained. Attribute an event to a feature only when the native session identity and its timing are known for that feature. Use the local helper below to compare session identities and select the phase interval. Keep raw trace files, session identifiers, timestamps and transcripts out of tool output sent to a model or a PR. For a session spanning multiple tasks, use the relevant task and phase interval. Distinguish the implementer’s session from the independent reviewer’s own reads. The newest trace file, a shared checkout or the reviewer's read cannot establish what the implementer consulted. When no binding is available, record implementation consultation as unknown. Review the available trace with the actual diff and local exceptions. A missing event leaves consultation unknown. Share only relevant conclusions under the project's existing disclosure rules. The worktree owner can discard the trace directory under Git metadata after review.

## Implementation handoff

For direct edits and planned increments, the agent captures the base revision and implementation start time before editing. After committing, bind the actual author's session, end time and decisions to that increment's base and head in the originating checkout. Use ordinary direct reads of registered guidance during the work. A decision names the registered label, changed path and how the guide affected an implementation choice. If inputs are unavailable, report author consultation as unknown in the handoff. Never reconstruct missing reads or use the review session as the author.

Run the installed [local handoff helper](../scripts/author_handoff.py) from the project's worktree. The examples use its path in this suite's checkout. In Codex it hashes the current native thread ID locally. In another host, an authorized local adapter can pass the SHA-256 digest of the actual author or reviewer session using the corresponding session option. Keep IDs and private adapter input out of prompts and command output. Capture the phase times locally with Unix seconds; delimit only this task. Repeat the decision option for each decision the author can substantiate.

```sh
python3 skills/clny-configure/scripts/author_handoff.py record \
  --base "$base" --head HEAD --started "$started" --ended "$ended" \
  --decision "$label" "$changed_path" "$reason"
```

The local record is created exclusively under this worktree's Git metadata after the head exists. If a coordinator commits the agent's edits, preserve that author's exact range and phase in a private host handoff. Record subsequent agents' contributions separately. A branch name or Git author email cannot identify the native tool session.

## Independent review

Start with the actual PR base and head. In the author checkout, list the recorded increments contained in that comparison and inspect each relevant pair. Use full revisions from the list. In a sibling worktree use the original checkout via `--author-worktree` on both commands. A separate clone without access to the original metadata returns unknown. No record travels with a push.

```sh
python3 skills/clny-configure/scripts/author_handoff.py list --base "$pr_base" --head "$pr_head"
python3 skills/clny-configure/scripts/author_handoff.py inspect --base "$increment_base" --head "$increment_head"
```

The helper compares identities and phase times locally and returns matched decision statements. Use only that summary in model context. Do not open raw traces, transcripts or the private binding in a model tool call. Review the exact increment diff, check each rationale against the actual implementation, and check whether the PR head still carries that behavior. Record any uncovered range or unavailable identity as unknown. These local records rely on trusted participants and are disposable. A match supports access; the reasoning and final behavior still require independent judgment.

## After configure

1. From the actual project root, run the [guidance reachability check](contract-and-rubric.md#check-root-reachability) on an independently selected set of expected guides. Check each distinct human and editor entry point. An installed package alone does not establish project adoption.
2. Run the project's documented validation procedure. For CLNY itself this is `uv run --no-project python scripts/check_suite.py`. It covers package metadata, guidance routes and the tool regressions.
3. Verify the effective hook registration, recorder revision and registry in each actual profile. Exercise a direct registered read and an unrelated read. Compare the expected label locally using only a bounded summary. Synthetic hook input verifies routing and filtering; native delivery requires a real host event. Keep profiles with unavailable trust, delivery or attribution explicitly unverified.
4. After the next committed change, have a fresh reviewer discover the author's covered range through the ordinary review entry point. Record the result and keep missing evidence visible. The presence of a local trace does not measure adherence on its own.
