"""Read and validate public GitHub issue threads through two complete, matching observations without caching or publishing evidence."""

import datetime as dt
import json
import os
import re
import subprocess
import sys


class Hold(Exception):
    """Evidence is unavailable, incomplete, or inconsistent."""


INCOMPLETE = "Hold: incomplete public evidence."
TRANSPORT = "Hold: public evidence transport failed."
DISAGREEMENT = "Hold: public evidence observations disagree."
FIELDS = """id url title body state updatedAt lastEditedAt parent { id url }
subIssues(first:100) { totalCount pageInfo { hasNextPage } nodes { id url } }
comments(first:50,after:$cursor) {
 totalCount pageInfo { hasNextPage endCursor }
 nodes { databaseId url updatedAt isMinimized body }
}"""
ISSUE_KEYS = "id url title body state updatedAt lastEditedAt parent subIssues comments"


def require(condition, explanation=INCOMPLETE):
    if not condition:
        raise Hold(explanation)


def keys(value, expected):
    require(type(value) is dict and set(value) == set(expected.split()))


def text(value, nonempty=False):
    require(type(value) is str and (not nonempty or bool(value)))
    value.encode("utf-8")


def integer(value, minimum=0):
    require(type(value) is int and value >= minimum)


def timestamp(value, nullable=False):
    if value is None and nullable:
        return
    text(value)
    require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value))
    dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def detach(value):
    """Copy JSON containers separately, even when fixtures alias them."""
    if type(value) is dict:
        require(all(type(key) is str for key in value))
        return {key: detach(item) for key, item in value.items()}
    if type(value) is list:
        return [detach(item) for item in value]
    require(value is None or type(value) in (str, int, bool, float))
    if type(value) is float:
        require(float("-inf") < value < float("inf"))
    return value


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def gh_fetch(query, variables):
    environment = dict(os.environ, GH_PROMPT_DISABLED="1", GH_PAGER="cat")
    try:
        result = subprocess.run(
            ["gh", "api", "graphql", "--hostname", "github.com", "--input", "-"],
            input=json.dumps({"query": query, "variables": variables}),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=45,
            env=environment,
            check=False,
        )
        require(result.returncode == 0, TRANSPORT)
    except Exception:
        raise Hold(TRANSPORT) from None
    return json.loads(result.stdout, object_pairs_hook=unique_object)


