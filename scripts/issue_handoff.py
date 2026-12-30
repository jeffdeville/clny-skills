"""Match supervised issue reports to assignment pins and delegate decision admission to ParentReturns."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
from typing import Callable

from scripts.assignment_admission import Grant
from scripts.child_delivery import Delivery, Expected, matched_return
from scripts.parent_returns import Decision, Hold, ParentReturns, Return, Scope


def _require(condition: bool) -> None:
    if not condition:
        raise Hold("invalid issue handoff input")


def _text(value: object) -> None:
    _require(type(value) is str and bool(value.strip()))
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeError:
        raise Hold("invalid issue handoff text") from None


def _number(value: object) -> None:
    _require(type(value) is int and 0 < value < 2**63)


def _texts(value: object, *, nonempty: bool = False) -> None:
    _require(type(value) is tuple)
    _require(not nonempty or bool(value))
    for item in value:
        _text(item)


@dataclass(frozen=True, kw_only=True)
class Assignment:
    """Independent supervisor pins, including the complete ordered due prefix."""

    grant: Grant
    sender: str
    attempt: int
    notices: tuple[str, ...]
    prior_recipients: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _require(type(self.grant) is Grant)
        _text(self.sender)
        _number(self.attempt)
        _texts(self.notices, nonempty=True)
        _texts(self.prior_recipients)
        # A worker may stop before the inbox changes. Matching its entire
        # history gives no authority to send an old notice to a new lead.
        _require(len(self.prior_recipients) <= len(self.notices))
        _require(len(set(self.notices)) == len(self.notices))


@dataclass(frozen=True, kw_only=True)
class Report:
    expected: Expected
    notice: str
    outcome: str
    blocker: str

    def __post_init__(self) -> None:
        _require(type(self.expected) is Expected)
        for item in (self.notice, self.outcome, self.blocker):
            _text(item)
        _require(self.outcome in ("partial", "stuck", "finished", "failed", "cancelled"))


@dataclass(frozen=True, kw_only=True)
class Window:
    """Authenticity, completeness, disclosure and authority are supervisor assertions."""

    scope: Scope
    lineage: tuple[tuple[int, str], ...]
    recipient: str
    obligations: tuple[str, ...]
    assignments: tuple[Assignment, ...]
    reports: tuple[Report, ...]
    deliveries: tuple[Delivery, ...]

    def __post_init__(self) -> None:
        _require(type(self.scope) is Scope)
        _texts(self.obligations, nonempty=True)
        _require(len(set(self.obligations)) == len(self.obligations))
        for items in (self.assignments, self.reports, self.deliveries):
            _require(type(items) is tuple and bool(items))
        attempts, workers, children, senders, notices = (set() for _ in range(5))
        for assignment in self.assignments:
            _require(type(assignment) is Assignment)
            grant = assignment.grant
            for value, seen in ((grant.attempt, attempts), (grant.worker, workers),
                                (grant.path[-1][0], children), (assignment.sender, senders)):
                _require(value not in seen)
                seen.add(value)
            for notice in assignment.notices:
                _require(notice not in notices)
                notices.add(notice)
        _text(self.recipient)
        _require(self.recipient not in senders)
        for assignment in self.assignments:
            for old in assignment.prior_recipients:
                _require(old != self.recipient and old not in senders)
        for report in self.reports:
            _require(type(report) is Report)
        for delivery in self.deliveries:
            _require(type(delivery) is Delivery)


def collect(*, window: Window) -> tuple[Return, ...]:
    """Match every due notice, including covered prefix entries, without consulting history."""
    try:
        _require(type(window) is Window)
        reports: dict[str, Report] = {}
        deliveries: dict[str, Delivery] = {}
        for report in window.reports:
            _require(report.notice not in reports)
            reports[report.notice] = report
        for delivery in window.deliveries:
            if delivery.notice in deliveries:
                _require(deliveries[delivery.notice] == delivery)
            else:
                deliveries[delivery.notice] = delivery
        due = {notice for assignment in window.assignments for notice in assignment.notices}
        _require(due == set(reports) == set(deliveries))
        returns = []
        for assignment in sorted(window.assignments, key=lambda item: item.grant.path[-1][0]):
            prior = assignment.prior_recipients
            terminal = False
            for ordinal, notice in enumerate(assignment.notices, start=1):
                _require(not terminal)
                report = reports[notice]
                expected = report.expected
                _require(expected.grant == assignment.grant)
                _require(expected.sender == assignment.sender)
                _require(expected.attempt == assignment.attempt)
                _require(expected.ordinal == ordinal)
                result = matched_return(
                    scope=window.scope, lineage=window.lineage,
                    recipient=prior[ordinal-1] if ordinal <= len(prior) else window.recipient,
                    expected=expected,
                    delivery=deliveries[notice], outcome=report.outcome,
                    blocker=report.blocker,
                )
                _require(type(result) is Return)
                returns.append(result)
                terminal = report.outcome in ("finished", "failed", "cancelled")
        return tuple(returns)
    except Exception:
        raise Hold("issue handoff could not be matched") from None


@dataclass(frozen=True, kw_only=True)
class LeadContext:
    """Private supervisor view; not an approved provider prompt or publication."""

    scope: Scope
    obligations: tuple[str, ...]
    founding_scope: Scope
    handovers: tuple[dict, ...]
    batches: tuple[dict, ...]


def _stored_scope(record: object) -> Scope:
    _require(type(record) is dict)
    _require(set(record) == {"project", "run", "path", "mode", "revision"})
    _require(type(record["path"]) is list)
    scope = Scope(**{**record, "path": tuple(record["path"])})
    return scope


def _context(*, prior: dict, scope: Scope,
             obligations: tuple[str, ...]) -> LeadContext:
    _require(type(prior) is dict and set(prior) == {"handovers", "batches"})
    rows, batches = prior["handovers"], prior["batches"]
    _require(type(rows) is list and bool(rows))
    _require(type(batches) is list)
    scopes = []
    revisions = set()
    for index, row in enumerate(rows):
        _require(type(row) is dict and set(row) == {"scope", "obligations"})
        mandate = _stored_scope(row["scope"])
        _require((mandate.project, mandate.run, mandate.path) ==
                 (scope.project, scope.run, scope.path))
        _require(mandate.revision not in revisions)
        revisions.add(mandate.revision)
        scopes.append(mandate)
        if index == 0:
            _require(row["obligations"] is None)
        else:
            _text(row["obligations"])
    _require(scopes[-1] == scope)
    _require(all(type(batch) is dict for batch in batches))
    # Current obligations are independently verified, not reconstructed from
    # opaque historical prose. Preserve every historical obligation separately.
    return LeadContext(
        scope=scope, obligations=obligations, founding_scope=scopes[0],
        handovers=tuple(deepcopy(rows[1:])), batches=tuple(deepcopy(batches)),
    )


def _previous_inboxes(window: Window) -> dict[str, str]:
    return {assignment.notices[i]: recipient
            for assignment in window.assignments
            for i, recipient in enumerate(assignment.prior_recipients)}


def _require_confirmed(store: ParentReturns, prior: dict[str, str],
                       returns: tuple[Return, ...]) -> None:
    if not prior:
        return
    # Read outside the authority callback. The store checks the original
    # receipts again under its own lock when reserving fresh work.
    confirmed = {r["notice"]: r for batch in store.history()
                 if batch["status"] == "confirmed" for r in batch["returns"]}
    for item in returns:
        if item.notice in prior:
            _require(confirmed.get(item.notice) == asdict(item))


LeadDecide = Callable[[tuple[Return, ...], LeadContext], Decision]


def wake(*, store: ParentReturns, window: Window,
         authorized: Callable[[], Window | None], decide: LeadDecide) -> str:
    """Use the sole history owner; any uncertainty requires reconciliation, not retry."""
    return _wake(store=store, window=window, authorized=authorized, decide=decide)


def _wake(*, store: ParentReturns, window: Window,
          authorized: Callable[[], Window | None], decide: LeadDecide,
          observations: tuple[Return, ...] = (), recheck_before_save: bool = False) -> str:
    """Internal route for observations verified by current_reports, never inbox data."""
    try:
        _require(type(observations) is tuple)
        _require(all(type(r) is Return and r.is_exit for r in observations))
        _require(type(store) is ParentReturns)
        _require(callable(authorized) and callable(decide))
        returns = collect(window=window)
        scope = Scope(**asdict(window.scope))
        obligations = tuple(window.obligations)
        previous = _previous_inboxes(window)
        recipient = window.recipient

        def current() -> Scope:
            try:
                refreshed = authorized()
                _require(type(refreshed) is Window)
                live = collect(window=refreshed)
                # Each matched return binds the complete grant, scope, delivery
                # and exact body. Obligation text is a separate supervisor input.
                _require(live == returns and refreshed.scope == scope)
                _require(refreshed.obligations == obligations)
                _require(refreshed.recipient == recipient and _previous_inboxes(refreshed) == previous)
                return scope
            except Exception:
                raise Hold("issue handoff authority unavailable or changed") from None

        def lead(fresh: tuple[Return, ...], prior: dict) -> Decision:
            current()
            _require(all(item.notice not in previous for item in fresh))
            context = _context(prior=prior, scope=scope, obligations=obligations)
            # The caller must select approved disclosure and recheck authority
            # before effects. No follow-up dispatch belongs in this callback.
            return decide(fresh, context)

        current()
        _require_confirmed(store, previous, returns)
        return store.wake(
            returns + observations, current=current, decide=lead,
            recheck_before_save=recheck_before_save,
        )
    except Exception:
        raise Hold("parent wake held; reconcile before further action") from None
