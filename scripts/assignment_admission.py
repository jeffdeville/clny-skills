"""Reserve one issue and worker before starting a supervised process.

A supervised adapter authenticates mandates, independently verifies current grants,
issues globally unique attempt tokens bound to packet/worker, and reconciles effects.
Revisions bind instructions/purpose, criteria, permissions, parent and resources.
Only that supervisor may control or settle. The owning UID and database are trusted;
this module is not a sandbox against same-UID mutation. Callbacks must be fast and
local; spawn must initiate at most one process and return without waiting. Never
retry spawn after an exception. Uncertain reservations require explicit settlement.
"""

from __future__ import annotations

import json
import os
import sqlite3
import stat
import tempfile
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterator


class Hold(Exception):
    """Admission denied or uncertain; no automatic retry is authorized."""


def text(value: object) -> None:
    if type(value) is not str or not value.strip():
        raise Hold("Expected nonblank text")


def number(value: object, minimum: int = 1) -> None:
    if type(value) is not int or value < minimum:
        raise Hold("Invalid integer")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def encode(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True, kw_only=True)
class Grant:
    project: str
    run: str
    path: tuple[tuple[int, str], ...]
    worker: str
    attempt: str
    packet: str

    def __post_init__(self) -> None:
        for value in (self.project, self.run, self.worker, self.attempt, self.packet):
            text(value)
        if type(self.path) is not tuple or not self.path:
            raise Hold("Path must be a nonempty tuple")
        seen: set[int] = set()
        for entry in self.path:
            if type(entry) is not tuple or len(entry) != 2:
                raise Hold("Invalid path entry")
            issue, revision = entry
            number(issue)
            text(revision)
            if issue in seen:
                raise Hold("Repeated issue in path")
            seen.add(issue)

    @classmethod
    def from_record(cls, record: dict) -> Grant:
        """Rebuild the assignment from an inspected attempt after restart."""
        if type(record) is not dict or type(record.get("path")) is not list:
            raise Hold("Missing recorded assignment path")
        if any(type(pair) is not list for pair in record["path"]):
            raise Hold("Malformed recorded assignment path")
        try:
            return cls(**{**record, "path": tuple(tuple(pair) for pair in record["path"])})
        except TypeError:
            raise Hold("Invalid recorded assignment fields") from None


SCHEMA = (
    "CREATE TABLE scope(project TEXT, run TEXT, root INTEGER, version INTEGER, "
    "paused INTEGER, generation INTEGER)",
    "CREATE TABLE pins(issue INTEGER PRIMARY KEY, revision TEXT NOT NULL)",
    "CREATE TABLE seen(issue INTEGER, revision TEXT, PRIMARY KEY(issue,revision))",
    "CREATE TABLE events(seq INTEGER PRIMARY KEY, observed TEXT, facts TEXT)",
    "CREATE TABLE attempts(attempt TEXT PRIMARY KEY, grant_json TEXT NOT NULL, "
    "issue INTEGER, worker TEXT, generation INTEGER, native TEXT UNIQUE, "
    "state_dir TEXT, outcome TEXT, evidence TEXT, cost TEXT, stale INTEGER, "
    "reserved TEXT, launched TEXT, settled TEXT)",
    "CREATE UNIQUE INDEX active_issue ON attempts(issue) WHERE outcome IS NULL",
    "CREATE UNIQUE INDEX active_worker ON attempts(worker) WHERE outcome IS NULL",
)


