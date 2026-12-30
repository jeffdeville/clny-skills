"""Claim supervised draft creation and review requests durably without granting review or merge authority.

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
from typing import Iterator, Protocol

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
        if rows != [(1, project, str(directory), str(checkout))]:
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


def handoff_draft(*, directory: Path, checkout: Path, plan: Plan,
                  adapter: Adapter) -> Handoff:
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
            return _handoff(db, plan, adapter)
    except Hold:
        raise
    except Exception as error:
        raise Hold('Handoff failed or uncertain; reconcile without resending') from error


def _handoff(db: sqlite3.Connection, plan: Plan, adapter: Adapter) -> Handoff:
    encoded = _encode(asdict(plan))
    scope = (plan.repository, plan.branch)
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

    return _request_reviews(db, plan, adapter, pr)


def _request_reviews(db: sqlite3.Connection, plan: Plan, adapter: Adapter, pr: int) -> Handoff:
    for role in plan.roster:
        receipts = _check_draft(db, adapter, plan, pr)
        request = Request(pr=pr, plan=plan, role=role)
        if request.identity in receipts:
            continue
        if db.execute('SELECT 1 FROM requests WHERE identity=?', (request.identity,)).fetchone():
            raise Hold('Review claim unresolved; no automatic resend')
        db.execute('INSERT INTO requests(identity) VALUES(?)', (request.identity,))
        # Includes other roles, so a conflicting receipt blocks the next effect.
        receipts = _check_draft(db, adapter, plan, pr)
        if request.identity in receipts:
            raise Hold('Unexpected receipt appeared after claim; reconcile')
        _authorize(adapter, plan)
        adapter.request_review(request)
        receipts = _check_draft(db, adapter, plan, pr)
        if request.identity not in receipts:
            raise Hold('Callback return does not prove launch')

    receipts = _check_draft(db, adapter, plan, pr)
    expected = tuple(Request(pr=pr, plan=plan, role=r).identity for r in plan.roster)
    if any(identity not in receipts for identity in expected):
        raise Hold('Required review evidence missing')
    _authorize(adapter, plan)
    return Handoff(pr=pr, receipts=tuple(receipts[identity] for identity in expected))
