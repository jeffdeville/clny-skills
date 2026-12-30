"""Build a local, reviewed map without copying GitHub prose into the page."""

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from scripts.github_threads import read_threads, require, unique_object


STAGES = frozenset(
    {
        "In progress",
        "Complete",
        "Integrated",
        "Reported",
        "Readiness withheld",
        "Failed check",
        "On hold",
        "Waiting",
        "Deferred",
        "Stopped",
        "Decision",
        "Historical",
    }
)


def _digest(value):
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _reference_number(reference, rows, by_id):
    require(reference["id"] in by_id)
    number = by_id[reference["id"]]
    require(reference["url"] == rows[number]["url"])
    return number


def _tree_paths(rows, root):
    """Require one complete reciprocal tree and derive integer paths."""
    by_id = {row["id"]: number for number, row in rows.items()}
    require(len(by_id) == len(rows))
    children = {}
    parents = {}
    listed_by = {number: set() for number in rows}
    for number, row in rows.items():
        parent = row["parent"]
        parents[number] = (
            None if parent is None else _reference_number(parent, rows, by_id)
        )
        children[number] = [
            _reference_number(child, rows, by_id) for child in row["subIssues"]["nodes"]
        ]
        require(len(set(children[number])) == len(children[number]))
        for child in children[number]:
            require(child != number)
            listed_by[child].add(number)

    require(parents[root] is None)
    for number in rows:
        if number == root:
            require(not listed_by[number])
        else:
            require(parents[number] is not None)
            require(listed_by[number] == {parents[number]})

    paths = {}
    pending = [(root, [root])]
    while pending:
        number, path = pending.pop()
        require(number not in paths)
        paths[number] = path
        for child in reversed(children[number]):
            pending.append((child, path + [child]))
    require(set(paths) == set(rows))
    return paths


def inventory(
    *, repository: str, numbers: tuple[int, ...], root: int, fetch=None
) -> tuple[dict, dict, dict]:
    """Bind complete private thread evidence to a verified tree and scope pins."""
    require(type(root) is int and root > 0)
    require(type(numbers) is tuple and root in numbers)
    reply = read_threads(repository=repository, numbers=numbers, fetch=fetch)
    observed = reply["data"]["repository"]
    rows = {number: observed[f"i{number}"] for number in sorted(numbers)}
    paths = _tree_paths(rows, root)
    sources = {
        number: _digest(
            {
                "kind": "issue-map-source-v1",
                "repository": repository,
                "root": root,
                "number": number,
                "row": row,
            }
        )
        for number, row in rows.items()
    }
    pins = {}
    for number in rows:
        scope = set(paths[number])
        scope.update(other for other, path in paths.items() if number in path)
        pins[number] = {
            "source": sources[number],
            "scope": _digest(
                {
                    "kind": "issue-map-scope-v1",
                    "sources": [[member, sources[member]] for member in sorted(scope)],
                }
            ),
        }
    return rows, paths, pins


def inspect(*, repository, root, numbers, fetch=None):
    """Return review material without source prose or a decision to approve it."""
    _, _, pins = inventory(
        repository=repository, root=root, numbers=numbers, fetch=fetch
    )
    return dict(
        repository=repository,
        root=root,
        issues={
            str(n): dict(pin, summary=None, dependencies={}) for n, pin in pins.items()
        },
    )


def _label(value):
    require(type(value) is str and value.strip())
    value.encode("utf-8")
    return value


def _link(item, repository, rows, pins):
    """Return only the approved label and destination, or flag a changed citation."""
    base = f"https://github.com/{repository}/"
    url = _label(item["url"])
    label = _label(item["label"])
    require(url.startswith(base))
    route = url[len(base) :]
    issue = re.fullmatch(r"issues/([1-9][0-9]*)(?:#([A-Za-z0-9_-]+))?", route)
    if issue:
        require(set(item) == {"label", "url", "scope"})
        number = int(issue[1])
        if number not in pins or pins[number]["scope"] != item["scope"]:
            return None
        if issue[2] and issue[2].startswith("issuecomment-"):
            require(
                any(note["url"] == url for note in rows[number]["comments"]["nodes"])
            )
    else:
        require(set(item) == {"label", "url"})
        require(
            re.fullmatch(
                r"(?:pull/[1-9][0-9]*(?:/files)?|commit/[0-9a-f]{40}|blob/[0-9a-f]{40}/[A-Za-z0-9_./-]+|actions/runs/[0-9]+/job/[0-9]+)(?:#[A-Za-z0-9_-]+)?",
                route,
            )
        )
        require(not set(route.split("#")[0].split("/")).intersection({"", ".", ".."}))
    return dict(label=label, url=url)


def _dependencies(entries, repository, paths, pins):
    """Find external issue branches reached through child reports and citations."""
    tree = {n: {k for k, path in paths.items() if n in path} for n in paths}
    cited = {}
    for n in paths:
        summary = entries[str(n)]["summary"]
        links = summary.get("reading", []) if summary else []
        cited[n] = set()
        for link in links:
            match = re.fullmatch(
                re.escape(f"https://github.com/{repository}/issues/")
                + r"([1-9][0-9]*)(?:#[A-Za-z0-9_-]+)?",
                link["url"],
            )
            if match and int(match[1]) != n:
                cited[n].add(int(match[1]))
    result = {}
    for n, branch in tree.items():
        pending = set(branch)
        visited = set()
        external = {}
        while pending:
            child = pending.pop()
            visited.add(child)
            for target in cited[child]:
                if target not in branch:
                    external[str(target)] = pins.get(target, {}).get("scope")
                pending.update(tree.get(target, set()) - visited)
        result[str(n)] = external
    return result


