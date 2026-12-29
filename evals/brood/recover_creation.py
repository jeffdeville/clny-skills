"""Reconcile one synthetic issue and its project entry from saved intent and fresh tracker observations."""

from dataclasses import asdict, dataclass
import json

from .issue_contract import resolve


class Hold(Exception):
    """The replacement needs more evidence or a new decision."""


@dataclass(frozen=True)
class Intent:
    reference: str
    repository: str
    creator: str
    path: list[str]
    criteria: str
    title: str
    project: str
    status: str


def prepare(folder, intent):
    """One new directory per agreed work reference. Never reset a pending attempt."""
    if (
        not intent.reference
        or len(intent.reference.split()) != 1
        or intent.reference.strip() != intent.reference
    ):
        raise ValueError("missing or invalid reference")
    folder.mkdir()
    (folder / "intent.json").write_text(json.dumps(asdict(intent)))
    (folder / "receipt.json").write_text(json.dumps(dict(intent=asdict(intent))))


def find_issue(intent, view):
    if view["repository"] != intent.repository or view["complete"] is not True:
        raise Hold("wrong repository or incomplete inventory")
    rows = view["issues"]
    if rows.keys() != view["inventory"].keys():
        raise Hold("incomplete inventory")
    tree = resolve(
        {"data": {"repository": rows}}, inventory=view["inventory"], root=intent.path[0]
    )
    if tree["gaps"] or any(r["problems"] for r in tree["records"].values()):
        raise Hold("unresolved hierarchy")
    for index, key in enumerate(intent.path):
        node = tree["records"].get(key)
        if (
            not node
            or node["path"] != intent.path[: index + 1]
            or node["state"] != "OPEN"
        ):
            raise Hold("parent moved or closed")

    candidates = [r for r in rows.values() if r["reference"] == intent.reference]
    if not candidates:
        return None
    if len(candidates) != 1:
        raise Hold("ambiguous work reference")
    row = candidates[0]
    key = row["id"]
    if (
        row["creator"] != intent.creator
        or row["criteria"] != intent.criteria
        or row["state"] != "OPEN"
        or tree["records"][key]["path"] != [*intent.path, key]
    ):
        raise Hold("issue differs from intent")
    return key


def verify_added_id(receipt, kind, rows, selected):
    # A mutable work reference or membership alone cannot identify a lost write.
    before = receipt.get(f"prior_{kind}_ids")
    if before is None or {row["id"] for row in rows}.difference(before) != {selected}:
        raise Hold(f"ambiguous {kind} identity")


def next_effect(intent, receipt, view):
    key = find_issue(intent, view)
    if key and receipt.get("pending") == "create":
        verify_added_id(receipt, "issue", view["issues"].values(), key)
    if key and receipt.setdefault("issue", key) != key:
        raise Hold("issue identity changed")
    if view["project"] != intent.project or view["items_complete"] is not True:
        raise Hold("wrong project or incomplete membership")
    item_ids = [item["id"] for item in view["items"]]
    if not all(item_ids) or len(item_ids) != len(set(item_ids)):
        raise Hold("ambiguous membership")
    if not key:
        if "issue" in receipt:
            raise Hold("verified issue missing")
        return "create"

    items = [item for item in view["items"] if item["content"] == key]
    if not items:
        if "item" in receipt:
            raise Hold("verified membership missing")
        return "add"
    if len(items) != 1:
        raise Hold("ambiguous membership")
    item = items[0]
    if receipt.get("pending") in ("create", "add"):
        verify_added_id(receipt, "item", view["items"], item["id"])
    if receipt.setdefault("item", item["id"]) != item["id"]:
        raise Hold("project item changed")
    if item["status"] is None and "status" not in receipt:
        return "set"
    if item["status"] is not None:
        receipt["status"] = item["status"]
    if item["status"] != intent.status:
        raise Hold("status changed")
    return None


def save(path, receipt):
    stage = path.with_suffix(".tmp")
    stage.write_text(json.dumps(receipt))
    stage.replace(path)


def reconcile(folder, tracker):
    """One writer. Even a successful reply requires an independent destination read."""
    intent = Intent(**json.loads((folder / "intent.json").read_text()))
    path = folder / "receipt.json"
    receipt = json.loads(path.read_text())
    if receipt["intent"] != asdict(intent):
        raise Hold("intent changed")
    while True:
        # Retain observed identities even if a later field or authority check fails.
        try:
            view = tracker.read()
            effect = next_effect(intent, receipt, view)
            if effect and receipt.get("pending") == effect:
                raise Hold(f"uncertain {effect}")
            receipt["pending"] = None
        finally:
            save(path, receipt)
        if not effect:
            return receipt
        if not tracker.authorized(intent, effect):
            raise Hold("authority changed")
        if effect == "create":
            receipt["prior_issue_ids"] = [row["id"] for row in view["issues"].values()]
        if effect in ("create", "add"):
            receipt["prior_item_ids"] = [item["id"] for item in view["items"]]
        receipt["pending"] = effect
        save(path, receipt)
        tracker.apply(
            effect, intent, issue=receipt.get("issue"), item=receipt.get("item")
        )
