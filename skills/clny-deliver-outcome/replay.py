"""Validate a Foreman's journal index and render a self-contained decision replay."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit


def nonempty(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected nonempty text")
    return value


def array(items):
    if not isinstance(items, list):
        raise ValueError("expected an array")
    return items


def timestamp(value):
    parsed = datetime.fromisoformat(nonempty(value).replace("Z", "+00:00"))
    if not parsed.tzinfo:
        raise ValueError("include timezone in posting times")
    return parsed.astimezone(timezone.utc).isoformat(timespec="milliseconds")


def evidence_link(link):
    url = nonempty(link["url"])
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username is not None:
        raise ValueError("expected an HTTPS evidence link without credentials")
    return dict(title=nonempty(link["title"]), url=url)


def iteration(row):
    item = {key: nonempty(row[key]) for key in ("id", "role", "title", "trigger", "next")}
    item["parent"] = None if row["parent"] is None else nonempty(row["parent"])
    item["start"] = timestamp(row["start"])
    item["end"] = None if row["end"] is None else timestamp(row["end"])
    item["result"] = None if row["result"] is None else nonempty(row["result"])
    if bool(item["end"]) != bool(item["result"]):
        raise ValueError("a return needs both its time and its result")
    if item["end"] and item["end"] < item["start"]:
        raise ValueError("return predates opening")
    item["criteria"] = [nonempty(c) for c in array(row["criteria"])]
    if not item["criteria"]:
        raise ValueError("name at least one affected criterion")
    item["evidence"] = [evidence_link(link) for link in array(row["evidence"])]
    item["findings"] = array(row["findings"])
    return item


def reconcile(finding, source, by_id):
    if source["end"] is None:
        raise ValueError("record an interim return before reporting findings")
    text = nonempty(finding["text"])
    criterion = finding.get("criterion")
    if criterion is None and len(source["criteria"]) == 1:
        criterion = source["criteria"][0]
    if criterion not in source["criteria"]:
        raise ValueError("name the affected criterion for each finding")
    action = finding.get("action")
    reason = finding.get("reason")
    if action is not None and reason is not None:
        raise ValueError("choose an assignment or a disposition")
    if reason is not None:
        nonempty(reason)
    if action is not None:
        target = by_id.get(nonempty(action))
        if not target or target is source or target["start"] < source["end"]:
            raise ValueError(f"invalid follow-up assignment {action}")
        if criterion not in target["criteria"]:
            raise ValueError(f"follow-up {action} does not address {criterion}")
    return dict(text=text, criterion=criterion, action=action, reason=reason, gap=action is None and reason is None)


def prepare(journal):
    items = sorted((iteration(row) for row in array(journal["iterations"])), key=lambda i: i["start"])
    by_id = {row["id"]: row for row in items}
    if not items or len(by_id) != len(items):
        raise ValueError("provide iterations with unique IDs")
    order = {row["id"]: pos for pos, row in enumerate(items)}
    for row in items:
        parent = row["parent"]
        if parent is not None:
            if parent not in by_id:
                raise ValueError(f"missing parent at {parent}")
            if order[parent] >= order[row["id"]]:
                raise ValueError("record each parent before its children")
        row["findings"] = [reconcile(f, row, by_id) for f in row["findings"]]
        for finding in row["findings"]:
            if finding["action"] and order[finding["action"]] <= order[row["id"]]:
                raise ValueError("record the finding before its follow-up")
    return dict(title=nonempty(journal["title"]), summary=nonempty(journal["summary"]),
                iterations=items)


def read_journal(path):
    data = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".md":
        blocks = re.findall(r"^```clny-replay[ \t]*\n(.*?)^```[ \t]*$", data, re.M | re.S)
        if len(blocks) != 1:
            raise ValueError("expected one clny-replay block in the parent journal")
        data = blocks[0]
    return prepare(json.loads(data))


def render(data, destination):
    template = Path(__file__).with_name("replay.html").read_text(encoding="utf-8")
    payload = json.dumps(data).replace("<", "\\u003c")
    if template.count("__REPLAY_DATA__") != 1:
        raise ValueError("missing or ambiguous data slot")
    with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
        artifact = Path(directory) / "index.html"
        artifact.write_text(template.replace("__REPLAY_DATA__", payload), encoding="utf-8")
        artifact.replace(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--check", action="store_true", help="fail after rendering if follow-up is missing")
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".html" or args.output.resolve() in (
            args.journal.resolve(), Path(__file__).with_name("replay.html").resolve()
        ):
            raise ValueError("use a separate HTML destination")
        data = read_journal(args.journal)
        render(data, args.output)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError) as error:
        parser.error(str(error))
    gaps = 0
    for row in data["iterations"]:
        for finding in row["findings"]:
            if finding["gap"]:
                gaps += 1
                print(f"Missing follow-up in {row['title']}: {finding['text']}")
    print(f"{len(data['iterations'])} iterations, {gaps} findings without follow-up")
    return int(args.check and gaps > 0)


if __name__ == "__main__":
    raise SystemExit(main())
