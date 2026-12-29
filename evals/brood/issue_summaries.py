"""Build a local reading view of the public initiative from one bounded GitHub reply."""

import hashlib
import json
from pathlib import Path

from .issue_contract import INVENTORY, ROOT, read_github, resolve


def fingerprint(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def sources(row):
    """Accept a complete public thread only. Never copy unreviewed prose into the view."""
    comments = row.get("comments") or {}
    notes = comments.get("nodes")
    if (
        not isinstance(notes, list)
        or len(notes) != comments.get("totalCount")
        or (comments.get("pageInfo") or {}).get("hasNextPage") is not False
    ):
        return None
    for note in notes:
        if (
            not note
            or note.get("isMinimized") is not False
            or not note.get("updatedAt")
        ):
            return None
        number = note.get("databaseId")
        if (
            type(number) is not int
            or note.get("url") != f"{row['url']}#issuecomment-{number}"
        ):
            return None
    if len({n["databaseId"] for n in notes}) != len(notes):
        return None
    return notes


def review_key(row, notes):
    # Bind prose to its issue, parent, state and exact reviewed sequence of comments.
    fields = ("id", "title", "body", "lastEditedAt", "parent", "state")
    return fingerprint([[row.get(field) for field in fields], notes])


def decision_log(root, decisions):
    notes = sources(root) if root else None
    seen = {n["databaseId"]: n for n in notes or []}
    result = []
    for decision in decisions:
        source = seen.get(decision["id"])
        if not source or fingerprint(source) != decision["digest"]:
            return []  # Never fall back to an older instruction when an amendment vanishes.
        result.append(
            dict(text=decision["text"], source=source["url"], at=source["updatedAt"])
        )
    return result


def report(row, review):
    notes = sources(row)
    if notes is None:
        return {"attention": "Incomplete or restricted thread"}
    if not review:
        return {"attention": "No evidence review"}
    count = review["count"]
    if review_key(row, notes[:count]) != review["digest"]:
        return {"attention": "Source changed since review"}
    item = dict(
        title=row["title"],
        review=review["summary"],
        evidence=notes[count - 1]["url"] if count else row["url"],
        sources=[row["url"]] + [note["url"] for note in notes[:count]],
        source_titles=["Original brief"]
        + [
            note["body"].split("\n", 1)[0].lstrip("# ")[:100]
            if note["body"].startswith(("## ", "### "))
            else "Report from " + note["updatedAt"][:10]
            for note in notes[:count]
        ],
        reviewed_at=review["updated"],
    )
    if len(notes) > count or row["updatedAt"] != review["updated"]:
        item.update(
            attention="New activity since review",
            latest=(notes[-1]["url"] if len(notes) > count else row["url"]),
        )
    return item


def summarize(reply, reviews):
    repo = (reply.get("data") or {}).get("repository") or {}
    if repo.get("visibility") != "PUBLIC":
        raise ValueError("Public visibility unverified")
    tree = resolve(reply, inventory=INVENTORY, root=ROOT)
    by_url = {url: repo.get(alias) for alias, url in INVENTORY.items()}
    nodes = tree["records"]
    for node in nodes.values():
        if not node["path"]:
            node["attention"] = "Unresolved ancestry"
            continue
        row = by_url[node["url"]]
        node.update(report(row, reviews["issues"].get(row["id"])))
    authority = (
        decision_log(repo.get("i65"), reviews["decisions"])
        if nodes.get(ROOT, {}).get("path")
        else []
    )
    gaps = tree["gaps"]
    if authority:
        for decision, verified in zip(reviews["decisions"], authority):
            for held in decision.get("held", []):
                if held in nodes and nodes[held]["path"]:
                    nodes[held]["hold"] = verified["source"]
    for key in gaps:
        if key in nodes:
            nodes[key]["attention"] = "Missing child evidence"
    # Do not infer acceptance from the state of children. Propagate uncertainty upward.
    for key, node in nodes.items():
        node["children"] = [
            k for k, child in nodes.items() if child["path"][-2:-1] == [key]
        ]
        descendants = [k for k, child in nodes.items() if key in child["path"][:-1]]
        node["unresolved"] = sum("attention" in nodes[k] for k in descendants)
        node["closed"] = sum(nodes[k]["state"] == "CLOSED" for k in descendants)
        node["descendants"] = len(descendants)
        node["latest_change"] = max(
            descendants + [key], key=lambda k: nodes[k]["updated"] or ""
        )
        node["check_scope"] = (
            not authority
            or not node["path"]
            or any("attention" in nodes[k] for k in node["path"])
        )
    incomplete = bool(tree["gaps"]) or any(not n["path"] for n in nodes.values())
    if incomplete:
        for node in nodes.values():
            node["check_scope"] = True
    return dict(
        root=ROOT,
        observed=tree["observed"],
        records=nodes,
        decisions=authority,
        incomplete=incomplete,
        missing=len(gaps),
        board="Outside this public view",
    )


def main():
    reviews = json.loads(Path(__file__).with_name("reviewed.json").read_text())
    try:
        view = summarize(read_github(details=True), reviews)
    except ValueError:
        raise SystemExit("Public evidence unavailable. No summary produced.") from None
    print(json.dumps(view, indent=2))


if __name__ == "__main__":
    main()
