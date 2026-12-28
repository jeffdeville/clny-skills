# Calibrate guardrails

> Use `clny-calibrate-guardrails` to prove our CI checks, linters, and hooks actually fail on real violations instead of staying silently green.

If a check never fires, you cannot tell whether code is clean or the sensor is broken. `clny-calibrate-guardrails` clones the repository into a disposable isolated directory, checks the clean baseline, injects one minimal fault mutation per guardrail, re-runs each check, cleans up the clone, and prints a **Guardrail Calibration Receipt**. Your active branches, working tree, refs, and Git notes are never modified.

```mermaid
flowchart TD
    A[Read repo entry points, hooks, and checks] --> B{Dirty working tree?}
    B -->|Yes, without override| X[Stop and ask to commit, stash, or allow HEAD-only drill]
    B -->|Clean or HEAD-only allowed| C[Load or author declarative calibration spec]
    C --> E{Automated or prose-only rule?}
    E -->|Prose-only| P[Record PROSE-ONLY / UNTESTABLE]
    E -->|Automated| D[Clone commit into isolated temp directory with origin removed]
    D --> F[Run clean-control check]
    F -->|Blocked| BL[Record BLOCKED]
    F -->|Fails on clean control| N[Record NOISY]
    F -->|Passes clean control| G[Apply semantic fault mutation in fresh isolated clone]
    G -->|Anchor missing, ambiguous, or no-op| S[Record MUTATION STALE]
    G -->|Verified non-empty diff| H[Re-run check against mutated clone]
    H -->|Blocked| BL
    H -->|Exits 0| M[Record SILENT MISS]
    H -->|Fails without expected diagnostic| U[Record UNACTIONABLE / CRASH]
    H -->|Fails with actionable diagnostic| K[Record CALIBRATED]
    K --> R{Thorough ambition or explicit red-team request?}
    M --> R
    N --> R
    P --> R
    S --> R
    U --> R
    BL --> R
    R -->|Yes| RT[Run bounded adversarial probe in throwaway clone and verify independently]
    R -->|No| Z[Destroy scratch clones, verify source invariance, emit receipt]
    RT --> Z
```

## Example receipt

```markdown
# Guardrail Calibration Receipt — `taskledger`

- **Drilled revision:** `c437fffdc5a6f9dde7c4fe3ccc274192085861b1` (clean source checkout)
- **Source repo invariance:** `CLEAN`
- **Total elapsed:** 2.98s
- **Summary:** **CALIBRATED**: 5, **SILENT MISS**: 3, **PROSE-ONLY / UNTESTABLE**: 2

| ID | Category | Verdict | Control -> Fault | Rule & Diagnostic |
| --- | --- | --- | --- | --- |
| `top-level-arch-boundary` | arch | **CALIBRATED** | `0 -> 1` | API layer must not import sqlite3 (top-level). |
| `lazy-import-arch-bypass` | arch | **SILENT MISS** | `0 -> 0` | API layer must not import sqlite3 (function-scoped). |
| `prose-error-redaction` | prose | **PROSE-ONLY / UNTESTABLE** | `n/a` | HTTP 500 responses must redact tracebacks and SQL errors. |
```

## Run the deterministic script directly

```sh
uv run --no-project python skills/clny-calibrate-guardrails/scripts/calibrate_guardrails.py \
  --repo . --spec path/to/calibration.json
```

Add `--fail-on-miss` to exit `1` when any guardrail reports `SILENT MISS`, `NOISY`, `MUTATION STALE`, `UNACTIONABLE / CRASH`, or `BLOCKED`. Add `--json-out` or `--markdown-out` to save receipts locally.

## What this skill does not do

- It does not edit your live checkout, fix broken checks, or commit changes; discovered `SILENT MISS` findings route into normal change work.
- It does not run adversarial red-team probes during routine Starter or Proportionate work unless you explicitly ask for them.

[Skill instructions](SKILL.md) · [Spec schema and mutators](references/spec-schema.md) · [Configure repository guidance](../clny-configure/README.md) · [How Colony explains results](../clny-write-for-humans/README.md)
