"""Check the phone disclosure and project list with synthetic work map projections."""

import json
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/clny-deliver-outcome"))
import mobile


class PhoneBrief(unittest.TestCase):
    def setUp(self):
        self.brief = dict(
            promise="Count donations", change="Counted six books", risk="One duplicate",
            owner="Sam", next="Check identifiers", decision="Keep both copies?",
            claims=[dict(block="books", text="Six donations")],
            review=dict(by="Pat", verdict="supported", challenge="Checked the register"),
        )
        self.view = dict(
            title="Library", at="2026-12-21", head="a" * 64, issues=0, revisions=[],
            branches=[dict(id="desk", title="Desk")],
            steps=[dict(id="books", branch="desk", members=["return"])],
            rows=[dict(id="return", parent=None, end="2026-12-20", evidence=[], findings=[])],
        )

    def listed_state(self, data):
        run = SimpleNamespace(project="catalog", name="Library")
        with patch.object(mobile, "read_map", return_value=data):
            return mobile.summary("demo", run, None)["state"]

    def test_reviewed_brief_excludes_local_bindings_at_every_level(self):
        brief = dict(self.brief, digest="private", review=dict(self.brief["review"], digest="private"),
                     claims=[dict(self.brief["claims"][0], source="private")])
        data = mobile.phone_view(dict(self.view, brief=brief), "r1")
        self.assertEqual(data.get("brief"), self.brief)
        self.assertEqual(self.listed_state(data), "Completed")

    def test_pending_and_disputed_briefs_keep_closed_runs_in_review(self):
        self.assertEqual(self.listed_state(mobile.phone_view(self.view, "r1")), "Completed")
        self.view["brief"] = self.brief
        self.brief["review"]["verdict"] = "disputed"
        disputed = mobile.phone_view(self.view, "r1")
        self.assertEqual(self.listed_state(disputed), "Review needed")
        self.assertEqual(disputed["brief"]["review"], self.brief["review"])
        pending = mobile.phone_view(dict(self.view, brief_pending=True), "r1")
        self.assertNotIn("brief", pending)
        self.assertTrue(pending["brief_pending"])
        self.assertEqual(self.listed_state(pending), "Review needed")

    def test_unrelated_withheld_assignment_hides_the_entire_brief(self):
        self.view["rows"].append(dict(id="other", hidden=True))
        for pending in (False, True):
            data = mobile.phone_view(dict(self.view, brief=self.brief, brief_pending=pending), "r1")
            self.assertNotIn("brief", json.dumps(data))
            self.assertEqual(self.listed_state(data), "Restricted")
