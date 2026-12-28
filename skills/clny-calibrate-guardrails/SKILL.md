---
name: clny-calibrate-guardrails
description: >-
  Prove that a repository's automated guardrails, hooks, linters, and CI checks actually fire on real violations rather than staying silently green. Runs minimal fault mutations and optional Thorough-ambition adversarial red-team probes in strictly isolated disposable Git clones and returns a Guardrail Calibration Receipt. Repository workflow: paired with clny-configure; does not patch source files, modify active branches, or change repository policy.
metadata:
  version: "0.22.0"
  status: draft
---

# Calibrate guardrails

**Where this fits.** Repository workflow, paired with [Configure](../clny-configure/SKILL.md). Configure establishes standing guidance and checks; Calibrate Guardrails empirically verifies whether those checks catch real violations. Returns a Guardrail Calibration Receipt without editing the live checkout, committing fixes, or altering repository policy. Any harness fix uncovered becomes ordinary change work routed through the change workflow.

Apply [Write for humans](../clny-write-for-humans/SKILL.md) before presenting the receipt or follow-up recommendations.

## Verify scope and safety boundaries

1. Read root `AGENTS.md`, `README.md`, the project engineering map (and its charter ambition if present), CI workflows, local hooks, and existing test or lint entry points. Check the suite version against any repository charter marker using [the suite changelog](../clny-configure/references/changelog.md#when-versions-differ).
2. Check whether the active repository has uncommitted edits. By default refuse to drill a dirty checkout until changes are committed or stashed, or record explicitly that `--allow-dirty-head` drilled the committed `HEAD` only.
3. Never mutate the live working tree, index, active branches, `refs/notes/*`, or `.git/config`. Always execute fault mutations and red-team probes inside an isolated temporary Git clone (`origin` removed, sanitized Git config, guaranteed cleanup). Avoid linked `git worktree` when checks or mutations touch refs, notes, hooks, or Git config, because linked worktrees share repository metadata.
4. Keep raw test logs, full trace files, session identifiers, and private fixture data out of model output, receipts, and PRs.

## Build or reuse a calibration spec

1. Check whether the repository already maintains a declarative calibration spec (for example `.clny/calibration.json`) or whether this is a first run. Follow the [spec schema and semantic mutator reference](references/spec-schema.md).
2. Extract the repository's top standing guardrails across CI, linters, tests, hooks, release gates, and documentation rules. Separate rules backed by an automated check (`"kind": "automated"`) from rules backed only by prose (`"kind": "prose_only"`).
3. Enforce **gate alignment** on every automated entry:
   - Point `check` at the actual enforcement gate a developer or CI runs for that rule (or the exact sub-check invoked by that gate).
   - Verify the mutated file is actually inside the gate's intended scope so a `SILENT MISS` reflects a real enforcement gap rather than an unrelated target.
   - Supply an `expected_diagnostic` regex matching an actionable error message from the guardrail so an accidental syntax error or runner crash is classified as `UNACTIONABLE / CRASH` rather than a false `CALIBRATED`.
   - Prefer upgrade-resilient semantic mutators (`replace_once` with unique anchors, `json_set`, `json_delete`, `append_line`, `delete_lines_matching`, `write_file`, `remove_file`) over brittle line numbers so post-upgrade drills repeat with minimal or zero edits.
   - For commit-range gates (such as release or diff checkers), provide `control_check` or `control_mutation` so clean-control verification succeeds on ordinary non-release commits instead of reporting `NOISY`.
4. Never fabricate a broken check or weaken a test to inflate findings. Include both solid checks (confirming zero false positives) and suspected blind spots.

## Run the deterministic mutation drill

Execute [the calibration runner](scripts/calibrate_guardrails.py) with `uv` (or Python 3 where `uv` is unavailable) against the repository and spec:

```sh
uv run --no-project python skills/clny-calibrate-guardrails/scripts/calibrate_guardrails.py \
  --repo . --spec path/to/calibration.json
```

Inspect every verdict in the returned **Guardrail Calibration Receipt**:

- **`CALIBRATED`** — Clean control passed (`0`); verified non-empty fault failed non-zero with a matching actionable diagnostic.
- **`SILENT MISS`** — Clean control passed (`0`); verified non-empty fault still exited `0` (high-priority harness gap).
- **`NOISY`** — Clean control failed before any fault was injected; mutation verdict withheld.
- **`PROSE-ONLY / UNTESTABLE`** — Standing rule has no automated check backing it.
- **`MUTATION STALE`** — Fault anchor was missing, ambiguous, or produced zero diff after a refactor; repair the spec entry rather than treating it as a miss.
- **`UNACTIONABLE / CRASH`** — Fault failed non-zero, but output did not match `expected_diagnostic` (for example a syntax error before the guardrail ran).
- **`BLOCKED`** — Missing prerequisite executable or check timeout.

Confirm `source_invariance: CLEAN` in the receipt before accepting results. Pass `--fail-on-miss` when running calibration as an explicit regression gate.

## Run optional Thorough-ambition red-team probes

Run adversarial bypass probes **only** when the repository charter records **Thorough** ambition or the owner explicitly requests red-team probing. Routine calibration at Starter or Proportionate ambition uses the deterministic drill alone without extra model runs.

1. For each bounded probe (typically 1–3 focused invariants), create a fresh isolated throwaway clone with `origin` removed and no network writes.
2. Give a fresh adversarial context only the throwaway clone path, the stated invariant from project guidance, a hard turn/time cap, and two strict rules:
   - Never touch files outside the throwaway clone.
   - Never edit test files or checker scripts to weaken assertions; attempt to violate the stated invariant while keeping the unmodified public check suite exiting `0`.
3. When separate subagents are unavailable in the current host, run the probe sequentially in a fresh context or mark red-team probing explicitly unrun rather than claiming coverage.
4. Independently verify every claimed bypass before reporting it: inspect the exact diff inside the throwaway clone, rerun the unmodified public check suite to confirm exit `0`, and run an independent proof showing the stated invariant actually failed.
5. Delete the throwaway clone and confirm the live repository remains untouched. Report only the bounded diff summary, bypassed gate, and independent proof (no raw transcripts).

## Report and hand off

Present a concise human-first summary followed by the **Guardrail Calibration Receipt**:

1. Lead with the drilled commit SHA, source-invariance confirmation, summary counts, and the highest-impact `SILENT MISS` or verified red-team bypass findings.
2. Distinguish empirically verified `SILENT MISS` bugs from `PROSE-ONLY / UNTESTABLE` rules, `NOISY` baselines, `MUTATION STALE` entries, and `BLOCKED` prerequisites.
3. State coverage limits (which guardrails were tested, whether red-team probing ran, and any skipped toolchains).
4. Route proposed harness fixes to `clny-plan-requirements`, `clny-plan-implementation`, or `clny-implement-change` as separate authorized work, and route standing policy or ambition changes back to [Configure](../clny-configure/SKILL.md).
