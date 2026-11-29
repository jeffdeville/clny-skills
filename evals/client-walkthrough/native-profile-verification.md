# Native recorder verification in the CLNY checkout

On November 29, 2026, four fresh CLI sessions exercised the repository's own hook registrations at `af8d487`, using recorder blob `624e01e09b289594db25c5f939086efdb091ee92`. Each client read the registered naming guide and then the unregistered root `.gitignore` in separate tool calls. A local helper checked both successful tool results and located the trace by hashing the session identity from the native client stream. Each passing session produced exactly one record containing only the `naming` label.

| Client | Effective profile | Delivery |
| --- | --- | --- |
| Claude Code 2.1.330 | Editing, `acceptEdits` | Passed |
| Claude Code 2.1.330 | Review, `plan` | Passed |
| Codex CLI 0.153.4 | Editing, workspace writable | Passed after persisting trust for the checkout and recorder |
| Codex CLI 0.153.4 | Review, workspace read-only | Passed after the same trust change |

**Trust and isolation.** Claude loaded the project registration in its normal settings; only Read was exposed for the probes, with MCP servers excluded. The client reported the requested permission mode in each session. A macOS read barrier kept raw recorder files out of reach. Codex used the normal account and checkout with native permission profiles for writable editing and read-only review, both with private evidence paths denied. Local controls confirmed that a normal guide was readable, a protected control was unreadable, and a disposable workspace write succeeded only in the editing profile. The Codex runs used named permission overlays to preserve those limits; the result applies to those tested configurations.

Before the trust change, Codex discovered zero project recorder registrations. Both native sessions completed the same two reads without delivering a trace. With owner approval, the checkout and exact handler were trusted. A fresh discovery reported the reviewed handler trusted, and both repeated probes passed. This trust decision is local to the machine, checkout path and handler. An updated command or another checkout requires a new check.

**Repeating the check.** Start at the [configured validation procedure](../../skills/clny-configure/references/guidance-tracing.md#after-configure). Use a fresh session per profile, a registered guide and an unrelated file. Capture native tool outcomes privately on the host. The local check must first establish that both reads succeeded, then verify the one expected label and the absence of an extra event in that session's worktree Git metadata. Return only a bounded result. Keep raw event streams, session identifiers and recorder entries out of model tool output, issues and PRs. For a committed feature, use the separate [author handoff](../../skills/clny-configure/references/guidance-tracing.md#independent-review) to evaluate whether a decision followed the guide.

This check establishes delivery for one ordinary registered read per profile. It does not measure adherence to the guide, every available tool or discovery in other installations.
