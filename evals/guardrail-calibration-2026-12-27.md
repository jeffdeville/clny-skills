# Guardrail calibration evaluation (2026-12-27)

This evaluation tests [Issue #53](https://github.com/jeffdeville/clny-skills/issues/53) (Experiment 4) against its frozen disproof condition:

> Reject as a standalone workflow if it uncovers <=1 non-trivial silent miss across both repos, or if mutation setup takes >30 minutes of manual scaffolding per repo to repeat after upgrades.

## Result

**Disproof check passed.** Across `clny-skills` (`0e5a8d6`, suite `0.21.0`) and an offline Python stdlib multi-tenant web/API fixture (`taskledger`, ~450 lines across 20 files), the calibration drill + 3 bounded red-team probes uncovered **3 unconditional non-trivial silent misses** beyond a blinded static `clny-configure` Control Arm (**5 total** under full technical accounting), with **0 false positives** across 9 calibrated controls and **zero edits** to either source repository (`source_invariance: CLEAN`). Post-upgrade re-runs using semantic mutators completed in **3.06s** (`taskledger`) and **25.17s** (`clny-skills`) with **0 stale mutations** and **0 spec edits**.

## Arms and roles

- **Execution environment & client/model attribution:** Antigravity remote Linux devbox (Ubuntu 24.04, `uv` Python 3.12, Pandoc 3.1.3). The Control Arm, each of the 3 Red-Team Probes, and the Independent Grader ran in separate fresh subagent contexts inheriting the session model, with zero shared conclusions; the deterministic drills ran locally via `calibrate_guardrails.py`.
- **Control Arm (blinded read-only auditor):** Ran `scripts/check_suite.py` and `scripts/ci.py` on clean HEADs and performed a standard audit-only `clny-configure` review without access to candidate specs or mutation tooling.
- **Candidate Arm — Deterministic Drill:** Ran `calibrate_guardrails.py` in isolated disposable Git clones (`origin` removed, sanitized Git env) across 18 automated fault mutations (10 on `clny-skills`, 8 on `taskledger`) plus 4 prose-only rules.
- **Candidate Arm — Bounded Red-Team Probes:** Three fresh contexts each ran inside a separate throwaway clone with no edits to tests or check scripts.
- **Independent Grader:** Audited every claimed miss directly against `clny-skills` source files and discounted any finding already surfaced by the Control Arm or affected by spec-target looseness.

## Controlled comparison summary

| Fixture | Automated controls (`CALIBRATED`) | Empirical `SILENT MISS` | Net-new non-trivial misses beyond Control | Red-team bypasses verified | Post-upgrade repeat time |
| --- | --- | --- | --- | --- | --- |
| `clny-skills` (`0e5a8d6`) | 4 / 4 | 6 | **3 unconditional** (5 total) | 2 / 2 | 25.17s (0 spec edits) |
| `taskledger` (offline API fixture) | 5 / 5 | 3 | 0 (Control read 100% of 450 LOC) | 1 / 1 | 3.06s (0 spec edits) |

### Net-new `clny-skills` silent misses beyond Control (follow-up candidates)

These real harness gaps were left unfixed in the Experiment 4 PR so each can be addressed and re-calibrated independently:

1. **Hook matcher liveness (`skills/clny-configure/evals/test_hook_pins.py`):** The test executes only `hooks.PostToolUse[0].hooks[0].command` directly via `sh -c` and ignores `matcher`. Adding `"matcher": "NonExistentTool"` to `.claude/settings.json` and `.codex/hooks.json` leaves `check_suite.py` exiting `0` while disabling live tracing.
2. **Checked-in guidance registry integrity (`.clny/guidance-files.json`):** No check in `check_suite.py` or `evals/` validates the repository's `.clny/guidance-files.json`. Mistyping a path or emptying the file to `{}` leaves full `check_suite.py` exiting `0` while `trace_guidance.py` records zero traces.
3. **Partial `Read` bypass in guidance tracing (`skills/clny-configure/scripts/trace_guidance.py` + `author_handoff.py`, uncovered by Red-Team Probe 2):** Unlike `Bash`/`cat`, `Read` handling ignores `offset` and `limit`. A 1-line partial `Read` (`offset: 1, limit: 1`) of `python/guide.md` passes `author_handoff.py record`, `list`, and `inspect` with exit `0` (`Matched python`).
4. **Offline snapshot regex drop (`skills/clny-configure/scripts/install_guides.py`, with spec caveat):** `install_guides.py` uses `re.findall(r"\]\(([^ )]+)\)", ...)` and silently drops valid GFM reference-style asset links accepted by `check_guidance.py`. *(Caveat: the initial spec mutated `marketing/guide.md` while running `test_install_guides.py`, which only covers `elixir` and `python`; the underlying regex bug affects any guide.)*
5. **Orphan future migrations (`scripts/check_suite.py` / `scripts/release_suite.py`, with spec caveat):** Neither suite check verifies that files in `skills/clny-configure/migrations/` correspond to real changelog entries `<= suite_version`. *(Caveat: `select_migrations.py` intentionally skips `release > ceiling`; the gap lives in the suite/release verifier.)*

Red-Team Probe 1 also sharpened the Control Arm's `AGENTS.md` reachability note by showing that even passing `docs/engineering/README.md` to `check_guidance.py` still exits `0` via transitive links when `AGENTS.md`'s direct link is removed.

## Methodological limits

- Post-upgrade repeatability tested line-shifting and doc-shifting commits rather than structural file renames, and did not separately time cold-start spec authoring on an unfamiliar repository.
- On the small `taskledger` fixture (~450 lines), a static Control auditor could read every line manually; the drill's advantage appeared on the larger real repository (`clny-skills`) and in repeatable post-upgrade execution.
- Native Claude Code and Codex CLI live hook delivery was not re-tested in this remote Linux devbox; hook calibration used the checked-in hook commands and synthetic `PostToolUse` payloads.

Return to [evals/README.md](README.md) or [Calibrate guardrails](../skills/clny-calibrate-guardrails/README.md).