class Admission:
    def _configure(self, directory: Path, project: str, run: str, root: int) -> None:
        text(project)
        text(run)
        number(root)
        if not isinstance(directory, Path) or not directory.is_absolute():
            raise Hold("Directory must be an absolute Path")
        try:
            info = directory.lstat()
            if (
                not stat.S_ISDIR(info.st_mode)
                or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) != 0o700
            ):
                raise Hold("Directory must be owned by this UID with mode 0700")
            # Disallow symlink components as well as a symlink final component.
            if directory.resolve(strict=True) != directory:
                raise Hold("Directory must be canonical and contain no symlinks")
        except OSError:
            raise Hold("Directory unavailable") from None
        self.directory = directory
        self.database = directory / "admission.sqlite3"
        self.project, self.run, self.root = project, run, root

    @classmethod
    def create(cls, directory: Path, *, project: str, run: str, root: int) -> Admission:
        self = cls.__new__(cls)
        self._configure(directory, project, run, root)
        try:
            fd = os.open(self.database, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            os.close(fd)
            with self._transaction(identity=False) as db:
                for statement in SCHEMA:
                    db.execute(statement)
                db.execute("INSERT INTO scope VALUES(?,?,?,0,0,0)", (project, run, root))
                self._event(db, kind="created", project=project, run=run, root=root)
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        except Exception:
            # A failed initialization is deliberately not silently overwritten.
            raise Hold("Exclusive initialization failed") from None
        return self

    def __init__(self, directory: Path, *, project: str, run: str, root: int):
        self._configure(directory, project, run, root)
        with self._transaction() as db:
            db.execute("SELECT issue, revision FROM pins LIMIT 0")

    @contextmanager
    def _transaction(self, *, identity: bool = True, timeout: float = 0.2) -> Iterator[sqlite3.Connection]:
        db = None
        try:
            info = self.database.lstat()
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) != 0o600
                or info.st_nlink != 1
            ):
                raise Hold("Database must be a private owned regular file")
            db = sqlite3.connect(
                self.database.as_uri() + "?mode=rw", uri=True, timeout=timeout, isolation_level=None
            )
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            if identity:
                rows = db.execute("SELECT * FROM scope").fetchall()
                if len(rows) != 1 or tuple(rows[0])[:3] != (self.project, self.run, self.root):
                    raise Hold("Admission identity mismatch")
            yield db
            db.commit()
        except Hold:
            raise
        except Exception:
            raise Hold("Operation failed or uncertain; reconcile before retry") from None
        finally:
            if db is not None:
                try:
                    if db.in_transaction:
                        db.rollback()
                finally:
                    db.close()

    def _event(self, db: sqlite3.Connection, **facts: object) -> None:
        db.execute("INSERT INTO events(observed,facts) VALUES(?,?)", (now(), encode(facts)))

    def _grant(self, grant: Grant) -> str:
        if type(grant) is not Grant:
            raise Hold("Expected Grant")
        grant.__post_init__()
        if (grant.project, grant.run, grant.path[0][0]) != (self.project, self.run, self.root):
            raise Hold("Grant outside admission scope")
        return encode(asdict(grant))

    def _stale(self, db: sqlite3.Connection, path: list | tuple, generation: int) -> bool:
        epoch = db.execute("SELECT generation FROM scope").fetchone()[0]
        pins = dict(db.execute("SELECT issue,revision FROM pins").fetchall())
        return epoch != generation or any(i in pins and pins[i] != r for i, r in path)

    def _check(
        self,
        db: sqlite3.Connection,
        grant: Grant,
        current: Callable[[], Grant | None],
        generation: int | None = None,
    ) -> int:
        fresh = current()
        if fresh is None or self._grant(fresh) != self._grant(grant):
            raise Hold("Authorization stale or unknown")
        scope = db.execute("SELECT * FROM scope").fetchone()
        epoch = scope["generation"] if generation is None else generation
        if scope["paused"] or self._stale(db, grant.path, epoch):
            raise Hold("Paused or superseded authorization")
        return epoch

    def control(
        self,
        *,
        expected: int,
        action: str,
        requested: str,
        evidence: str,
        issue: int | None = None,
        revision: str | None = None,
    ) -> int:
        number(expected, 0)
        for value in (action, requested, evidence):
            text(value)
        with self._transaction() as db:
            scope = db.execute("SELECT * FROM scope").fetchone()
            if expected != scope["version"]:
                raise Hold("Control version conflict")
            if action in ("pause", "release"):
                if issue is not None or revision is not None:
                    raise Hold("Pause/release cannot specify a branch")
                paused = action == "pause"
                if paused == bool(scope["paused"]):
                    raise Hold("Control requires a meaningful transition")
                db.execute(
                    "UPDATE scope SET paused=?, generation=generation+?", (int(paused), int(paused))
                )
            elif action == "replace":
                number(issue)
                text(revision)
                if issue == self.root:
                    raise Hold("Cannot replace root")
                if db.execute(
                    "SELECT 1 FROM seen WHERE issue=? AND revision=?", (issue, revision)
                ).fetchone():
                    raise Hold("Revision has already been used")
                db.execute("INSERT INTO seen VALUES(?,?)", (issue, revision))
                db.execute("INSERT OR REPLACE INTO pins VALUES(?,?)", (issue, revision))
            else:
                raise Hold("Unknown control action")
            version = expected + 1
            db.execute("UPDATE scope SET version=?", (version,))
            self._event(
                db,
                kind="control",
                version=version,
                action=action,
                requested=requested,
                evidence=evidence,
                issue=issue,
                revision=revision,
            )
            return version

    def dispatch(
        self, grant: Grant, *, current: Callable[[], Grant | None], spawn: Callable[[Grant, Path], str]
    ) -> str:
        encoded = self._grant(grant)
        with self._transaction() as db:
            generation = self._check(db, grant, current)
            if db.execute(
                "SELECT 1 FROM attempts WHERE attempt=? OR (outcome IS NULL AND (issue=? OR worker=?))",
                (grant.attempt, grant.path[-1][0], grant.worker),
            ).fetchone():
                raise Hold("Attempt consumed or issue/worker already active")
            state_dir = Path(tempfile.mkdtemp(prefix="attempt-", dir=self.directory))
            os.chmod(state_dir, 0o700)
            db.execute(
                "INSERT INTO attempts(attempt,grant_json,issue,worker,generation,"
                "state_dir,reserved) VALUES(?,?,?,?,?,?,?)",
                (
                    grant.attempt,
                    encoded,
                    grant.path[-1][0],
                    grant.worker,
                    generation,
                    str(state_dir),
                    now(),
                ),
            )
            db.executemany("INSERT OR IGNORE INTO pins VALUES(?,?)", grant.path)
            db.executemany("INSERT OR IGNORE INTO seen VALUES(?,?)", grant.path)
            self._event(db, kind="reserved", attempt=grant.attempt)
        # Reservation is now durable, even if any following operation fails.
        try:
            fresh = current()
            if fresh is None or self._grant(fresh) != encoded:
                raise Hold("Authorization stale or unknown")
        except Exception:
            raise Hold("Reservation unresolved: authorization recheck failed") from None
        with self._transaction() as db:
            row = db.execute("SELECT * FROM attempts WHERE attempt=?", (grant.attempt,)).fetchone()
            if row is None or row["outcome"] is not None or row["native"] is not None:
                raise Hold("Reservation no longer launchable")
            self._check(db, grant, current, generation)
            native = spawn(grant, state_dir)
            text(native)
            db.execute(
                "UPDATE attempts SET native=?, launched=? WHERE attempt=?",
                (native, now(), grant.attempt),
            )
            self._event(db, kind="launched", attempt=grant.attempt, native=native)
        return native

    def settle(
        self,
        grant: Grant,
        *,
        native: str | None,
        outcome: str,
        cost: str,
        evidence: str,
        stopped: bool,
        reconciled: bool,
    ) -> None:
        encoded = self._grant(grant)
        if type(stopped) is not bool or type(reconciled) is not bool or not (stopped and reconciled):
            raise Hold("Supervisor must verify launch incapacity and reconciliation")
        for value in (outcome, cost, evidence):
            text(value)
        if outcome not in ("finished", "failed", "cancelled", "not_started"):
            raise Hold("Invalid outcome")
        if native is not None:
            text(native)
        if (native is None) != (outcome == "not_started"):
            raise Hold("Only verified not_started may omit native identity")
        with self._transaction() as db:
            row = db.execute("SELECT * FROM attempts WHERE attempt=?", (grant.attempt,)).fetchone()
            if row is None or row["grant_json"] != encoded:
                raise Hold("Settlement does not match reservation")
            if row["outcome"] is not None:
                if (row["native"], row["outcome"], row["cost"], row["evidence"]) != (
                    native,
                    outcome,
                    cost,
                    evidence,
                ):
                    raise Hold("Settlement conflicts with terminal evidence")
                return
            if row["native"] is not None and row["native"] != native:
                raise Hold("Native identity mismatch")
            stale = self._stale(db, grant.path, row["generation"])
            db.execute(
                "UPDATE attempts SET native=?,outcome=?,cost=?,evidence=?,stale=?,"
                "settled=? WHERE attempt=?",
                (native, outcome, cost, evidence, int(stale), now(), grant.attempt),
            )
            self._event(
                db,
                kind="settled",
                attempt=grant.attempt,
                outcome=outcome,
                native=native,
                cost=cost,
                evidence=evidence,
                stale=stale,
                stopped=stopped,
                reconciled=reconciled,
            )

    def check_active(self, *, expected: int) -> None:
        """Check the control cutoff without waiting or invoking review callbacks."""
        number(expected, 0)
        with self._transaction(timeout=0.0) as db:
            scope = db.execute("SELECT version, paused FROM scope").fetchone()
            if scope["version"] != expected or scope["paused"]:
                raise Hold("Control changed or paused")

    def inspect(self) -> dict:
        # Wait briefly behind an unrelated launch. Keep the same lock order
        # with pending controls and never repeat an operation on contention.
        with self._transaction(timeout=1.0) as db:
            scope = db.execute("SELECT * FROM scope").fetchone()
            events = [
                dict(seq=r["seq"], observed=r["observed"], **json.loads(r["facts"]))
                for r in db.execute("SELECT * FROM events ORDER BY seq")
            ]
            pins = dict(db.execute("SELECT issue,revision FROM pins").fetchall())
            attempts = []
            for row in db.execute("SELECT * FROM attempts ORDER BY reserved,attempt"):
                item = dict(row)
                item["grant"] = json.loads(item.pop("grant_json"))
                item["stale"] = bool(item["stale"]) or self._stale(
                    db, item["grant"]["path"], item["generation"]
                )
                # Distinguish a pause from a changed path for evidence review.
                # No observation here renews a reservation or a launch grant.
                item["prior_generation_only"] = (
                    item["stale"] and item["generation"] < scope["generation"]
                    and all(pins.get(i) == rev for i, rev in item["grant"]["path"])
                )
                attempts.append(item)
            return dict(
                version=scope["version"], paused=bool(scope["paused"]), events=events, attempts=attempts
            )