def _review(entry, number, repository, rows, pins, dependencies):
    required = {"source", "scope", "summary", "dependencies"}
    require(required <= entry.keys() <= required | {"review_task"})
    task = {}
    if "review_task" in entry:
        supplied = entry["review_task"]
        require(type(supplied) is dict)
        require(bool(supplied) and supplied.keys() <= {"title", "reviewer"})
        task = {key: _label(value) for key, value in supplied.items()}
    result = _summary_review(entry, number, repository, rows, pins, dependencies)
    if "attention" in result and task:
        result.update(task)
    return result


def _summary_review(entry, number, repository, rows, pins, dependencies):
    summary = entry["summary"]
    if summary is None:
        return dict(attention="No review yet")
    if entry["source"] != pins[number]["source"]:
        return dict(attention="This issue changed. Review its discussion again.")
    if entry["scope"] != pins[number]["scope"]:
        return dict(attention="Related work changed. Check the conclusion again.")
    if None in dependencies.values():
        return dict(attention="A cited issue is outside this map. Check its source.")
    if entry["dependencies"] != dependencies:
        return dict(
            attention="A linked conclusion changed. Review the related branches."
        )
    required = {"title", "stage", "role", "finding", "limit", "next"}
    require(required <= summary.keys() <= required | {"example", "decision", "reading"})
    approved = {key: _label(summary[key]) for key in summary if key != "reading"}
    require(approved["stage"] in STAGES)
    require(type(summary.get("reading")) is list and summary["reading"])
    links = [_link(item, repository, rows, pins) for item in summary["reading"]]
    if None in links:
        return dict(attention="A cited branch changed. Check the evidence again.")
    return dict(title=approved.pop("title"), review=dict(approved, reading=links))


def _checked(review, fetch):
    require(set(review) == {"repository", "root", "issues"})
    repository, root, entries = review["repository"], review["root"], review["issues"]
    require(
        type(entries) is dict and all(re.fullmatch("[1-9][0-9]*", k) for k in entries)
    )
    rows, paths, pins = inventory(
        repository=repository, root=root, numbers=tuple(map(int, entries)), fetch=fetch
    )
    return rows, paths, pins, _dependencies(entries, repository, paths, pins)


def snapshot(review, *, fetch=None):
    repository, root, entries = review["repository"], review["root"], review["issues"]
    rows, paths, pins, dependencies = _checked(review, fetch)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    records = {}
    for n, row in rows.items():
        below = [k for k, path in paths.items() if n in path[:-1]]
        records[str(n)] = dict(
            url=row["url"],
            state=row["state"],
            updated=row["updatedAt"],
            path=list(map(str, paths[n])),
            children=[str(k) for k in below if paths[k][-2] == n],
            descendants=len(below),
            closed=sum(rows[k]["state"] == "CLOSED" for k in below),
            **_review(entries[str(n)], n, repository, rows, pins, dependencies[str(n)]),
        )
    return dict(
        repository=repository,
        root=str(root),
        records=records,
        observed=now.isoformat(),
        deadline=(now + timedelta(minutes=15)).isoformat(),
    )


def render(view):
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    require(template.count("/*SNAPSHOT*/null") == 1)
    for field in ("observed", "deadline"):
        template = template.replace(
            "<!--" + field + "-->", view[field][:19].replace("T", " ") + " UTC"
        )
    payload = json.dumps(view, ensure_ascii=True).replace("<", "\\u003c")
    return template.replace("/*SNAPSHOT*/null", payload)


def refresh(review_path, output, *, fetch=None):
    """Replace a single local map after rendering succeeds. Use a trusted single writer."""
    require(output.suffix == ".html" and not output.is_symlink())
    require(review_path.resolve() != output.resolve())
    if output.exists():
        require(output.is_file() and not output.samefile(review_path))
    review = json.loads(
        review_path.read_text(encoding="utf-8"), object_pairs_hook=unique_object
    )
    view = snapshot(review, fetch=fetch)
    page = render(view)
    pending = sum("attention" in node for node in view["records"].values())
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as target:
        temporary = Path(target.name)
        try:
            target.write(page.encode("utf-8"))
            target.flush()
            os.fsync(target.fileno())
            target.close()
            os.replace(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)
    return pending


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser(
        "inspect", help="Read the root and every listed descendant"
    )
    start.add_argument("repository")
    start.add_argument("root", type=int)
    start.add_argument("descendants", nargs="*", type=int)
    deps = commands.add_parser(
        "dependencies", help="Show the external sources a reviewer must check"
    )
    deps.add_argument("review", type=Path)
    update = commands.add_parser(
        "refresh", help="Build a local HTML file from a private review"
    )
    update.add_argument("review", type=Path)
    update.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "inspect":
            data = inspect(
                repository=args.repository,
                root=args.root,
                numbers=(args.root, *args.descendants),
            )
            print(json.dumps(data, indent=2))
        elif args.command == "dependencies":
            review = json.loads(
                args.review.read_text(encoding="utf-8"), object_pairs_hook=unique_object
            )
            _, _, pins, dependencies = _checked(review, None)
            for n, pin in pins.items():
                require(
                    all(
                        review["issues"][str(n)][key] == value
                        for key, value in pin.items()
                    )
                )
            print(json.dumps(dependencies, sort_keys=True, indent=2))
        else:
            pending = refresh(args.review, args.output)
            print(f"Local map updated. Issues needing review: {pending}.")
    except Exception:
        print(
            "Map operation failed. Check the inventory, access, review fingerprints, stage and output path.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
