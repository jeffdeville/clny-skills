"""Stateless supervisor checks; no execution, persistence, or authority grants."""

from dataclasses import asdict, dataclass, replace
import hashlib
import json


class Hold(Exception):
    """Input needs independent supervisor reconciliation."""


def _require(ok: bool, message: str) -> None:
    if not ok:
        raise Hold(message)


def _text(value: object, name: str, *, optional: bool = False) -> None:
    _require(type(value) is str, f"{name} must be a string")
    _require((optional and value == "") or bool(value.strip()), f"{name} must be nonblank")


def _tuple(value: object, name: str, *, nonempty: bool = False) -> None:
    _require(type(value) is tuple, f"{name} must be a tuple")
    _require(not nonempty or bool(value), f"{name} must not be empty")


def _unique(values: tuple, name: str) -> None:
    _require(len(set(values)) == len(values), f"duplicate {name}")


def _strings(values: tuple, name: str, *, nonempty: bool = False) -> None:
    _tuple(values, name, nonempty=nonempty)
    for value in values:
        _text(value, name)
    _unique(values, name)


def _ids(values: tuple, name: str) -> None:
    _tuple(values, name, nonempty=True)
    for value in values:
        _require(type(value) is int and value > 0, f"invalid {name} ID")
    _unique(values, name)


def _rows(values: tuple, name: str, width: int) -> None:
    _tuple(values, name)
    for row in values:
        _tuple(row, name)
        _require(len(row) == width, f"invalid {name} row")
        for value in row:
            _text(value, name)
    _unique(tuple(row[0] for row in values), name)


_DUTIES = {
    "research": ("question", "alternatives", "evidence", "allocation"),
    "implementation": ("accepted behavior", "dependencies", "verification", "review", "documentation"),
}


@dataclass(frozen=True, kw_only=True)
class Mandate:
    project: str
    run: str
    path: tuple[int, ...]
    revision: str
    mode: str
    role: str
    authority: str
    outcome: str
    comparisons: tuple[str, ...]
    obligations: tuple[str, ...]
    duties: tuple[tuple[str, str], ...]

    def __post_init__(self) -> None:
        for name in ("project", "run", "revision", "mode", "role", "authority", "outcome"):
            _text(getattr(self, name), name)
        _ids(self.path, "path")
        _require(self.mode in _DUTIES, "invalid mode")
        _require(self.role in ("lead", "leaf"), "invalid role")
        _strings(self.comparisons, "comparisons")
        _strings(self.obligations, "obligations", nonempty=True)
        _rows(self.duties, "duties", 2)
        _require(
            set(label for label, _ in self.duties) == set(_DUTIES[self.mode]),
            "duties must contain exactly the mode labels and actual values",
        )


@dataclass(frozen=True, kw_only=True)
class Report:
    notice: str
    child: int
    revision: str
    evidence: str
    outcome: str
    blocker: str

    def __post_init__(self) -> None:
        for name in ("notice", "revision", "evidence", "outcome"):
            _text(getattr(self, name), name)
        _ids((self.child,), "child")
        _require(
            self.outcome in ("finished", "failed", "stuck", "partial", "cancelled"), "invalid outcome"
        )
        _text(self.blocker, "blocker")


def _check(value: object, cls: type) -> None:
    _require(type(value) is cls, f"expected {cls.__name__}")
    value.__post_init__()


@dataclass(frozen=True, kw_only=True)
class Batch:
    scope: Mandate
    children: tuple[int, ...]
    reports: tuple[Report, ...]
    triggers: tuple[str, ...]

    def __post_init__(self) -> None:
        _check(self.scope, Mandate)
        _require(self.scope.role == "lead", "only a lead may receive a batch")
        _ids(self.children, "children")
        _require(
            not set(self.children).intersection(self.scope.path), "children must exclude the issue path"
        )
        _tuple(self.reports, "reports", nonempty=True)
        for report in self.reports:
            _check(report, Report)
            _require(report.revision == self.scope.revision, "stale report revision")
        _unique(tuple(r.notice for r in self.reports), "notice")
        _require(
            set(r.child for r in self.reports) <= set(self.children),
            "report outside the immediate children",
        )
        _strings(self.triggers, "triggers")
        _require(
            set(self.triggers) <= {"success", "blocker", "contrary", "resources"}, "invalid trigger"
        )
        _require(
            not any(r.outcome in ("failed", "stuck", "cancelled") for r in self.reports)
            or "blocker" in self.triggers,
            "failed, stuck or cancelled return needs blocker trigger",
        )


@dataclass(frozen=True, kw_only=True)
class Proposal:
    action: str
    reason: str
    responses: tuple[tuple[str, str, str], ...]
    closed: tuple[tuple[str, str], ...] = ()
    next_step: str
    rival: str = ""
    no_rival: str = ""
    reversal: str = ""

    def __post_init__(self) -> None:
        for name in ("action", "reason", "next_step"):
            _text(getattr(self, name), name)
        for name in ("rival", "no_rival", "reversal"):
            _text(getattr(self, name), name, optional=True)
        _require(
            self.action in ("continue", "combine", "redirect", "replace", "stop", "escalate"),
            "invalid action",
        )
        _rows(self.responses, "responses", 3)
        _require(
            all(row[1] in ("accept", "decline", "defer") for row in self.responses),
            "invalid response disposition",
        )
        _rows(self.closed, "closed obligations", 2)
        _require(not (self.rival and self.no_rival), "rival explanations conflict")


