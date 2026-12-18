"""Exercise project observations at the public journal, map and recovery boundaries."""

from datetime import datetime, timedelta, timezone
import json
import unittest

import test_work_map as maps
from test_recovery import task


def ticket(title):
    return dict(
        title=title,
        revision="r1",
        owner="Desk",
        priority="Normal",
        state="active",
        criteria="edition-1",
        approval="mandate-1",
        pulls=[],
    )


def project():
    return dict(
        checked="2026-01-01T00:00:00Z",
        parent="library",
        items={
            "library": ticket("Deliver catalog"),
            "search": ticket("Index donations"),
        },
        bindings={"speed": "search"},
        pending={},
    )


class Tracking(unittest.TestCase):
    setUp = maps.WorkMap.setUp
    save = maps.WorkMap.save
    inspect = maps.WorkMap.inspect
    cli = maps.WorkMap.cli
    change = maps.WorkMap.change
    page = maps.WorkMap.page
    view = maps.WorkMap.view
    adopt = maps.WorkMap.adopt
    record_original = maps.WorkMap.record_original

    def observe(self, **patch):
        current = datetime.now(timezone.utc)
        observation = dict(
            receipt=self.head,
            checked=current.isoformat(),
            valid_until=(current + timedelta(minutes=1)).isoformat(),
            items=self.project["items"],
        )
        observation.update(patch)
        self.live.write_text(json.dumps(observation))
        return ["--tracker", str(self.live)]

    def enroll(self):
        self.spec = self.journal["work_map"] = maps.catalog()
        self.project = self.spec["tracking"] = project()
        self.live = self.root.parent / "fresh.json"
        self.project["items"]["search"].update(
            url="https://example.org/issues/6",
            pulls=[
                dict(
                    url="https://example.org/pull/7",
                    head="a" * 40,
                    base="b" * 40,
                    state="open",
                )
            ],
        )
        self.record_original()
        self.checkpoint.write_text(f"History head {self.head}\n")

    def test_visible_map_joins_issue_to_commits_and_keeps_it_out_of_shared_replay(self):
        self.enroll()
        view = self.view()
        self.assertEqual(view["tracking"], self.project)
        self.assertEqual(
            view["steps"][0]["changes"][0]["ref"],
            view["tracking"]["items"]["search"]["pulls"][0]["head"],
        )
        self.assertNotIn("mandate-1", self.report.read_text())
        self.spec["withheld"] = ["audit-1"]
        self.record_original()
        self.assertNotIn("mandate-1", self.page.read_text())
        self.assertNotIn("issues/6", self.page.read_text())

    def test_tracker_enrollment_cannot_be_silently_removed(self):
        self.enroll()
        self.spec.pop("tracking")
        self.record_original(expected=2)

    def prepare_dependent(self):
        self.enroll()
        self.journal["iterations"].append(
            dict(
                self.journal["iterations"][0],
                id="new",
                parent="catalog-1",
                title="Prepare index",
            )
        )
        self.spec["steps"].append(
            dict(
                id="build",
                branch="books",
                title="Build",
                after=["speed"],
                members=["new"],
            )
        )
        self.project["bindings"]["build"] = "library"
        self.policy["operations"]["build"] = task("new")

    def test_completed_prerequisite_allows_dependents_after_reconciliation(self):
        self.prepare_dependent()
        self.project["items"]["search"]["state"] = "completed"
        self.record_original()
        self.adopt()
        fresh = self.observe()
        self.assertEqual(
            self.inspect(*fresh)["tracking"], dict(holds={}, blocked=["speed"])
        )
        self.assertEqual(self.inspect(*fresh, "--brief", "build")["assignment"], "new")

    def test_hold_propagates_through_empty_branches(self):
        self.prepare_dependent()
        self.spec["branches"].extend(
            [
                dict(id="middle", title="Middle", after=["books"]),
                dict(id="later", title="Later", after=["middle"]),
            ]
        )
        self.spec["steps"][-1].update(branch="later", after=[])
        self.record_original()
        self.adopt()
        self.assertEqual(
            self.inspect(*self.observe())["operations"]["build"], "eligible"
        )
        self.project["items"]["search"]["state"] = "paused"
        self.assertEqual(
            self.inspect(*self.observe())["operations"]["build"], "tracker"
        )

    def test_fresh_observations_block_changed_work_but_leave_other_assignments_eligible(
        self,
    ):
        self.prepare_dependent()
        self.record_original()
        self.adopt()
        self.assertEqual(self.inspect()["operations"]["build"], "tracker")
        self.assertNotEqual(
            self.cli(
                "--claim", "build", "--head", self.head, "--owner", "coordinator"
            ).returncode,
            0,
        )
        for key, value in [
            ("priority", "Low"),
            ("owner", "Elsewhere"),
            ("criteria", "v2"),
            ("approval", "withdrawn"),
            ("revision", "r2"),
            ("state", "completed"),
            ("pulls", []),
        ]:
            items = json.loads(json.dumps(self.project["items"]))
            items["search"][key] = value
            inputs = self.observe(items=items)
            report = self.inspect(*inputs)
            self.assertEqual(
                report["operations"], {"build": "tracker", "read": "eligible"}
            )
            self.assertIn(key, report["tracking"]["holds"]["search"])
            self.assertNotEqual(self.cli(*inputs, "--brief", "build").returncode, 0)
            self.assertNotEqual(
                self.cli(
                    *inputs,
                    "--claim",
                    "build",
                    "--head",
                    self.head,
                    "--owner",
                    "coordinator",
                ).returncode,
                0,
            )
        fresh = self.observe()
        self.assertEqual(self.inspect(*fresh, "--brief", "build")["assignment"], "new")
        self.change(*fresh, "--claim", "build")
        self.assertEqual(self.inspect(*fresh)["operations"]["read"], "tracker")
        self.assertEqual(self.inspect()["pending"], ["build"])

    def test_pending_missing_and_expired_records_fail_closed_but_returns_are_recordable(
        self,
    ):
        self.enroll()
        self.adopt()
        for patch in [
            dict(items={}),
            dict(valid_until="2001-01-01T00:00:00Z"),
            dict(receipt="0" * 64),
        ]:
            args = self.observe(**patch)
            self.assertEqual(self.inspect(*args)["operations"]["read"], "tracker")
            self.assertEqual(self.cli(*args, "--check").returncode, 1)
        self.change(*self.observe(), "--claim", "read")
        self.assertEqual(self.inspect()["operations"]["read"], "tracker")
        self.assertEqual(self.inspect()["pending"], ["read"])
        (self.root / "effect.txt").write_text("sent")
        maps.recovery.Recovery.proof(self)
        self.change("--finish", "read", "ack.json")
        self.assertEqual(self.inspect()["operations"]["read"], "returned")
        self.assertEqual(self.inspect()["pending"], [])

    def test_only_required_publication_holds_an_otherwise_current_parent(self):
        self.enroll()
        self.project["pending"]["library"] = "record-1"
        self.record_original()
        self.adopt()
        self.assertEqual(
            self.inspect(*self.observe())["tracking"]["holds"],
            {"library": ["publication pending"]},
        )
        self.assertEqual(self.inspect(*self.observe())["operations"]["read"], "tracker")
        self.assertNotIn("record-1", self.page.read_text())
        self.assertEqual(self.view()["tracking"]["pending"], {"library": True})
