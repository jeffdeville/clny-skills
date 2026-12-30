"""Prepare a supervisor's account of one finished reply for the current reports check.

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
from scripts.current_reports import Launch
from scripts.issue_handoff import Assignment, Report
from scripts.parent_returns import Hold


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
