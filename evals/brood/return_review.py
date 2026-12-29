"""Match a synthetic return to its launch, then check a lead's proposed decisions.

Only the operator sees full receipts. Neither a worker reference nor a proposed
decision grants authority. No tracker writes, retries or scheduling happen here.
"""

from dataclasses import dataclass
import json
from pathlib import Path

from .claim_receipts import Blocked, Receipts, Reply


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Repeated response field")
    return fields


def _invalid_number(value):
    raise ValueError("Non-finite JSON number")


def _object(raw):
    if not isinstance(raw, str):
        raise ValueError("Expected text")
    value = json.loads(raw, object_pairs_hook=_unique_fields, parse_constant=_invalid_number)
    if not isinstance(value, dict):
        raise ValueError("Expected one object")
    return value


def _active(store, launch):
    receipts = store.inspect()
    matches = [r for r in receipts if r.id == launch]
    if len(matches) != 1 or matches[0].response is not None:
        raise Blocked("Unknown or settled launch")
    if sum(r.id[:8] == launch[:8] for r in receipts) != 1:
        raise Blocked("Ambiguous reference. Reconcile using full launch IDs")
    return matches[0]


def worker_brief(store: Receipts, *, launch: str) -> dict:
    """Supply the scope and one short reference before a new authorized turn."""
    receipt = _active(store, launch)
    if receipt.agent_id or store.observe().problems(receipt.issue, receipt.prior):
        raise Blocked("Bound or changed assignment")
    binding = receipt.prior[receipt.issue]
    mandate = binding.mandate
    return dict(
        reference=receipt.id[:8], issue=receipt.issue, parent=binding.parent,
        question=mandate.scope, criteria=mandate.criteria, powers=mandate.powers,
        instructions="Return one JSON object with exactly reference and answer. "
                     "Copy the reference exactly. Put the result in a nonempty answer object.",
    )


def _failure(raw, expected):
    try:
        reply = _object(raw)
    except (ValueError, RecursionError):
        return "invalid_format"
    if set(reply) != {"reference", "answer"}:
        return "invalid_format"
    if reply["reference"] != expected:
        return "reference_mismatch"
    if not isinstance(reply["answer"], dict) or not reply["answer"]:
        return "invalid_format"
    return None


def settle_return(
    store: Receipts, *, launch: str, observed_state: Path, agent_id: str,
    raw: str, evidence: str, stopped: bool, reconciled: bool,
):
    """The operator independently identifies the launch and retains source evidence."""
    receipt = _active(store, launch)
    if (not receipt.agent_id or receipt.agent_id != agent_id or
            receipt.state != observed_state or stopped is not True or reconciled is not True):
        raise Blocked("Unconfirmed origin or settlement")
    reason = _failure(raw, receipt.id[:8])
    if reason:
        store.reject(
            launch, observed_state=observed_state, agent_id=agent_id,
            evidence=evidence, reason=reason,
            stopped=stopped, reconciled=reconciled,
        )
        return
    original = receipt.prior[receipt.issue].mandate
    reply = Reply(agent_id=agent_id, issue=receipt.issue, version=original.version,
                  criteria=original.criteria, text=raw)
    store.finish(launch, reply=reply, settled=True)


def _actions(row, *, historical=False):
    actions = ["stop", "escalate"]
    if historical or row["current"] is True:
        actions.append("retry")
        if row["attempt"] == "returned":
            actions.append("accept")
    return actions


def _fields(action):
    return ["action", "reason", "remaining"] + (["change"] if action == "retry" else [])


def _check_choice(row, choice, *, historical):
    if not isinstance(choice, dict):
        raise Blocked("Expected a structured disposition")
    action = choice.get("action")
    if action not in _actions(row, historical=historical):
        raise Blocked("Action unavailable for this return or scope")
    if set(choice) != set(_fields(action)) or not all(
        isinstance(v, str) and v.strip() for v in choice.values()
    ):
        raise Blocked("Explain the disposition, remaining work and any retry change")