def _canonical(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def decide(*, batch: Batch, proposal: Proposal) -> dict:
    _check(batch, Batch)
    _check(proposal, Proposal)
    _require(
        set(row[0] for row in proposal.responses) == set(r.notice for r in batch.reports),
        "responses must cover every notice",
    )
    closed = set(row[0] for row in proposal.closed)
    _require(closed <= set(batch.scope.obligations), "unknown closed obligation")
    if batch.triggers:
        _require(bool(proposal.reversal), "trigger requires a reversal criterion")
        _require(
            bool(proposal.rival) != bool(proposal.no_rival),
            "trigger requires a rival or explicit no-rival explanation",
        )
    return json.loads(
        _canonical(
            {
                "batch": asdict(batch),
                "proposal": asdict(proposal),
                "remaining": [o for o in batch.scope.obligations if o not in closed],
            }
        )
    )


def project(record: dict) -> dict:
    """Project a decide record without approving any proposed work."""
    digest = hashlib.sha256(_canonical(record).encode("utf-8")).hexdigest()
    proposal = record["proposal"]
    return {
        "action": proposal["action"],
        "reason": proposal["reason"],
        "notices": tuple(r["notice"] for r in record["batch"]["reports"]),
        "obligations": _canonical(record["remaining"]),
        "follow_up": proposal["next_step"] + "\nrecord-sha256:" + digest,
    }


def _native(value: object) -> None:
    if type(value) in (str, int):
        return
    if type(value) is list:
        for item in value:
            _native(item)
        return
    _require(type(value) is dict, "record must contain only canonical JSON values")
    for key, item in value.items():
        _require(type(key) is str, "record keys must be strings")
        _native(item)


def recover(*, batch: Batch, record: dict, decision: dict, notified: str | None = None) -> dict:
    """Reconcile evidence only; successful recovery never permits replay."""
    try:
        _check(batch, Batch)
        _require(
            type(record) is dict and set(record) == {"batch", "proposal", "remaining"},
            "incomplete decision record",
        )
        _native(record)
        data = dict(record["proposal"])
        for name in ("responses", "closed"):
            data[name] = tuple(tuple(row) for row in data[name])
        proposal = Proposal(**data)
        expected = decide(batch=batch, proposal=proposal)
        _require(record == expected, "record differs from the verified batch or decision")
        projection = project(expected)
        _require(
            type(decision) is dict and set(decision) == set(projection),
            "missing or extra decision fields",
        )
        _strings(decision["notices"], "decision notices", nonempty=True)
        for name in ("action", "reason", "obligations", "follow_up"):
            _text(decision[name], name)
        _require(decision == projection, "effective decision or digest does not match")
        if notified is not None:
            _text(notified, "notification evidence")
        return {
            "action": proposal.action,
            "reason": proposal.reason,
            "next_step": proposal.next_step,
            "remaining": list(expected["remaining"]),
            "notification": "pending" if notified is None else notified,
        }
    except (TypeError, ValueError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        raise Hold("malformed recovery input") from exc


def handover(*, prior: Mandate, new: Mandate, approval: str, affected: tuple[str, ...]) -> None:
    _check(prior, Mandate)
    _check(new, Mandate)
    _text(approval, "approval")
    _strings(affected, "affected obligations", nonempty=True)
    _require(prior.role == new.role == "lead", "handover requires two leads")
    _same_issue(prior, new)
    _require(prior.mode != new.mode, "handover must change mode")
    _require(approval == new.authority, "approval must match new authority")
    _require(set(affected) <= set(prior.obligations), "unknown affected obligation")
    _require(
        set(prior.obligations) == set(new.obligations),
        "mode changes must preserve the exact set of open obligations",
    )


def continuation(*, active_revision: str, batch: Batch, record: dict, decision: dict) -> Mandate | None:
    """Derive the next open work from the verified effective decision."""
    _text(active_revision, "current revision")
    _check(batch, Batch)
    _require(batch.scope.revision == active_revision, "recover the latest approved mandate first")
    status = recover(batch=batch, record=record, decision=decision)
    remaining = status["remaining"]
    if remaining and status["action"] in ("stop", "escalate"):
        raise Hold("outstanding obligations await a new authorized decision")
    return replace(batch.scope, obligations=tuple(remaining)) if remaining else None


def commission(
    *, batch: Batch, record: dict, decision: dict, approved: Mandate | None, proposed: Mandate
) -> None:
    """Check a distinct approved delivery after the last research obligation closes."""
    _require(
        not recover(batch=batch, record=record, decision=decision)["remaining"], "research still open"
    )
    _check(approved, Mandate)
    _check(proposed, Mandate)
    _require(proposed == approved, "proposed delivery differs from approved scope")
    prior = batch.scope
    _require(
        prior.mode == "research" and proposed.mode == "implementation" and proposed.role == "lead",
        "expected research followed by an implementation lead",
    )
    _same_issue(prior, proposed)


def _same_issue(prior: Mandate, new: Mandate) -> None:
    for name in ("project", "run", "path", "outcome", "comparisons"):
        _require(getattr(prior, name) == getattr(new, name), f"handover changed {name}")
    _require(prior.authority != new.authority, "use a distinct transition approval reference")
    _require(prior.revision != new.revision, "handover requires a fresh revision")
