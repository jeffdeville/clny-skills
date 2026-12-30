"""Record a supervised parent decision before acting on its next notification."""
from __future__ import annotations

import json
import os
import sqlite3
import stat
from contextlib import contextmanager
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterator


class Hold(Exception):
    """Inspect persisted history before any further inference."""


def _text(value: object) -> bool:
    return type(value) is str and bool(value.strip())


def _positive(value: object) -> bool:
    return type(value) is int and 0 < value < 2**63


def _dump(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='microseconds').replace('+00:00', 'Z')


@dataclass(frozen=True, kw_only=True)
class Scope:
    project: str
    run: str
    path: tuple[int, ...]
    mode: str
    revision: str

    def __post_init__(self) -> None:
        if (not all(_text(v) for v in (self.project, self.run, self.mode, self.revision))
                or self.mode not in ('research', 'implementation')
                or type(self.path) is not tuple or not self.path
                or not all(_positive(v) for v in self.path)
                or len(set(self.path)) != len(self.path)):
            raise Hold('invalid input')


@dataclass(frozen=True, kw_only=True)
class Return:
    notice: str
    child: int
    attempt: int
    ordinal: int
    evidence: str
    contrary: str
    cost: str
    remaining: str
    proposed: str
    completed: str

    def __post_init__(self) -> None:
        for field in fields(self):
            value = getattr(self, field.name)
            if not (_positive(value) if field.name in ('child', 'attempt', 'ordinal')
                    else _text(value)):
                raise Hold('invalid input')


@dataclass(frozen=True, kw_only=True)
class Decision:
    action: str
    reason: str
    notices: tuple[str, ...]
    obligations: str
    follow_up: str

    def __post_init__(self) -> None:
        if (not all(_text(v) for v in (self.action, self.reason, self.obligations, self.follow_up))
                or self.action not in ('continue', 'combine', 'redirect', 'replace', 'stop', 'escalate')
                or type(self.notices) is not tuple or not self.notices
                or not all(_text(v) for v in self.notices)
                or len(set(self.notices)) != len(self.notices)):
            raise Hold('invalid input')


Current = Callable[[], Scope | None]
Decide = Callable[[tuple[Return, ...], list[dict]], Decision]


