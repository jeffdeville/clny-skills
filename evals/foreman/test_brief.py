import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from demo_brief import assessed, fixture, work_map


class Brief(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.journal = fixture()
        self.spec = self.journal["work_map"]
        self.brief = self.spec["brief"]

    def view(self, **policy):
        return work_map.project(assessed(self.journal), head="a"*64, root=self.root, policy=policy, stale=[])

    def bind(self):
        self.brief["binding"] = work_map.brief_binding(assessed(self.journal))

    def test_draft_and_dispute(self):
        self.assertTrue(self.view()["brief_pending"])
        self.bind()
        self.assertEqual(self.view()["brief"]["review"]["verdict"], "disputed")
        self.assertNotIn("binding", self.view()["brief"])
        self.brief.pop("review")
        self.assertNotIn("brief", self.view())

    def test_correction_even_after_intermediate_synthesis(self):
        self.bind()
        self.journal["iterations"][-1]["result"] = "Both signs work."
        self.spec["steps"][-1]["what"] = "Two of two passed."
        self.assertTrue(self.view()["brief_pending"])
        self.bind()
        self.brief["decision"] = "Open now."
        self.assertTrue(self.view()["brief_pending"])

    def test_deep_hold_hides_ancestor_and_brief(self):
        self.bind()
        data = self.view(holds=["walk"])
        self.assertNotIn("brief", data)
        self.assertNotIn("Room 3", json.dumps(data))
        self.assertTrue(all(row.get("hidden") for row in data["rows"]))

    def test_evidence_drift(self):
        report = self.root / "trial.json"
        report.write_bytes(b"first")
        self.spec["sources"] = {report.name: hashlib.sha256(report.read_bytes()).hexdigest()}
        self.spec["steps"][-1]["changes"] = [dict(kind="Tool", by="walk", text="Walk", source=report.name)]
        self.bind()
        self.assertIn("brief", self.view())
        report.write_bytes(b"second")
        self.assertNotIn("brief", self.view())

    def test_invalid_claim(self):
        self.brief["claims"][0]["block"] = "unknown"
        with self.assertRaisesRegex(ValueError, "claim"):
            self.view()

    def test_updated_leaf_still_requires_parent_review(self):
        old = assessed(fixture())
        self.journal["iterations"][-1]["result"] = "Both signs work."
        self.spec["steps"][-1]["what"] = "Both passed."
        self.bind()
        new = assessed(json.loads(json.dumps(self.journal)))
        stale = work_map.outdated([dict(snapshot=old), dict(snapshot=new)])
        self.assertEqual(stale, {"hall", "signs", "west"})
        view = work_map.project(new, head="b"*64, root=self.root, policy={}, stale=stale)
        self.assertTrue(view["brief_pending"])
        self.assertNotIn("brief", view)
        for step in self.spec["steps"][:-1]:
            step["reviewed"] = "Second walk"
        fresh = assessed(self.journal)
        self.assertFalse(work_map.outdated([dict(snapshot=r) for r in (old, new, fresh)]))

    def test_discussion_checks_tracker_and_anchor(self):
        from datetime import datetime, timedelta, timezone
        import discuss
        from demo_brief import demo
        from test_tracking import project

        tracking = self.spec["tracking"] = project()
        tracking["items"]["search"]["state"] = "completed"
        tracking["bindings"] = dict.fromkeys((s["id"] for s in self.spec["steps"]), "search")
        records = self.root / "records"
        demo(records, self.journal)
        head = (records / "checkpoint.md").read_text().split()[-1]
        now = datetime.now(timezone.utc)
        observed = self.root / "observation.json"
        observed.write_text(json.dumps(dict(receipt=head, checked=now.isoformat(),
                                            valid_until=(now + timedelta(minutes=1)).isoformat(),
                                            items=tracking["items"])))
        result = discuss.resolve(records, head, head, "walk", observed)
        self.assertEqual(result["assignments"][0]["role"], "Independent observer")
        self.assertEqual([lead["id"] for lead in result["leads"]], ["west", "signs", "hall", "release"])
        with self.assertRaises(ValueError):
            discuss.resolve(records, head, head, "walk")
        with self.assertRaises(ValueError):
            discuss.resolve(records, head, "0"*64, "walk", observed)
