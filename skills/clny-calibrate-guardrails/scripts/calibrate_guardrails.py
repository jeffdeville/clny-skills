"""Run isolated guardrail fault-mutation drills and emit structured calibration receipts."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time


VERDICT_CALIBRATED = "CALIBRATED"
VERDICT_SILENT_MISS = "SILENT MISS"
VERDICT_NOISY = "NOISY"
VERDICT_PROSE_ONLY = "PROSE-ONLY / UNTESTABLE"
VERDICT_STALE = "MUTATION STALE"
VERDICT_UNACTIONABLE = "UNACTIONABLE / CRASH"
VERDICT_BLOCKED = "BLOCKED"

DIAGNOSTIC_LIMIT = 240
VALID_KINDS = {"automated", "prose_only"}


@dataclass(frozen=True)
class CommandOutcome:
    returncode: int | None
    full_output: str
    excerpt: str
    elapsed_seconds: float
    blocked_reason: str = ""


@dataclass(frozen=True)
class GuardrailResult:
    id: str
    rule: str
    category: str
    verdict: str
    detail: str
    control_rc: int | None
    mutated_rc: int | None
    diagnostic: str
    elapsed_seconds: float


def isolated_git_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_TERMINAL_PROMPT"] = "0"
    for key in (
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_COMMON_DIR",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_CONFIG_PARAMETERS",
        "GIT_CONFIG_COUNT",
    ):
        env.pop(key, None)
    if extra:
        env.update(extra)
    return env


def git_output(repo: Path, *args: str, env: dict[str, str] | None = None) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        env=env or isolated_git_env(),
        check=True,
    )
    return proc.stdout.rstrip("\n")


def repo_fingerprint(repo: Path) -> dict[str, str]:
    head = git_output(repo, "rev-parse", "HEAD")
    status = git_output(repo, "status", "--porcelain")
    refs = git_output(repo, "for-each-ref", "--format=%(refname) %(objectname)")
    return {"head": head, "status": status, "refs": refs}


def clone_isolated(source_repo: Path, revision: str, dest: Path) -> None:
    env = isolated_git_env()
    shallow = git_output(source_repo, "rev-parse", "--is-shallow-repository", env=env) == "true"
    clone_cmd = ["git", "clone", "--no-hardlinks", "--quiet"]
    if not shallow:
        clone_cmd.append("--local")
    clone_cmd.extend([str(source_repo), str(dest)])
    proc = subprocess.run(clone_cmd, capture_output=True, text=True, env=env, check=False)
    if proc.returncode != 0:
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        # Only copy standalone shallow repos whose .git is a real directory, never a linked worktree pointer.
        if not (shallow and (source_repo / ".git").is_dir()):
            reason = proc.stderr.strip() or f"git clone exited {proc.returncode}"
            raise ValueError(f"failed to create isolated clone: {reason}")
        shutil.copytree(source_repo, dest, symlinks=True)
        hooks_dir = dest / ".git" / "hooks"
        if hooks_dir.exists():
            shutil.rmtree(hooks_dir, ignore_errors=True)
        subprocess.run(
            ["git", "-C", str(dest), "checkout", "--detach", "--force", "--quiet", revision],
            capture_output=True,
            text=True,
            env=env,
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(dest), "clean", "-fdx", "--quiet"],
            capture_output=True,
            text=True,
            env=env,
            check=True,
        )
    else:
        subprocess.run(
            ["git", "-C", str(dest), "checkout", "--detach", "--quiet", revision],
            capture_output=True,
            text=True,
            env=env,
            check=True,
        )
    for remote in git_output(dest, "remote", env=env).splitlines():
        if remote.strip():
            subprocess.run(
                ["git", "-C", str(dest), "remote", "remove", remote.strip()],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )


def _truncate_text(text: str, limit: int = DIAGNOSTIC_LIMIT) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def compact_excerpt(combined: str, focus_pattern: str | None = None) -> str:
    lines = [line.strip() for line in combined.splitlines() if line.strip()]
    if not lines:
        return ""
    if focus_pattern:
        matcher = re.compile(focus_pattern, re.IGNORECASE)
        for index, line in enumerate(lines):
            if matcher.search(line):
                window = lines[max(0, index - 1) : min(len(lines), index + 2)]
                return _truncate_text(" | ".join(window))
    return _truncate_text(" | ".join(lines[-4:]))


def run_check(
    workspace: Path,
    command: list[str],
    timeout_seconds: int = 120,
    extra_env: dict[str, str] | None = None,
    stdin_text: str | None = None,
) -> CommandOutcome:
    rendered = [
        arg.replace("{python}", sys.executable).replace("{repo}", str(workspace))
        for arg in command
    ]
    env = isolated_git_env(extra_env)
    started = time.monotonic()
    try:
        proc = subprocess.run(
            rendered,
            cwd=workspace,
            input=stdin_text,
            capture_output=True,
            text=True,
            env=env,
            timeout=timeout_seconds,
            check=False,
        )
    except (FileNotFoundError, PermissionError) as exc:
        label = "missing executable" if isinstance(exc, FileNotFoundError) else "unexecutable command"
        return CommandOutcome(
            returncode=None,
            full_output="",
            excerpt="",
            elapsed_seconds=round(time.monotonic() - started, 3),
            blocked_reason=f"{label}: {exc.filename or rendered[0]}",
        )
    except subprocess.TimeoutExpired:
        return CommandOutcome(
            returncode=None,
            full_output="",
            excerpt="",
            elapsed_seconds=round(time.monotonic() - started, 3),
            blocked_reason=f"timed out after {timeout_seconds}s",
        )
    combined = proc.stderr + ("\n" if proc.stderr and proc.stdout else "") + proc.stdout
    return CommandOutcome(
        returncode=proc.returncode,
        full_output=combined,
        excerpt=compact_excerpt(combined),
        elapsed_seconds=round(time.monotonic() - started, 3),
    )


def _resolve_repo_path(workspace: Path, rel_path: str) -> Path:
    target = (workspace / rel_path).resolve()
    root = workspace.resolve()
    if not target.is_relative_to(root):
        raise ValueError(f"mutation path escapes isolated workspace: {rel_path}")
    return target


def _navigate_json_parent(data: object, pointer: str) -> tuple[object, str | int]:
    parts = pointer.split(".")
    cur = data
    for part in parts[:-1]:
        if isinstance(cur, list):
            cur = cur[int(part)]
        elif isinstance(cur, dict):
            cur = cur[part]
        else:
            raise KeyError(f"cannot descend through {type(cur).__name__} at '{part}'")
    leaf: str | int = int(parts[-1]) if isinstance(cur, list) else parts[-1]
    return cur, leaf


def apply_single_mutation(workspace: Path, spec: dict) -> None:
    kind = spec["type"]
    if kind == "multi":
        steps = spec.get("steps", [])
        if not steps:
            raise ValueError("multi mutation requires non-empty steps")
        for step in steps:
            apply_single_mutation(workspace, step)
        return

    target = _resolve_repo_path(workspace, spec["path"])

    if kind == "write_file":
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(spec["content"], encoding="utf-8")
        return

    if kind == "remove_file":
        if not (target.is_file() or target.is_symlink()):
            raise ValueError(f"target file missing or not a file: {spec['path']}")
        target.unlink()
        return

    if not target.is_file():
        raise ValueError(f"target file missing: {spec['path']}")
    before = target.read_text(encoding="utf-8")

    if kind == "replace_once":
        old = spec["old"]
        new = spec["new"]
        allow_multiple = bool(spec.get("allow_multiple", False))
        if spec.get("regex"):
            matches = list(re.finditer(old, before, flags=re.MULTILINE))
            if not matches:
                raise ValueError(f"regex pattern did not match in {spec['path']}")
            if len(matches) > 1 and not allow_multiple:
                raise ValueError(f"ambiguous regex matched {len(matches)} times in {spec['path']}")
            after = re.sub(old, new, before, count=1, flags=re.MULTILINE)
        else:
            count = before.count(old)
            if count == 0:
                raise ValueError(f"anchor text not found in {spec['path']}")
            if count > 1 and not allow_multiple:
                raise ValueError(f"ambiguous anchor matched {count} times in {spec['path']}")
            after = before.replace(old, new, 1)
    elif kind == "append_line":
        sep = "" if (not before or before.endswith("\n")) else "\n"
        after = before + sep + spec["line"].rstrip("\n") + "\n"
    elif kind == "delete_lines_matching":
        pattern = re.compile(spec["pattern"])
        kept = [line for line in before.splitlines(keepends=True) if not pattern.search(line)]
        after = "".join(kept)
    elif kind in {"json_set", "json_delete"}:
        payload = json.loads(before)
        parent, leaf = _navigate_json_parent(payload, spec["pointer"])
        if kind == "json_set":
            if isinstance(parent, dict):
                parent[str(leaf)] = spec["value"]
            elif isinstance(parent, list):
                parent[int(leaf)] = spec["value"]
            else:
                raise ValueError(f"unsupported JSON container for {spec['pointer']}")
        else:
            if isinstance(parent, dict) and str(leaf) in parent:
                del parent[str(leaf)]
            elif isinstance(parent, list):
                parent.pop(int(leaf))
            else:
                raise ValueError(f"JSON key missing at {spec['pointer']}")
        after = json.dumps(payload, indent=2) + "\n"
    else:
        raise ValueError(f"unknown mutation type: {kind}")

    if after == before:
        raise ValueError(f"mutation produced no change in {spec['path']}")
    target.write_text(after, encoding="utf-8")


def apply_mutation_and_verify(workspace: Path, mutation: dict) -> str:
    apply_single_mutation(workspace, mutation)
    diff_status = git_output(workspace, "status", "--porcelain")
    if not diff_status.strip():
        raise ValueError("mutation left isolated working tree unchanged")
    commit_msg = mutation.get("commit_message")
    if commit_msg:
        env = isolated_git_env(
            {
                "GIT_AUTHOR_NAME": "CLNY Calibration",
                "GIT_AUTHOR_EMAIL": "calibration@local.invalid",
                "GIT_COMMITTER_NAME": "CLNY Calibration",
                "GIT_COMMITTER_EMAIL": "calibration@local.invalid",
            }
        )
        subprocess.run(["git", "-C", str(workspace), "add", "-A"], env=env, check=True, capture_output=True)
        subprocess.run(
            ["git", "-C", str(workspace), "-c", "commit.gpgsign=false", "commit", "--no-verify", "--quiet", "-m", commit_msg],
            env=env,
            check=True,
            capture_output=True,
        )
    return diff_status


def validate_spec(spec: dict) -> list[dict]:
    if not isinstance(spec, dict):
        raise ValueError("Calibration spec must be a JSON object")
    guardrails = spec.get("guardrails")
    if not isinstance(guardrails, list) or not guardrails:
        raise ValueError("Calibration spec must declare a non-empty guardrails list")
    seen: set[str] = set()
    for index, entry in enumerate(guardrails):
        if not isinstance(entry, dict):
            raise ValueError(f"Guardrail entry {index} must be an object")
        gid = entry.get("id")
        rule = entry.get("rule")
        if not isinstance(gid, str) or not gid.strip():
            raise ValueError(f"Guardrail entry {index} requires a non-empty string 'id'")
        if gid in seen:
            raise ValueError(f"Calibration spec contains duplicate guardrail ID: {gid}")
        seen.add(gid)
        if not isinstance(rule, str) or not rule.strip():
            raise ValueError(f"Guardrail '{gid}' requires a non-empty string 'rule'")
        kind = entry.get("kind", "automated")
        if kind not in VALID_KINDS:
            raise ValueError(f"Guardrail '{gid}' has invalid kind '{kind}'; expected one of {sorted(VALID_KINDS)}")
        if kind == "automated":
            check = entry.get("check")
            if not isinstance(check, list) or not check or not all(isinstance(part, str) for part in check):
                raise ValueError(f"Automated guardrail '{gid}' requires a non-empty string list 'check'")
            if not isinstance(entry.get("mutation"), dict):
                raise ValueError(f"Automated guardrail '{gid}' requires a 'mutation' object")
            expected_diag = entry.get("expected_diagnostic")
            if expected_diag is not None:
                if not isinstance(expected_diag, str):
                    raise ValueError(f"Guardrail '{gid}' expected_diagnostic must be a string")
                try:
                    re.compile(expected_diag, re.IGNORECASE)
                except re.error as exc:
                    raise ValueError(f"Guardrail '{gid}' has invalid expected_diagnostic regex: {exc}") from exc
    return guardrails


def _run_clean_control(
    source_repo: Path,
    revision: str,
    entry: dict,
    scratch_root: Path,
    control_cache: dict[str, CommandOutcome],
) -> tuple[CommandOutcome | None, str | None]:
    control_command = entry.get("control_check", entry["check"])
    control_mutation = entry.get("control_mutation")
    timeout = int(entry.get("timeout_seconds", 120))
    extra_env = entry.get("env")
    stdin_text = entry.get("stdin")
    cache_key = json.dumps(
        {
            "cmd": control_command,
            "timeout_seconds": timeout,
            "env": extra_env,
            "stdin": stdin_text,
            "control_mutation": control_mutation,
        },
        sort_keys=True,
    )
    if cache_key in control_cache:
        return control_cache[cache_key], None

    control_dir = scratch_root / f"control-{len(control_cache)}"
    clone_isolated(source_repo, revision, control_dir)
    try:
        if control_mutation:
            try:
                apply_mutation_and_verify(control_dir, control_mutation)
            except (ValueError, KeyError, IndexError, json.JSONDecodeError, re.error) as exc:
                return None, f"Control mutation could not be applied: {exc}"
        outcome = run_check(control_dir, control_command, timeout, extra_env, stdin_text)
    finally:
        shutil.rmtree(control_dir, ignore_errors=True)
    control_cache[cache_key] = outcome
    return outcome, None


def evaluate_guardrail(
    source_repo: Path,
    revision: str,
    entry: dict,
    scratch_root: Path,
    control_cache: dict[str, CommandOutcome],
) -> GuardrailResult:
    gid = entry["id"]
    rule = entry["rule"]
    category = entry.get("category", "general")
    kind = entry.get("kind", "automated")
    started = time.monotonic()

    def build(verdict: str, detail: str, control_rc: int | None = None, mutated_rc: int | None = None, diagnostic: str = "") -> GuardrailResult:
        return GuardrailResult(
            id=gid,
            rule=rule,
            category=category,
            verdict=verdict,
            detail=detail,
            control_rc=control_rc,
            mutated_rc=mutated_rc,
            diagnostic=diagnostic,
            elapsed_seconds=round(time.monotonic() - started, 3),
        )

    if kind == "prose_only":
        return build(VERDICT_PROSE_ONLY, entry.get("rationale", "No automated check backs this rule."))

    command = entry["check"]
    timeout = int(entry.get("timeout_seconds", 120))
    extra_env = entry.get("env")
    stdin_text = entry.get("stdin")

    control, control_error = _run_clean_control(source_repo, revision, entry, scratch_root, control_cache)
    if control_error is not None or control is None:
        return build(VERDICT_STALE, control_error or "Control setup failed.")
    if control.blocked_reason:
        return build(VERDICT_BLOCKED, f"Clean control blocked: {control.blocked_reason}", diagnostic=control.excerpt)
    if control.returncode != 0:
        return build(
            VERDICT_NOISY,
            f"Clean control failed with exit {control.returncode}; mutation skipped.",
            control_rc=control.returncode,
            diagnostic=control.excerpt,
        )

    mutated_dir = scratch_root / f"mut-{re.sub(r'[^a-zA-Z0-9_-]', '_', gid)}"
    clone_isolated(source_repo, revision, mutated_dir)
    try:
        try:
            apply_mutation_and_verify(mutated_dir, entry["mutation"])
        except (ValueError, KeyError, IndexError, json.JSONDecodeError, re.error) as exc:
            return build(VERDICT_STALE, f"Fault mutation could not be applied: {exc}", control_rc=control.returncode)
        mutated = run_check(mutated_dir, command, timeout, extra_env, stdin_text)
    finally:
        shutil.rmtree(mutated_dir, ignore_errors=True)

    if mutated.blocked_reason:
        return build(
            VERDICT_BLOCKED,
            f"Mutated check blocked: {mutated.blocked_reason}",
            control_rc=control.returncode,
            diagnostic=mutated.excerpt,
        )
    if mutated.returncode == 0:
        return build(
            VERDICT_SILENT_MISS,
            "Check exited 0 despite verified fault mutation.",
            control_rc=control.returncode,
            mutated_rc=0,
            diagnostic=mutated.excerpt,
        )

    expected_diag = entry.get("expected_diagnostic")
    if expected_diag:
        if not re.search(expected_diag, mutated.full_output, re.IGNORECASE):
            return build(
                VERDICT_UNACTIONABLE,
                f"Check exited {mutated.returncode}, but output did not match expected diagnostic /{expected_diag}/.",
                control_rc=control.returncode,
                mutated_rc=mutated.returncode,
                diagnostic=mutated.excerpt,
            )
        return build(
            VERDICT_CALIBRATED,
            f"Clean control passed (0); fault failed ({mutated.returncode}) with actionable diagnostic.",
            control_rc=control.returncode,
            mutated_rc=mutated.returncode,
            diagnostic=compact_excerpt(mutated.full_output, focus_pattern=expected_diag),
        )

    return build(
        VERDICT_CALIBRATED,
        f"Clean control passed (0); fault failed ({mutated.returncode}) with non-zero exit.",
        control_rc=control.returncode,
        mutated_rc=mutated.returncode,
        diagnostic=mutated.excerpt,
    )


def _table_cell(text: str) -> str:
    return " ".join(text.splitlines()).replace("|", "\\|")


def format_markdown_receipt(receipt: dict) -> str:
    counts = receipt["summary"]
    lines = [
        f"# Guardrail Calibration Receipt — `{receipt['repository']}`",
        "",
        f"- **Drilled revision:** `{receipt['revision']}`"
        + (
            " (source checkout had uncommitted changes; drilled committed revision only)"
            if receipt["source_dirty"]
            else " (clean source checkout)"
        ),
        f"- **Source repo invariance:** `{receipt['source_invariance']}`",
        f"- **Total elapsed:** {receipt['elapsed_seconds']:.2f}s",
        "- **Summary:** " + ", ".join(f"**{k}**: {v}" for k, v in counts.items() if v > 0),
        "",
        "| ID | Category | Verdict | Control -> Fault | Rule & Diagnostic |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in receipt["results"]:
        if item["control_rc"] is None:
            rcs = "n/a"
        else:
            fault_rc = "n/a" if item["mutated_rc"] is None else str(item["mutated_rc"])
            rcs = f"{item['control_rc']} -> {fault_rc}"
        diag = _table_cell(item["diagnostic"] or item["detail"])
        rule = _table_cell(item["rule"])
        lines.append(f"| `{item['id']}` | {item['category']} | **{item['verdict']}** | `{rcs}` | {rule}<br>_{diag}_ |")
    return "\n".join(lines) + "\n"


def run_drill(
    repo: Path,
    spec_path: Path,
    revision: str = "HEAD",
    allow_dirty_head: bool = False,
) -> dict:
    repo = repo.resolve()
    toplevel = Path(git_output(repo, "rev-parse", "--show-toplevel")).resolve()
    if repo != toplevel:
        raise ValueError(f"--repo must point to the repository root ({toplevel}), not a subdirectory ({repo})")

    before = repo_fingerprint(repo)
    source_dirty = bool(before["status"].strip())
    if source_dirty and not allow_dirty_head:
        raise ValueError(
            "Source repository has uncommitted changes; commit/stash first or pass --allow-dirty-head to drill the committed revision only."
        )
    resolved_rev = git_output(repo, "rev-parse", "--verify", f"{revision}^{{commit}}")
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    guardrails = validate_spec(spec)

    started = time.monotonic()
    control_cache: dict[str, CommandOutcome] = {}
    results: list[GuardrailResult] = []
    with tempfile.TemporaryDirectory(prefix="clny-calibration-") as tmp:
        scratch_root = Path(tmp)
        for entry in guardrails:
            results.append(evaluate_guardrail(repo, resolved_rev, entry, scratch_root, control_cache))

    after = repo_fingerprint(repo)
    invariant = "CLEAN" if before == after else "VIOLATED"
    summary: dict[str, int] = {
        VERDICT_CALIBRATED: 0,
        VERDICT_SILENT_MISS: 0,
        VERDICT_NOISY: 0,
        VERDICT_PROSE_ONLY: 0,
        VERDICT_STALE: 0,
        VERDICT_UNACTIONABLE: 0,
        VERDICT_BLOCKED: 0,
    }
    for result in results:
        summary[result.verdict] = summary.get(result.verdict, 0) + 1

    return {
        "schema": 1,
        "repository": spec.get("repository", repo.name),
        "revision": resolved_rev,
        "source_dirty": source_dirty,
        "source_invariance": invariant,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "summary": summary,
        "results": [asdict(result) for result in results],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Target Git repository root")
    parser.add_argument("--spec", type=Path, required=True, help="Declarative guardrail calibration JSON spec")
    parser.add_argument("--revision", default="HEAD", help="Git revision to drill (default: HEAD)")
    parser.add_argument("--allow-dirty-head", action="store_true", help="Allow drilling committed revision when source tree is dirty")
    parser.add_argument("--json-out", type=Path, help="Optional path to write full JSON receipt")
    parser.add_argument("--markdown-out", type=Path, help="Optional path to write Markdown receipt")
    parser.add_argument("--fail-on-miss", action="store_true", help="Exit 1 on SILENT MISS, NOISY, MUTATION STALE, UNACTIONABLE / CRASH, or BLOCKED")
    args = parser.parse_args(argv)

    try:
        receipt = run_drill(
            repo=args.repo,
            spec_path=args.spec,
            revision=args.revision,
            allow_dirty_head=args.allow_dirty_head,
        )
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError, json.JSONDecodeError, re.error) as exc:
        print(f"Calibration error: {exc}", file=sys.stderr)
        return 2

    markdown = format_markdown_receipt(receipt)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    if args.markdown_out:
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.write_text(markdown, encoding="utf-8")

    print(markdown)
    if receipt["source_invariance"] != "CLEAN":
        return 2
    if args.fail_on_miss:
        bad = (
            receipt["summary"][VERDICT_SILENT_MISS]
            + receipt["summary"][VERDICT_NOISY]
            + receipt["summary"][VERDICT_STALE]
            + receipt["summary"][VERDICT_UNACTIONABLE]
            + receipt["summary"][VERDICT_BLOCKED]
        )
        return 1 if bad > 0 else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