class ParentReturns:
    @staticmethod
    def _directory(path: Path) -> None:
        if os.name != 'posix':
            raise Hold('requires local POSIX storage')
        if not isinstance(path, Path):
            raise Hold('invalid input')
        info = path.parent.stat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077):
            raise Hold('invalid input')

    @classmethod
    def create(cls, path: Path, scope: Scope) -> ParentReturns:
        if type(scope) is not Scope:
            raise Hold('invalid input')
        cls._directory(path)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        # Failed initialization deliberately leaves an unusable file, never overwritten.
        connection = sqlite3.connect(path.absolute().as_uri() + '?mode=rw', uri=True)
        try:
            with connection:
                connection.execute('BEGIN IMMEDIATE')
                connection.execute('CREATE TABLE binding (scope TEXT NOT NULL)')
                connection.execute('INSERT INTO binding VALUES (?)', (_dump(asdict(scope)),))
                connection.execute('''CREATE TABLE batches (
                    id INTEGER PRIMARY KEY, received TEXT NOT NULL,
                    decision TEXT, decided TEXT, confirmed TEXT)''')
                connection.execute('''CREATE TABLE receipts (
                    notice TEXT PRIMARY KEY, child INTEGER NOT NULL,
                    attempt INTEGER NOT NULL, ordinal INTEGER NOT NULL,
                    payload TEXT NOT NULL, batch INTEGER NOT NULL REFERENCES batches(id),
                    UNIQUE(child, attempt, ordinal))''')
                connection.execute('CREATE INDEX by_batch ON receipts(batch)')
        finally:
            connection.close()
        return cls(path, scope)

    def __init__(self, path: Path, scope: Scope) -> None:
        if type(scope) is not Scope:
            raise Hold('invalid input')
        self._directory(path)
        self._path, self._scope = path.absolute(), scope
        self._binding = _dump(asdict(scope))
        with self._db():
            pass

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        self._directory(self._path)
        info = self._path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077):
            raise Hold('invalid input')
        connection = sqlite3.connect(self._path.as_uri() + '?mode=rw', uri=True)
        try:
            connection.execute('PRAGMA foreign_keys=ON')
            connection.execute('PRAGMA synchronous=FULL')
            with connection:
                if connection.execute('SELECT scope FROM binding').fetchall() != [(self._binding,)]:
                    raise Hold('authority unavailable')
                yield connection
        finally:
            connection.close()

    def _authority(self, current: Current) -> None:
        active = current()
        if type(active) is not Scope or active != self._scope:
            raise Hold('authority unavailable')

    @staticmethod
    def _history(connection: sqlite3.Connection) -> list[dict]:
        result = []
        for bid, received, decision, decided, confirmed in connection.execute('SELECT * FROM batches ORDER BY id'):
            returns = [json.loads(row[0]) for row in connection.execute(
                'SELECT payload FROM receipts WHERE batch=? ORDER BY rowid', (bid,))]
            result.append(dict(id=bid, status='confirmed' if confirmed else 'decided' if decision else 'reserved',
                               returns=returns, received=received,
                               decision=json.loads(decision) if decision else None,
                               decided=decided, confirmed=confirmed))
        return result

    def history(self) -> list[dict]:
        with self._db() as connection:
            connection.execute('BEGIN')
            return self._history(connection)

    def _unique(self, returns: tuple[Return, ...]) -> tuple[Return, ...]:
        if type(returns) is not tuple or not returns:
            raise Hold('invalid input')
        incoming: dict[str, Return] = {}
        sources: dict[tuple[int, int, int], str] = {}
        for item in returns:
            if type(item) is not Return:
                raise Hold('invalid input')
            if item.child in self._scope.path:
                raise Hold('invalid input')
            key = (item.child, item.attempt, item.ordinal)
            if ((item.notice in incoming and incoming[item.notice] != item)
                    or (key in sources and sources[key] != item.notice)):
                raise Hold('conflicting return')
            incoming[item.notice], sources[key] = item, item.notice
        return tuple(incoming.values())

    def _reserve(self, incoming: tuple[Return, ...], current: Current):
        self._authority(current)
        with self._db() as connection:
            connection.execute('BEGIN IMMEDIATE')
            self._authority(current)
            fresh = []
            for item in incoming:
                rows = connection.execute('''SELECT payload FROM receipts
                                          WHERE notice=? OR (child=? AND attempt=? AND ordinal=?)''',
                                          (item.notice, item.child, item.attempt, item.ordinal)).fetchall()
                if rows and rows != [(_dump(asdict(item)),)]:
                    raise Hold('conflicting return')
                if not rows:
                    fresh.append(item)
            prior = self._history(connection)
            if any(batch['status'] != 'confirmed' for batch in prior):
                raise Hold('unresolved batch')
            if not fresh:
                return None
            bid = connection.execute('INSERT INTO batches(received) VALUES (?)', (_now(),)).lastrowid
            for item in fresh:
                connection.execute('INSERT INTO receipts VALUES (?,?,?,?,?,?)',
                                   (item.notice, item.child, item.attempt, item.ordinal, _dump(asdict(item)), bid))
        return bid, tuple(fresh), prior

    def wake(self, returns: tuple[Return, ...], *, current: Current, decide: Decide) -> str:
        """Reserve the exact new results before calling the lead outside the transaction."""
        reservation = self._reserve(self._unique(returns), current)
        if reservation is None:
            return 'covered'
        bid, fresh, prior = reservation
        self._authority(current)
        expected = {item.notice for item in fresh}
        decision = decide(fresh, prior)
        if type(decision) is not Decision or set(decision.notices) != expected:
            raise Hold('uncertain effect')
        payload = _dump(asdict(decision))
        # Keep the answer even if a pause arrived while the lead was thinking.
        with self._db() as connection:
            connection.execute('BEGIN IMMEDIATE')
            changed = connection.execute('UPDATE batches SET decision=?, decided=? WHERE id=? AND decision IS NULL',
                                         (payload, _now(), bid)).rowcount
            if changed != 1:
                raise Hold('uncertain effect')
        self._authority(current)
        return 'decided'

    def confirm(self, batch_id: int, decision: Decision, *, current: Current) -> None:
        """Confirm an exact decision independently read back by the supervisor."""
        if not _positive(batch_id) or type(decision) is not Decision:
            raise Hold('invalid input')
        payload = _dump(asdict(decision))
        self._authority(current)
        with self._db() as connection:
            connection.execute('BEGIN IMMEDIATE')
            self._authority(current)
            row = connection.execute('SELECT decision, confirmed FROM batches WHERE id=?', (batch_id,)).fetchone()
            if row is None or row[0] != payload:
                raise Hold('conflicting decision')
            if row[1] is None:
                connection.execute('UPDATE batches SET confirmed=? WHERE id=?', (_now(), batch_id))
