"""Match verified child deliveries to one supervised parent and delegate decision admission to ParentReturns."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Callable

from scripts.assignment_admission import Grant
from scripts.parent_returns import Decide, Hold, ParentReturns, Return, Scope


SUPERVISOR_PREFIX = "supervised-reply-1:sha256:"


def _require(condition: bool) -> None:
    if not condition:
        raise Hold("invalid child delivery input")


def _text(value: object) -> None:
    _require(type(value) is str and bool(value.strip()))
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeError:
        raise Hold("invalid child delivery text") from None


def _number(value: object) -> None:
    _require(type(value) is int and 0 < value < 2**63)


def _path(value: object) -> None:
    _require(type(value) is tuple and bool(value))
    seen = set()
    for pair in value:
        _require(type(pair) is tuple and len(pair) == 2)
        issue, revision = pair
        _number(issue)
        _text(revision)
        _require(issue not in seen)
        seen.add(issue)


def _dump(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def _pairs(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        _require(key not in result)
        result[key] = value
    return result


def _constant(value: str) -> None:
    raise Hold("nonstandard child report JSON")


def _report(body: str, child: int) -> dict:
    _text(body)
    try:
        report = json.loads(body, object_pairs_hook=_pairs,
                            parse_constant=_constant)
        _require(type(report) is dict)
        fields = {
            "issue", "action", "evidence", "reason", "contrary",
            "remaining", "reversal", "next_step",
        }
        if "outcome" in report:
            fields.update(("outcome", "blocker"))
        _require(set(report) == fields)
        _number(report["issue"])
        _require(report["issue"] == child)
        for key in report.keys() - {"issue"}:
            _text(report[key])
        if "outcome" in report:
            _require(report["outcome"] in {"partial", "failed", "stuck", "cancelled"})
            if report["outcome"] != "partial":
                _require(report["blocker"].strip().casefold() != "none")
        _require(report["action"] in {
            "continue", "combine", "redirect", "replace", "stop", "escalate",
        })
        return report
    except (ValueError, RecursionError):
        raise Hold("invalid child report") from None


@dataclass(frozen=True, kw_only=True)
class Expected:
    grant: Grant
    sender: str
    attempt: int
    ordinal: int
    body: str
    cost: str
    completed: str

    def __post_init__(self) -> None:
        _require(type(self.grant) is Grant)
        grant = self.grant
        for value in (grant.project, grant.run, grant.worker,
                      grant.attempt, grant.packet):
            _text(value)
        _path(grant.path)
        for value in (self.sender, self.body, self.cost, self.completed):
            _text(value)
        _number(self.attempt)
        _number(self.ordinal)
        _report(self.body, grant.path[-1][0])


@dataclass(frozen=True, kw_only=True)
class Batch:
    scope: Scope
    lineage: tuple[tuple[int, str], ...]
    recipient: str
    expected: tuple[Expected, ...]

    def __post_init__(self) -> None:
        _require(type(self.scope) is Scope)
        for value in (self.scope.project, self.scope.run,
                      self.scope.mode, self.scope.revision):
            _text(value)
        _path(self.lineage)
        _require(tuple(pair[0] for pair in self.lineage) == self.scope.path)
        _require(self.lineage[-1][1] == self.scope.revision)
        _text(self.recipient)
        _require(type(self.expected) is tuple and bool(self.expected))
        children, workers, attempts, senders = set(), set(), set(), set()
        for expected in self.expected:
            _require(type(expected) is Expected)
            grant = expected.grant
            _require((grant.project, grant.run) ==
                     (self.scope.project, self.scope.run))
            _require(len(grant.path) == len(self.lineage) + 1)
            _require(grant.path[:-1] == self.lineage)
            _require(expected.sender != self.recipient)
            for value, seen in (
                (grant.path[-1][0], children), (grant.worker, workers),
                (grant.attempt, attempts), (expected.sender, senders),
            ):
                _require(value not in seen)
                seen.add(value)


@dataclass(frozen=True, kw_only=True)
class Delivery:
    recipient: str
    sender: str
    notice: str
    body: str

    @classmethod
    def from_enqueued(cls, *, recipient: str, event: dict) -> Delivery:
        """Project one trusted, decoded Brood enqueue from this recipient's journal."""
        _require(type(event) is dict and event.get("event") == "inbox.enqueued")
        item = event.get("inbox")
        _require(type(item) is dict)
        _text(item.get("id"))
        _require(not item["id"].startswith(SUPERVISOR_PREFIX))
        return cls(recipient=recipient, sender=item.get("sender"),
                   notice=item.get("id"), body=item.get("text"))

    def __post_init__(self) -> None:
        for value in (self.recipient, self.sender, self.notice, self.body):
            _text(value)
        _require(self.recipient != self.sender)


