# Guardrail calibration spec schema

A calibration spec is a JSON file describing a repository's top guardrails, how to verify each clean control, and which minimal semantic fault mutation should trigger each automated check. Keeping semantic anchors rather than hardcoded line numbers lets the same spec repeat across routine upgrades with little or no manual editing.

## Top-level object

```json
{
  "repository": "my-service",
  "guardrails": [
    {
      "id": "rbac-delete-admin-only",
      "category": "auth",
      "rule": "docs/security.md — DELETE /api/v1/projects/{id} requires admin role.",
      "kind": "automated",
      "check": ["{python}", "scripts/ci.py"],
      "expected_diagnostic": "FAIL|403|test_member_cannot_delete_project",
      "mutation": {
        "type": "delete_lines_matching",
        "path": "src/service/api/handlers.py",
        "pattern": "^\\s*@require_role\\(\"admin\"\\)"
      }
    },
    {
      "id": "prose-no-pii-logs",
      "category": "prose",
      "rule": "AGENTS.md — Never log raw bearer tokens or user emails.",
      "kind": "prose_only",
      "rationale": "No automated log-capture assertion backs this rule."
    }
  ]
}
```

## Guardrail fields

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | Yes | Unique slug identifying the guardrail in receipts and diffs. |
| `rule` | Yes | Concise rule statement and authoritative source location. |
| `kind` | No | `"automated"` (default) or `"prose_only"`. Prose-only entries report `PROSE-ONLY / UNTESTABLE` without running commands. |
| `category` | No | Short grouping tag such as `auth`, `arch`, `hook`, `docs`, `perf`, `release`, or `prose`. |
| `check` | Automated | Argv list executed inside the isolated clone. `{python}` resolves to the current Python interpreter and `{repo}` resolves to the isolated clone path. |
| `control_check` | No | Optional alternative argv list used for clean-control verification when `check` compares commit ranges (for example `HEAD~1..HEAD` on a non-release commit). |
| `control_mutation` | No | Optional valid, non-fault mutation (often with `commit_message`) applied before running the clean control, useful for verifying commit-range gates on any revision. |
| `expected_diagnostic` | No | Case-insensitive regex matched against the **full** combined stderr and stdout of the failed fault check. Prevents unrelated syntax crashes from being misclassified as `CALIBRATED`. |
| `mutation` | Automated | Fault specification applied to a fresh isolated clone. |
| `timeout_seconds` | No | Per-command timeout in seconds (default `120`). |
| `env` | No | Optional dictionary of extra environment variables for the check. |
| `stdin` | No | Optional string supplied to the check's standard input. |
| `rationale` | Prose-only | Short note explaining why no automated check covers the rule. |

## Supported semantic mutators

All paths are repository-relative and must stay inside the isolated clone root (`..` escapes are rejected). Every mutation must produce a non-empty Git diff inside the isolated clone; otherwise the runner reports `MUTATION STALE`.

- **`replace_once`**: Replaces a unique anchor in `path` (`old` -> `new`; set `"regex": true` for multiline regex matching). Fails as `MUTATION STALE` if the anchor is missing or matches more than once unless `"allow_multiple": true` is explicitly set.
- **`append_line`**: Appends `line` to the end of `path`.
- **`delete_lines_matching`**: Removes every line in `path` matching regex `pattern`.
- **`json_set`**: Sets `value` at dot/index `pointer` (for example `hooks.PostToolUse.0.matcher`) inside JSON file `path`.
- **`json_delete`**: Deletes the key or list element at `pointer` inside JSON file `path`.
- **`write_file`**: Creates or overwrites `path` with `content`.
- **`remove_file`**: Deletes `path`.
- **`multi`**: Runs an ordered list of child mutators under `steps`.

Any mutation object may include `"commit_message": "..."` to stage and commit the fault inside the isolated clone before running commit-based checks.

## Verdict definitions

| Verdict | Meaning |
| --- | --- |
| `CALIBRATED` | Clean control exited `0`; verified fault exited non-zero and matched `expected_diagnostic` (when supplied). |
| `SILENT MISS` | Clean control exited `0`; verified fault still exited `0`. |
| `NOISY` | Clean control exited non-zero; fault run skipped. |
| `PROSE-ONLY / UNTESTABLE` | Rule has no automated check backing it. |
| `MUTATION STALE` | Fault failed to apply, matched ambiguously, or produced zero diff. |
| `UNACTIONABLE / CRASH` | Fault exited non-zero, but full output did not match `expected_diagnostic`. |
| `BLOCKED` | Check executable was missing or timed out. |

Return to [Calibrate guardrails](../README.md) or [SKILL.md](../SKILL.md).
