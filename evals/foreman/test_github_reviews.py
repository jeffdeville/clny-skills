"""Exercise public PR observations without requesting or submitting a review."""

import contextlib
import io
import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from scripts import github_reviews as reader


REPO = "example/project"
URL = "https://github.com/" + REPO + "/pull/7"
WHEN = "2026-12-30T08:30:00Z"
BOT = {"__typename": "Bot", "login": "reviewer[bot]", "id": "bot"}
TEAM = {"__typename": "Team", "id": "team", "slug": "data",
        "organization": {"login": "example"}}


def review(state="APPROVED", commit="c", **overrides):
    return dict({"id": "review", "state": state, "commit": {"oid": commit * 40} if commit else None,
                 "author": BOT, "url": URL + "#pullrequestreview-123",
                 "submittedAt": WHEN}, **overrides)


def event(number, kind="ReviewRequestedEvent", person=TEAM):
    return {"id": str(number), "__typename": kind, "createdAt": WHEN,
            "requestedReviewer": person}


class Pages:
    """Small pages exercise each connection independently."""

    def __init__(self, **connections):
        self.data = {key: [] for key in reader.CONNECTIONS}
        self.data.update(connections)
        self.calls = []
        self.mutate = lambda key, pr: None
        self.visibility = "PUBLIC"
        self.probes = 0

    def __call__(self, query, variables):
        self.calls.append(query)
        repo = dict(id="project", nameWithOwner=REPO, visibility=self.visibility)
        if "number" not in variables:
            self.probes += 1
        else:
            key, = [name for name in self.data if name + "(" in query]
            pr = dict(id="pr", url=URL, number=7, state="OPEN", baseRefName="main",
                      baseRefOid="b"*40, headRefOid="c"*40,
                      baseRef={"target": {"oid": "b"*40}})
            items = self.data[key]
            start = int(variables["cursor"] or 0)
            info = dict(hasNextPage=start+1 < len(items),
                        endCursor=str(start+1) if items else None)
            pr[key] = dict(totalCount=len(items), nodes=deepcopy(items[start:start+1]),
                           pageInfo=info)
            self.mutate(key, pr)
            repo["pullRequest"] = pr
        return {"data": {"repository": repo}}

    def read(self):
        return reader.read_reviews(REPO, 7, self)


class Activity(unittest.TestCase):
    def test_request_removal_and_new_request_coexist_with_prior_reviews(self):
        pages = Pages(
            reviewRequests=[{"id": "a", "requestedReviewer": TEAM},
                            {"id": "b", "requestedReviewer": BOT}],
            timelineItems=[event(1), event(2, "ReviewRequestRemovedEvent"),
                           {"__typename": "IssueComment", "id": "comment"}, event(3)],
            reviews=[review(commit="a"), review("COMMENTED", id="other",
                                              url=URL + "#pullrequestreview-124")],
            reviewThreads=[dict(id="t", isResolved=False, isOutdated=True),
                           dict(id="s", isResolved=True, isOutdated=False)])
        result = pages.read()
        self.assertEqual(pages.probes, 2)
        history = result["timelineItems"]
        self.assertEqual([e["id"] for e in history["nodes"]], ["1", "2", "3"])
        self.assertEqual(history["totalCount"], 4)
        self.assertTrue(history["complete"])
        result["observed"] = WHEN
        shown = reader.summary(result)
        for part in ("Outstanding requests (2)", "example/data", "reviewer[bot]",
                     "request removed", "different head `" + "a"*40 + "`",
                     "current head `" + "c"*40 + "`", "COMMENTED", "1 of 2",
                     "1 on outdated lines"):
            self.assertIn(part, shown)
        for query in pages.calls:
            self.assertNotIn("body", query)

    def test_unknowns_and_pending_are_preserved(self):
        pages = Pages(reviewRequests=[{"id": "hidden", "requestedReviewer": None}],
                      reviews=[review("PENDING", author=None, commit=None, submittedAt=None)])
        result = pages.read()
        result["observed"] = WHEN
        shown = reader.summary(result)
        for part in ("unknown reviewer", "unknown commit", "not submitted"):
            self.assertIn(part, shown)

    def test_hidden_reviewers_are_distinguished_by_request_id(self):
        requests = [{"id": key, "requestedReviewer": None} for key in ("a", "b")]
        report = Pages(reviewRequests=requests, reviews=[review()]).read()
        self.assertEqual([r["id"] for r in report["reviewRequests"]["nodes"]], ["a", "b"])
        self.assertEqual(report["reviews"]["totalCount"], 1)
        with self.assertRaises(reader.Hold):
            Pages(reviewRequests=[requests[0], requests[0]]).read()

    def test_hidden_timeline_item_marks_request_history_partial(self):
        pages = Pages(reviews=[review("CHANGES_REQUESTED")])

        def hidden(key, pr):
            if key == "timelineItems":
                pr[key]["totalCount"] = 1

        pages.mutate = hidden
        result = pages.read()
        self.assertFalse(result["timelineItems"]["complete"])
        self.assertEqual(result["reviews"]["nodes"][0]["state"], "CHANGES_REQUESTED")
        with patch.object(reader, "read_reviews", return_value=result):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(reader.main([REPO, "7", "--json"]), 2)
            self.assertFalse(json.loads(out.getvalue())["timelineItems"]["complete"])

    def test_no_reviews_is_distinct_from_inaccessible_data(self):
        self.assertEqual(Pages().read()["reviews"]["totalCount"], 0)
        pages = Pages()
        pages.visibility = "PRIVATE"
        with self.assertRaises(reader.Hold):
            pages.read()
        self.assertEqual(len(pages.calls), 1)
        self.assertNotIn("pullRequest(", pages.calls[0])

    def test_changed_target_at_same_head_and_partial_pages_hold(self):
        for change in ("base", "target", "missing", "cursor", "duplicate", "foreign"):
            with self.subTest(change=change):
                pages = Pages(reviews=[review(), review("DISMISSED", id="other",
                                                      url=URL + "#pullrequestreview-124")])

                def mutate(key, pr):
                    if key != "reviews":
                        return
                    page = pr[key]
                    if change == "base" and pages.probes == 2:
                        pr["baseRef"]["target"]["oid"] = "d"*40
                    if change == "target":
                        pr["baseRefName"] = "another"
                    if change == "missing":
                        page["pageInfo"]["hasNextPage"] = False
                    if change == "cursor":
                        page["pageInfo"]["endCursor"] = "1"
                    if change == "duplicate":
                        page["nodes"][0]["id"] = "repeat"
                    if change == "foreign":
                        page["nodes"][0]["url"] = "https://example.org/other"

                pages.mutate = mutate
                with self.assertRaises(reader.Hold):
                    pages.read()

    def test_review_dismissed_between_two_consistent_reads(self):
        pages = Pages(reviews=[review()])

        def dismiss(key, pr):
            if key == "reviews" and pages.probes == 2:
                pr[key]["nodes"][0]["state"] = "DISMISSED"

        pages.mutate = dismiss
        with self.assertRaises(reader.Hold) as raised:
            pages.read()
        self.assertEqual(str(raised.exception), reader.DISAGREEMENT)

    def test_names_cannot_inject_markdown_or_notifications(self):
        pages = Pages(reviews=[review(author=dict(BOT, login="bad`\n@team"))])
        result = pages.read()
        result["observed"] = WHEN
        self.assertNotIn("@team", reader.summary(result))
        self.assertIn("unknown reviewer", reader.summary(result))
