"""Prepare approved finished replies and delegate parent decisions to the current reports check.

The supervisor independently corroborates the bytes and approves a disclosure-safe
summary, preserving the approval separately from the worker. Rebuild these inputs
on each authorization check. Only wake_with_exits checks the whole parent window.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json

from scripts.assignment_admission import Admission, Grant
from scripts.brood_launch import inspect_reply
from scripts.child_delivery import Delivery, Expected, SUPERVISOR_PREFIX
from scripts.current_reports import Clearance, EarlierDecision, Launch, wake_with_exits
from scripts.issue_handoff import Assignment, Report, Window
from scripts.parent_returns import Hold, Scope


def _hash(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


@dataclass(frozen=True, kw_only=True, repr=False)
class Approval:
    """Private, immutable supervisor record. Keep the original fingerprint across restarts."""

    grant: Grant
    native: str
    pid: int
    reply_digest: str
    attempt: int
    recipient: str
    summary: str
    cost: str
    completed: str

    def fingerprint(self) -> str:
        return _hash(asdict(self))


@dataclass(frozen=True, kw_only=True, repr=False)
class Handoff:
    assignment: Assignment
    report: Report
    delivery: Delivery
    launch: Launch


@dataclass(frozen=True, kw_only=True, repr=False)
class ApprovedReply:
    approval: Approval
    approved_fingerprint: str
    no_outside_response: bool


@dataclass(frozen=True, kw_only=True, repr=False)
class FinishedBatch:
    scope: Scope
    replies: tuple[ApprovedReply, ...]
    obligations: tuple[str, ...]
    history: str
    control_version: int
    evidence: str
    previous: tuple[EarlierDecision, ...] = ()


def _direct_children(admission: Admission, scope: Scope, version: int) -> dict:
    state = admission.inspect()
    if (
        type(version) is not int
        or type(state["version"]) is not int
        or state["version"] != version
        or state["paused"] is not False
    ):
        raise ValueError
    rows = {}
    for row in state["attempts"]:
        grant = Grant.from_record(row["grant"])
        if len(grant.path) >= 2 and grant.path[-2][0] == scope.path[-1]:
            if row["attempt"] != grant.attempt or grant.attempt in rows:
                raise ValueError
            rows[grant.attempt] = row
    return rows


def wake_finished(*, admission, store, read_approval, decide) -> str:
    """Reread independent local authority for every check on the exclusive route.

    Coordinate one parent writer and additions to the due set across this call,
    not controls. Never delay a pause. Pauses, replacements, revocation,
    withdrawal and invalidation must remain available even during a slow lead.
    read_approval verifies all sources, original pins, prior reviewed decisions,
    current permission and exclusivity without network or parent-store access.
    Recheck current authority at the last local cutoff before any effect.
    If authority changes after that cutoff, reconcile the
    existing reservation and privately saved response without another lead call.
    Records alone never establish approval or background authority. Unknown
    outside action requires Hold. Repeated children and workers are unsupported.
    """
    def current():
        try:
            batch = read_approval()
            if type(batch) is not FinishedBatch or type(batch.scope) is not Scope:
                raise ValueError
            scope = batch.scope
            scope.__post_init__()
            if type(batch.replies) is not tuple or not batch.replies:
                raise ValueError
            for reply in batch.replies:
                if type(reply) is not ApprovedReply or type(reply.approval) is not Approval:
                    raise ValueError
            approvals = tuple(reply.approval for reply in batch.replies)
            lineage = approvals[0].grant.path[:-1]
            recipient = approvals[0].recipient
            if (
                not lineage
                or tuple(issue for issue, revision in lineage) != scope.path
                or lineage[-1][1] != scope.revision
            ):
                raise ValueError
            for approval in approvals:
                grant = approval.grant
                if (
                    grant.path[:-1] != lineage
                    or (grant.project, grant.run) != (scope.project, scope.run)
                    or approval.recipient != recipient
                ):
                    raise ValueError

            determination = _hash(asdict(batch))

            # Include every direct child before considering outcome or staleness.
            initial = _direct_children(admission, scope, batch.control_version)
            supplied = tuple(approval.grant.attempt for approval in approvals)
            if len(set(supplied)) != len(supplied) or set(initial) != set(supplied):
                raise ValueError
            handoffs = tuple(
                prepare(
                    admission=admission,
                    approval=reply.approval,
                    approved_fingerprint=reply.approved_fingerprint,
                    no_outside_response=reply.no_outside_response,
                )
                for reply in batch.replies
            )
            # Finish potentially blocking inventory work before renewing authority.
            # Direct-child additions are serialized and settlements are immutable.
            if _direct_children(admission, scope, batch.control_version) != initial:
                raise ValueError
            renewed = read_approval()
            # Equality distinguishes records from dicts and tuples from lists.
            # The original serialized value also distinguishes True from 1.
            if (
                type(renewed) is not FinishedBatch
                or renewed != batch
                or _hash(asdict(renewed)) != determination
            ):
                raise ValueError
            # Last local cutoff, not atomicity: never wait after renewal.
            # No review callback runs under the Admission lock.
            admission.check_active(expected=batch.control_version)
            return Clearance(
                window=Window(
                    scope=scope, lineage=lineage, recipient=recipient,
                    assignments=tuple(item.assignment for item in handoffs),
                    reports=tuple(item.report for item in handoffs),
                    deliveries=tuple(item.delivery for item in handoffs),
                    obligations=batch.obligations,
                ),
                launches=tuple(item.launch for item in handoffs),
                excluded=(), evidence=batch.evidence, history=batch.history,
                previous=batch.previous, control_version=batch.control_version,
            )
        except Exception:
            raise Hold("Reconcile finished replies and current authorization before handoff.") from None

    try:
        if type(admission) is not Admission or not callable(read_approval):
            raise ValueError
        return wake_with_exits(
            admission=admission, store=store, clearance=current(),
            authorized=current, decide=decide,
        )
    except Exception:
        raise Hold("Reconcile finished replies and current authorization before handoff.") from None


def prepare(
    *,
    admission: Admission,
    approval: Approval,
    approved_fingerprint: str,
    no_outside_response: bool,
    for_exclusion_only: bool = False,
) -> Handoff:
    """Hold if another route may have acted. Never call a lead or modify the reservation."""
    try:
        if (
            type(approval) is not Approval
            or approval.fingerprint() != approved_fingerprint
            or no_outside_response is not True
        ):
            raise ValueError
        grant = approval.grant
        found = inspect_reply(admission=admission, grant=grant, native=approval.native)
        if (
            type(approval.pid) is not int
            or approval.pid != found.pid
            or approval.reply_digest != found.digest
            or len(grant.path) < 2
        ):
            raise ValueError
        state = admission.inspect()
        (row,) = (r for r in state["attempts"] if r["attempt"] == grant.attempt)
        if (
            state["paused"]
            or type(for_exclusion_only) is not bool
            or row["stale"] is not for_exclusion_only
            or row["outcome"] != "finished"
            or not row["settled"]
            or row["cost"] != approval.cost
        ):
            raise ValueError

        # One process, one final reply. Changes conflict under the same notice.
        notice = SUPERVISOR_PREFIX + _hash([grant.project, grant.run, grant.attempt, 1])
        sender = "supervisor:" + approved_fingerprint
        summary = Expected(
            grant=grant,
            sender=sender,
            attempt=approval.attempt,
            ordinal=1,
            body=approval.summary,
            cost=approval.cost,
            completed=approval.completed,
        )
        account = json.loads(summary.body)
        if "outcome" in account:
            raise ValueError
        account["evidence"] = (
            f"Supervisor summary of reply SHA-256 {found.digest}. "
            + account["evidence"]
        )
        body = json.dumps(account, sort_keys=True)
        expected = replace(summary, body=body)
        return Handoff(
            assignment=Assignment(
                grant=grant, sender=sender, attempt=approval.attempt, notices=(notice,)
            ),
            report=Report(
                expected=expected, notice=notice, outcome="finished", blocker="none"
            ),
            delivery=Delivery(
                recipient=approval.recipient, sender=sender, notice=notice, body=body
            ),
            launch=Launch(attempt=grant.attempt, sender=sender, native=approval.native),
        )
    except Exception:
        raise Hold(
            "Reconcile the original reply and any earlier response before handoff."
        ) from None
