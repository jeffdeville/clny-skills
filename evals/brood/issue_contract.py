"""Resolve a declared issue inventory for reporting and flag discrepancies in private assignment bindings."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import subprocess
import sys


NUMBERS = (*range(65, 87), 98)
ROOT = "I_kwDOVvzgKc8AAAABtr3gQg"
INVENTORY = {
    f"i{n}": f"https://github.com/jeffdeville/clny-skills/issues/{n}" for n in NUMBERS
}


def github_query(numbers, *, details=False):
    """Bound the read to the declared GitHub fixture and detect truncated child lists."""
    fields = " ".join(f"i{int(n)}:issue(number:{int(n)}){{...row}}" for n in numbers)
    extra = (
        """
      title body lastEditedAt
      comments(first:50) {
        totalCount pageInfo { hasNextPage }
        nodes { databaseId url body updatedAt isMinimized }
      }
    """
        if details
        else ""
    )
    return """
    query { repository(owner:"jeffdeville",name:"clny-skills"){ visibility %s } }
    fragment row on Issue {
      id url updatedAt state parent { id url }
      subIssues(first:100){ totalCount pageInfo { hasNextPage } nodes { id url } }
      %s
    }
    """ % (fields, extra)


def read_inventory(reply, inventory):
    """Keep only the requested issue fields. A partial response cannot prove absence."""
    repo = (reply.get("data") or {}).get("repository") or {}
    gaps = {}
    for error in reply.get("errors", []):
        path = error.get("path") or []
        reason = "denied" if error.get("type") == "FORBIDDEN" else "read error"
        if len(path) < 2 or path[0] != "repository" or path[1] not in inventory:
            return {}, {"inventory": reason}
        gaps[path[1]] = reason

    issues = {}
    for alias, locator in inventory.items():
        row = repo.get(alias)
        if alias in gaps:
            continue
        if not row or not row.get("id"):
            gaps[alias] = "unavailable"
        elif row.get("url") != locator:
            gaps[alias] = "locator changed"
        elif row["id"] in issues:
            gaps[alias] = "duplicate identity"
            gaps[issues[row["id"]]] = "duplicate identity"
        else:
            issues[row["id"]] = alias
    return {key: repo[name] for key, name in issues.items() if name not in gaps}, gaps


def resolve(reply, *, inventory, root, unsupported=()):
    """Validate both directions before deriving paths. Unsupported edges require separate evidence."""
    issues, gaps = read_inventory(reply, inventory)
    problems = defaultdict(set)
    parents = resolve_parents(issues, root, unsupported, gaps, problems)

    if root not in issues:
        gaps["root"] = "unavailable root"
    records = {}
    for key, row in issues.items():
        path, faults = [], set()
        cursor = key
        while cursor in issues:
            if cursor in path:
                faults.add("cycle")
                break
            path.append(cursor)
            faults.update(problems[cursor])
            cursor = parents[cursor]
        records[key] = dict(
            url=row["url"],
            updated=row.get("updatedAt"),
            state=row.get("state"),
            path=[] if faults else path[::-1],
            problems=sorted(faults),
        )
    return dict(
        root=root,
        observed=datetime.now(timezone.utc).isoformat(),
        records=records,
        gaps=gaps,
    )


def resolve_parents(issues, root, unsupported, gaps, problems):
    parents = {}
    listed_by = defaultdict(set)
    for key, row in issues.items():
        if not row.get("updatedAt") or row.get("state") not in ("OPEN", "CLOSED"):
            problems[key].add("incomplete issue")
        children = row.get("subIssues") or {}
        nodes = children.get("nodes") or []
        if (
            (children.get("pageInfo") or {}).get("hasNextPage") is not False
            or children.get("totalCount") != len(nodes)
            or children.get("nodes") is None
        ):
            problems[key].add("incomplete children")
        for child in nodes:
            child_id = (child or {}).get("id")
            if child_id not in issues:
                gaps[key] = "unavailable child"
            elif (
                child.get("url") != issues[child_id]["url"]
                or key in listed_by[child_id]
            ):
                problems[child_id].add("conflicting child reference")
            else:
                listed_by[child_id].add(key)

    for key, row in issues.items():
        native = row.get("parent")
        reference = row.get("parentReference")
        if "parent" not in row:
            problems[key].add("incomplete parent")
        if reference is not None and (native is not None or key not in unsupported):
            problems[key].add("conflicting parent reference")
        link = native if native is not None else reference
        parent = link.get("id") if isinstance(link, dict) else None
        parents[key] = parent
        if key == root:
            if link is not None:
                problems[key].add("root has parent")
        elif parent not in issues:
            problems[key].add("missing ancestor")
        elif link.get("url") != issues[parent]["url"]:
            problems[key].add("conflicting parent locator")
        if listed_by[key] != ({parent} if native is not None else set()):
            problems[key].add("nonreciprocal parent")

    return parents


@dataclass(frozen=True)
class Mandate:
    authority: str
    scope: str
    criteria: str
    powers: str
    version: str
    held: bool


@dataclass(frozen=True)
class Binding:
    url: str
    parent: str | None
    mandate: Mandate


def discrepancies(tree, issue, *, prior, current, execution_parents):
    """Compare a private assignment with independently verified inputs. Never authorize an effect."""
    path = tree["records"].get(issue, {}).get("path")
    if not path:
        return ["unresolved path"]
    findings = []
    parent = None
    for key in path:
        row = tree["records"][key]
        mandate = current.get(key)
        if row["state"] != "OPEN":
            findings.append("closed issue")
        if not mandate or not all(
            isinstance(v, str) and v.strip()
            for v in (
                mandate.authority,
                mandate.scope,
                mandate.criteria,
                mandate.powers,
                mandate.version,
            )
        ):
            findings.append("unknown mandate")
        elif mandate.held is not False:
            findings.append("held or unknown")
        if prior.get(key) != Binding(row["url"], parent, mandate):
            findings.append("binding changed")
        if key not in execution_parents or execution_parents[key] != parent:
            findings.append("execution parent unresolved")
        parent = key
    return findings


def read_github(*, details=False):
    try:
        response = subprocess.run(
            [
                "gh",
                "api",
                "graphql",
                "--hostname",
                "github.com",
                "-f",
                "query=" + github_query(NUMBERS, details=details),
            ],
            capture_output=True,
            timeout=45,
        )
        reply = json.loads(response.stdout)
        if response.returncode and not reply.get("errors"):
            raise ValueError()
    except (OSError, subprocess.TimeoutExpired, ValueError):
        sys.exit("GitHub read failed. Check access before retrying.")
    return reply


def main():
    tree = resolve(read_github(), inventory=INVENTORY, root=ROOT)
    print(json.dumps(tree, indent=2))
    return int(
        bool(tree["gaps"]) or any(r["problems"] for r in tree["records"].values())
    )


if __name__ == "__main__":
    sys.exit(main())
