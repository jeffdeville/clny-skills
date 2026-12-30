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
        self.page_size = 1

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
            end = min(start + self.page_size, len(items))
            info = dict(hasNextPage=end < len(items),
                        endCursor=str(end) if items else None)
            pr[key] = dict(totalCount=len(items), nodes=deepcopy(items[start:end]),
                           pageInfo=info)
            if key == "timelineItems":
                pr[key].update(filteredCount=len(items) - start, pageCount=end - start)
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
                pr[key].update(totalCount=1, filteredCount=1, pageCount=1)

        pages.mutate = hidden
        result = pages.read()
        self.assertFalse(result["timelineItems"]["complete"])
        self.assertFalse(result["timelineItems"]["visibleComplete"])
        self.assertEqual(result["timelineItems"]["filteredCount"], 1)
        self.assertEqual(result["timelineItems"]["visibleCount"], 0)
        result["observed"] = WHEN
        self.assertIn("0 actual, 1 expected visible, 1 overall", reader.summary(result))
        self.assertEqual(result["reviews"]["nodes"][0]["state"], "CHANGES_REQUESTED")
        with patch.object(reader, "read_reviews", return_value=result):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(reader.main([REPO, "7", "--json"]), 2)
            self.assertFalse(json.loads(out.getvalue())["timelineItems"]["complete"])

    def test_counts_are_selected_only_on_unfiltered_timeline(self):
        pages = Pages()
        pages.read()
        for query in pages.calls:
            timeline = "timelineItems(" in query
            self.assertEqual("filteredCount" in query, timeline)
            self.assertEqual("pageCount" in query, timeline)
            self.assertNotIn("itemTypes", query)
            self.assertNotIn("body", query)
            self.assertNotIn("mutation", query)

    def test_eight_overall_seven_visible_is_success_with_history_warning(self):
        for size in (3, 100):
            with self.subTest(page_size=size):
                pages = Pages(timelineItems=[event(i) for i in range(7)],
                              reviews=[review()],
                              reviewThreads=[dict(id="t", isResolved=True, isOutdated=False)])
                pages.page_size = size
                evidence = []

                def gap(key, pr):
                    if key == "timelineItems":
                        page = pr[key]
                        page["totalCount"] = 8
                        evidence.append((page["filteredCount"], page["pageCount"]))

                pages.mutate = gap
                result = pages.read()
                expected = [(7, 3), (4, 3), (1, 1)] if size == 3 else [(7, 7)]
                self.assertEqual(evidence, expected * 2)
                history = result["timelineItems"]
                self.assertFalse(history["complete"])
                self.assertTrue(history["visibleComplete"])
                self.assertEqual(history["filteredCount"], 7)
                self.assertEqual(history["visibleCount"], 7)
                self.assertEqual(result["reviews"]["totalCount"], 1)
                self.assertEqual(result["reviewThreads"]["totalCount"], 1)
                for flags in ([], ["--json"]):
                    out = io.StringIO()
                    with patch.object(reader, "read_reviews", return_value=deepcopy(result)):
                        with contextlib.redirect_stdout(out):
                            self.assertEqual(reader.main([REPO, "7"] + flags), 0)
                    if flags:
                        report = json.loads(out.getvalue())
                        self.assertFalse(report["timelineItems"]["complete"])
                        self.assertTrue(report["timelineItems"]["visibleComplete"])
                        self.assertEqual(report["timelineItems"]["filteredCount"], 7)
                        self.assertNotIn("_countEvidence", report["timelineItems"])
                    else:
                        self.assertIn("Incomplete request history", out.getvalue())
                        self.assertIn("7 actual, 7 expected visible, 8 overall", out.getvalue())
                        self.assertIn("Provider and merge eligibility unchecked", out.getvalue())

    def test_zero_visible_positive_total_is_success_with_warning(self):
        pages = Pages(reviews=[review()])

        def gap(key, pr):
            if key == "timelineItems":
                pr[key]["totalCount"] = 8

        pages.mutate = gap
        result = pages.read()
        history = result["timelineItems"]
        self.assertTrue(history["visibleComplete"])
        self.assertFalse(history["complete"])
        self.assertEqual(history["filteredCount"], 0)
        out = io.StringIO()
        with patch.object(reader, "read_reviews", return_value=result):
            with contextlib.redirect_stdout(out):
                self.assertEqual(reader.main([REPO, "7"]), 0)
        self.assertIn("Incomplete request history", out.getvalue())
        self.assertIn("0 actual, 0 expected visible, 8 overall", out.getvalue())

    def test_terminal_visible_shortages_keep_other_lists(self):
        for sliced in (0, 1):
            with self.subTest(pageCount=sliced):
                pages = Pages(reviews=[review()],
                              reviewRequests=[dict(id="r", requestedReviewer=TEAM)],
                              reviewThreads=[dict(id="t", isResolved=False, isOutdated=False)])

                def shortage(key, pr):
                    if key == "timelineItems":
                        pr[key].update(totalCount=8, filteredCount=1, pageCount=sliced)

                pages.mutate = shortage
                result = pages.read()
                self.assertFalse(result["timelineItems"]["visibleComplete"])
                for key in ("reviews", "reviewRequests", "reviewThreads"):
                    self.assertEqual(len(result[key]["nodes"]), 1)
                for flags in ([], ["--json"]):
                    out = io.StringIO()
                    with patch.object(reader, "read_reviews", return_value=deepcopy(result)):
                        with contextlib.redirect_stdout(out):
                            self.assertEqual(reader.main([REPO, "7"] + flags), 2)
                    if flags:
                        self.assertFalse(json.loads(out.getvalue())["timelineItems"]["visibleComplete"])
                    else:
                        self.assertIn("0 actual, 1 expected visible, 8 overall", out.getvalue())

    def test_malformed_timeline_counts_exit_one(self):
        cases = [(field, value) for field in ("totalCount", "filteredCount", "pageCount")
                 for value in (True, -1, 1.0, "1", None)]
        cases += [("filteredCount", 2), ("pageCount", 2), ("pageCount", 101),
                  ("pageCount", 0)]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                pages = Pages(timelineItems=[event(1)])

                def malformed(key, pr):
                    if key == "timelineItems":
                        pr[key][field] = value

                pages.mutate = malformed
                real_read_reviews = reader.read_reviews
                with patch.object(reader, "read_reviews",
                                  side_effect=lambda repository, number: real_read_reviews(
                                      repository, number, fetch=pages)):
                    with contextlib.redirect_stderr(io.StringIO()):
                        self.assertEqual(reader.main([REPO, "7", "--json"]), 1)

    def test_later_page_count_drift_in_either_read_is_rejected(self):
        for read_number in (1, 2):
            for field in ("totalCount", "filteredCount"):
                with self.subTest(read=read_number, field=field):
                    pages = Pages(timelineItems=[event(i) for i in range(7)])
                    pages.page_size = 3

                    def drift(key, pr):
                        if key == "timelineItems":
                            page = pr[key]
                            page["totalCount"] = 8
                            if pages.probes == read_number and page["pageInfo"]["endCursor"] == "6":
                                page[field] += 1

                    pages.mutate = drift
                    with self.assertRaises(reader.Hold):
                        pages.read()

    def test_changed_page_count_evidence_between_reads_is_rejected(self):
        pages = Pages(timelineItems=[event(1)])

        def drift(key, pr):
            if key == "timelineItems":
                pr[key].update(totalCount=2, filteredCount=2,
                               pageCount=pages.probes)

        pages.mutate = drift
        with self.assertRaises(reader.Hold) as raised:
            pages.read()
        self.assertEqual(str(raised.exception), reader.DISAGREEMENT)

    def test_invalid_timeline_cursor_and_next_page_are_rejected(self):
        for change in ("repeated", "missing", "next"):
            with self.subTest(change=change):
                pages = Pages(timelineItems=[event(1), event(2)])

                def invalid(key, pr):
                    if key == "timelineItems":
                        info = pr[key]["pageInfo"]
                        if change == "repeated":
                            info["endCursor"] = "1"
                        elif change == "missing":
                            info["endCursor"] = None
                        else:
                            info["hasNextPage"] = True

                pages.mutate = invalid
                with self.assertRaises(reader.Hold):
                    pages.read()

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
