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
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


@dataclass(frozen=True, kw_only=True)
class Scope:
    project: str
    run: str
    path: tuple[int, ...]
    mode: str
    revision: str

    def __post_init__(self) -> None:
        if (
            not all(_text(v) for v in (self.project, self.run, self.mode, self.revision))
            or self.mode not in ("research", "implementation")
            or type(self.path) is not tuple
            or not self.path
            or not all(_positive(v) for v in self.path)
            or len(set(self.path)) != len(self.path)
        ):
            raise Hold("invalid input")


EXIT_PREFIX = "supervisor-exit-1:sha256:"


@dataclass(frozen=True, kw_only=True)
class Return:
    notice: str
    child: int
    attempt: int
    ordinal: int
    revision: str
    outcome: str
    blocker: str
    evidence: str
    contrary: str
    cost: str
    remaining: str
    proposed: str
    completed: str

    @property
    def is_exit(self) -> bool:
        return type(self.ordinal) is int and self.ordinal == 0

    def __post_init__(self) -> None:
        if not _text(self.notice):
            raise Hold("invalid notice")
        if self.is_exit:
            digest = self.notice.removeprefix(EXIT_PREFIX)
            if (not self.notice.startswith(EXIT_PREFIX) or len(digest) != 64
                    or any(c not in "0123456789abcdef" for c in digest)
                    or self.outcome not in ("failed", "cancelled")):
                raise Hold("invalid supervisor observation")
        elif self.notice.startswith(EXIT_PREFIX):
            raise Hold("reserved notice namespace")
        if self.outcome not in ("finished", "failed", "stuck", "partial", "cancelled"):
            raise Hold("invalid outcome")
        for field in fields(self):
            value = getattr(self, field.name)
            if field.name == "ordinal" and self.is_exit:
                continue
            numeric = field.name in ("child", "attempt", "ordinal")
            if not (_positive(value) if numeric else _text(value)):
                raise Hold("invalid input")


@dataclass(frozen=True, kw_only=True)
class Decision:
    action: str
    reason: str
    notices: tuple[str, ...]
    obligations: str
    follow_up: str

    def __post_init__(self) -> None:
        if (
            not all(_text(v) for v in (self.action, self.reason, self.obligations, self.follow_up))
            or self.action not in ("continue", "combine", "redirect", "replace", "stop", "escalate")
            or type(self.notices) is not tuple
            or not self.notices
            or not all(_text(v) for v in self.notices)
            or len(set(self.notices)) != len(self.notices)
        ):
            raise Hold("invalid input")


Current = Callable[[], Scope | None]
Decide = Callable[[tuple[Return, ...], dict], Decision]


