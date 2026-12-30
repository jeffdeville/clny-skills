"""Coordinate supervised draft creation and review rounds without granting merge authority.

Use one private store per project. Reuse the exact directory across restarts.
Only the local supervisor can authorize effects or verify external evidence.
See docs/engineering/draft-handoff.md for the adapter and recovery contracts.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import sqlite3
import stat
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import current_thread
from typing import Callable, Iterator, Protocol

from scripts.assignment_admission import Hold


_SCHEMA = """
CREATE TABLE scope(version INTEGER, project TEXT, directory TEXT, checkout TEXT);
CREATE TABLE handoffs(
    repository TEXT NOT NULL, branch TEXT NOT NULL, plan TEXT NOT NULL,
    create_claim INTEGER NOT NULL DEFAULT 0, pr INTEGER,
    PRIMARY KEY(repository, branch));
CREATE TABLE requests(
    identity TEXT PRIMARY KEY, native TEXT UNIQUE);
"""


def _text(value: object) -> None:
    if type(value) is not str or not value.strip() or any(ord(c) < 32 for c in value):
        raise Hold('Expected nonblank text without control characters')


def _hex(value: object, length: int) -> None:
    if type(value) is not str or re.fullmatch('[0-9a-f]{%d}' % length, value) is None:
        raise Hold('Invalid comparison digest')


def _encode(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


@dataclass(frozen=True, kw_only=True)
class Comparison:
    base: str
    head: str
    diff_sha256: str
    criteria_sha256: str
    guides_sha256: str

    def __post_init__(self) -> None:
        for value in (self.base, self.head):
            _hex(value, 40)
        for value in (self.diff_sha256, self.criteria_sha256, self.guides_sha256):
            _hex(value, 64)


@dataclass(frozen=True, kw_only=True)
class Role:
    name: str
    provider: str
    purpose: str

    def __post_init__(self) -> None:
        _text(self.name)
        _text(self.provider)
        if not re.fullmatch('[a-z0-9][a-z0-9_-]*', self.provider):
            raise Hold('Provider must use its canonical lowercase identity')
        if self.purpose not in ('independent', 'specialist'):
            raise Hold('Unknown review purpose')


@dataclass(frozen=True, kw_only=True)
class Plan:
    project: str
    repository: str
    branch: str
    comparison: Comparison
    round: int
    authors: tuple[str, ...]
    roster: tuple[Role, ...]
    target: str = 'main'
    adopt_pr: int | None = None

    def __post_init__(self) -> None:
        for value in (self.project, self.repository, self.branch):
            _text(value)
        if re.fullmatch(r'[a-z0-9_.-]+/[a-z0-9_.-]+', self.repository) is None:
            raise Hold('Expected canonical lowercase owner/repository')
        if self.target != 'main' or self.branch == 'main':
            raise Hold('Expected a feature branch targeting main')
        if type(self.comparison) is not Comparison:
            raise Hold('Expected Comparison')
        self.comparison.__post_init__()
        if type(self.round) is not int or self.round < 1:
            raise Hold('Expected explicit positive authorized round')
        if type(self.authors) is not tuple or not self.authors:
            raise Hold('Expected complete author provider tuple')
        for provider in self.authors:
            _text(provider)
            if not re.fullmatch('[a-z0-9][a-z0-9_-]*', provider):
                raise Hold('Noncanonical author provider')
        if len(set(self.authors)) != len(self.authors):
            raise Hold('Repeated author provider')
        if type(self.roster) is not tuple or not self.roster:
            raise Hold('Expected immutable roster')
        for role in self.roster:
            if type(role) is not Role:
                raise Hold('Expected Role')
            role.__post_init__()
        if len({r.name for r in self.roster}) != len(self.roster):
            raise Hold('Repeated role')
        independent = [r for r in self.roster if r.purpose == 'independent']
        if not independent or any(r.provider in self.authors for r in independent):
            raise Hold('Independent review must exclude every author provider')
        if not any(r.purpose == 'specialist' for r in self.roster):
            raise Hold('Specialist review required')
        if self.adopt_pr is not None and (type(self.adopt_pr) is not int or self.adopt_pr < 1):
            raise Hold('Invalid adoption authorization')


@dataclass(frozen=True, kw_only=True)
class Draft:
    number: int
    repository: str
    branch: str
    target: str
    comparison: Comparison
    state: str
    draft: bool
    creation_identity: str | None = None


@dataclass(frozen=True, kw_only=True)
class Observation:
    # Complete all-state inventory for the canonical repository/head branch.
    complete: bool
    drafts: tuple[Draft, ...]


@dataclass(frozen=True, kw_only=True)
class Request:
    pr: int
    plan: Plan
    role: Role

    @property
    def identity(self) -> str:
        # No attempt token: retries cannot acquire a different role identity.
        return _encode(dict(pr=self.pr, repository=self.plan.repository,
                            branch=self.plan.branch, target=self.plan.target,
                            comparison=asdict(self.plan.comparison),
                            round=self.plan.round, role=asdict(self.role)))


@dataclass(frozen=True, kw_only=True)
class Receipt:
    identity: str
    native: str
    settled: bool = False


@dataclass(frozen=True, kw_only=True)
class Handoff:
    pr: int
    receipts: tuple[Receipt, ...]
    next_decision: str = 'Verify current reviews, findings and required owner approvals'


class Adapter(Protocol):
    def authorize(self, plan: Plan) -> Plan | None:
        """Independently revalidate live authorization; return its exact plan."""
        ...

    def observe(self, plan: Plan) -> Observation:
        """Verify all-state remote inventory and exact comparison from live sources."""
        ...

    def verified_receipts(self, plan: Plan, pr: int) -> tuple[Receipt, ...]:
        """Independently verify complete runner inventory, including other roles.

        Raise Hold for inaccessible, incomplete, contradictory or unauthenticated
        records. Include historical and settled receipts; never filter conflicts.
        """
        ...

    def create_draft(self, plan: Plan, identity: str) -> object:
        """Create at most one draft; bind recoverable provenance to identity."""
        ...

    def request_review(self, request: Request) -> object:
        """Initiate at most one supervised review; return is not launch evidence."""
        ...


SupervisedDispatch = Callable[[Request, Callable[[], None]], object]


def _dispatch_claim(db: sqlite3.Connection, adapter: Adapter, request: Request,
                    dispatch: SupervisedDispatch) -> None:
    """Dispatch through a trusted provider that claims first inside reserved spawn.

    The provider must serialize live local authority through launch, including
    transition authority. This callable contract is not a provider sandbox.
    Reservation uncertainty requires manual reconciliation in the provider.
    """
    owner = current_thread()
    active = True
    attempted = False
    claimed = False
    invalid = False
    identity = request.identity

    def claim() -> None:
        nonlocal attempted, claimed, invalid
        if current_thread() is not owner or not active or attempted or invalid:
            invalid = True
            raise Hold('Claim must occur once, synchronously during dispatch')
        attempted = True
        db.execute('INSERT INTO requests(identity) VALUES(?)', (identity,))
        claimed = True

    try:
        _authorize(adapter, request.plan)
        dispatch(request, claim)
        if not claimed or invalid:
            raise Hold('Supervised dispatch did not make exactly one valid claim')
    finally:
        active = False


class RecheckAdapter(Adapter, Protocol):
    def authorize_recheck(self, previous: Plan, plan: Plan, evidence: str) -> bool:
        """Verify live transition authority and the immutable evidence digest.

        Independently bind prior findings, decisions, tests, outstanding
        obligations and this exact transition. Serialize withdrawal with
        dispatch, as for authorize; a digest alone grants no authority.
        """
        ...


def _private(path: Path, *, directory: bool) -> None:
    info = path.lstat()
    expected = 0o700 if directory else 0o600
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != expected
            or (not directory and info.st_nlink != 1)):
        raise Hold('Store must be private and owned by the trusted UID')


def _paths(directory: Path, checkout: Path) -> Path:
    for path in (directory, checkout):
        if not isinstance(path, Path) or not path.is_absolute() or path.resolve(strict=True) != path:
            raise Hold('Expected canonical existing absolute paths')
    if not checkout.is_dir() or directory.is_relative_to(checkout):
        raise Hold('Store must be outside checkout')
    _private(directory, directory=True)
    return directory / 'handoff.sqlite3'


def provision(*, directory: Path, checkout: Path, project: str) -> None:
    """Initialize the supervisor's new private directory once before accepting work."""
    _text(project)
    try:
        database = _paths(directory, checkout)
        if any(directory.iterdir()):
            raise Hold('Expected a new empty directory')
        os.close(os.open(database, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        with closing(sqlite3.connect(database.as_uri() + '?mode=rw', uri=True)) as db:
            db.executescript(_SCHEMA)
            db.execute('INSERT INTO scope VALUES(1,?,?,?)', (project, str(directory), str(checkout)))
            db.commit()
    except (OSError, sqlite3.Error) as error:
        raise Hold('Provisioning failed. Inspect the directory before proceeding.') from error


@contextmanager
def _store(directory: Path, checkout: Path, project: str) -> Iterator[sqlite3.Connection]:
    database = _paths(directory, checkout)
    _private(database, directory=False)
    # On macOS a flock on the SQLite file conflicts with SQLite’s own locks.
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    db = None
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        opened, current = os.fstat(fd), directory.stat()
        if (opened.st_dev, opened.st_ino) != (current.st_dev, current.st_ino):
            raise Hold('Store replaced')
        db = sqlite3.connect(database.as_uri() + '?mode=rw', uri=True,
                             timeout=0, isolation_level=None)
        db.execute('PRAGMA synchronous=FULL')
        if db.execute('PRAGMA journal_mode').fetchone()[0] != 'delete':
            raise Hold('Expected provisioned DELETE journal mode')
        rows = db.execute('SELECT version,project,directory,checkout FROM scope').fetchall()
        if (len(rows) != 1 or rows[0][0] not in (1, 2)
                or rows[0][1:] != (project, str(directory), str(checkout))):
            raise Hold('Store scope mismatch')
        yield db
    finally:
        if db is not None:
            db.close()
        os.close(fd)


def _authorize(adapter: Adapter, plan: Plan) -> None:
    approved = adapter.authorize(plan)
    if type(approved) is not Plan or approved != plan:
        raise Hold('Live approval missing or stale')
    approved.__post_init__()


def _creation_identity(plan: Plan) -> str:
    # Deliberately independent of comparison and round.
    return _encode(['draft', plan.project, plan.repository, plan.branch, 'main'])


def _observe(adapter: Adapter, plan: Plan) -> Draft | None:
    _authorize(adapter, plan)
    observation = adapter.observe(plan)
    if (type(observation) is not Observation or observation.complete is not True
            or type(observation.drafts) is not tuple):
        raise Hold('Incomplete remote inventory')
    if not observation.drafts:
        return None
    if len(observation.drafts) != 1:
        raise Hold('Ambiguous remote PR inventory')
    draft = observation.drafts[0]
    if (type(draft) is not Draft or type(draft.number) is not int or draft.number < 1
            or draft.repository != plan.repository or draft.branch != plan.branch
            or draft.target != plan.target or type(draft.comparison) is not Comparison
            or draft.comparison != plan.comparison or draft.state != 'open'
            or draft.draft is not True):
        raise Hold('Closed, stale, replaced or invalid draft')
    return draft


def _receipts(db: sqlite3.Connection, adapter: Adapter, plan: Plan,
              pr: int) -> dict[str, Receipt]:
    receipts = adapter.verified_receipts(plan, pr)
    if type(receipts) is not tuple:
        raise Hold('Expected complete verified receipt tuple')
    expected = {Request(pr=pr, plan=plan, role=r).identity for r in plan.roster}
    claims = dict(db.execute('SELECT identity,native FROM requests'))
    found: dict[str, Receipt] = {}
    natives: set[str] = set()
    for receipt in receipts:
        if type(receipt) is not Receipt or type(receipt.settled) is not bool:
            raise Hold('Malformed receipt')
        _text(receipt.identity)
        _text(receipt.native)
        if (receipt.identity not in expected or receipt.identity not in claims
                or receipt.identity in found or receipt.native in natives
                or claims[receipt.identity] not in (None, receipt.native)):
            raise Hold('Duplicate, unclaimed or mismatched receipt')
        found[receipt.identity] = receipt
        natives.add(receipt.native)
    for identity in expected:
        if claims.get(identity) is not None and identity not in found:
            raise Hold('Previously verified receipt disappeared')
    # Each statement commits independently; verification cannot authorize resend.
    for receipt in found.values():
        db.execute('UPDATE requests SET native=? WHERE identity=?',
                   (receipt.native, receipt.identity))
    return found


def _check_draft(db: sqlite3.Connection, adapter: Adapter, plan: Plan,
                 pr: int) -> dict[str, Receipt]:
    draft = _observe(adapter, plan)
    if draft is None or draft.number != pr:
        raise Hold('Pinned draft missing or replaced')
    return _receipts(db, adapter, plan, pr)


def _decode_plan(encoded: str) -> Plan:
    fields = json.loads(encoded)
    fields['comparison'] = Comparison(**fields['comparison'])
    fields['authors'] = tuple(fields['authors'])
    fields['roster'] = tuple(Role(**role) for role in fields['roster'])
    plan = Plan(**fields)
    if _encode(asdict(plan)) != encoded:
        raise Hold('Noncanonical stored plan')
    return plan


def _history(db: sqlite3.Connection, current: Plan,
             pr: int | None) -> list[tuple[Plan, str | None]]:
    if db.execute('SELECT version FROM scope').fetchone()[0] == 1:
        return []
    rows = db.execute(
        'SELECT round,plan,evidence FROM rounds '
        'WHERE repository=? AND branch=? ORDER BY round',
        (current.repository, current.branch)).fetchall()
    history: list[tuple[Plan, str | None]] = []
    comparisons: set[str] = set()
    for number, encoded, evidence in rows:
        recorded = _decode_plan(encoded)
        comparison = _encode(asdict(recorded.comparison))
        if (recorded.round != number
                or (recorded.project, recorded.repository, recorded.branch, recorded.target)
                != (current.project, current.repository, current.branch, current.target)
                or comparison in comparisons or pr is None
                or (recorded.adopt_pr is not None and recorded.adopt_pr != pr)):
            raise Hold('Invalid branch history')
        if history:
            _hex(evidence, 64)
            if (recorded.round != history[-1][0].round + 1 or recorded.adopt_pr != pr
                    or not set(history[-1][0].authors).issubset(recorded.authors)):
                raise Hold('Noncontiguous branch history')
        elif evidence is not None:
            raise Hold('Invalid history baseline')
        history.append((recorded, evidence))
        comparisons.add(comparison)
    if history and (len(history) < 2 or history[-1][0] != current):
        raise Hold('History and current plan disagree')
    return history


def _check_claim_inventory(db: sqlite3.Connection) -> None:
    # Requests are project-wide. Account for every claim without deleting or
    # overlooking another branch's legitimate history.
    known: set[str] = set()
    for encoded, pr in db.execute('SELECT plan,pr FROM handoffs').fetchall():
        plan = _decode_plan(encoded)
        history = _history(db, plan, pr)
        if pr is None:
            continue
        if type(pr) is not int or pr < 1:
            raise Hold('Invalid stored PR')
        plans = [recorded for recorded, _ in history] if history else [plan]
        for recorded in plans:
            known.update(Request(pr=pr, plan=recorded, role=role).identity
                         for role in recorded.roster)
    if any(identity not in known for identity, in db.execute('SELECT identity FROM requests')):
        raise Hold('Unknown or extra review claim')


class _Recheck:
    """Keep transition authority and historical receipts on the existing effect path."""

    def __init__(self, db: sqlite3.Connection, adapter: RecheckAdapter,
                 previous: Plan, plan: Plan, evidence: str, pr: int,
                 predecessors: tuple[Plan, ...]) -> None:
        self.db = db
        self.adapter = adapter
        self.previous = previous
        self.plan = plan
        self.evidence = evidence
        self.pr = pr
        self.old = {Request(pr=pr, plan=recorded, role=role).identity
                    for recorded in predecessors for role in recorded.roster}
        self.current = {Request(pr=pr, plan=plan, role=role).identity
                        for role in plan.roster}
        if self.old & self.current:
            raise Hold('Repeated review identity')

    def authorize(self, plan: Plan) -> Plan:
        if plan != self.plan:
            raise Hold('Recheck plan changed')
        if self.adapter.authorize_recheck(self.previous, plan, self.evidence) is not True:
            raise Hold('Transition authority missing or revoked')
        _authorize(self.adapter, plan)
        return plan

    def observe(self, plan: Plan) -> Observation:
        return self.adapter.observe(plan)

    def verified_receipts(self, plan: Plan, pr: int) -> tuple[Receipt, ...]:
        if plan != self.plan or pr != self.pr:
            raise Hold('Recheck receipt scope changed')
        # One independent, unfiltered inventory on every check, including
        # checks after promotion and after each effect.
        receipts = self.adapter.verified_receipts(plan, pr)
        if type(receipts) is not tuple:
            raise Hold('Expected complete verified receipt tuple')
        _check_claim_inventory(self.db)
        claims = dict(self.db.execute('SELECT identity,native FROM requests'))
        found: set[str] = set()
        natives: set[str] = set()
        current: list[Receipt] = []
        for receipt in receipts:
            if type(receipt) is not Receipt or type(receipt.settled) is not bool:
                raise Hold('Malformed receipt')
            _text(receipt.identity)
            _text(receipt.native)
            if (receipt.identity not in self.old | self.current
                    or receipt.identity in found or receipt.native in natives):
                raise Hold('Unknown or duplicate receipt')
            found.add(receipt.identity)
            natives.add(receipt.native)
            if receipt.identity in self.old:
                # Never let independent discovery backfill a predecessor's
                # unresolved claim. Its native must already be durable.
                if (claims.get(receipt.identity) != receipt.native
                        or receipt.settled is not True):
                    raise Hold('Prior review missing, unresolved, changed or active')
            else:
                current.append(receipt)
        if not self.old <= found:
            raise Hold('Prior review inventory incomplete')
        # The existing receipt checker verifies and records only current work.
        return tuple(current)

    def create_draft(self, plan: Plan, identity: str) -> object:
        raise Hold('A recheck must never create a PR')

    def request_review(self, request: Request) -> object:
        return self.adapter.request_review(request)


def _promote(db: sqlite3.Connection, previous: Plan, plan: Plan,
             evidence: str, history: list[tuple[Plan, str | None]]) -> None:
    # No external calls in this transaction. The scope marker makes the old
    # v1 implementation refuse the entire upgraded store, without relying on
    # PRAGMA user_version. History and activation commit together.
    db.execute('BEGIN IMMEDIATE')
    try:
        if db.execute('SELECT version FROM scope').fetchone()[0] == 1:
            db.execute('CREATE TABLE rounds('
                       'repository TEXT NOT NULL, branch TEXT NOT NULL, '
                       'round INTEGER NOT NULL, plan TEXT NOT NULL, evidence TEXT, '
                       'PRIMARY KEY(repository,branch,round))')
            db.execute("CREATE TRIGGER rounds_no_update BEFORE UPDATE ON rounds "
                       "BEGIN SELECT RAISE(ABORT, 'Immutable round history'); END")
            db.execute("CREATE TRIGGER rounds_no_delete BEFORE DELETE ON rounds "
                       "BEGIN SELECT RAISE(ABORT, 'Immutable round history'); END")
        if not history:
            db.execute('INSERT INTO rounds VALUES(?,?,?,?,NULL)',
                       (previous.repository, previous.branch, previous.round,
                        _encode(asdict(previous))))
        db.execute('INSERT INTO rounds VALUES(?,?,?,?,?)',
                   (plan.repository, plan.branch, plan.round, _encode(asdict(plan)), evidence))
        changed = db.execute(
            'UPDATE handoffs SET plan=? WHERE repository=? AND branch=? AND plan=?',
            (_encode(asdict(plan)), plan.repository, plan.branch, _encode(asdict(previous))))
        if changed.rowcount != 1:
            raise Hold('Predecessor changed before promotion')
        db.execute('UPDATE scope SET version=2')
        db.commit()
    except BaseException:
        db.rollback()
        raise


def recheck_draft(*, directory: Path, checkout: Path, previous: Plan,
                  plan: Plan, evidence: str, adapter: RecheckAdapter,
                  supervised_dispatch: SupervisedDispatch | None = None) -> Handoff:
    """Promote or resume one authorized corrected round on the same pinned draft.

    Evidence is an immutable digest, not raw findings or authority. Historical
    receipts must already be recorded and independently verified as settled.
    Unknown claims remain consumed; interruption never authorizes a resend.
    """
    try:
        if type(previous) is not Plan or type(plan) is not Plan:
            raise Hold('Expected immutable approved plans')
        previous.__post_init__()
        plan.__post_init__()
        _hex(evidence, 64)
        if not set(previous.authors).issubset(plan.authors):
            raise Hold('A recheck must retain every previous author provider')
        if ((previous.project, previous.repository, previous.branch, previous.target)
                != (plan.project, plan.repository, plan.branch, plan.target)
                or plan.round != previous.round + 1 or plan.adopt_pr is None
                or plan.comparison == previous.comparison):
            raise Hold('Expected a fresh contiguous round on the same draft')
        with _store(directory, checkout, plan.project) as db:
            row = db.execute(
                'SELECT plan,create_claim,pr FROM handoffs WHERE repository=? AND branch=?',
                (plan.repository, plan.branch)).fetchone()
            if (row is None or row[1] not in (0, 1)
                    or type(row[2]) is not int or row[2] != plan.adopt_pr):
                raise Hold('A recheck requires an already pinned draft')
            current = _decode_plan(row[0])
            pr = row[2]
            history = _history(db, current, pr)
            if current == plan:
                if (not history or history[-2][0] != previous
                        or history[-1][1] != evidence):
                    raise Hold('Changed transition replay')
                predecessors = tuple(recorded for recorded, _ in history[:-1])
                promote = False
            elif current == previous:
                predecessors = tuple(recorded for recorded, _ in history) or (previous,)
                if any(recorded.comparison == plan.comparison for recorded in predecessors):
                    raise Hold('Comparison already used in branch history')
                promote = True
            else:
                raise Hold('Stale activation or changed transition')
            guarded = _Recheck(db, adapter, previous, plan, evidence, pr, predecessors)
            # Validate the new live comparison against the old durable receipts
            # before activation. This cannot fill a null predecessor native.
            _check_draft(db, guarded, plan, pr)
            _authorize(guarded, plan)
            if promote:
                _promote(db, previous, plan, evidence, history)
            # Reuse the original claim-before-effect and recovery machinery.
            # Its receipt checks retain all predecessors through the wrapper;
            # its effect and completion authorization checks include transition
            # authority even on an otherwise completed restart.
            return _request_reviews(db, plan, guarded, pr, supervised_dispatch)
    except Hold:
        raise
    except Exception as error:
        raise Hold('Recheck failed or uncertain; reconcile without resending') from error


def handoff_draft(*, directory: Path, checkout: Path, plan: Plan,
                  adapter: Adapter,
                  supervised_dispatch: SupervisedDispatch | None = None) -> Handoff:
    """Open/recover one draft and request each frozen review role at most once.

    Hold means stop effects and reconcile, not permission to retry callbacks.
    Calling this function again may recover independent evidence for old claims.
    A changed comparison, roster or round holds with all old records preserved.
    """
    try:
        if type(plan) is not Plan:
            raise Hold('Expected immutable approved Plan')
        plan.__post_init__()
        with _store(directory, checkout, plan.project) as db:
            return _handoff(db, plan, adapter, supervised_dispatch)
    except Hold:
        raise
    except Exception as error:
        raise Hold('Handoff failed or uncertain; reconcile without resending') from error


def _handoff(db: sqlite3.Connection, plan: Plan, adapter: Adapter,
             supervised_dispatch: SupervisedDispatch | None = None) -> Handoff:
    encoded = _encode(asdict(plan))
    scope = (plan.repository, plan.branch)
    if (db.execute('SELECT version FROM scope').fetchone()[0] == 2
            and db.execute('SELECT 1 FROM rounds WHERE repository=? AND branch=?',
                           scope).fetchone() is not None):
        raise Hold('Activated recheck requires its exact transition and live authority')
    _authorize(adapter, plan)
    row = db.execute('SELECT plan,create_claim,pr FROM handoffs '
                     'WHERE repository=? AND branch=?', scope).fetchone()
    if row is not None and row[0] != encoded:
        raise Hold('Frozen plan changed. Reconcile old obligations before replacement.')
    draft = _observe(adapter, plan)
    if row is None:
        if (draft.number if draft else None) != plan.adopt_pr:
            raise Hold('Existing draft and adoption authority disagree')
        db.execute('INSERT INTO handoffs(repository,branch,plan) VALUES(?,?,?)',
                   (*scope, encoded))
        claimed, pr = 0, None
    else:
        _, claimed, pr = row

    if pr is None:
        if draft is None:
            if claimed or plan.adopt_pr is not None:
                raise Hold('Claimed or authorized existing draft missing; never recreate')
            db.execute('UPDATE handoffs SET create_claim=1 WHERE repository=? AND branch=?', scope)
            # The claim is committed before both the final check and effect.
            if _observe(adapter, plan) is not None:
                raise Hold('Remote draft appeared after claim; reconcile provenance')
            _authorize(adapter, plan)
            adapter.create_draft(plan, _creation_identity(plan))
            draft = _observe(adapter, plan)
            claimed = 1
            if draft is None:
                raise Hold('Create acknowledgement is not independent evidence')
        if claimed:
            if draft.creation_identity != _creation_identity(plan):
                raise Hold('Draft does not prove recovery of claimed creation')
        elif plan.adopt_pr != draft.number:
            raise Hold('Existing draft adoption not explicitly authorized')
        pr = draft.number
        db.execute('UPDATE handoffs SET pr=? WHERE repository=? AND branch=?', (pr, *scope))
    elif draft is None or draft.number != pr:
        raise Hold('Pinned draft missing or replaced')

    return _request_reviews(db, plan, adapter, pr, supervised_dispatch)


def _request_reviews(db: sqlite3.Connection, plan: Plan, adapter: Adapter, pr: int,
                     supervised_dispatch: SupervisedDispatch | None = None) -> Handoff:
    for role in plan.roster:
        receipts = _check_draft(db, adapter, plan, pr)
        request = Request(pr=pr, plan=plan, role=role)
        if request.identity in receipts:
            continue
        if db.execute('SELECT 1 FROM requests WHERE identity=?', (request.identity,)).fetchone():
            raise Hold('Review claim unresolved; no automatic resend')
        if supervised_dispatch is None:
            db.execute('INSERT INTO requests(identity) VALUES(?)', (request.identity,))
            # Includes other roles, so a conflicting receipt blocks the next effect.
            receipts = _check_draft(db, adapter, plan, pr)
            if request.identity in receipts:
                raise Hold('Unexpected receipt appeared after claim; reconcile')
            _authorize(adapter, plan)
            adapter.request_review(request)
        else:
            _dispatch_claim(db, adapter, request, supervised_dispatch)
        receipts = _check_draft(db, adapter, plan, pr)
        if request.identity not in receipts:
            raise Hold('Callback return does not prove launch')

    receipts = _check_draft(db, adapter, plan, pr)
    expected = tuple(Request(pr=pr, plan=plan, role=r).identity for r in plan.roster)
    if any(identity not in receipts for identity in expected):
        raise Hold('Required review evidence missing')
    _authorize(adapter, plan)
    return Handoff(pr=pr, receipts=tuple(receipts[identity] for identity in expected))
