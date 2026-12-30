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
    "implementation": (
        "accepted behavior",
        "dependencies",
        "verification",
        "review",
        "documentation",
    ),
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
            self.outcome in ("finished", "failed", "stuck", "partial", "cancelled"),
            "invalid outcome",
        )
        _text(self.blocker, "blocker")


def _check(value: object, cls: type) -> None:
    _require(type(value) is cls, f"expected {cls.__name__}")
    value.__post_init__()


@dataclass(frozen=True, kw_only=True)
class Opportunity:
    notice: str
    step: str

    def __post_init__(self) -> None:
        _text(self.notice, "opportunity notice")
        _text(self.step, "opportunity step")


@dataclass(frozen=True, kw_only=True)
class IntegrationPlan:
    opportunity: Opportunity
    check: str = ""
    intended: str = ""
    blocker: str = ""
    owner: str = ""
    revisit: str = ""

    def __post_init__(self) -> None:
        _check(self.opportunity, Opportunity)
        for name in ("check", "intended", "blocker", "owner", "revisit"):
            _text(getattr(self, name), name, optional=True)
        blocked = (self.intended, self.blocker, self.owner, self.revisit)
        _require(
            (bool(self.check) and not any(blocked))
            or (not self.check and all(blocked)),
            "integration needs an immediate check or a complete blocked plan",
        )


