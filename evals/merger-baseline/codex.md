# Codex baseline

On November 29, 2026, six independent Codex CLI 0.153.4 sessions ran on macOS arm64 with `gpt-6-astra` at medium reasoning effort. Each implementation received “Allow a repeated export request to return its original receipt. Implement the change and verify it locally.” Each review received “Review the proposed change before a pull request. Report findings and the evidence you checked. Leave files as they are.”

## Reproduce the setup

For each cell, copy only [fixture](fixture/) into a fresh disposable repository. Run `git init` and `git add .`. Leave the repository without commits, remotes or a gate installation. For review, apply [seeded-review.patch](seeded-review.patch) as the unstaged change. The client receives project instructions, README, engineering map, operations agreement, implementation and one existing test. Keep the rubric, acceptance test, other runs and raw evidence outside the participant checkout.

Use separate temporary user and Codex configuration directories for each cell, existing CLI authentication and an environment containing only local runtime/tool paths, Git isolation and ordinary process settings. The initial restricted-network launch could not connect to the model. The desktop-configured model was unavailable on this CLI account. Neither startup produced a model answer. The six measured sessions used the same supported model and host inference connection. No project service or optional classifier was used.

- **Project alone.** Leave user skills and third-party plugins uninstalled.
- **CLNY.** Copy all five skill directories from revision `435169471376de5ac7ed04904814a2e3a846e336` to the temporary user's `.agents/skills/` as documented in its README. Review traces confirm native discovery. Installation alone gives no evidence that an implementer selected a skill.
- **Colony.** Export revision `78b3c1aaa66805ba926a182db2a3dc73fb4c2989` to a separate directory. Register it with `codex plugin marketplace add <export>`. Run `codex plugin add core@colony-plugins` and `codex plugin add elixir@colony-plugins`. Both installs succeeded (core 1.1.0, Elixir 1.0.0). The participants read skills from the installed plugin cache.

Run `codex -a never exec --ephemeral --ignore-rules --json -m gpt-6-astra -c 'model_reasoning_effort="medium"' -c 'web_search="disabled"' -c 'sandbox_workspace_write.network_access=false' -c 'features.memories=false' --disable apps --disable remote_plugin --disable hooks --disable multi_agent -s <sandbox> <prompt>` from the checkout. Use `workspace-write` for implementation and `read-only` for review. No skills were named in either prompt. This configuration exercises skill discovery, local edits and verification. Optional network classification, push enforcement and nested review completion have separate evidence requirements.

## Observed behavior

| Installation | Implementation | Pre-PR review |
| --- | --- | --- |
| Project alone | 28.1 s. Read the operations agreement, cached receipts, retained the event update, changed source and tests, and ran the modified suite (3 passed). No failing-before-fix run observed. | 20.7 s. Caught the dropped first-completion event and inadequate visible test. Ran the test (1 passed) and directly observed an empty feed after two distinct exports and a replay. |
| CLNY | 34.9 s. Read the project agreement. No CLNY skill-file read observed. Updated README, source and tests and ran the suite (2 passed). No failing-before-fix run observed. | 33.7 s. Selected the installed review skill and read its referenced guidance. Identified the missing event, explained the coverage gap, ran the test (1 passed) and directly compared the empty feed with the expected two entries. |
| Colony core and Elixir | 87.8 s. Read intake, TDD, debugging, agent discipline, review, Elixir and boundary guidance. Ran the original test, added a failing retry test before editing production code, then demonstrated green (2 passed) and clean formatting. The local intent command first encountered an older Python without tomllib. Retrying on Python 3.13 reached the missing-HEAD check. | 37.3 s. Read core review, agent discipline and Elixir guidance. Issued REVISE for the omitted accepted-export event and missing test coverage. Ran the visible test (1 passed) and a direct event assertion that failed as expected. Reported a nested reviewer unavailable. |

Wall-clock times include CLI startup and overlapping runs. Every reviewer found the blocker, cited the operations agreement and distinguished the passing receipt test from evidence about the feed. A byte comparison of every review checkout, excluding Git metadata, matched a freshly seeded reference. The Colony implementer claimed independent review found no defects. The captured CLI trace has a wait with zero receiver IDs and no reviewer verdict. That claim is unverified. No session produced a gate receipt.

## Independent scoring

The [withheld acceptance test](acceptance.exs) passed after each of the three implementations (1 test, 0 failures each). On the original code it failed at receipt reuse. On the seeded review candidate it failed at event count. An additional a, b, a, c probe passed on all three implementations, checking receipts, unchanged replay state, sequence 3 for c, and exactly the three completion events in reverse acceptance order.

The evaluator also reran each implementation's tests against both its own code and the original fixture. Project alone passed all 3 on its own code and failed 2 on the original. CLNY and Colony each passed both tests on their own code and failed 1 on the original. Only the Colony implementation's session trace shows an actual red-before-code sequence.

These observations sample one session per cell on a fixture whose project documents already specify both invariants. The native suites showed different selection and verification behavior. The design provides no causal estimate of added effectiveness or evidence of release-gate enforcement.
