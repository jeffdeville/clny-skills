"""Reserve synthetic Brood launches and record one local result per verified assignment."""

from collections.abc import Callable
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from .issue_contract import Binding, Mandate, discrepancies


class Blocked(Exception):
    """Keep any existing reservation until the operator reconciles it."""


@dataclass(frozen=True)
class Observation:
    tree: dict
    mandates: dict[str, Mandate]
    execution_parents: dict[str, str | None]

    def problems(self, issue, prior):
        return discrepancies(
            self.tree,
            issue,
            prior=prior,
            current=self.mandates,
            execution_parents=self.execution_parents,
        )


@dataclass(frozen=True, kw_only=True)
class Reply:
    agent_id: str
    issue: str
    version: str
    criteria: str
    text: str


@dataclass(frozen=True)
class Receipt:
    id: str
    state: Path
    slot: str
    issue: str
    version: str
    agent_id: str | None = None
    response: str | None = None
    effect: bool = False
    rejection: str | None = None
    prior: dict[str, Binding] | None = field(default=None, repr=False)


def read_bindings(snapshot):
    return {
        key: Binding(row["url"], row["parent"], Mandate(**row["mandate"]))
        for key, row in json.loads(snapshot).items()
    }


@dataclass(frozen=True)
class Receipts:
    directory: Path
    observe: Callable[[], Observation]

    @property
    def database(self):
        return self.directory / "claims.sqlite"

    def create(self):
        """Start a new private trial. Never initialize on recovery."""
        self.directory.mkdir(mode=0o700)
        self.database.touch(mode=0o600, exist_ok=False)
        with closing(sqlite3.connect(self.database)) as db:
            db.executescript("""
                CREATE TABLE claims (
                    id TEXT PRIMARY KEY, state TEXT UNIQUE NOT NULL,
                    slot TEXT NOT NULL CHECK (slot IN ('one', 'two')),
                    issue TEXT NOT NULL, version TEXT NOT NULL, prior TEXT NOT NULL,
                    agent_id TEXT UNIQUE, response TEXT,
                    UNIQUE(issue, version)
                );
                CREATE UNIQUE INDEX active_issue ON claims(issue) WHERE response IS NULL;
                CREATE UNIQUE INDEX active_slot ON claims(slot) WHERE response IS NULL;
                CREATE TABLE effects (launch TEXT PRIMARY KEY);
            """)

    @contextmanager
    def _transaction(self):
        uri = self.database.absolute().as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
            except sqlite3.IntegrityError as error:
                raise Blocked(
                    "Invalid slot or conflicting assignment or agent"
                ) from error

    def claim(self, *, slot, issue, prior: dict[str, Binding]):
        """Only a successful new claim permits an operator to invoke Brood once."""
        with self._transaction() as db:
            current = self.observe()
            if current.problems(issue, prior):
                raise Blocked("Assignment is unresolved or changed")
            path = current.tree["records"][issue]["path"]
            snapshot = json.dumps({key: asdict(prior[key]) for key in path})
            version = prior[issue].mandate.version
            launch = uuid4().hex
            state = self.directory.absolute() / launch
            db.execute(
                "INSERT INTO claims(id,state,slot,issue,version,prior) VALUES (?,?,?,?,?,?)",
                (launch, str(state), slot, issue, version, snapshot),
            )
            state.mkdir(mode=0o700)
        return Receipt(launch, state, slot, issue, version, prior=read_bindings(snapshot))

    def bind(self, launch, *, observed_state: Path, agent_id: str):
        """Use the operator's observed Brood identity, never the worker's answer."""
        if (
            not isinstance(agent_id, str)
            or not agent_id
            or agent_id.strip() != agent_id
        ):
            raise Blocked("Missing or ambiguous agent identity")
        with self._transaction() as db:
            bound = db.execute(
                """UPDATE claims SET agent_id=?
                   WHERE id=? AND state=? AND agent_id IS NULL""",
                (agent_id, launch, str(observed_state)),
            )
            if not bound.rowcount:
                raise Blocked("Unknown, mismatched or already bound launch")

    def finish(self, launch, *, reply: Reply, settled: bool):
        """After verified shutdown and reconciliation, retain even a stale response."""
        if (
            settled is not True
            or not isinstance(reply.text, str)
            or not reply.text.strip()
        ):
            raise Blocked("Unresolved work or missing response")
        with self._transaction() as db:
            row = db.execute(
                "SELECT * FROM claims WHERE id=? AND response IS NULL", (launch,)
            ).fetchone()
            if not row or not row["agent_id"]:
                raise Blocked("No active bound launch")
            prior = read_bindings(row["prior"])
            issue = row["issue"]
            if (
                reply.agent_id != row["agent_id"]
                or reply.issue != issue
                or reply.version != row["version"]
                or reply.criteria != prior[issue].mandate.criteria
            ):
                raise Blocked("Response does not match the bound assignment")
            if not self.observe().problems(issue, prior):
                db.execute("INSERT INTO effects(launch) VALUES (?)", (launch,))
            db.execute("UPDATE claims SET response=? WHERE id=?", (reply.text, launch))

    def reject(
        self, launch, *, observed_state: Path, agent_id: str, evidence: str,
        reason: str, stopped: bool, reconciled: bool,
    ):
        """Record an operator-verified failure without applying a worker result."""
        if stopped is not True or reconciled is not True:
            raise Blocked("Shutdown and reconciliation must both be confirmed")
        if not all(isinstance(s, str) and s.strip() for s in (agent_id, evidence, reason)):
            raise Blocked("Missing agent identity, failure evidence or reason")
        with self._transaction() as db:
            failed = db.execute(
                """UPDATE claims SET response=?
                   WHERE id=? AND state=? AND agent_id=? AND response IS NULL""",
                (evidence, launch, str(observed_state), agent_id),
            )
            if not failed.rowcount:
                raise Blocked("No matching active bound launch")
            # Keep the original reservation indexes and add the reason atomically.
            db.execute("""CREATE TABLE IF NOT EXISTS rejections (
                launch TEXT PRIMARY KEY, reason TEXT NOT NULL
            )""")
            db.execute(
                "INSERT INTO rejections(launch, reason) VALUES (?, ?)", (launch, reason)
            )

    def inspect(self):
        """Read back uncertain launches, terminal evidence, rejections and local effects."""
        with self._transaction() as db:
            rejections = {}
            if db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='rejections'"
            ).fetchone():
                rejections = dict(db.execute("SELECT launch, reason FROM rejections"))
            return [
                Receipt(
                    row["id"],
                    Path(row["state"]),
                    row["slot"],
                    row["issue"],
                    row["version"],
                    row["agent_id"],
                    row["response"],
                    effect=bool(row["effect"]),
                    rejection=rejections.get(row["id"]),
                    prior=read_bindings(row["prior"]),
                )
                for row in db.execute("""
                    SELECT claims.*, effects.launch IS NOT NULL AS effect
                    FROM claims LEFT JOIN effects ON claims.id=effects.launch
                """)
            ]
