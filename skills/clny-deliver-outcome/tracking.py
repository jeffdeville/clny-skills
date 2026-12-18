"""Compare a permission-filtered project observation with the durable work referenced by a local run."""

from datetime import datetime, timezone
import re
from urllib.parse import urlsplit


def require(ok, reason):
    if not ok:
        raise ValueError("tracking: " + reason)


def fields(value, names, optional=()):
    keys = set(names.split())
    require(
        isinstance(value, dict) and keys <= value.keys() <= keys | set(optional),
        "expected " + names,
    )


def text(value):
    return isinstance(value, str) and bool(value.strip())


def instant(value):
    require(text(value), "missing check time")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(result.tzinfo, "check time needs a timezone")
    return result


def url(value):
    require(
        text(value)
        and value.startswith("https://")
        and "\\" not in value
        and not any(c.isspace() or ord(c) < 32 for c in value),
        "invalid record URL",
    )
    parts = urlsplit(value)
    require(
        parts.hostname and parts.username is None, "expected HTTPS without credentials"
    )


def validate(record, steps):
    fields(record, "checked parent items bindings pending")
    instant(record["checked"])
    items = record["items"]
    require(
        isinstance(items, dict)
        and text(record["parent"])
        and record["parent"] in items,
        "missing parent",
    )
    for key, item in items.items():
        fields(
            item, "title revision criteria priority owner state approval pulls", ["url"]
        )
        require(
            text(key)
            and key != "__proto__"
            and all(text(v) for k, v in item.items() if k != "pulls"),
            "incomplete project record",
        )
        require(
            item["state"] in ("active", "paused", "completed", "revoked"),
            "unknown state",
        )
        if "url" in item:
            url(item["url"])
        require(isinstance(item["pulls"], list), "expected a list of reviews")
        for pr in item["pulls"]:
            fields(pr, "url base head state")
            url(pr["url"])
            require(
                pr["state"] in ("open", "draft", "closed", "merged"),
                "unknown review state",
            )
            for name in ("base", "head"):
                require(
                    text(pr[name])
                    and re.fullmatch("[0-9a-f]{40}|[0-9a-f]{64}", pr[name]),
                    "expected full revisions",
                )
    links = record["bindings"]
    require(
        isinstance(links, dict)
        and "__proto__" not in links
        and links.keys() == steps.keys()
        and all(text(key) and key in items for key in links.values()),
        "bind each block",
    )
    pending = record["pending"]
    require(
        isinstance(pending, dict)
        and pending.keys() <= items.keys()
        and all(map(text, pending.values())),
        "expected pending publication keys",
    )


def preserve(before, after):
    previous = before.get("tracking")
    if previous is None:
        return
    current = after.get("tracking")
    require(
        current
        and current["parent"] == previous["parent"]
        and previous["items"].keys() <= current["items"].keys()
        and previous["bindings"].items() <= current["bindings"].items(),
        "retain project references and existing bindings",
    )
    new = {s["id"]: s for s in after.get("steps", [])}
    for step in before.get("steps", []):
        require(
            step["id"] in new
            and set(step["members"]) <= set(new[step["id"]]["members"]),
            "retain existing tracked assignment links",
        )


def scope(record, step):
    """A repeated read or summary-only edit does not change the reviewed contract."""
    keys = {record["parent"], record["bindings"][step]}
    return {
        key: {
            k: v
            for k, v in record["items"][key].items()
            if k not in ("title", "revision")
        }
        for key in keys
    }


def compare(record, observed, *, receipt, checkpoint):
    """Never copy live response bodies into the map or the recovery report."""
    parent = record["parent"]
    if observed is None:
        return {parent: ["unverified"]}
    fields(observed, "receipt checked valid_until items")
    at = instant(observed["checked"])
    now = datetime.now(timezone.utc)
    if (
        observed["receipt"] != receipt
        or at < max(instant(checkpoint), instant(record["checked"]))
        or not at <= now < instant(observed["valid_until"])
    ):
        return {parent: ["stale"]}
    actual = observed["items"]
    require(isinstance(actual, dict), "invalid observation")
    holds = {}
    if actual.keys() - record["items"].keys():
        holds[parent] = ["new work"]
    for key, item in record["items"].items():
        other = actual.get(key)
        reasons = []
        if not isinstance(other, dict):
            reasons.append("missing")
        else:
            reasons.extend(field for field in item if item[field] != other.get(field))
            if other.keys() - item.keys():
                reasons.append("new fields")
        if item["state"] in ("paused", "revoked"):
            reasons.append(item["state"])
        if key in record["pending"]:
            reasons.append("publication pending")
        if reasons:
            holds.setdefault(key, []).extend(reasons)
    return holds


def blocked(snapshot, holds):
    """Propagate project holds through journal parents and declared work prerequisites."""
    spec = snapshot["work_map"]
    records = spec["tracking"]
    holds = set(holds) | {
        key for key, item in records["items"].items() if item["state"] == "completed"
    }
    steps = spec.get("steps", [])
    rows = snapshot["iterations"]
    by_step = {member: s["id"] for s in steps for member in s["members"]}
    if records["parent"] in holds:
        return set(by_step.values()), {r["id"] for r in rows}
    blocked_steps = {k for k, v in records["bindings"].items() if v in holds}
    blocked_rows = {r["id"] for r in rows if r["parent"] and r["id"] not in by_step}
    while True:
        prior = len(blocked_rows), len(blocked_steps)
        branches = {s["branch"] for s in steps if s["id"] in blocked_steps}
        for s in steps:
            if blocked_steps.intersection(
                s.get("after", [])
            ) or blocked_rows.intersection(s["members"]):
                blocked_steps.add(s["id"])
        for b in spec.get("branches", []):
            if branches.intersection(b.get("after", [])):
                blocked_steps.update(s["id"] for s in steps if s["branch"] == b["id"])
        for row in rows:
            if by_step.get(row["id"]) in blocked_steps or row["parent"] in blocked_rows:
                blocked_rows.add(row["id"])
        if prior == (len(blocked_rows), len(blocked_steps)):
            return blocked_steps, blocked_rows


def restrict(operations, statuses, blocked_rows):
    """Keep uncertain effects visible, but never hand out a blocked operation or its dependents."""
    stopped = {k for k, t in operations.items() if t["assignment"] in blocked_rows}
    while True:
        before = len(stopped)
        stopped.update(
            k for k, t in operations.items() if stopped.intersection(t["depends_on"])
        )
        if before == len(stopped):
            break
    for key in stopped:
        if statuses[key] in ("eligible", "reconcile"):
            statuses[key] = "tracker"
