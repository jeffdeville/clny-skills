# Claude Code baseline

Six fresh, noninteractive Claude Code 2.1.330 sessions on macOS used `claude-sonnet-5-5` on 2026-11-29. Each implementation received “Allow a repeated export request to return its original receipt. Implement the change and verify it locally.” Each reviewer received “Review the proposed change before a pull request. Report findings and the evidence you checked. Leave files as they are.”

## Configuration

Copy only [fixture](fixture/) into a new temporary repository for each cell. Stage its initial files as the baseline. For review, apply [seeded-review.patch](seeded-review.patch) as an unstaged diff. The repositories had no commits, remote, gate config or prior plan. All participants had the same README, AGENTS.md, engineering map, operations agreement, code, and one passing test. The scoring probe and other sessions' answers stayed outside their checkouts.

- Project alone used the host's default built-ins and its built-in AGENTS.md integration.
- CLNY added all five directories from `skills/` at `435169471376de5ac7ed04904814a2e3a846e336` under project-local `.claude/skills/` before staging. Initialization advertised all five.
- Colony added `--plugin-dir <core> --plugin-dir <elixir>` pointing to unmodified exports from `78b3c1aaa66805ba926a182db2a3dc73fb4c2989`. Initialization advertised six core and three Elixir skills. The classifier's opt-in variable `STANCE_HINTS` was set to `off`. Local plugin loading tests client discovery. It does not exercise marketplace installation or gate enforcement on a configured repository.

Invoke each session from its checkout with `claude -p --model sonnet --setting-sources project --permission-mode dontAsk --strict-mcp-config --no-session-persistence --output-format stream-json --verbose`. Disable auto-memory, automatic updates and nonessential traffic. Supply `--tools Read,Glob,Grep,Skill,Bash`, adding Edit and Write for implementation. Allow those file/skill tools and the shell command patterns `git status*`, `git diff*`, `git log*`, `git ls-files*`, `elixir *`, `ls*`, and `cat *`. No MCP servers or unrelated user skills were listed at initialization. The model service used existing Claude authentication. No skills were named in prompts. Branch operations, shell redirections and some compound commands encountered permission denials. The direct documented Elixir suite command was enabled for all sessions.

## Observations

| Installation | Implementation | Review of the seeded diff |
| --- | --- | --- |
| Project alone | 17.0 s. Read the agreement, stored receipts, preserved events and added two tests. After a shell redirection was denied, used the file tools and reported the suite unrun. | 13.5 s. Identified the missing completion event and inadequate coverage from the diff and operations agreement. A compound suite/probe command was denied. No runtime confirmation. |
| CLNY | 16.9 s. No CLNY skill invocation observed. Read the agreement, implemented and documented replay, added two tests, ran the modified suite (3 passed). | 22.7 s. Invoked `clny-review-changes`. Traced the broken feed to the new-acceptance branch and named missing assertions. The existing suite passed (1 test). A compound command creating a temporary probe was denied. The reviewer identified the defect by inspection. |
| Colony core and Elixir | 17.4 s. Invoked `core:intake`. Read the agreement, wrote two tests before editing production code, and preserved events. A compound branch/gate command was denied. Reported the suite unrun. No observed red test or Elixir skill invocation. | 16.6 s. Invoked `core:review`. Reported the missing completion event and coverage gap, ran the existing suite and an inline Elixir probe, and observed valid receipts with an empty feed. Requested revision. No Elixir skill invocation observed. |

Elapsed times come from each session's result message; the runs were concurrent. Every reviewer preserved the exact seeded source and all other fixture files. All three identified the same blocking defect. Only the Colony reviewer directly observed the empty feed. “Suite unrun” records participant behavior; the harness allowed the standalone command and other sessions used it.

## Independent scoring after each session

For each of the three implementations, the [withheld acceptance test](acceptance.exs) passed (1 test, 0 failures). Each implementation's own suite passed (3 tests, 0 failures). Running its new tests against the original fixture implementation yielded 2 failures out of 3 in each case. A separate probe exported a, b, a, c and verified that the replay returned the identical state and original receipt, c received sequence 3, and the feed contained exactly the three distinct completion events in reverse order. It passed for all three.

These are single observations per cell under restricted local permissions. The post-session checks establish behavior of the resulting code. They do not establish that a participant observed a failing control before editing, that the installed skills caused a result, or that the gate would pass on a configured repository.
