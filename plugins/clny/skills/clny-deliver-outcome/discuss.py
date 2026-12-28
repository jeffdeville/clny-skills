"""Resolve a brief claim, judgment fork, or blind spot to permitted assignments at an exact head."""
import argparse
import json
from pathlib import Path

import recover


def match_brief_item(brief, block, fork_id=None, blind_spot_index=None):
    if fork_id is not None and blind_spot_index is not None:
        raise ValueError("choose either fork or blind spot")
    if fork_id is not None:
        fork = next(
            (f for f in brief.get("forks", []) if f["id"] == fork_id and f["block"] == block),
            None,
        )
        if not fork:
            raise ValueError("unavailable fork")
        return {"fork": fork}
    if blind_spot_index is not None:
        spots = brief.get("blind_spots", [])
        if (
            isinstance(blind_spot_index, bool)
            or not isinstance(blind_spot_index, int)
            or not (0 <= blind_spot_index < len(spots))
            or spots[blind_spot_index]["block"] != block
        ):
            raise ValueError("unavailable blind spot")
        return {"blind_spot": spots[blind_spot_index]}
    claim = next((c for c in brief.get("claims", []) if c["block"] == block), None)
    if claim:
        return {"claim": claim}
    fork = next((f for f in brief.get("forks", []) if f["block"] == block), None)
    if fork:
        return {"fork": fork}
    spot = next((s for s in brief.get("blind_spots", []) if s["block"] == block), None)
    if spot:
        return {"blind_spot": spot}
    raise ValueError("unavailable claim")


FORK_PUBLIC_FIELDS = ("id", "block", "question", "context", "option_a", "option_b")


def resolve(
    root,
    head,
    receipt,
    block,
    tracker=None,
    *,
    fork_id=None,
    blind_spot_index=None,
    reveal_fork=False,
    reveal_review=False,
):
    if head != receipt:
        raise ValueError("checkpoint changed")
    data, revision, _, _ = recover.review_view(root, head, tracker=tracker)
    brief = data.get("brief", {})
    if not brief or ("tracking" in data and not data.get("tracker_current")):
        raise ValueError("unavailable claim")
    subject = match_brief_item(brief, block, fork_id=fork_id, blind_spot_index=blind_spot_index)
    has_forks = bool(brief.get("forks"))
    fork_withheld = has_forks and "fork" in subject and not reveal_fork
    verdict_withheld = has_forks and not reveal_review
    if fork_withheld:
        subject = {"fork": {k: subject["fork"][k] for k in FORK_PUBLIC_FIELDS}}
    step = next(s for s in data["steps"] if s["id"] == block and not s.get("status"))
    rows = {r["id"]: r for r in data["rows"] if not r.get("hidden")}
    members = [rows[key] for key in step["members"]]
    leads = {}
    for member in members:
        parent = member["parent"]
        while parent and parent not in leads:
            row = rows[parent]
            leads[parent] = {k: row[k] for k in ("id", "title", "role", "parent")}
            parent = row["parent"]
    result = dict(
        receipt=head,
        revision=revision,
        **subject,
        step=step,
        assignments=members,
        leads=list(leads.values()),
    )
    if fork_withheld:
        result["fork_withheld"] = True
    if verdict_withheld:
        result["verdict_withheld"] = True
    else:
        result["review"] = brief["review"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    parser.add_argument("--tracker", type=Path, help="authorized current project observation")
    for key in ("head", "receipt", "block"):
        parser.add_argument("--" + key, required=True)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--fork", dest="fork_id", help="judgment fork ID from the brief")
    scope.add_argument("--blind-spot", dest="blind_spot_index", type=int, help="0-based blind spot index")
    parser.add_argument(
        "--reveal-fork",
        action="store_true",
        help="include this fork's agent choice, rationale, switch trigger and rework cost once revealed",
    )
    parser.add_argument(
        "--reveal-review",
        action="store_true",
        help="include the brief review once the reader revealed the top-level verdict",
    )
    args = parser.parse_args()
    try:
        data = resolve(
            args.records,
            args.head,
            args.receipt,
            args.block,
            args.tracker,
            fork_id=args.fork_id,
            blind_spot_index=args.blind_spot_index,
            reveal_fork=args.reveal_fork,
            reveal_review=args.reveal_review,
        )
    except (KeyError, ValueError, TypeError, RuntimeError, StopIteration, OSError):
        parser.exit(1, "Claim unavailable. Check current access, receipt and evidence.\n")
    print(json.dumps(data, sort_keys=True))


if __name__ == "__main__":
    main()

