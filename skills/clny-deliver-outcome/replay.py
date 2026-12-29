"""Validate a Foreman's journal index and render a self-contained decision replay."""

import argparse
import work_map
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
    item["repairs"] = row.get("repairs", [])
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
    return dict(text=text, criterion=criterion, action=action, reason=reason, gap=True,
                id=nonempty(finding["id"]) if "id" in finding else None,
                state="Assigned" if action else "Unresolved")


def indexed(records):
    result = {}
    for record in array(records):
        key = nonempty(record["id"])
        if key in result:
            raise ValueError(f"duplicate finding ID {key}")
        result[key] = record
    return result


def assess(data, review):
    """Match the separate source inventory to the exact problem and returned work."""
    issues = data["issues"] = []
    rows = data["iterations"]
    by_id = {row["id"]: row for row in rows}
    findings = {}
    returns = {}
    for row in rows:
        if not row["end"]:
            issues.append("Open iteration · " + row["title"])
        for f in row["findings"]:
            key = f["id"]
            if key is None:
                issues.append("Missing stable ID · " + f["text"])
                continue
            if key in findings:
                raise ValueError(f"duplicate finding ID {key}")
            findings[key] = row, f
        for key, receipt in indexed(row.pop("repairs")).items():
            if key in returns or not row["end"]:
                raise ValueError(f"duplicate or unfinished repair {key}")
            returns[key] = row, nonempty(receipt["evidence"])
    inventory = {}
    if review is None:
        issues.append("Independent source inventory required")
    else:
        data["reviewer"] = nonempty(review["reviewer"])
        data["sources"] = [nonempty(s) for s in array(review["sources"])]
        if not data["sources"]:
            raise ValueError("name the original records examined")
        criteria = {c for row in rows for c in row["criteria"]}
        if set(map(nonempty, array(review["criteria"]))) != criteria:
            issues.append("Review and journal disagree on criteria")
        if nonempty(review["revision"]) != data["revision"]:
            issues.append("Stale review · repeat on current revision")
        else:
            inventory = indexed(review["findings"])
    for key, (row, f) in findings.items():
        target, evidence = returns.pop(key, (None, None))
        if target:
            if target is not by_id[f["action"] or row["id"]] or f["reason"]:
                raise ValueError(f"wrong repair owner for {key}")
            f.update(state="Implemented", evidence=evidence)
        item = inventory.pop(key, None)
        if not item:
            if review:
                issues.append(f"Missing independent assessment · {key}")
            continue
        if any(nonempty(item[k]) != f[k] for k in ("text", "criterion")):
            issues.append(f"Source mismatch · {key} · {item['text']}")
            continue
        f["source"] = nonempty(item["source"])
        verdict = item["verdict"]
        if verdict == "verified":
            if not target or item.get("iteration") != target["id"] or item.get("evidence") != evidence:
                issues.append(f"Missing or changed repair · {key}")
                continue
            f.update(state="Verified", check=nonempty(item["check"]), gap=False)
        elif verdict == "limitation":
            if not f["reason"] or item.get("decision") != f["reason"]:
                issues.append(f"Missing or changed scope decision · {key}")
                continue
            f.update(state="Accepted limitation", authority=nonempty(item["authority"]),
                     check=nonempty(item["check"]), gap=False)
        elif verdict in ("blocked", "reopened"):
            f.update(state=verdict.capitalize(), check=nonempty(item["check"]))
        elif verdict != "open":
            raise ValueError(f"unknown verdict for {key}")
    journey = review.get("journey") if review else None
    if not journey or journey not in findings or findings[journey][1]["state"] != "Verified":
        issues.append("Independent verification of the integrated journey required")
    for key, item in inventory.items():
        source = nonempty(item["source"])
        criterion = nonempty(item["criterion"])
        parent = next((r for r in rows if criterion in r["criteria"] and not r["parent"]), rows[0])
        parent["findings"].append(dict(id=key, criterion=criterion, text=nonempty(item["text"]),
                                       state="Omitted", source=source, gap=True,
                                       check=item.get("check"), reason=None, action=None))
        issues.append(f"Omitted finding · {key} · {source}")
    for key in returns:
        issues.append(f"Repair without finding · {key}")
    if not findings:
        issues.append("No identified findings · record the integrated journey check")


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
    result = dict(title=nonempty(journal["title"]), summary=nonempty(journal["summary"]),
                iterations=items, revision=nonempty(journal["revision"]) if "revision" in journal else None)
    if "work_map" in journal:
        result["work_map"] = work_map.validate(journal["work_map"], items)
    return result