class ParentReturns:
    @staticmethod
    def _directory(path: Path) -> None:
        if os.name != "posix":
            raise Hold("requires local POSIX storage")
        if not isinstance(path, Path):
            raise Hold("invalid input")
        info = path.parent.stat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise Hold("invalid input")

    @classmethod
    def create(cls, path: Path, scope: Scope) -> ParentReturns:
        if type(scope) is not Scope:
            raise Hold("invalid input")
        cls._directory(path)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        # Failed initialization deliberately leaves an unusable file, never overwritten.
        connection = sqlite3.connect(path.absolute().as_uri() + "?mode=rw", uri=True)
        try:
            with connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute("""CREATE TABLE mandates (
                    revision TEXT PRIMARY KEY, scope TEXT NOT NULL,
                    handover TEXT, obligations TEXT, recorded TEXT NOT NULL)""")
                connection.execute(
                    "INSERT INTO mandates VALUES (?,?,NULL,NULL,?)",
                    (scope.revision, _dump(asdict(scope)), _now()),
                )
                connection.execute("""CREATE TABLE batches (
                    id INTEGER PRIMARY KEY, received TEXT NOT NULL,
                    revision TEXT NOT NULL REFERENCES mandates(revision),
                    non_start TEXT, decision TEXT, deciding_revision TEXT,
                    basis TEXT, evidence TEXT, decided TEXT,
                    confirmed TEXT, confirming_revision TEXT, tracker TEXT,
                    corrections TEXT NOT NULL DEFAULT '[]')""")
                connection.execute("""CREATE TABLE receipts (
                    notice TEXT PRIMARY KEY, child INTEGER NOT NULL,
                    attempt INTEGER NOT NULL, ordinal INTEGER NOT NULL,
                    payload TEXT NOT NULL, batch INTEGER NOT NULL REFERENCES batches(id),
                    UNIQUE(child, attempt, ordinal))""")
                connection.execute("CREATE INDEX by_batch ON receipts(batch)")
                connection.execute("PRAGMA user_version=2")
        finally:
            connection.close()
        return cls(path, scope)

    def __init__(self, path: Path, scope: Scope) -> None:
        if type(scope) is not Scope:
            raise Hold("invalid input")
        self._directory(path)
        self._path, self._scope = path.absolute(), scope
        self._binding = _dump(asdict(scope))
        with self._db():
            pass

    @contextmanager
    def _db(self, *, write=False) -> Iterator[sqlite3.Connection]:
        self._directory(self._path)
        info = self._path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise Hold("invalid input")
        connection = sqlite3.connect(self._path.as_uri() + "?mode=rw", uri=True)
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA synchronous=FULL")
            with connection:
                connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                if connection.execute("PRAGMA user_version").fetchone() not in ((2,), (3,), (4,)):
                    raise Hold("incompatible parent decision store")
                row = connection.execute(
                    "SELECT scope FROM mandates ORDER BY rowid DESC LIMIT 1"
                ).fetchone()
                if row != (self._binding,):
                    raise Hold("authority unavailable")
                yield connection
        finally:
            connection.close()

    def _authority(self, current: Current) -> None:
        active = current()
        if type(active) is not Scope or active != self._scope:
            raise Hold("authority unavailable")

    def handover(self, new_scope: Scope, *, current: Current, evidence: str, obligations: str) -> None:
        """Fence old handles while retaining every receipt, including pending work."""
        old = self._scope
        if (
            type(new_scope) is not Scope
            or not _text(evidence)
            or not _text(obligations)
            or (new_scope.project, new_scope.run, new_scope.path) != (old.project, old.run, old.path)
        ):
            raise Hold("invalid handover")
        with self._db(write=True) as db:
            active = current()
            if type(active) is not Scope or active != new_scope:
                raise Hold("authority unavailable")
            if db.execute("SELECT 1 FROM mandates WHERE revision=?", (new_scope.revision,)).fetchone():
                raise Hold("revision already used")
            db.execute(
                "INSERT INTO mandates VALUES (?,?,?,?,?)",
                (new_scope.revision, _dump(asdict(new_scope)), evidence, obligations, _now()),
            )

    @staticmethod
    def _context(db: sqlite3.Connection) -> dict:
        db.row_factory = sqlite3.Row
        handovers = []
        for row in db.execute("SELECT * FROM mandates ORDER BY rowid"):
            handovers.append(
                dict(
                    scope=json.loads(row["scope"]),
                    evidence=row["handover"],
                    obligations=row["obligations"],
                    recorded=row["recorded"],
                )
            )
        batches = []
        for row in db.execute("SELECT * FROM batches ORDER BY id"):
            batch = dict(row)
            batch["corrections"] = json.loads(row["corrections"])
            batch["returns"] = [
                json.loads(r[0])
                for r in db.execute(
                    "SELECT payload FROM receipts WHERE batch=? ORDER BY rowid", (row["id"],)
                )
            ]
            if row["decision"]:
                batch["decision"] = json.loads(row["decision"])
            batch["status"] = (
                "confirmed"
                if row["confirmed"]
                else "decided"
                if row["decision"]
                else "not_started"
                if row["non_start"]
                else "reserved"
            )
            batches.append(batch)
        db.row_factory = None
        return dict(handovers=handovers, batches=batches)

    def context(self) -> dict:
        """Read every mandate and batch from one consistent snapshot."""
        with self._db() as db:
            return self._context(db)

    def history(self) -> list[dict]:
        return self.context()["batches"]

    def _unique(self, returns: tuple[Return, ...]) -> tuple[Return, ...]:
        if type(returns) is not tuple or not returns:
            raise Hold("invalid input")
        incoming: dict[str, Return] = {}
        sources: dict[tuple[int, int, int], str] = {}
        for item in returns:
            if type(item) is not Return:
                raise Hold("invalid input")
            if item.child in self._scope.path:
                raise Hold("invalid input")
            key = (item.child, item.attempt, item.ordinal)
            if (item.notice in incoming and incoming[item.notice] != item) or (
                key in sources and sources[key] != item.notice
            ):
                raise Hold("conflicting return")
            incoming[item.notice], sources[key] = item, item.notice
        return tuple(incoming.values())

    @staticmethod
    def _seen(connection, item):
        rows = connection.execute(
            "SELECT payload FROM receipts WHERE notice=? OR (child=? AND attempt=? AND ordinal=?)",
            (item.notice, item.child, item.attempt, item.ordinal),
        ).fetchall()
        if rows and rows != [(_dump(asdict(item)),)]:
            raise Hold("conflicting return")
        return bool(rows)

    @staticmethod
    def _check_exits(connection, fresh):
        # All insertion paths, including late supervisor decisions, share this fence.
        attempts = {}
        for item in fresh:
            attempts.setdefault((item.child, item.attempt), []).append(item)
        for key, incoming in attempts.items():
            if connection.execute(
                "SELECT 1 FROM receipts WHERE child=? AND attempt=? AND ordinal=0", key
            ).fetchone():
                raise Hold("new result after a recorded exit")
            if not any(r.is_exit for r in incoming):
                continue
            prior = connection.execute(
                "SELECT payload FROM receipts WHERE child=? AND attempt=?", key
            )
            reports = [Return(**json.loads(row[0])) for row in prior]
            reports.extend(r for r in incoming if not r.is_exit)
            if not reports or any(r.outcome not in ("partial", "stuck") for r in reports):
                raise Hold("exit requires unfinished work")
            if sorted(r.ordinal for r in reports) != list(range(1, len(reports) + 1)):
                raise Hold("incomplete progress before exit")

    @staticmethod
    def _insert(connection, fresh, revision):
        ParentReturns._check_exits(connection, fresh)
        # Commit the reader requirement with the receipts. Never downgrade a store.
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version < 4 and any(r.is_exit for r in fresh):
            connection.execute("PRAGMA user_version=4")
        elif version < 3 and any(r.outcome in ("partial", "cancelled") for r in fresh):
            connection.execute("PRAGMA user_version=3")
        bid = connection.execute(
            "INSERT INTO batches(received,revision) VALUES (?,?)", (_now(), revision)
        ).lastrowid
        for item in fresh:
            connection.execute(
                "INSERT INTO receipts VALUES (?,?,?,?,?,?)",
                (item.notice, item.child, item.attempt, item.ordinal, _dump(asdict(item)), bid),
            )
        return bid

    def accept_late(self, report: Return, decision: Decision, *, current: Current, evidence: str):
        """Record an old mandate's late result without calling the lead."""
        self._unique((report,))
        if not _text(evidence) or report.revision == self._scope.revision:
            raise Hold("expected evidence and prior revision")
        with self._db(write=True) as db:
            self._authority(current)
            if not db.execute("SELECT 1 FROM mandates WHERE revision=?", (report.revision,)).fetchone():
                raise Hold("unknown revision")
            if self._seen(db, report):
                bid = db.execute(
                    "SELECT batch FROM receipts WHERE notice=?", (report.notice,)
                ).fetchone()[0]
                if not db.execute(
                    "SELECT 1 FROM batches WHERE id=? AND basis='late'", (bid,)
                ).fetchone():
                    raise Hold("inspect existing batch before late reconciliation")
            else:
                bid = self._insert(db, (report,), report.revision)
            self._record(db, bid, decision, "late", evidence)
            return bid

    def _reserve(self, incoming: tuple[Return, ...], current: Current):
        self._authority(current)
        with self._db(write=True) as connection:
            self._authority(current)
            fresh = [item for item in incoming if not self._seen(connection, item)]
            if any(item.revision != self._scope.revision for item in fresh):
                raise Hold("unresolved stale report")
            prior = self._context(connection)
            if any(batch["status"] != "confirmed" for batch in prior["batches"]):
                raise Hold("unresolved batch")
            if not fresh:
                return None
            bid = self._insert(connection, fresh, self._scope.revision)
            connection.execute("UPDATE batches SET non_start=? WHERE id=?", (_now(), bid))
        return bid, tuple(fresh), prior

    def wake(
        self, returns: tuple[Return, ...], *, current: Current, decide: Decide,
        recheck_before_save: bool = False,
    ) -> str:
        """Reserve new results and call the lead outside the transaction.

        Current-report callers retain the response privately and require live
        permission to record it. Ordinary callers retain a late answer here.
        """
        reservation = self._reserve(self._unique(returns), current)
        if reservation is None:
            return "covered"
        bid, fresh, prior = reservation
        callback_context = self._for_lead(prior)
        self._authority(current)
        with self._db(write=True) as db:
            self._authority(current)
            admitted = db.execute(
                "UPDATE batches SET non_start=NULL WHERE id=? AND non_start IS NOT NULL "
                "AND decision IS NULL AND NOT EXISTS (SELECT 1 FROM batches WHERE id>?)",
                (bid, bid),
            ).rowcount
            if admitted != 1:
                raise Hold("reservation changed")
        # After admission a crash may have interrupted the callback. Never replay it.
        decision = decide(fresh, callback_context)
        with self._db(write=True) as db:
            if recheck_before_save:
                self._authority(current)
            self._record(db, bid, decision, "lead", None)
        self._authority(current)
        return "decided"

    @staticmethod
    def _for_lead(prior):
        """Exclude private corrections, links and supervisor notes from callback input."""
        fields = (
            "id",
            "status",
            "revision",
            "deciding_revision",
            "basis",
            "returns",
            "decision",
            "received",
            "decided",
            "confirmed",
        )
        return {
            "batches": [
                dict(
                    {k: row[k] for k in fields},
                    original_basis=(row["corrections"] or [row])[0]["basis"],
                )
                for row in prior["batches"]
            ],
            "handovers": [
                {"scope": row["scope"], "obligations": row["obligations"]} for row in prior["handovers"]
            ],
        }

    def _record(self, db, batch_id, decision, basis, evidence):
        if not _positive(batch_id) or type(decision) is not Decision:
            raise Hold("invalid decision")
        batch = db.execute(
            "SELECT revision, non_start, decision, basis, evidence FROM batches WHERE id=?", (batch_id,)
        ).fetchone()
        notices = {
            row[0] for row in db.execute("SELECT notice FROM receipts WHERE batch=?", (batch_id,))
        }
        if not batch or notices != set(decision.notices):
            raise Hold("decision does not cover this batch")
        revision, non_start, saved, prior_basis, prior_evidence = batch
        if non_start and basis != "supervisor":
            raise Hold("no call to recover")
        payload = _dump(asdict(decision))
        if saved:
            if (saved, prior_basis, prior_evidence) != (payload, basis, evidence):
                raise Hold("conflicting decision")
            return
        deciding = self._scope.revision if basis in ("supervisor", "late") else revision
        db.execute(
            """UPDATE batches SET decision=?, deciding_revision=?, basis=?,
                      evidence=?, decided=? WHERE id=?""",
            (payload, deciding, basis, evidence, _now(), batch_id),
        )

    def resolve(
        self, batch_id: int, decision: Decision, *, current: Current, evidence: str, basis: str
    ) -> None:
        """Save a verified prior answer or an authorized supervisor disposition."""
        if not _text(evidence) or not _text(basis) or basis not in ("recovered", "supervisor"):
            raise Hold("invalid reconciliation")
        with self._db(write=True) as db:
            self._authority(current)
            self._record(db, batch_id, decision, basis, evidence)

    def supersede(
        self,
        batch_id: int,
        *,
        version: int,
        expected: Decision,
        replacement: Decision,
        evidence: str,
        current: Current,
    ) -> None:
        """Retain the original when an authorized correction must precede publication."""
        if (
            not _positive(batch_id)
            or not _positive(version)
            or not _text(evidence)
            or type(expected) is not Decision
            or type(replacement) is not Decision
            or set(expected.notices) != set(replacement.notices)
            or expected == replacement
        ):
            raise Hold("invalid correction")
        with self._db(write=True) as db:
            self._authority(current)
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM batches WHERE id=?", (batch_id,)).fetchone()
            if not row or row["confirmed"] or row["decision"] != _dump(asdict(expected)):
                raise Hold("decision changed or already confirmed")
            archive = json.loads(row["corrections"])
            if version != len(archive) + 1:
                raise Hold("stale correction")
            old = {k: row[k] for k in ("deciding_revision", "decided", "basis", "evidence")}
            archive.append(dict(old, decision=asdict(expected)))
            db.execute(
                """UPDATE batches SET decision=?, deciding_revision=?, basis='supervisor',
                          evidence=?, decided=?, corrections=? WHERE id=?""",
                (
                    _dump(asdict(replacement)),
                    self._scope.revision,
                    evidence,
                    _now(),
                    _dump(archive),
                    batch_id,
                ),
            )

    def confirm(self, batch_id: int, decision: Decision, *, current: Current, tracker: str) -> None:
        """Confirm an exact decision independently read back by the supervisor."""
        if not _text(tracker) or not _positive(batch_id) or type(decision) is not Decision:
            raise Hold("invalid input")
        payload = _dump(asdict(decision))
        self._authority(current)
        with self._db(write=True) as connection:
            self._authority(current)
            row = connection.execute(
                "SELECT decision, confirmed, tracker FROM batches WHERE id=?", (batch_id,)
            ).fetchone()
            if row is None or row[0] != payload or (row[1] and row[2] != tracker):
                raise Hold("conflicting decision")
            if row[1] is None:
                connection.execute(
                    "UPDATE batches SET confirmed=?, confirming_revision=?, tracker=? WHERE id=?",
                    (_now(), self._scope.revision, tracker, batch_id),
                )