def review_batch(packet: dict, *, recorded: dict) -> list[dict]:
    """Use authorized tracker readback keyed by full launch. Ignore legacy summaries."""
    rows = []
    unmatched = recorded.copy()
    seen = set()
    for child in packet["direct_children"]:
        launch = child["launch"]
        reference = launch[:8] if launch else None
        if reference and reference in seen:
            raise Blocked("Ambiguous return. Reconcile using full launch IDs")
        seen.add(reference)
        row = dict(child, reference=reference, disposition=None)
        if launch and launch in unmatched and child["attempt"] in ("returned", "rejected", "withheld"):
            choice = unmatched.pop(launch)
            _check_choice(row, choice, historical=True)
            row["disposition"] = choice
        rows.append(row)
    if unmatched:
        raise Blocked("Decision has no matching terminal launch in this parent")
    return rows


@dataclass(frozen=True, kw_only=True)
class Progress:
    """Operator-verified facts at the cutoff of one delivered direct report."""

    earlier_turns: int | None = None
    narrower_launches: int | None = None
    diagnosis: str | None = None


_DIAGNOSES = {
    "missing_retry_change": "Retry omitted the separate change field",
    "wrong_decision_keys": "Decision keys did not match the pending references",
    "invalid_role": "Proposed action exceeded the assigned role",
}


def _history(row, facts):
    if not isinstance(facts, Progress):
        raise Blocked("Expected verified progress")
    for count in (facts.earlier_turns, facts.narrower_launches):
        if count is not None and (type(count) is not int or count < 0):
            raise Blocked("Expected a nonnegative count or unknown")
    failure = row["failure"]
    if facts.diagnosis is not None:
        if (row["attempt"] != "rejected" or failure != "Unspecified rejection"
                or not isinstance(facts.diagnosis, str) or facts.diagnosis not in _DIAGNOSES):
            raise Blocked("Unknown or conflicting diagnosis")
        failure = _DIAGNOSES[facts.diagnosis]
    return dict(
        reference=row["reference"], question=row["question"], attempt=row["attempt"],
        current=row["current"], failure=failure, earlier_turns=facts.earlier_turns,
        narrower_launches=facts.narrower_launches,
        disposition=dict(row["disposition"]) if row["disposition"] else None,
    )


def _pending(rows):
    return {
        r["reference"]: r for r in rows
        if r["attempt"] in ("returned", "rejected", "withheld") and r["disposition"] is None
    }


def lead_brief(rows: list[dict], *, verified: dict[str, Progress]) -> dict:
    """Present review_batch rows without operator identifiers or rejected content."""
    unmatched = verified.copy()
    history = []
    for row in rows:
        facts = Progress()
        if row["launch"] and row["attempt"] in ("returned", "rejected", "withheld"):
            facts = unmatched.pop(row["launch"], facts)
        history.append(_history(row, facts))
    if unmatched:
        raise Blocked("Progress has no matching terminal report")
    return dict(
        history=history,
        decide_now={
            ref: {action: _fields(action) for action in _actions(row)}
            for ref, row in _pending(rows).items()
        },
        instructions="Earlier turns and narrower launches count work, not success. "
                     "Null means unknown. Decide exactly the keys in decide_now. "
                     "For each, choose one listed action and supply its listed fields as "
                     "nonempty strings. For retry, put new evidence, capability or premise "
                     "in change. If nothing changed, escalate.",
    )


def decisions(rows: list[dict], *, raw: str) -> dict:
    """Resolve the lead's batch to full launch IDs for proposed tracker decisions."""
    try:
        proposals = _object(raw)
    except (ValueError, RecursionError) as error:
        raise Blocked("Invalid lead response") from error
    required = _pending(rows)
    if proposals.keys() != required.keys():
        raise Blocked("Decide every pending terminal return exactly once")
    for reference, row in required.items():
        _check_choice(row, proposals[reference], historical=False)
    return {row["launch"]: proposals[ref] for ref, row in required.items()}


def check_readback(proposed: dict, *, recorded: dict):
    """Compare a proposed batch against independently read tracker decisions."""
    if any(recorded.get(launch) != choice for launch, choice in proposed.items()):
        raise Blocked("Missing or changed decision. Reconcile before dependent action")
