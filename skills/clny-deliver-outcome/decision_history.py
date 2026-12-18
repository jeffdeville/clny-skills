"""Append assessed checkpoints without ever replacing an earlier decision."""

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

import tracking


def read_chain(folder, *, anchor="start", successor=None):
    chain = []
    head = anchor
    for number, path in enumerate(sorted(p for p in folder.iterdir() if p != successor), 1):
        if path.name != f"{number:08}.json" or path.is_symlink() or not path.is_file():
            raise ValueError(f"expected checkpoint {number} in dedicated history directory")
        raw = path.read_bytes()
        entry = json.loads(raw)
        if entry["previous"] != head:
            raise ValueError(f"broken decision history before checkpoint {number}")
        head = sha256(raw).hexdigest()
        chain.append(entry)
    return chain, head


def publish(folder, number, entry):
    # Link the complete file exclusively. A competing writer cannot replace this slot.
    raw = (json.dumps(entry, sort_keys=True, allow_nan=False) + "\n").encode()
    with tempfile.TemporaryDirectory(dir=folder.parent) as staging:
        path = Path(staging) / "entry"
        with path.open("wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(path, folder / f"{number:08}.json")
    return sha256(raw).hexdigest()


def obligations(snapshot):
    return {f["id"]: (row, f) for row in snapshot["iterations"] for f in row["findings"]}


def label(row):
    return f"{row['title']} ({row['role']}, {row['id']})"


def changes(previous, current):
    old_rows = {row["id"]: row for row in previous["iterations"]}
    rows = {row["id"]: row for row in current["iterations"]}
    before, after = obligations(previous), obligations(current)
    if old_rows.keys() - rows.keys() or before.keys() - after.keys():
        raise ValueError("retain prior iterations and findings, including withdrawn obligations")
    events = []
    for key, row in rows.items():
        old = old_rows.get(key)
        if not old:
            events.append(dict(kind="Opened", iteration=key, text=row["trigger"]))
        elif old["parent"] != row["parent"] or old["start"] != row["start"]:
            raise ValueError(f"changed iteration identity {key}")
        if row["result"] != (old or {}).get("result"):
            events.append(dict(kind="Returned" if not old or not old["result"] else "Revised return",
                               iteration=key, text=row["result"] or "Return withdrawn"))
        if old and label(old) != label(row):
            events.append(dict(kind="Responsibility changed", iteration=key, text="Previously " + label(old)))
        if old and old["next"] != row["next"]:
            events.append(dict(kind="Next decision", iteration=key, text=row["next"]))
    for key, (row, finding) in after.items():
        old_row, old = before.get(key, (None, {}))
        if old and (
            (old["state"] != "Omitted" and old_row["id"] != row["id"])
            or old["criterion"] != finding["criterion"]
            or old["text"] != finding["text"]
        ):
            raise ValueError(f"keep original finding {key} and append a correction")
        if old == finding:
            continue
        target = finding["action"]
        kind = finding["state"]
        if old.get("action") and old["action"] != target:
            kind = "Reassigned" if target else "Assignment withdrawn"
        elif old and not old["gap"] and finding["gap"]:
            kind = "Reopened"
        events.append(dict(kind=kind, iteration=row["id"], finding=key, text=finding["text"],
                           state=finding["state"], owner=target, prior=old.get("action"),
                           evidence=finding.get("evidence"), check=finding.get("check"),
                           decision=finding.get("reason")))
    for event in events:
        event["origin"] = label(rows[event["iteration"]])
        if event.get("owner"):
            event["assignedTo"] = label(rows[event["owner"]])
        if event.get("prior"):
            event["assignedFrom"] = label(old_rows[event["prior"]])
    if previous.get("work_map") != current.get("work_map"):
        if "work_map" in previous and "work_map" not in current:
            raise ValueError("retain recorded work map information")
        tracking.preserve(previous.get("work_map", {}), current["work_map"])
        updated = {s["id"]: s for s in current["work_map"].get("steps", [])}
        prior = {s["id"]: s for s in previous.get("work_map", {}).get("steps", [])}
        for key, step in updated.items():
            start = len(prior.get(key, {}).get("decisions", []))
            added = step.get("decisions", [])[start:]
            if any(d["kind"] == "approve" for d in added) and not any(
                c["kind"] == "Commit" for c in step.get("changes", [])
            ):
                raise ValueError("a new code decision needs code")
        for step in prior.values():
            before_choices = step.get("decisions", [])
            after_choices = updated.get(step["id"], {}).get("decisions", [])
            if before_choices != after_choices[:len(before_choices)]:
                raise ValueError("retain prior block decisions and append a correction")
        events.append(dict(kind="Work map revised", origin="Foreman",
                           text="Updated the local work map for this checkpoint."))
    return events


def require_ids(snapshot):
    if any(not f["id"] for r in snapshot["iterations"] for f in r["findings"]):
        raise ValueError("assign stable finding IDs before starting history")


def checkpoint(folder, expected, reason, at, snapshot):
    require_ids(snapshot)
    if reason and expected == "start":
        folder.mkdir(exist_ok=True)
    chain, head = read_chain(folder)
    last = chain[-1] if chain else None
    same = last and last["snapshot"] == snapshot
    duplicate = same and last["reason"] == reason and (at is None or last["at"] == at)
    retry = duplicate and last["previous"] == expected
    if head != expected and not retry:
        raise ValueError("history head mismatch, reconcile against the last saved receipt")
    if not same or (reason and not duplicate):
        if not reason:
            raise ValueError("current journal or review differs from recorded history")
        at = at or datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        if last and at < last["at"]:
            raise ValueError("checkpoint predates the last recorded decision")
        changes(last["snapshot"] if last else {"iterations": []}, snapshot)
        entry = dict(previous=head, reason=reason, at=at, snapshot=snapshot)
        head = publish(folder, len(chain) + 1, entry)
        chain.append(entry)
    return timeline_for(chain, head)


def timeline_for(chain, head):
    # Derive both the current view and the visible changes from committed records.
    timeline = []
    previous = {"iterations": []}
    for entry in chain:
        current = entry["snapshot"]
        timeline.append(dict(at=entry["at"], reason=entry["reason"],
                             events=changes(previous, current)))
        previous = current
    result = dict(previous, history=timeline, head=head)
    if "work_map" in previous:
        import work_map
        result["_map_updates"] = work_map.revisions(chain)
        result["_map_stale"] = sorted(work_map.outdated(chain))
    return result
