"""Bind one supervised assignment to an isolated Brood Codex turn and retain its unverified reply."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
import secrets
import stat
import subprocess
import tempfile
from typing import Callable

from scripts.assignment_admission import Admission, Grant, Hold

DRIVER = Path(__file__).resolve().with_name("brood_turn.exs")
MAX_REPLY = 4_000_000


@dataclass(frozen=True, kw_only=True)
class Installation:
    """Trusted, externally verified runtime and confinement settings for this project."""

    elixir: str
    codex: str
    ebins: tuple[str, ...]
    path: str
    confinement: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True, repr=False)
class Turn:
    prompt: str
    instructions: str
    model: str
    effort: str
    installation: Installation
    workspace: Path

    def digest(self) -> str:
        """Include the execution profile and driver in the packet approved by the project."""
        values = asdict(self)
        values["workspace"] = str(self.workspace)
        values["driver"] = hashlib.sha256(DRIVER.read_bytes()).hexdigest()
        return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Running:
    native: str
    process: subprocess.Popen
    record: Path

    def candidate(self, *, timeout: float) -> dict:
        """Read a possible answer after exit. A timeout leaves the process under supervision."""
        try:
            status = self.process.wait(timeout=timeout)
            if status == 0:
                with (self.record / "reply").open("rb") as source:
                    raw = source.read(MAX_REPLY + 1)
                if len(raw) <= MAX_REPLY:
                    answer = json.loads(raw, object_pairs_hook=_unique)
                    if _matches(answer, self.native, self.record):
                        # Brood may fill missing fields with zero or substitute reasoning tokens.
                        answer["brood_usage"] = {
                            k: answer.pop(k) for k in ("input", "cached", "output")
                        }
                        answer["verified_usage"] = None
                        return answer
        except (subprocess.TimeoutExpired, OSError, ValueError, RecursionError):
            pass
        raise Hold(
            "No verified reply format. Inspect process, usage and effects before settlement."
        )


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def _matches(reply, native, record):
    fields = {"input", "cached", "output", "duration_ms"}
    if type(reply) is not dict or reply.keys() != fields | {
        "nonce",
        "model",
        "effort",
        "text",
    }:
        return False
    launch = json.loads((record / "launch.json").read_bytes())
    return (
        reply["nonce"] == native == launch["native"]
        and reply["model"] == launch["model"]
        and reply["effort"] == launch["effort"]
        and type(reply["text"]) is str
        and bool(reply["text"].strip())
        and all(type(reply[k]) is int and reply[k] >= 0 for k in fields)
        and reply["input"] + reply["cached"] > 0
        and reply["output"] > 0
    )


def _write(record: Path, name: str, data: dict) -> None:
    with (record / name).open("x", encoding="utf-8") as stream:
        json.dump(data, stream)
        stream.flush()
        os.fsync(stream.fileno())


def _check(turn: Turn, directory: Path) -> None:
    runtime = turn.installation
    if type(runtime.ebins) is not tuple or type(runtime.confinement) is not tuple:
        raise Hold("Expected immutable runtime arguments")
    paths = (
        runtime.elixir,
        runtime.codex,
        *runtime.ebins,
        *runtime.path.split(os.pathsep),
    )
    if runtime.confinement:
        paths += (runtime.confinement[0],)
    if not runtime.ebins or not all(Path(path).is_absolute() for path in paths):
        raise Hold("Expected an approved installation with absolute paths")
    if not all(
        type(x) is str and x.strip() and "\0" not in x
        for x in (turn.prompt, turn.instructions, turn.model)
    ):
        raise Hold("Expected nonempty text")
    if max(
        len(turn.prompt.encode()), len(turn.instructions.encode())
    ) > 800_000 or turn.effort not in ("low", "medium", "high"):
        raise Hold("Unsupported prompt size or effort")
    root = turn.workspace
    if (
        root.resolve(strict=True) != root
        or root.is_relative_to(directory)
        or directory.is_relative_to(root)
    ):
        raise Hold("Separate canonical workspace required")
    if set(root.iterdir()) != {root / "codex"}:
        raise Hold("Use a fresh workspace containing only the isolated Codex home")
    for path in (root, root / "codex"):
        info = path.lstat()
        if (
            not stat.S_ISDIR(info.st_mode)
            or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o700
        ):
            raise Hold("Private owned workspace required")


def launch(
    *,
    admission: Admission,
    grant: Grant,
    current: Callable[[], Grant | None],
    turn: Turn,
) -> Running:
    """Start at most one turn. Inspect the original admission store on any uncertain exit."""
    if grant.packet != turn.digest():
        raise Hold("Approved request changed")
    _check(turn, admission.directory)
    root, runtime = turn.workspace, turn.installation
    native = secrets.token_hex(24)
    request = dict(
        nonce=native,
        prompt=turn.prompt,
        instructions=turn.instructions,
        model=turn.model,
        effort=turn.effort,
        codex=runtime.codex,
    )
    command = [*runtime.confinement, runtime.elixir]
    for path in runtime.ebins:
        command.extend(("-pa", path))
    command.append(str(DRIVER))
    env = dict(
        PATH=runtime.path,
        LANG="en_US.UTF-8",
        ERL_CRASH_DUMP=os.devnull,
        HOME=str(root / "home"),
        TMPDIR=str(root / "temp"),
        CODEX_HOME=str(root / "codex"),
        BROOD_STATE_DIR=str(root / "state"),
        BROOD_PROJECT_ROOT=str(root / "project"),
    )
    started = None

    def spawn(approved: Grant, record: Path) -> str:
        nonlocal started
        for name in ("home", "temp", "project", "state"):
            (root / name).mkdir(mode=0o700)
        _write(
            record,
            "launch.json",
            dict(
                native=native,
                workspace=str(root),
                attempt=approved.attempt,
                model=turn.model,
                effort=turn.effort,
            ),
        )
        with (record / "reply").open("xb") as reply:
            # The project serializes authority changes through this final decision.
            fresh = current()
            if type(fresh) is not Grant or fresh != approved:
                raise Hold("Authorization changed during launch preparation")
            process = subprocess.Popen(
                command,
                cwd=root / "project",
                env=env,
                stdin=source,
                stdout=reply,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            started = Running(native, process, record)
            _write(record, "process.json", dict(pid=process.pid))
        return native

    try:
        with tempfile.TemporaryFile(dir=admission.directory) as source:
            source.write(json.dumps(request).encode())
            source.seek(0)
            admission.dispatch(grant, current=current, spawn=spawn)
    except Exception as failure:
        if started is not None:
            raise Unconfirmed(started) from None
        if isinstance(failure, Hold):
            raise
        raise Hold(
            "Launch uncertain. Inspect the reservation before doing more work."
        ) from None
    if started is None:
        raise Hold("No launch observed")
    return started


class Unconfirmed(Hold):
    """A local process exists even though dispatch did not confirm the launch."""

    def __init__(self, running: Running):
        super().__init__("Process started. Reconcile the original reservation.")
        self.running = running
