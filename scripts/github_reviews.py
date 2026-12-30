"""Collect bounded public PR review evidence through two matching reads without deciding review satisfaction or merge permission."""

import re
import datetime as dt
import json
import sys

from .github_threads import (
    DISAGREEMENT, INCOMPLETE, TRANSPORT, Hold, detach, gh_fetch,
    integer, keys, require, text, timestamp, validate_selection,
)

PAGE_CAP = 200
ACTOR = """__typename ... on Node { id }
... on User { login } ... on Bot { login } ... on Mannequin { login }
... on Team { slug organization { login } }"""
HEADER = """id url number state baseRefName baseRefOid headRefOid
baseRef { target { oid } }"""
CONNECTIONS = {
    "reviewRequests": "id requestedReviewer { " + ACTOR + " }",
    "timelineItems": """__typename ... on Node { id }
... on ReviewRequestedEvent { createdAt requestedReviewer { ACTOR } }
... on ReviewRequestRemovedEvent { createdAt requestedReviewer { ACTOR } }""".replace("ACTOR", ACTOR),
    "reviews": "id state submittedAt url commit { oid } author { __typename ... on Node { id } login }",
    "reviewThreads": "id isResolved isOutdated",
}
HISTORY = {"ReviewRequestedEvent", "ReviewRequestRemovedEvent"}


def query(fields, paginated=False):
    variables = "$owner:String!,$name:String!"
    if paginated:
        variables += ",$number:Int!,$cursor:String"
    return ("query(" + variables + "){repository(owner:$owner,name:$name){"
            "id nameWithOwner visibility " + fields + "}}")


def read_page(fetch, repository, fields, number=None, cursor=None):
    owner, name = repository.split("/")
    variables = {"owner": owner, "name": name}
    if number is not None:
        variables.update(number=number, cursor=cursor)
    try:
        response = detach(fetch(query(fields, number is not None), variables))
    except Exception:
        raise Hold(TRANSPORT) from None
    require(type(response) is dict and "errors" not in response)
    require(set(response) in ({"data"}, {"data", "extensions"}))
    if "extensions" in response:
        require(type(response["extensions"]) is dict)
    keys(response["data"], "repository")
    repo = response["data"]["repository"]
    keys(repo, "id nameWithOwner visibility" + (" pullRequest" if fields else ""))
    text(repo["id"], True)
    require(repo["nameWithOwner"] == repository and repo["visibility"] == "PUBLIC")
    return repo


def oid(value):
    text(value)
    require(re.fullmatch(r"[0-9a-f]{40}", value) and value != "0" * 40)
    return value


def actor(value):
    if value is None:
        return {"type": "unknown", "id": None, "status": "null_or_deleted"}
    require(type(value) is dict)
    kind = value["__typename"]
    text(kind, True)
    expected = "__typename id"
    if "login" in value or kind in ("User", "Bot", "Mannequin"):
        expected += " login"
    elif kind == "Team":
        expected += " slug organization"
    keys(value, expected)
    text(value["id"], True)
    result = {"type": kind, "id": value["id"],
              "status": "supported" if kind in ("User", "Team", "Bot") else "unsupported"}
    if "login" in value:
        text(value["login"], True)
        result["login"] = value["login"]
    if kind == "Team":
        keys(value["organization"], "login")
        text(value["slug"], True)
        text(value["organization"]["login"], True)
        result.update(slug=value["slug"], organization=value["organization"]["login"])
    return result


def header(pr, repository, number, connection):
    keys(pr, "id url number state baseRefName baseRefOid headRefOid baseRef " + connection)
    text(pr["id"], True)
    integer(pr["number"], 1)
    require(pr["number"] == number)
    require(pr["url"] == f"https://github.com/{repository}/pull/{number}")
    require(pr["state"] in ("OPEN", "CLOSED", "MERGED"))
    text(pr["baseRefName"], True)
    oid(pr["baseRefOid"])
    oid(pr["headRefOid"])
    keys(pr["baseRef"], "target")
    keys(pr["baseRef"]["target"], "oid")
    live_base = oid(pr["baseRef"]["target"]["oid"])
    return dict(id=pr["id"], url=pr["url"], number=number, state=pr["state"],
                target=pr["baseRefName"], base=pr["baseRefOid"],
                live_base=live_base, head=pr["headRefOid"])


