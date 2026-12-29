"""Assemble a private lead's view from authorized commissions and inspected claims.

No issue writes or worker instructions. A launch ID locates private evidence.
The caller must authorize the audience, questions and disposition text separately.
"""

from .claim_receipts import Blocked, Observation, Receipt
from .issue_contract import Binding


def _direct_attempts(parent, receipts, commissions):
    requested = {(issue, binding.mandate.version) for issue, binding in commissions}
    attempts = {}
    by_launch = {}
    for receipt in receipts:
        binding = (receipt.prior or {}).get(receipt.issue)
        if not binding or receipt.version != binding.mandate.version:
            raise Blocked("Missing or inconsistent launch binding")
        if by_launch.setdefault(receipt.id, receipt) != receipt:
            raise Blocked("Conflicting copies of a launch")
        key = (receipt.issue, receipt.version)
        if binding.parent != parent:
            if key in requested:
                raise Blocked("Conflicting parent for this assignment")
            continue
        if attempts.setdefault(key, receipt) != receipt:
            raise Blocked("Ambiguous launch for the same assignment")
    return attempts


def _status(receipt):
    if receipt is None:
        return "unknown"
    if receipt.response is None:
        return "unresolved"
    if receipt.rejection is not None:
        return "rejected"
    return "returned" if receipt.effect else "withheld"


def _failure_summary(receipt):
    if not receipt or receipt.rejection is None:
        return None
    return {
        "reference_mismatch": "Reference mismatch",
        "invalid_format": "Invalid response format",
    }.get(receipt.rejection, "Unspecified rejection")


def parent_packet(
    *, parent: str, commissions: list[tuple[str, Binding]], current: Observation,
    receipts: list[Receipt], dispositions: dict[str, str],
) -> dict:
    """Return one row per authorized direct assignment, including old versions."""
    if not parent or not parent.strip():
        raise Blocked("Missing parent")
    attempts = _direct_attempts(parent, receipts, commissions)
    remaining = dispositions.copy()
    rows = []
    seen = set()
    for issue, binding in commissions:
        mandate = binding.mandate
        key = (issue, mandate.version)
        if binding.parent != parent or issue == parent or key in seen:
            raise Blocked("Expected distinct direct commissions")
        seen.add(key)
        receipt = attempts.pop(key, None)
        decision = None
        verified = None
        if receipt:
            if receipt.prior[issue] != binding:
                raise Blocked("Question or authority differs from the recorded launch")
            verified = not current.problems(issue, receipt.prior)
            if receipt.response is not None:
                decision = remaining.pop(receipt.id, None)
        rows.append(dict(
            issue=issue, assignment=mandate.version, criteria=mandate.criteria,
            question=mandate.scope, launch=receipt.id if receipt else None,
            attempt=_status(receipt), failure=_failure_summary(receipt),
            current=verified, disposition=decision,
        ))
    if attempts or remaining:
        raise Blocked("Missing commission or unmatched terminal disposition")
    return dict(parent=parent, direct_children=rows)