def validate_selection(repository, numbers):
    text(repository, True)
    parts = repository.split("/")
    require(len(parts) == 2)
    owner, name = parts
    require(len(owner) <= 39 and re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", owner))
    require(1 <= len(name) <= 100 and re.fullmatch(r"[A-Za-z0-9_.-]+", name))
    require(name not in (".", ".."))
    require(type(numbers) is tuple and bool(numbers))
    for number in numbers:
        integer(number, 1)
        require(number <= 2147483647)
    require(len(set(numbers)) == len(numbers))


def fetch_page(fetch, repository, numbers, cursor=None):
    aliases = " ".join(f"i{number}:issue(number:{number}){{{FIELDS}}}" for number in numbers)
    query = (
        "query($owner:String!,$name:String!,$cursor:String){"
        "repository(owner:$owner,name:$name){nameWithOwner visibility " + aliases + "}}"
    )
    owner, name = repository.split("/")
    try:
        raw = fetch(query, {"owner": owner, "name": name, "cursor": cursor})
    except Exception:
        raise Hold(TRANSPORT) from None
    response = detach(raw)
    require(type(response) is dict and "errors" not in response)
    require(set(response) in ({"data"}, {"data", "extensions"}))
    if "extensions" in response:
        require(type(response["extensions"]) is dict)
    keys(response["data"], "repository")
    repo = response["data"]["repository"]
    keys(repo, "nameWithOwner visibility " + " ".join(f"i{n}" for n in numbers))
    require(type(repo["nameWithOwner"]) is str and repo["nameWithOwner"] == repository)
    require(type(repo["visibility"]) is str and repo["visibility"] == "PUBLIC")
    return repo


def reference(value, repository, identities):
    keys(value, "id url")
    text(value["id"], True)
    text(value["url"], True)
    require(
        re.fullmatch(
            re.escape(f"https://github.com/{repository}/issues/") + r"[1-9][0-9]*", value["url"]
        )
    )
    # Repeated relationship references are valid, but identities must agree.
    for key, other in ((("id", value["id"]), value["url"]), (("url", value["url"]), value["id"])):
        require(key not in identities or identities[key] == other)
        identities[key] = other


def validate_issue(issue, repository, number, identities):
    keys(issue, ISSUE_KEYS)
    reference({"id": issue["id"], "url": issue["url"]}, repository, identities)
    require(issue["url"] == f"https://github.com/{repository}/issues/{number}")
    for field in ("title", "body", "state"):
        text(issue[field])
    require(issue["state"] in ("OPEN", "CLOSED"))
    timestamp(issue["updatedAt"])
    timestamp(issue["lastEditedAt"], nullable=True)
    if issue["parent"] is not None:
        reference(issue["parent"], repository, identities)
        require(issue["parent"]["id"] != issue["id"])
    children = issue["subIssues"]
    keys(children, "totalCount pageInfo nodes")
    integer(children["totalCount"])
    keys(children["pageInfo"], "hasNextPage")
    require(children["pageInfo"]["hasNextPage"] is False)
    require(type(children["nodes"]) is list)
    require(len(children["nodes"]) == children["totalCount"] <= 100)
    child_ids = {issue["id"]}
    for child in children["nodes"]:
        reference(child, repository, identities)
        require(child["id"] not in child_ids)
        child_ids.add(child["id"])
    return {key: value for key, value in issue.items() if key != "comments"}


def append_comments(connection, issue_url, accumulated, seen_ids, cursors):
    keys(connection, "totalCount pageInfo nodes")
    integer(connection["totalCount"])
    page = connection["pageInfo"]
    keys(page, "hasNextPage endCursor")
    require(type(page["hasNextPage"]) is bool)
    cursor = page["endCursor"]
    if cursor is not None:
        text(cursor, True)
        require(cursor not in cursors)
        cursors.add(cursor)
    nodes = connection["nodes"]
    require(type(nodes) is list and len(nodes) <= 50)
    for comment in nodes:
        keys(comment, "databaseId url updatedAt isMinimized body")
        integer(comment["databaseId"], 1)
        require(comment["databaseId"] not in seen_ids)
        seen_ids.add(comment["databaseId"])
        text(comment["url"])
        require(comment["url"] == issue_url + "#issuecomment-" + str(comment["databaseId"]))
        timestamp(comment["updatedAt"])
        require(comment["isMinimized"] is False)
        text(comment["body"])
        accumulated.append(comment)
    count = len(accumulated)
    require(count <= connection["totalCount"])
    require(page["hasNextPage"] == (count < connection["totalCount"]))
    if page["hasNextPage"]:
        require(bool(nodes) and cursor is not None)
    else:
        require(bool(nodes) or count == 0)
        require(bool(nodes) or cursor is None)
    return cursor if page["hasNextPage"] else None


def read_issue(fetch, repository, number, first, identities, comment_ids):
    header = validate_issue(first, repository, number, identities)
    comments, cursors = [], set()
    connection = first["comments"]
    require(type(connection) is dict)
    total = connection.get("totalCount")
    for page_number in range(200):
        cursor = append_comments(connection, header["url"], comments, comment_ids, cursors)
        require(connection["totalCount"] == total, DISAGREEMENT)
        if cursor is None:
            return dict(
                header,
                comments={
                    "totalCount": total,
                    "pageInfo": {"hasNextPage": False},
                    "nodes": comments,
                },
            )
        require(page_number < 199)
        issue = fetch_page(fetch, repository, (number,), cursor)[f"i{number}"]
        require(validate_issue(issue, repository, number, identities) == header, DISAGREEMENT)
        connection = issue["comments"]


def traverse(fetch, repository, numbers):
    output = {"visibility": "PUBLIC"}
    identities, comment_ids = {}, set()
    for offset in range(0, len(numbers), 12):
        group = numbers[offset : offset + 12]
        first = fetch_page(fetch, repository, group)
        for number in group:
            alias = f"i{number}"
            output[alias] = read_issue(
                fetch, repository, number, first[alias], identities, comment_ids
            )
    return {"data": {"repository": output}}


def read_threads(*, repository: str, numbers: tuple[int, ...], fetch=None) -> dict:
    """Return matching complete observations; this does not guarantee a snapshot."""
    try:
        validate_selection(repository, numbers)
        reader = gh_fetch if fetch is None else fetch
        first = traverse(reader, repository, numbers)
        second = traverse(reader, repository, numbers)
        require(first == second, DISAGREEMENT)
        return first
    except Hold as error:
        explanation = str(error)
        if explanation not in (TRANSPORT, INCOMPLETE, DISAGREEMENT):
            explanation = INCOMPLETE
    except Exception:
        explanation = INCOMPLETE
    raise Hold(explanation) from None


def main():
    try:
        require(len(sys.argv) >= 3)
        require(all(re.fullmatch(r"[1-9][0-9]*", arg) for arg in sys.argv[2:]))
        result = read_threads(repository=sys.argv[1], numbers=tuple(map(int, sys.argv[2:])))
        issues = [
            value for key, value in result["data"]["repository"].items() if key != "visibility"
        ]
        print(f"{len(issues)} issues, {sum(len(i['comments']['nodes']) for i in issues)} comments")
        return 0
    except Exception:
        print("Could not verify the complete public discussion.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
