"""Exercise summaries without a GitHub login or private execution records."""

from copy import deepcopy
import json
from pathlib import Path
import unittest

from evals.brood.issue_summaries import (
    INVENTORY,
    ROOT,
    fingerprint,
    review_key,
    summarize,
)


def note(row, number):
    return dict(
        databaseId=number,
        url=f"{row['url']}#issuecomment-{number}",
        body="never copy pending text",
        updatedAt="2026-12-01T12:00:00Z",
        isMinimized=False,
    )


def reference(row):
    return {"id": row["id"], "url": row["url"]}


def link(child, parent):
    child["parent"] = reference(parent)
    group = parent["subIssues"]
    group["nodes"].append(reference(child))
    group["totalCount"] += 1


def review(row):
    notes = row["comments"]["nodes"]
    return dict(
        count=len(notes),
        updated=row["updatedAt"],
        digest=review_key(row, notes),
        summary=dict(stage="Failed check", limit="unresolved", next="retry?"),
    )


class ReadingView(unittest.TestCase):
    def setUp(self):
        rows = {}
        for alias, url in INVENTORY.items():
            empty = dict(totalCount=0, pageInfo=dict(hasNextPage=False), nodes=[])
            rows[alias] = dict(
                id=ROOT if alias == "i65" else alias,
                url=url,
                title="public title",
                state="OPEN",
                parent=None,
                body="never copy pending text",
                updatedAt="2026-12-01T12:00:00Z",
                subIssues=deepcopy(empty),
                comments=deepcopy(empty),
            )
        self.root, self.lead, self.leaf = (rows[k] for k in ("i65", "i66", "i70"))
        for row in list(rows.values())[1:]:
            link(row, self.lead if row is self.leaf else self.root)
        notes = [note(self.root, n) for n in (1, 2, 3)]
        self.root["comments"].update(totalCount=3, nodes=notes)
        self.reviews = dict(
            issues={row["id"]: review(row) for row in rows.values()},
            decisions=[
                dict(id=n["databaseId"], digest=fingerprint(n), text=text)
                for n, text in zip(notes, ("plan", "launch", "amendment"))
            ],
        )
        self.reply = dict(data=dict(repository=dict(visibility="PUBLIC", **rows)))

    def read(self):
        view = summarize(self.reply, self.reviews)
        self.assertNotIn("never copy pending text", json.dumps(view))
        return view

    def test_new_report_leaves_decisions_visible_but_marks_scope_for_review(self):
        self.root["comments"]["nodes"].append(note(self.root, 4))
        self.root["comments"]["totalCount"] += 1
        view = self.read()
        self.assertEqual(view["decisions"][-1]["text"], "amendment")
        self.assertTrue(view["records"][ROOT]["latest"].endswith("issuecomment-4"))
        self.assertTrue(view["records"]["i70"]["check_scope"])

    def test_owner_edit_never_reinstates_superseded_instruction(self):
        self.root["comments"]["nodes"][-1]["body"] = "new owner wording"
        view = self.read()
        self.assertEqual(view["decisions"], [])
        self.assertNotIn("review", view["records"][ROOT])
        self.assertEqual(self.read()["records"], view["records"])

    def test_historical_branch_cannot_replace_missing_owner_decision(self):
        path = Path(__file__).parents[1] / "brood" / "reviewed.json"
        records = json.loads(path.read_text())
        setup = next(
            item
            for item in records["issues"].values()
            if item["summary"]["role"] == "Orchestration lead"
            and item["summary"]["stage"] == "Reported"
        )
        self.reviews["issues"]["i66"]["summary"] = setup["summary"]
        self.root["comments"]["nodes"][-1]["isMinimized"] = True
        view = self.read()
        self.assertFalse(view["decisions"])
        self.assertTrue(view["records"]["i66"]["check_scope"])
        self.assertNotIn("superseded", json.dumps(view["records"]["i66"]))

    def test_earlier_supporting_reports_remain_linked(self):
        self.assertEqual(
            self.read()["records"][ROOT]["sources"],
            [self.root["url"]] + [n["url"] for n in self.root["comments"]["nodes"]],
        )

    def test_private_or_minimized_source(self):
        self.root["comments"]["nodes"][1]["isMinimized"] = True
        view = self.read()
        self.assertFalse(view["decisions"])
        self.assertNotIn("title", view["records"][ROOT])
        self.reply["data"]["repository"]["visibility"] = "PRIVATE"
        with self.assertRaises(ValueError):
            self.read()

    def test_denied_child_does_not_imply_parent_completion(self):
        self.reply["errors"] = [dict(type="FORBIDDEN", path=["repository", "i70"])]
        view = self.read()
        self.assertTrue(view["incomplete"])
        self.assertGreater(view["records"][ROOT]["unresolved"], 0)
        self.assertNotIn("i70", view["records"])
        self.assertEqual(view["records"]["i66"]["path"], [ROOT, "i66"])

    def test_changed_child_and_incomplete_page_roll_up(self):
        self.leaf["updatedAt"] = "2026-12-02T12:00:00Z"
        self.leaf["comments"]["pageInfo"]["hasNextPage"] = True
        view = self.read()
        for key in (ROOT, "i66"):
            self.assertEqual(view["records"][key]["latest_change"], "i70")
            self.assertEqual(view["records"][key]["unresolved"], 1)
        self.assertNotIn("review", view["records"]["i70"])

    def test_move_updates_both_branches_without_annotations(self):
        self.lead["subIssues"].update(nodes=[], totalCount=0)
        link(self.leaf, self.reply["data"]["repository"]["i67"])
        view = self.read()["records"]
        self.assertEqual(view["i66"]["children"], [])
        self.assertEqual(view["i67"]["children"], ["i70"])
        self.assertNotIn("review", view["i70"])
        self.reviews["issues"].clear()
        self.assertEqual(self.read()["records"]["i70"]["path"], [ROOT, "i67", "i70"])

    def test_closed_children_do_not_accept_parent_and_reopening_invalidates_review(
        self,
    ):
        self.leaf["state"] = "CLOSED"
        self.reviews["issues"]["i70"] = review(self.leaf)
        lead = self.read()["records"]["i66"]
        self.assertEqual(lead["closed"], lead["descendants"])
        self.assertEqual(lead["review"]["stage"], "Failed check")
        self.leaf["state"] = "OPEN"
        view = self.read()["records"]
        self.assertNotIn("review", view["i70"])
        self.assertEqual(view["i66"]["closed"], 0)