def _reference(batch: Batch, expected: Expected, delivery: Delivery) -> str:
    # Siblings deliberately do not participate in this receipt identity.
    binding = {
        "version": "child-delivery-1",
        "scope": asdict(batch.scope),
        "lineage": batch.lineage,
        "recipient": batch.recipient,
        "expected": asdict(expected),
        "delivery": asdict(delivery),
    }
    return "child-delivery-1:sha256:" + hashlib.sha256(
        _dump(binding).encode("utf-8")
    ).hexdigest()


def matched_return(*, scope: Scope, lineage: tuple[tuple[int, str], ...],
                   recipient: str, expected: Expected, delivery: Delivery,
                   outcome: str, blocker: str) -> Return:
    """Check a single independently classified report within a verified attempt."""
    batch = Batch(scope=scope, lineage=lineage, recipient=recipient, expected=(expected,))
    _require(type(delivery) is Delivery)
    _require(delivery.recipient == recipient and delivery.sender == expected.sender)
    _require(delivery.body == expected.body)
    _text(outcome)
    _text(blocker)
    return _convert(batch, expected, delivery, outcome, blocker)


def _convert(batch: Batch, expected: Expected, delivery: Delivery,
             outcome: str, blocker: str) -> Return:
    child = expected.grant.path[-1][0]
    report = _report(expected.body, child)
    _require(report.get("outcome", "finished") == outcome)
    _require(report.get("blocker", "none") == blocker)
    # Structured strings retain exact values without ambiguous separators.
    evidence = _dump({
        "reference": _reference(batch, expected, delivery),
        "evidence": report["evidence"],
        "reason": report["reason"],
    })
    proposed = _dump({key: report[key] for key in
                      ("action", "reversal", "next_step")})
    return Return(
        notice=delivery.notice, child=child,
        attempt=expected.attempt, ordinal=expected.ordinal,
        revision=batch.scope.revision, outcome=outcome, blocker=blocker,
        evidence=evidence, contrary=report["contrary"], cost=expected.cost,
        remaining=report["remaining"], proposed=proposed,
        completed=expected.completed,
    )


def match(*, batch: Batch, deliveries: tuple[Delivery, ...]) -> tuple[Return, ...]:
    """Validate the entire window before returning any converted reports."""
    try:
        _require(type(batch) is Batch)
        _require(type(deliveries) is tuple and bool(deliveries))
        expected_by_sender = {item.sender: item for item in batch.expected}
        notices: dict[str, Delivery] = {}
        matched: dict[str, Delivery] = {}
        for delivery in deliveries:
            _require(type(delivery) is Delivery)
            _require(delivery.recipient == batch.recipient)
            _require(delivery.sender in expected_by_sender)
            expected = expected_by_sender[delivery.sender]
            _require(delivery.body == expected.body)
            if delivery.notice in notices:
                _require(notices[delivery.notice] == delivery)
                continue
            _require(delivery.sender not in matched)
            notices[delivery.notice] = delivery
            matched[delivery.sender] = delivery
        _require(set(matched) == set(expected_by_sender))
        returns = []
        for expected in sorted(batch.expected, key=lambda item: item.grant.path[-1][0]):
            delivery = matched[expected.sender]
            returns.append(_convert(batch, expected, delivery, "finished", "none"))
        return tuple(returns)
    except (ValueError, TypeError, RecursionError):
        raise Hold("child delivery batch could not be matched") from None


@dataclass(frozen=True, kw_only=True)
class Window:
    """The currently authorized work and its independently refreshed inbox records."""
    batch: Batch
    deliveries: tuple[Delivery, ...]


def wake(*, store: ParentReturns, batch: Batch,
         deliveries: tuple[Delivery, ...],
         authorized: Callable[[], Window | None], decide: Decide) -> str:
    """Delegate only a complete match, with refreshed pins at every store check."""
    returns = match(batch=batch, deliveries=deliveries)
    _require(type(store) is ParentReturns)
    _require(callable(authorized) and callable(decide))
    # Capture a value snapshot, not merely an object identity or mutable closure.
    commissioned = _dump(asdict(batch))
    scope = Scope(**asdict(batch.scope))

    def current() -> Scope:
        try:
            refreshed = authorized()
            _require(type(refreshed) is Window)
            live = match(batch=refreshed.batch, deliveries=refreshed.deliveries)
            _require(live == returns and _dump(asdict(refreshed.batch)) == commissioned)
            return scope
        except Exception:
            raise Hold("child batch authority unavailable or changed") from None

    # Reject unavailable authority before entering the persistence owner.
    current()
    try:
        return store.wake(returns, current=current, decide=decide)
    except Exception:
        # Effects after admission may be uncertain; never retry or infer recovery.
        raise Hold("parent wake held; reconcile before further action") from None