def normalize(node, connection, pr_url):
    if connection == "reviewRequests":
        keys(node, "id requestedReviewer")
        text(node["id"], True)
        return node["id"], {"id": node["id"], "requestedReviewer": actor(node["requestedReviewer"])}
    require(type(node) is dict)
    text(node["id"], True)
    result = {"id": node["id"]}
    if connection == "timelineItems":
        text(node["__typename"], True)
        historical = node["__typename"] in HISTORY
        keys(node, "id __typename" + (" createdAt requestedReviewer" if historical else ""))
        result["type"] = node["__typename"]
        if historical:
            timestamp(node["createdAt"])
            result.update(createdAt=node["createdAt"], requestedReviewer=actor(node["requestedReviewer"]))
    elif connection == "reviews":
        keys(node, "id state submittedAt url commit author")
        require(node["state"] in ("PENDING", "COMMENTED", "APPROVED", "CHANGES_REQUESTED", "DISMISSED"))
        timestamp(node["submittedAt"], nullable=True)
        require(node["submittedAt"] is not None or node["state"] == "PENDING")
        text(node["url"])
        require(re.fullmatch(re.escape(pr_url) + r"#pullrequestreview-[1-9][0-9]*", node["url"]))
        commit = node["commit"]
        if commit is not None:
            keys(commit, "oid")
            oid(commit["oid"])
        result.update(state=node["state"], submittedAt=node["submittedAt"], url=node["url"],
                      actor=actor(node["author"]), commit=commit["oid"] if commit else "unknown")
    else:
        keys(node, "id isResolved isOutdated")
        require(type(node["isResolved"]) is bool and type(node["isOutdated"]) is bool)
        result.update(isResolved=node["isResolved"], isOutdated=node["isOutdated"])
    return node["id"], result


def observe(fetch, repository, number):
    # This separate public-only probe precedes all event metadata requests.
    public = read_page(fetch, repository, "")
    output, expected_header = {"repository": repository, "repository_id": public["id"], "visibility": "PUBLIC"}, None
    for connection, fields in CONNECTIONS.items():
        cursor, total, nodes, seen, cursors = None, None, [], set(), set()
        timeline = connection == "timelineItems"
        initial_filtered, remaining, count_evidence = None, None, []
        selection = ("pullRequest(number:$number){" + HEADER + " " + connection
                     + "(first:100,after:$cursor){totalCount "
                     + ("filteredCount pageCount " if timeline else "")
                     + "pageInfo{hasNextPage endCursor}nodes{" + fields + "}}}")
        for page_number in range(PAGE_CAP):
            repo = read_page(fetch, repository, selection, number, cursor)
            require(repo["id"] == public["id"], DISAGREEMENT)
            pr = repo["pullRequest"]
            current = header(pr, repository, number, connection)
            if expected_header is None:
                expected_header = current
            require(current == expected_header, DISAGREEMENT)
            page = pr[connection]
            keys(page, "totalCount pageInfo nodes" + (" filteredCount pageCount" if timeline else ""))
            integer(page["totalCount"])
            require(page["totalCount"] <= 100 * PAGE_CAP)
            if total is None:
                total = page["totalCount"]
            require(page["totalCount"] == total, DISAGREEMENT)
            info, batch = page["pageInfo"], page["nodes"]
            keys(info, "hasNextPage endCursor")
            require(type(info["hasNextPage"]) is bool)
            require(type(batch) is list and len(batch) <= 100)
            if timeline:
                filtered, sliced = page["filteredCount"], page["pageCount"]
                integer(filtered)
                integer(sliced)
                require(sliced <= min(100, filtered) and filtered <= total)
                require(len(batch) <= sliced)
                if initial_filtered is None:
                    initial_filtered = filtered
                else:
                    require(filtered == remaining, DISAGREEMENT)
                remaining = filtered - sliced
                require(not info["hasNextPage"] or remaining > 0)
                count_evidence.append((filtered, sliced, len(batch),
                                       info["hasNextPage"], info["endCursor"]))
            for node in batch:
                identity, normalized = normalize(node, connection, current["url"])
                require(identity not in seen)
                seen.add(identity)
                nodes.append(normalized)
            cursor = info["endCursor"]
            if cursor is not None:
                text(cursor, True)
                require(cursor not in cursors)
                cursors.add(cursor)
            require(len(nodes) <= total)
            if timeline:
                require(len(nodes) <= initial_filtered)
            else:
                require(info["hasNextPage"] == (len(nodes) < total))
            require(bool(batch) or (not info["hasNextPage"] and cursor is None))
            require(not batch or cursor is not None)
            if not info["hasNextPage"]:
                break
            require(page_number + 1 < PAGE_CAP)
        output[connection] = {"totalCount": total, "nodes": nodes}
        if timeline:
            output[connection].update(filteredCount=initial_filtered,
                                      visibleComplete=len(nodes) == initial_filtered,
                                      _countEvidence=count_evidence)
    output["pullRequest"] = expected_header
    return output


