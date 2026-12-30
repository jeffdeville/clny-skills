"""Check that a work map never receives a partial or visibly changing discussion."""

from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from scripts.github_threads import Hold, read_threads


REPO = "owner/project"
STAMP = "2026-12-30T01:12:30Z"
SENTINEL = "private-source-must-not-appear"
SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "github_threads.py"


def identity(number):
    return {"id": f"node{number}", "url": f"https://github.com/{REPO}/issues/{number}"}


def page(number, total, start):
    issue = identity(number)
    end = min(start + 50, total)
    comments = []
    for i in range(start, end):
        key = number * 1000 + i
        comments.append(
            dict(
                databaseId=key,
                url=f"{issue['url']}#issuecomment-{key}",
                updatedAt=STAMP,
                isMinimized=False,
                body=f"{SENTINEL} {i}",
            )
        )
    return dict(
        issue,
        title="A finding",
        body=SENTINEL,
        updatedAt=STAMP,
        lastEditedAt=None,
        state="OPEN",
        parent=identity(1) if number != 1 else None,
        subIssues=dict(totalCount=0, pageInfo=dict(hasNextPage=False), nodes=[]),
        comments=dict(
            totalCount=total,
            nodes=comments,
            pageInfo=dict(hasNextPage=end < total, endCursor=f"cursor-{end}" if end else None),
        ),
    )


def reply(rows):
    return {"data": {"repository": dict(rows, nameWithOwner=REPO, visibility="PUBLIC")}}


class Pages:
    def __init__(self, total, change=None):
        self.total = total
        self.change = change
        self.calls = []

    def __call__(self, query, variables):
        self.calls.append((query, deepcopy(variables)))
        cursor = variables.get("cursor")
        start = int(cursor.split("-")[1]) if cursor else 0
        numbers = [int(n) for n in re.findall(r"i([0-9]+)\s*:\s*issue\s*\(", query)]
        rows = {f"i{n}": page(n, self.total, start) for n in numbers}
        result = reply(rows)
        if self.change:
            self.change(len(self.calls), result)
        return result

    def read(self, numbers=(1,)):
        return read_threads(repository=REPO, numbers=numbers, fetch=self)