def read_journal(path):
    data = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".md":
        blocks = re.findall(r"^```clny-replay[ \t]*\n(.*?)^```[ \t]*$", data, re.M | re.S)
        if len(blocks) != 1:
            raise ValueError("expected one clny-replay block in the parent journal")
        data = blocks[0]
    return prepare(json.loads(data))


def html_for(data):
    template = Path(__file__).with_name("replay.html").read_text(encoding="utf-8")
    payload = json.dumps({k: v for k, v in data.items() if k not in ("work_map", "_map_stale", "_map_updates")}).replace("<", "\\u003c")
    if template.count("__REPLAY_DATA__") != 1:
        raise ValueError("missing or ambiguous data slot")
    return template.replace("__REPLAY_DATA__", payload)


def render(data, destination):
    with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
        artifact = Path(directory) / "index.html"
        artifact.write_text(html_for(data), encoding="utf-8")
        artifact.replace(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--check", action="store_true", help="fail after rendering on outstanding obligations")
    parser.add_argument("--review", type=Path, help="separate independent source inventory (JSON)")
    parser.add_argument("--history", type=Path, help="dedicated decision directory")
    parser.add_argument("--head", help="previous receipt SHA-256, or start for a new run")
    parser.add_argument("--record", help="append a checkpoint explaining this decision")
    parser.add_argument("--at", help="original ISO posting time for historical imports")
    parser.add_argument("--refresh-map", action="store_true", help="rebuild the map without appending history")
    args = parser.parse_args()
    uploads = []
    progress = None
    try:
        if args.output.suffix.lower() != ".html" or args.output.resolve() in (
            args.journal.resolve(), Path(__file__).with_name("replay.html").resolve()
        ):
            raise ValueError("use a separate HTML destination")
        if args.refresh_map and not args.history:
            raise ValueError("refresh requires verified history")
        if args.history and args.output.resolve() == args.history.resolve().parent / work_map.FILE:
            raise ValueError("keep map and replay outputs separate")
        data = read_journal(args.journal)
        if args.review and args.review.resolve() in (args.output.resolve(), args.journal.resolve()):
            raise ValueError("keep review separate from journal and output")
        assess(data, json.loads(args.review.read_text(encoding="utf-8")) if args.review else None)
        if args.history:
            from decision_history import checkpoint

            if args.history.resolve() in args.output.resolve().parents:
                raise ValueError("keep replay output outside the decision directory")
            if args.at and not args.record:
                raise ValueError("--at requires --record")
            reason = nonempty(args.record) if args.record is not None else None
            at = timestamp(args.at) if args.at is not None else None
            from publish import begin, check_permission, inspect_publication

            if reason and args.refresh_map:
                raise ValueError("use --refresh-map without --record")
            root = args.history.resolve().parent
            if reason or args.refresh_map:
                check_permission()
            data = checkpoint(args.history, nonempty(args.head), reason, at, data)
            protected = data.get("work_map", {}).get("sources", {})
            if reason or args.refresh_map:
                progress = begin(root, data["head"], protected)
            else:
                inspect_publication(root, data["head"], protected)
            print("History head", data["head"], flush=True)
            if reason or args.refresh_map:
                result = work_map.refresh(data, at=data["history"][-1]["at"],
                                          updates=data.pop("_map_updates", []), root=root, head=data["head"],
                                          stale=data.pop("_map_stale", []), uploads=uploads)
                print("Work map", json.dumps(result), flush=True)
        elif any(value is not None for value in (args.head, args.record, args.at)):
            raise ValueError("history options require --history")
        data.pop("_map_updates", None)
        try:
            render(data, args.output)
        finally:
            if args.record is not None or args.refresh_map:
                from publish import finish

                finish(uploads, progress)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError) as error:
        parser.error(str(error))
    for issue in data["issues"]:
        print(issue)
    gaps = 0
    for row in data["iterations"]:
        for finding in row["findings"]:
            if finding["gap"]:
                gaps += 1
                print(f"{finding['state']} in {row['title']}: {finding['text']}")
    print(f"{len(data['iterations'])} iterations, {gaps} open findings, {len(data['issues'])} review issues")
    return int(args.check and bool(gaps or data["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