def read_reviews(repository, number, fetch=gh_fetch):
    """Report matching reads. Check timeline completeness before interpreting past requests."""
    try:
        validate_selection(repository, (number,))
        first = observe(fetch, repository, number)
        require(first == observe(fetch, repository, number), DISAGREEMENT)
        timeline = first["timelineItems"]
        del timeline["_countEvidence"]
        timeline["visibleCount"] = len(timeline["nodes"])
        timeline["complete"] = timeline["totalCount"] == timeline["visibleCount"]
        timeline["nodes"] = [node for node in timeline["nodes"] if node["type"] in HISTORY]
        timeline["retainedCount"] = len(timeline["nodes"])
        return first
    except Hold as error:
        explanation = str(error) if str(error) in (TRANSPORT, INCOMPLETE, DISAGREEMENT) else INCOMPLETE
    except Exception:
        explanation = INCOMPLETE
    raise Hold(explanation) from None


def display_actor(person):
    if person["status"] != "supported":
        return "unknown reviewer"
    if person["type"] == "Team":
        name = person["organization"] + "/" + person["slug"]
    else:
        name = person["login"]
    # Exclude Markdown, mentions and line breaks from the Actions summary.
    if not re.fullmatch(r"[A-Za-z0-9_.\-/]+(?:\[bot\])?", name):
        return "unknown reviewer"
    return name


def summary(data):
    """Show observations separately. A new request can follow an earlier approval."""
    pr = data["pullRequest"]
    timeline = data["timelineItems"]
    pending = data["reviewRequests"]["nodes"]
    reviews = data["reviews"]["nodes"]
    threads = data["reviewThreads"]["nodes"]
    opened = [t for t in threads if not t["isResolved"]]
    lines = [
        f"### GitHub review activity for [PR {pr['number']}]({pr['url']})",
        "",
        f"Observed {data['observed']} · Activity only. Provider and merge eligibility unchecked.",
        "",
        f"Head `{pr['head']}` · PR base `{pr['base']}` · Target tip `{pr['live_base']}`",
        "",
    ]
    if pr["base"] != pr["live_base"]:
        lines.append("**The target moved. Check the current comparison again.**")
    if not timeline["complete"]:
        lines.append("**Incomplete request history. Missing contents are unknown.**")
    lines.append(f"Timeline entries: {timeline['visibleCount']} actual, "
                 f"{timeline['filteredCount']} expected visible, {timeline['totalCount']} overall.")
    lines.append("Visible collection complete." if timeline["visibleComplete"] else
                 "**Visible collection incomplete.**")
    lines += ["", f"**Outstanding requests ({len(pending)})**"]
    for item in pending:
        lines.append(f"- `{display_actor(item['requestedReviewer'])}`")
    lines += ["", "**Reviews and drafts**"]
    if not reviews:
        lines.append("No native reviews visible. General PR comments do not count.")
    for review in reviews:
        commit = review["commit"]
        where = ("unknown commit" if commit == "unknown" else
                 f"current head `{commit}`" if commit == pr["head"] else f"different head `{commit}`")
        lines.append(f"- `{display_actor(review['actor'])}` · [{review['state']}]({review['url']})"
                     f" · {review['submittedAt'] or 'not submitted'} · {where}")
    lines += ["", f"**Open conversations** · {len(opened)} of {len(threads)}, "
              f"including {sum(t['isOutdated'] for t in opened)} on outdated lines.",
              "", "**Visible request history**"]
    if not timeline["nodes"]:
        lines.append("No request events visible.")
    for event in timeline["nodes"]:
        verb = "requested" if event["type"] == "ReviewRequestedEvent" else "request removed"
        lines.append(f"- {event['createdAt']} · {verb} · "
                     f"`{display_actor(event['requestedReviewer'])}`")
    lines += ["", "Refresh after a thread resolution or base change. "
              "Request removal alone does not establish completion."]
    return "\n".join(lines)


def main(args):
    if len(args) not in (2, 3) or (len(args) == 3 and args[2] != "--json"):
        print("Usage: python -m scripts.github_reviews OWNER/REPO NUMBER [--json]", file=sys.stderr)
        return 1
    try:
        data = read_reviews(args[0], int(args[1]))
        data["observed"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        output = json.dumps(data, ensure_ascii=True) if len(args) == 3 else summary(data)
        require(len(output.encode("utf-8")) < 1000000 or len(args) == 3)
    except (Hold, ValueError) as error:
        reason = str(error) if str(error) in (DISAGREEMENT, TRANSPORT) else INCOMPLETE
        print(reason, file=sys.stderr)
        return 1
    print(output)
    return 0 if data["timelineItems"]["visibleComplete"] else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
