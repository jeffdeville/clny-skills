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
        """Read a candidate after successful exit; timeout retains supervision."""
        try:
            if self.process.wait(timeout=timeout) == 0:
                _, answer, _ = _read_reply(self.record, self.native)
                return answer
        except (
            subprocess.TimeoutExpired,
            Hold,
            OSError,
            ValueError,
            TypeError,
            LookupError,
            RecursionError,
            RuntimeError,
        ):
            pass
        raise Hold(
            "No verified reply format. Inspect process, usage and effects before settlement."
        ) from None


@dataclass(frozen=True, repr=False)
class Recovered:
    """Unverified evidence only, not permission to use or settle an answer."""

    pid: int
    digest: str
    answer: dict
    exit_code: None = None


def inspect_reply(*, admission: Admission, grant: Grant, native: str) -> Recovered:
    """Inspect a committed launch without renewing authority or settling work."""
    try:
        if type(admission) is not Admission or type(grant) is not Grant:
            raise ValueError
        grant.__post_init__()
        if (grant.project, grant.run, grant.path[0][0]) != (
            admission.project,
            admission.run,
            admission.root,
        ):
            raise ValueError
        if not _text(native):
            raise ValueError
        snapshot = admission.inspect()
        rows = [r for r in snapshot["attempts"] if r["attempt"] == grant.attempt]
        if len(rows) != 1:
            raise ValueError
        row = rows[0]
        if (
            Grant.from_record(row["grant"]) != grant
            or row["issue"] != grant.path[-1][0]
            or row["worker"] != grant.worker
            or row["native"] != native
            or not _text(row["launched"])
        ):
            raise ValueError
        # Settlement may supply a native identity, but cannot supply this event.
        launches = [
            e
            for e in snapshot["events"]
            if e.get("kind") == "launched" and e.get("attempt") == grant.attempt
        ]
        if len(launches) != 1 or launches[0].get("native") != native:
            raise ValueError
        record = Path(row["state_dir"])
        _directory(admission.directory)
        if record.parent != admission.directory:
            raise ValueError
        raw, answer, pid = _read_reply(record, native, attempt=grant.attempt)
        return Recovered(pid=pid, digest=hashlib.sha256(raw).hexdigest(), answer=answer)
    except (
        Hold,
        OSError,
        ValueError,
        TypeError,
        LookupError,
        RecursionError,
        RuntimeError,
    ):
        raise Hold("Reply inspection failed; reconcile the original attempt.") from None


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def _constant(value):
    raise ValueError


def _json(raw):
    return json.loads(raw, object_pairs_hook=_unique, parse_constant=_constant)


def _text(value):
    return type(value) is str and bool(value.strip()) and "\0" not in value


def _directory(path):
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError
    info = path.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.geteuid()
        or stat.S_IMODE(info.st_mode) != 0o700
    ):
        raise ValueError
    return info


def _read_file(directory, name, limit):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    try:
        before = os.fstat(fd)
        if (
            not stat.S_ISREG(before.st_mode)
            or before.st_uid != os.geteuid()
            or before.st_nlink != 1
            or before.st_size > limit
        ):
            raise ValueError
        chunks = []
        remaining = limit + 1
        while remaining:
            chunk = os.read(fd, min(remaining, 65536))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        raw = b"".join(chunks)
        after = os.fstat(fd)
        if (
            len(raw) > limit
            or len(raw) != before.st_size
            or (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
            != (after.st_size, after.st_mtime_ns, after.st_ctime_ns)
        ):
            raise ValueError
        return raw
    finally:
        os.close(fd)


def _read_reply(record, native, *, attempt=None):
    info = _directory(record)
    directory = os.open(record, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        opened = os.fstat(directory)
        if (info.st_dev, info.st_ino) != (opened.st_dev, opened.st_ino):
            raise ValueError
        launch = _json(_read_file(directory, "launch.json", MAX_REPLY))
        if type(launch) is not dict or launch.keys() != {
            "native",
            "workspace",
            "attempt",
            "model",
            "effort",
        }:
            raise ValueError
        if (
            not all(_text(value) for value in launch.values())
            or launch["native"] != native
            or launch["effort"] not in ("low", "medium", "high")
            or not Path(launch["workspace"]).is_absolute()
            or (attempt is not None and launch["attempt"] != attempt)
        ):
            raise ValueError
        pid = None
        if attempt is not None:
            process = _json(_read_file(directory, "process.json", 4096))
            if (
                type(process) is not dict
                or process.keys() != {"pid"}
                or type(process["pid"]) is not int
                or process["pid"] <= 0
            ):
                raise ValueError
            pid = process["pid"]
        raw = _read_file(directory, "reply", MAX_REPLY)
        answer = _json(raw)
        if not _matches(answer, native, launch):
            raise ValueError
        answer["brood_usage"] = {
            key: answer.pop(key) for key in ("input", "cached", "output")
        }
        answer["text"].encode("utf-8")
        answer["verified_usage"] = None
        return raw, answer, pid
    finally:
        os.close(directory)


def _matches(reply, native, launch):
    fields = {"input", "cached", "output", "duration_ms"}
    if type(reply) is not dict or reply.keys() != fields | {
        "nonce",
        "model",
        "effort",
        "text",
    }:
        return False
    return (
        reply["nonce"] == native == launch["native"]
        and reply["model"] == launch["model"]
        and reply["effort"] == launch["effort"]
        and type(reply["text"]) is str
        and bool(reply["text"].strip())
        and all(type(reply[key]) is int and reply[key] >= 0 for key in fields)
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
    before_spawn: Callable[[], None] | None = None,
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
        if before_spawn is not None:
            before_spawn()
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