class PublicThreads(unittest.TestCase):
    def test_all_reviewed_fields_survive_across_pages_and_batches(self):
        for total in (0, 50, 52, 101):
            with self.subTest(total=total):
                fetch = Pages(total)
                rows = fetch.read((1, 2))["data"]["repository"]
                expected = page(1, total, 0)
                for start in range(50, total, 50):
                    expected["comments"]["nodes"].extend(page(1, total, start)["comments"]["nodes"])
                expected["comments"]["pageInfo"] = {"hasNextPage": False}
                self.assertEqual(rows["i1"], expected)
                self.assertEqual(rows["i2"]["parent"], identity(1))
                self.assertEqual(len(rows["i2"]["comments"]["nodes"]), total)
                self.assertEqual(len(fetch.calls), 2 * (1 + 2 * max(0, (total - 1) // 50)))
        many = Pages(1)
        self.assertEqual(len(many.read(tuple(range(1, 14)))["data"]["repository"]), 14)
        self.assertEqual(len(many.calls), 4)

    def test_refuses_old_edit_even_with_unchanged_count_and_time(self):
        def edit(call, data):
            if call == 3:
                data["data"]["repository"]["i1"]["comments"]["nodes"][0]["body"] = "correction"

        with self.assertRaises(Hold):
            Pages(52, edit).read()

    def test_second_page_cannot_move_the_issue_or_drop_a_comment(self):
        for change in (
            lambda r: r.update(parent=identity(42)),
            lambda r: r.update(state="CLOSED"),
            lambda r: r.update(url=identity(2)["url"]),
            lambda r: r.pop("lastEditedAt"),
            lambda r: r["comments"].update(totalCount=53),
            lambda r: r["comments"]["nodes"].pop(),
            lambda r: r["comments"]["nodes"].__setitem__(0, page(1, 1, 0)["comments"]["nodes"][0]),
            lambda r: r["comments"]["nodes"][0].update(isMinimized=True),
            lambda r: r["comments"]["nodes"][0].update(url=identity(3)["url"]),
            lambda r: r["comments"]["nodes"][0].update(databaseId=True),
            lambda r: r["comments"]["nodes"][0].pop("body"),
            lambda r: r["subIssues"]["pageInfo"].update(hasNextPage=True),
        ):

            def damage(call, data):
                if call == 2:
                    change(data["data"]["repository"]["i1"])

            with self.assertRaises(Hold):
                Pages(52, damage).read()

    def test_repeated_cursor_stops_before_another_call(self):
        def repeat(call, data):
            if call == 2:
                data["data"]["repository"]["i1"]["comments"]["pageInfo"]["endCursor"] = "cursor-50"

        fetch = Pages(101, repeat)
        with self.assertRaises(Hold):
            fetch.read()
        self.assertEqual(len(fetch.calls), 2)

    def test_partial_or_restricted_reply_cannot_cross_the_reader_boundary(self):
        for change in (
            lambda r: r.update(errors=[{"message": SENTINEL}]),
            lambda r: r["data"]["repository"].update(visibility="PRIVATE"),
            lambda r: r["data"]["repository"].update(nameWithOwner="owner/other"),
            lambda r: r["data"]["repository"].update(i1=None),
            lambda r: r["data"]["repository"].pop("i1"),
        ):

            def fail(call, data):
                if call == 2:
                    change(data)

            with self.assertRaises(Hold) as caught:
                Pages(52, fail).read()
            self.assertNotIn(SENTINEL, str(caught.exception))

    def test_invalid_selection_never_reaches_github(self):
        for repo, numbers in (
            ("../a", (1,)),
            (REPO, (True,)),
            (REPO, ()),
            (REPO, (1, 1)),
            ("owner/repo/extra", (1,)),
            (REPO, (0,)),
            (REPO, (2**31,)),
        ):
            fetch = Pages(1)
            with self.assertRaises(Hold):
                read_threads(repository=repo, numbers=numbers, fetch=fetch)
            self.assertFalse(fetch.calls)

    def test_transport_failure_exposes_no_content_and_cannot_use_a_prior_result(self):
        def unavailable(call, data):
            if call == 4:
                raise RuntimeError(SENTINEL)

        with self.assertRaises(Hold) as caught:
            Pages(52, unavailable).read()
        self.assertNotIn(SENTINEL, str(caught.exception))

    def test_consistent_counts_cannot_hide_conflicting_identities(self):
        def same_id(call, data):
            repo = data["data"]["repository"]
            repo["i2"]["id"] = repo["i1"]["id"]

        def same_comment(call, data):
            note = data["data"]["repository"]["i2"]["comments"]["nodes"][0]
            note.update(databaseId=1000, url=identity(2)["url"] + "#issuecomment-1000")

        for change in (same_id, same_comment):
            with self.assertRaises(Hold):
                Pages(1, change).read((1, 2))

    def test_redelivery_of_a_mutated_response_cannot_rewrite_the_first_observation(self):
        shared = reply({"i1": page(1, 1, 0)})
        calls = []

        def mutate(query, variables):
            if calls:
                shared["data"]["repository"]["i1"]["comments"]["nodes"][0]["body"] = "changed"
            calls.append(query)
            return shared

        with self.assertRaises(Hold):
            read_threads(repository=REPO, numbers=(1,), fetch=mutate)

    @unittest.skipUnless(os.name == "posix", "uses an executable GitHub CLI fixture")
    def test_command_only_discloses_counts_or_a_safe_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            fake = root / "gh"
            fake.write_text(
                f"#!{sys.executable}\n"
                "import sys,os,json\n"
                "args = sys.argv[1:]\n"
                "assert args[:2] == ['api','graphql'] and 'github.com' in args\n"
                "req = json.load(sys.stdin)\n"
                "assert 'query' in req and 'owner' in req['variables'].values()\n"
                f"print({SENTINEL!r},file=sys.stderr)\n"
                "print(os.environ['FAKE_REPLY'])\n"
            )
            fake.chmod(0o700)
            for payload, succeeds in (
                (json.dumps(reply({"i1": page(1, 1, 0)})), True),
                (SENTINEL, False),
                (json.dumps({"errors": [{"message": SENTINEL}]}), False),
            ):
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), REPO, "1"],
                    cwd=folder,
                    env=dict(
                        os.environ,
                        PATH=folder + os.pathsep + os.environ["PATH"],
                        FAKE_REPLY=payload,
                    ),
                    capture_output=True,
                    text=True,
                    timeout=12,
                )
                self.assertEqual(result.returncode == 0, succeeds)
                self.assertNotIn(SENTINEL, result.stderr + result.stdout)
                if succeeds:
                    self.assertIn("1", result.stdout)
                else:
                    self.assertEqual(result.stdout, "")
                    self.assertNotIn("Traceback", result.stderr)
