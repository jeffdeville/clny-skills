"""Resolve one claim to permitted assignments at an exact, independently supplied head."""
import argparse
import json
from pathlib import Path

import recover


def resolve(root, head, receipt, block, tracker=None):
    if head != receipt:
        raise ValueError("checkpoint changed")
    data, revision, _, _ = recover.review_view(root, head, tracker=tracker)
    brief = data.get("brief", {})
    claim = next((c for c in brief.get("claims", []) if c["block"] == block), None)
    if not claim or ("tracking" in data and not data.get("tracker_current")):
        raise ValueError("unavailable claim")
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
    return dict(receipt=head, revision=revision, claim=claim, review=brief["review"],
                step=step, assignments=members, leads=list(leads.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    parser.add_argument("--tracker", type=Path, help="authorized current project observation")
    for key in ("head", "receipt", "block"):
        parser.add_argument("--" + key, required=True)
    args = parser.parse_args()
    try:
        data = resolve(args.records, args.head, args.receipt, args.block, args.tracker)
    except (KeyError, ValueError, TypeError, RuntimeError, StopIteration, OSError):
        parser.exit(1, "Claim unavailable. Check current access, receipt and evidence.\n")
    print(json.dumps(data, sort_keys=True))


if __name__ == "__main__":
    main()
