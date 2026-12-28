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

    def add_catchup_fields(self):
        self.brief["mandate"] = "Verify both entrance signs before opening the hall."
        self.brief["reversibility"] = dict(
            status="flagged", note="Preview updated; physical sign reprint pending."
        )
        self.brief["forks"] = [
            dict(
                id="west-sign-fix",
                block="walk",
                question="Hold opening until the west sign is reprinted?",
                context="The digital preview shows Room 4 while the corridor sign still reads Room 3.",
                option_a="Hold doors until the printed sign is replaced and walked.",
                option_b="Open on schedule with a staff member stationed at the west door.",
                flip_condition="Delaying doors costs more than staffing the west entrance.",
                rework_cost="15 minutes to assign a host.",
                agent_choice="A",
                agent_rationale="Holding prevents unescorted guests from reaching the wrong room.",
            )
        ]
        self.brief["blind_spots"] = [
            dict(
                block="walk",
                kind="substitute",
                blast_radius="high",
                gap="Automated check verified the preview screen, not the printed corridor sign.",
                cheapest_check="Walk the west entrance after mounting the new sign.",
            )
        ]
        self.brief["folded_count"] = 2

    def test_catchup_brief_validation_binding_and_holds(self):
        self.add_catchup_fields()
        self.bind()
        projected = self.view()
        self.assertEqual(projected["brief"]["mandate"], self.brief["mandate"])
        self.assertEqual(projected["brief"]["reversibility"]["status"], "flagged")
        self.assertEqual(projected["brief"]["forks"][0]["id"], "west-sign-fix")
        self.assertEqual(projected["brief"]["blind_spots"][0]["kind"], "substitute")
        self.assertEqual(projected["brief"]["folded_count"], 2)

        self.brief["forks"][0]["option_a"] = "Changed wording after binding."
        self.assertTrue(self.view()["brief_pending"])
        self.bind()
        self.brief["blind_spots"][0]["gap"] = "Changed gap after binding."
        self.assertTrue(self.view()["brief_pending"])
        self.bind()
        held = self.view(holds=["walk"])
        self.assertNotIn("brief", held)
        self.assertNotIn("west-sign-fix", json.dumps(held))
        self.assertNotIn("printed corridor sign", json.dumps(held))

    def test_catchup_brief_rejects_invalid_fields(self):
        self.add_catchup_fields()
        high_spot = self.brief["blind_spots"][0]
        low_spot = dict(high_spot, blast_radius="low")
        five_forks = [dict(self.brief["forks"][0], id=f"f-{i}") for i in range(5)]
        six_spots = [dict(high_spot, gap=f"gap-{i}") for i in range(6)]
        cases = [
            ("mandate", "   "),
            ("reversibility", dict(status="unknown", note="bad")),
            ("reversibility", dict(status="flagged", note="ok", extra="nope")),
            ("forks", []),
            ("forks", five_forks),
            ("forks", [dict(self.brief["forks"][0], agent_choice="C")]),
            ("forks", [dict(self.brief["forks"][0], block="missing")]),
            ("forks", [dict(self.brief["forks"][0], extra="nope")]),
            ("forks", [self.brief["forks"][0], self.brief["forks"][0]]),
            ("blind_spots", []),
            ("blind_spots", six_spots),
            ("blind_spots", [low_spot, high_spot]),
            ("blind_spots", [dict(high_spot, kind="guess")]),
            ("blind_spots", [dict(high_spot, blast_radius="critical")]),
            ("blind_spots", [dict(high_spot, block="missing")]),
            ("blind_spots", [dict(high_spot, extra="nope")]),
            ("folded_count", -1),
            ("folded_count", True),
            ("folded_count", False),
            ("folded_count", 1.5),
        ]
        for key, bad_value in cases:
            with self.subTest(key=key, bad_value=bad_value):
                saved = self.brief[key]
                self.brief[key] = bad_value
                with self.assertRaises(ValueError):
                    self.view()
                self.brief[key] = saved
        self.brief["folded_count"] = 0
        self.bind()
        self.assertEqual(self.view()["brief"]["folded_count"], 0)

    def test_discussion_resolves_fork_and_blind_spot(self):
        import discuss
        from demo_brief import demo

        self.add_catchup_fields()
        records = self.root / "records"
        demo(records, self.journal)
        head = (records / "checkpoint.md").read_text().split()[-1]
        # Default (unrevealed) withholds fork answer fields and brief review independently.
        fork_res = discuss.resolve(records, head, head, "walk", fork_id="west-sign-fix")
        self.assertEqual(fork_res["fork"]["id"], "west-sign-fix")
        self.assertTrue(fork_res["fork_withheld"])
        self.assertTrue(fork_res["verdict_withheld"])
        self.assertNotIn("claim", fork_res)
        self.assertNotIn("review", fork_res)
        for hidden_key in ("agent_choice", "agent_rationale", "flip_condition", "rework_cost"):
            self.assertNotIn(hidden_key, fork_res["fork"])
        # Revealing just the picked fork returns choice/rationale/rework while keeping brief review withheld.
        fork_only = discuss.resolve(
            records, head, head, "walk", fork_id="west-sign-fix", reveal_fork=True
        )
        self.assertNotIn("fork_withheld", fork_only)
        self.assertTrue(fork_only["verdict_withheld"])
        self.assertNotIn("review", fork_only)
        self.assertEqual(fork_only["fork"]["agent_choice"], "A")
        self.assertIn("flip_condition", fork_only["fork"])
        # Revealing both fork and brief review returns the full fork and review.
        revealed_fork = discuss.resolve(
            records, head, head, "walk", fork_id="west-sign-fix", reveal_fork=True, reveal_review=True
        )
        self.assertNotIn("fork_withheld", revealed_fork)
        self.assertNotIn("verdict_withheld", revealed_fork)
        self.assertEqual(revealed_fork["fork"]["agent_choice"], "A")
        self.assertEqual(revealed_fork["review"]["verdict"], "disputed")
        spot_res = discuss.resolve(records, head, head, "walk", blind_spot_index=0)
        self.assertEqual(spot_res["blind_spot"]["kind"], "substitute")
        self.assertNotIn("fork_withheld", spot_res)
        self.assertTrue(spot_res["verdict_withheld"])
        self.assertNotIn("review", spot_res)
        self.assertNotIn("claim", spot_res)
        revealed_spot = discuss.resolve(
            records, head, head, "walk", blind_spot_index=0, reveal_review=True
        )
        self.assertNotIn("verdict_withheld", revealed_spot)
        self.assertEqual(revealed_spot["review"]["verdict"], "disputed")
        with self.assertRaises(ValueError):
            discuss.resolve(records, head, head, "west", fork_id="west-sign-fix")
        with self.assertRaises(ValueError):
            discuss.resolve(records, head, head, "walk", fork_id="missing")
        with self.assertRaises(ValueError):
            discuss.resolve(records, head, head, "walk", blind_spot_index=5)
        with self.assertRaises(ValueError):
            discuss.resolve(records, head, head, "walk", blind_spot_index=-1)
        with self.assertRaises(ValueError):
            discuss.resolve(records, head, head, "walk", blind_spot_index=True)
        with self.assertRaises(ValueError):
            discuss.resolve(records, head, head, "walk", fork_id="west-sign-fix", blind_spot_index=0)