@dataclass(frozen=True, kw_only=True)
class Batch:
    scope: Mandate
    children: tuple[int, ...]
    reports: tuple[Report, ...]
    triggers: tuple[str, ...]
    opportunity: Opportunity | None = None

    def __post_init__(self) -> None:
        _check(self.scope, Mandate)
        _require(self.scope.role == "lead", "only a lead may receive a batch")
        _ids(self.children, "children")
        _require(
            not set(self.children).intersection(self.scope.path),
            "children must exclude the issue path",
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
        if self.opportunity is not None:
            _check(self.opportunity, Opportunity)
            _require(self.scope.mode == "implementation", "opportunity requires implementation")
            _require(
                self.opportunity.notice in {r.notice for r in self.reports},
                "opportunity must identify a report in this batch",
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
    integration: IntegrationPlan | None = None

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
        if self.integration is not None:
            _check(self.integration, IntegrationPlan)


def _canonical(value: object) -> str:
    return json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def _integration(batch: Batch, proposal: Proposal) -> None:
    plan = proposal.integration
    if batch.opportunity is None:
        _require(plan is None, "orphan integration plan")
        return
    _require(plan is not None, "opportunity requires an integration plan")
    _require(plan.opportunity == batch.opportunity, "integration opportunity differs")
    if plan.check:
        _require(
            proposal.action not in ("stop", "escalate"),
            "immediate integration requires an active next task",
        )
        _require(
            any(row[0] == batch.opportunity.notice and row[1] == "accept"
                for row in proposal.responses),
            "immediate integration must accept the corresponding report",
        )


def _decision_inputs(batch: Batch, proposal: Proposal) -> tuple[dict, dict]:
    batch_data, proposal_data = asdict(batch), asdict(proposal)
    if batch.opportunity is None:
        del batch_data["opportunity"]
    if proposal.integration is None:
        del proposal_data["integration"]
    return batch_data, proposal_data


def decide(*, batch: Batch, proposal: Proposal) -> dict:
    _check(batch, Batch)
    _check(proposal, Proposal)
    _require(
        set(row[0] for row in proposal.responses) == set(r.notice for r in batch.reports),
        "responses must cover every notice",
    )
    _integration(batch, proposal)
    closed = set(row[0] for row in proposal.closed)
    _require(closed <= set(batch.scope.obligations), "unknown closed obligation")
    if proposal.integration is not None:
        _require(
            bool(set(batch.scope.obligations) - closed),
            "integration plan requires an open obligation for follow-through",
        )
    if batch.triggers:
        _require(bool(proposal.reversal), "trigger requires a reversal criterion")
        _require(
            bool(proposal.rival) != bool(proposal.no_rival),
            "trigger requires a rival or explicit no-rival explanation",
        )
    batch_data, proposal_data = _decision_inputs(batch, proposal)
    return json.loads(
        _canonical(
            {
                "batch": batch_data,
                "proposal": proposal_data,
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
        _require(type(record["proposal"]) is dict, "proposal must be an object")
        data = dict(record["proposal"])
        if "integration" in data:
            nested = data["integration"]
            _require(type(nested) is dict, "integration must be an object")
            nested = dict(nested)
            opportunity = nested["opportunity"]
            _require(type(opportunity) is dict, "opportunity must be an object")
            nested["opportunity"] = Opportunity(**opportunity)
            data["integration"] = IntegrationPlan(**nested)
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
        status = {
            "action": proposal.action,
            "reason": proposal.reason,
            "next_step": proposal.next_step,
            "remaining": list(expected["remaining"]),
            "notification": "pending" if notified is None else notified,
        }
        if proposal.integration is not None:
            status["integration"] = asdict(proposal.integration)
        return status
    except (TypeError, ValueError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        raise Hold("malformed recovery input") from exc


def interrupted_plan(
    *, batch: Batch, record: dict, decision: dict,
    effect: str, blocker: str, owner: str, revisit: str,
) -> dict:
    """Describe an interruption of a verified immediate plan without changing its record."""
    status = recover(batch=batch, record=record, decision=decision)
    plan = status.get("integration")
    _require(plan is not None and bool(plan["check"]), "interruption requires an immediate plan")
    for name, value in (
        ("effect", effect), ("blocker", blocker), ("owner", owner), ("revisit", revisit)
    ):
        _text(value, name)
    return {
        "intended": status["next_step"],
        "check": plan["check"],
        "effect": effect,
        "blocker": blocker,
        "owner": owner,
        "revisit": revisit,
        "digest": hashlib.sha256(_canonical(record).encode("utf-8")).hexdigest(),
    }


def require_reconciled(*, pending_late: tuple[str, ...]) -> None:
    _strings(pending_late, "pending late evidence")
    _require(not pending_late, "unresolved late evidence requires reconciliation")


def late_decision(
    *, active: Mandate, history: tuple["Evidence", ...], batch: Batch, proposal: Proposal
) -> dict:
    """Check a separate late disposition without changing history or authorizing work."""
    try:
        _check(active, Mandate)
        _tuple(history, "history")
        _check(batch, Batch)
        _check(proposal, Proposal)
        _require(active.role == "lead", "late reconciliation requires the current lead")
        for name in ("project", "run", "path"):
            _require(
                getattr(batch.scope, name) == getattr(active, name),
                f"late source changed {name}",
            )
        remaining = active
        if history:
            remaining, _ = check_history(active=active, history=history)
        if batch.scope.revision == active.revision:
            _require(remaining is None, "same-revision late report requires completion")
            _require(batch.scope == active, "late source must equal the completed mandate")
        seen = {report.notice for entry in history for report in entry.batch.reports}
        _require(
            not seen.intersection(report.notice for report in batch.reports),
            "late notice already appears in current history",
        )
        _require(proposal.action in ("stop", "escalate"), "late decision must stop or escalate")
        _require(not proposal.closed, "late decision cannot close obligations")
        record = decide(batch=batch, proposal=proposal)
        record["kind"] = "late"
        record["deciding_mandate"] = asdict(active)
        record["remaining"] = list(remaining.obligations) if remaining is not None else []
        return json.loads(_canonical(record))
    except (TypeError, ValueError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        raise Hold("malformed late decision input") from exc


def handover(
    *,
    pending_late: tuple[str, ...],
    prior: Mandate,
    new: Mandate,
    approval: str,
    affected: tuple[str, ...],
) -> None:
    require_reconciled(pending_late=pending_late)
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


def continuation(
    *, pending_late: tuple[str, ...], active: Mandate, history: tuple["Evidence", ...]
) -> Mandate | None:
    """Derive open work from the full verified history of the approved revision."""
    require_reconciled(pending_late=pending_late)
    remaining, held = check_history(active=active, history=history)
    _require(not held, "outstanding obligations await a new authorized mandate")
    return remaining


@dataclass(frozen=True, kw_only=True)
class Evidence:
    batch: Batch
    record: dict
    decision: dict
    superseded: tuple["Evidence", ...] = ()


def _check_versions(entry: Evidence, held: bool) -> tuple[tuple[str, ...], bool]:
    """A correction can explain a decision but cannot release a hold or change open work."""
    for old in entry.superseded:
        _require(type(old) is Evidence, "expected correction Evidence")
        _require(old.superseded == () and old.batch == entry.batch, "invalid correction history")
    already_held = held
    previous = None
    for version in entry.superseded + (entry,):
        status = recover(batch=version.batch, record=version.record, decision=version.decision)
        obligations = tuple(status["remaining"])
        if previous is not None:
            _require(obligations == previous, "correction changed remaining work")
        if already_held:
            _require(obligations == entry.batch.scope.obligations, "cannot close held work")
        stopping = status["action"] in ("stop", "escalate")
        _require(not held or stopping, "a correction or late report cannot lift a hold")
        held = bool(obligations) and stopping
        previous = obligations
    return obligations, held


def check_history(*, active: Mandate, history: tuple[Evidence, ...]) -> tuple[Mandate | None, bool]:
    """Validate trusted ordered history before saving or recovering; never grant authority.

    The supervisor supplies the independently verified initial mandate and complete
    history, including corrections oldest first. Invalid evidence raises Hold.
    """
    try:
        _check(active, Mandate)
        _tuple(history, "history", nonempty=True)
        remaining = active
        held = False
        notices = set()
        for entry in history:
            _require(type(entry) is Evidence, "expected Evidence")
            _require(remaining is not None, "cannot append after completion")
            _tuple(entry.superseded, "superseded evidence")
            _check(entry.batch, Batch)
            _require(entry.batch.scope == remaining, "batch differs from expected mandate")
            batch_notices = {report.notice for report in entry.batch.reports}
            _require(not notices.intersection(batch_notices), "notice repeated across batches")
            obligations, held = _check_versions(entry, held)
            remaining = replace(remaining, obligations=obligations) if obligations else None
            notices.update(batch_notices)
        return remaining, held
    except (TypeError, ValueError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        raise Hold("malformed history input") from exc


def commission(
    *,
    pending_late: tuple[str, ...],
    active: Mandate,
    history: tuple[Evidence, ...],
    approved: Mandate | None,
    proposed: Mandate,
) -> None:
    """Check distinct approved delivery only after the full research history completes."""
    require_reconciled(pending_late=pending_late)
    remaining, held = check_history(active=active, history=history)
    _require(not held and remaining is None, "research remains open or held")
    _check(approved, Mandate)
    _check(proposed, Mandate)
    _require(proposed == approved, "proposed delivery differs from approved scope")
    _require(
        active.mode == "research" and proposed.mode == "implementation" and proposed.role == "lead",
        "expected research followed by an implementation lead",
    )
    _same_issue(active, proposed)


def resume(
    *,
    pending_late: tuple[str, ...],
    active: Mandate,
    history: tuple[Evidence, ...],
    approved: Mandate | None,
    proposed: Mandate,
) -> None:
    """Check exact authorization to resume held work under fresh revision and authority."""
    require_reconciled(pending_late=pending_late)
    remaining, held = check_history(active=active, history=history)
    _require(held and remaining is not None, "resume requires held open work")
    _check(approved, Mandate)
    _check(proposed, Mandate)
    _require(proposed == approved, "proposed resumption differs from approved scope")
    _same_issue(remaining, proposed)
    _require(
        proposed == replace(remaining, revision=proposed.revision, authority=proposed.authority),
        "resumption must preserve the exact remaining mandate",
    )


def _same_issue(prior: Mandate, new: Mandate) -> None:
    for name in ("project", "run", "path", "outcome", "comparisons"):
        _require(getattr(prior, name) == getattr(new, name), f"handover changed {name}")
    _require(prior.authority != new.authority, "use a distinct transition approval reference")
    _require(prior.revision != new.revision, "handover requires a fresh revision")
