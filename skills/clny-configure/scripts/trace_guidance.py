"""Record recognized tool access to registered guidance from post-tool events."""
import hashlib
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path


def read_paths(event):
    args = event.get("tool_input", {})
    tool = event.get("tool_name", "")
    if tool == "Read" and isinstance(args.get("file_path"), str):
        return [args["file_path"]], Path(event["cwd"])
    if tool not in {"Bash", "exec_command", "functions.exec_command"}:
        return [], None
    cmd = args.get("command", args.get("cmd", ""))
    # Only simple cat commands. Pipelines, substitutions and partial reads
    # cannot establish that the whole named guide was returned.
    if not isinstance(cmd, str) or any(ch in cmd for ch in ";&|<>$`*?[]{}()\n"):
        return [], None
    words = shlex.split(cmd, comments=True)
    if words[:1] != ["cat"] or not words[1:] or any(w.startswith(("-", "~")) for w in words[1:]):
        return [], None
    return words[1:], Path(args.get("workdir") or event["cwd"])


def record(event):
    if event.get("hook_event_name") != "PostToolUse" or not event.get("session_id"):
        return
    response = event.get("tool_response")
    if isinstance(response, dict):
        if response.get("is_error") or response.get("exit_code", 0) != 0:
            return
        if response.get("session_id") is not None and response.get("exit_code") is None:
            return
    files, base = read_paths(event)
    if not files:
        return
    cwd = Path(event["cwd"])
    info = subprocess.run(
        ["git", "rev-parse", "--show-toplevel", "--absolute-git-dir"],
        cwd=cwd, capture_output=True, text=True, check=False,
    )
    if info.returncode:
        return
    root, git_dir = map(Path, info.stdout.splitlines())
    manifest = root / ".clny/guidance-files.json"
    if not manifest.is_file():
        return
    paths = json.loads(manifest.read_text())
    if not isinstance(paths, dict) or not all(isinstance(path, str) for path in paths.values()):
        raise ValueError("invalid guidance file map")
    observed = {(cwd / base / Path(f)).resolve() for f in files}
    labels = sorted(label for label, path in paths.items()
                    if (root / Path(path).expanduser()).resolve() in observed)
    if not labels:
        return
    session = hashlib.sha256(event["session_id"].encode()).hexdigest()
    directory = git_dir / "clny-guidance-traces"
    directory.mkdir(mode=0o700, exist_ok=True)
    entry = {"time": time.time(), "tool": event["tool_name"], "guides": labels}
    fd = os.open(directory / (session + ".jsonl"), os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
    try:
        os.write(fd, (json.dumps(entry) + "\n").encode())
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        record(json.load(sys.stdin))
    except (ValueError, KeyError, TypeError, OSError, AttributeError, RuntimeError):
        print("CLNY guidance trace unavailable for this event", file=sys.stderr)
