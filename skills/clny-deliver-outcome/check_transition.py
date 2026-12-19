"""Find contradictions in a proposed Foreman transition without writing state or authorizing work."""

import argparse
import json
from pathlib import Path

from investigations import decision_errors


def identifiers(values):
    if not isinstance(values, list) or any(
        not isinstance(value, str) or not value.strip() for value in values
    ):
        raise ValueError("expected a list of nonempty identifiers")
    return values


def contradictions(snapshot):
    proposal = snapshot["proposal"]
    if proposal not in ("dispatch", "deliver", "await", "limit", "exhausted"):
        raise ValueError("unknown proposal")
    if snapshot["control"] != "active":
        yield "scope is not active"

    cap, spent, committed, cost = (
        snapshot[key] for key in ("cap", "spent", "committed", "next_cost")
    )
    if any(type(value) is not int or value < 0 for value in (cap, spent, committed, cost)):
        raise ValueError("expected bounded nonnegative integer amounts")
    if proposal == "deliver" and spent + committed > cap:
        yield "cumulative spending exceeds cap"
    if proposal == "dispatch" and spent + committed + cost > cap:
        yield "dispatch exceeds cap"
    if proposal != "dispatch" and cost:
        yield "stop includes new spending"

    answered = identifiers(snapshot["answered"])
    applied = identifiers(snapshot["applied"])
    if len(set(answered)) != len(answered) or sorted(answered) != sorted(applied):
        yield "decision applications disagree with answers"

    ready = identifiers(snapshot["ready"])
    outstanding = identifiers(snapshot["open"])
    if proposal == "dispatch":
        if "strategy" in snapshot:
            yield from decision_errors(snapshot["strategy"])
        if not ready:
            yield "no ready work"
        return
    if ready:
        yield "ready work remains"
    revision = snapshot["revision"]
    if not isinstance(revision, str) or not revision.strip():
        raise ValueError("missing revision")
    if snapshot["challenge"] != revision:
        yield "missing or stale stop challenge"
    if proposal == "deliver":
        if outstanding:
            yield "open obligations remain"
        required = identifiers(snapshot["required"])
        if set(required) - set(identifiers(snapshot["challenged"])):
            yield "missing criterion challenge"
        accepted = snapshot["accepted"]
        if not isinstance(accepted, dict):
            raise ValueError("expected acceptance by criterion")
        if "journey" not in required or any(accepted.get(key) != revision for key in required):
            yield "missing or stale acceptance"
    elif not outstanding:
        yield "no unresolved obligation for proposed stop"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
        findings = list(contradictions(snapshot))
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    for finding in findings:
        print(finding)
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(main())
