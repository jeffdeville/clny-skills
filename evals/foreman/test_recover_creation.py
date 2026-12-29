"""Interrupt synthetic issue publication and resume from files and independent destination reads."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evals.brood.recover_creation import Hold, Intent, prepare, reconcile
from evals.foreman.test_issue_contract import issue, link


WORK = Intent(
    reference="record-4",
    repository="library",
    creator="editor",
    path=["root"],
    criteria="v2",
    title="Check index",
    project="board",
    status="Todo",
)


class Tracker:
    """Model committed effects separately from replies. A repeated create really adds a duplicate."""

    def __init__(self):
        self.rows = dict(root=dict(issue("root"), reference=None))
        self.items = []
        self.effects = []
        self.grant = WORK
        self.allowed = {"create", "add", "set"}
        self.complete = self.items_complete = True
        self.interrupt = lambda effect: None
        self.insert("other", "record-40")

    def insert(self, key, reference):
        self.rows[key] = dict(
            issue(key, "root"),
            reference=reference,
            creator="editor",
            title="Check index",
            criteria="v2",
            body="Original",
        )
        children = self.rows["root"]["subIssues"]
        children["nodes"].append(link(key))
        children["totalCount"] += 1

    def read(self):
        if self.complete is None:
            raise PermissionError("issue read denied")
        return dict(
            repository="library",
            complete=self.complete,
            issues=deepcopy(self.rows),
            inventory={key: link(key)["url"] for key in self.rows},
            project="board",
            items=deepcopy(self.items),
            items_complete=self.items_complete,
        )

    def authorized(self, intent, effect):
        return intent == self.grant and effect in self.allowed

    def apply(self, effect, intent, *, issue, item):
        self.effects.append(effect)
        if effect == "create":
            # Parent stored, requested Project membership absent on readback.
            self.insert(f"new-{len(self.rows)}", intent.reference)
        elif effect == "add":
            self.items.append(
                dict(id=f"entry-{len(self.items)}", content=issue, status=None)
            )
        elif effect == "set":
            next(i for i in self.items if i["id"] == item)["status"] = intent.status
        else:
            raise AssertionError(effect)
        self.interrupt(effect)


def lose_reply(effect):
    raise TimeoutError(effect)


class Recovery(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name) / "handoff"
        prepare(self.folder, WORK)
        self.tracker = Tracker()

    def resume(self):
        return reconcile(self.folder, self.tracker)

    def test_lost_reply_at_each_effect_replacement_reuses_one_issue_and_one_item(self):
        self.tracker.interrupt = lose_reply
        for effect in ("create", "add", "set"):
            with self.assertRaisesRegex(TimeoutError, effect):
                self.resume()
            receipt = json.loads((self.folder / "receipt.json").read_text())
            self.assertEqual(receipt["pending"], effect)
            self.tracker.rows["new-2"]["body"] = "Human correction"
        final = self.resume()
        self.assertIsNone(final["pending"])
        self.assertEqual(
            (final["issue"], final["item"], final["status"]),
            ("new-2", "entry-0", "Todo"),
        )
        self.assertEqual(final, self.resume())
        self.assertEqual(self.tracker.effects, ["create", "add", "set"])
        self.assertEqual(
            self.tracker.items, [dict(id="entry-0", content="new-2", status="Todo")]
        )
        self.assertEqual(len(self.tracker.rows), 3)
        self.assertEqual(
            self.tracker.rows["root"]["subIssues"]["nodes"],
            [link("other"), link("new-2")],
        )
        for key in ("other", "new-2"):
            self.assertEqual(self.tracker.rows[key]["title"], WORK.title)
            self.assertEqual(self.tracker.rows[key]["parent"], link("root"))
        self.assertEqual(self.tracker.rows["new-2"]["body"], "Human correction")

    def test_existing_reference_is_reused_and_ambiguous_or_changed_matches_hold(self):
        self.tracker.insert("existing", WORK.reference)
        self.tracker.insert("duplicate", WORK.reference)
        with self.assertRaisesRegex(Hold, "ambiguous"):
            self.resume()
        self.tracker.rows["duplicate"]["reference"] = "other"
        self.tracker.rows["existing"]["criteria"] = "v3"
        with self.assertRaisesRegex(Hold, "differs"):
            self.resume()
        self.tracker.rows["existing"]["criteria"] = "v2"
        self.assertEqual(self.resume()["issue"], "existing")
        self.assertEqual(self.tracker.effects, ["add", "set"])

    def test_missing_marker_after_uncertain_create_never_triggers_a_second_create(self):
        self.tracker.interrupt = lose_reply
        with self.assertRaises(TimeoutError):
            self.resume()
        self.tracker.rows["new-2"]["reference"] = None
        with self.assertRaisesRegex(Hold, "uncertain create"):
            self.resume()
        self.assertEqual(self.tracker.effects, ["create"])

    def test_denied_or_partial_reads_do_not_prove_absence(self):
        self.tracker.complete = None
        with self.assertRaisesRegex(PermissionError, "denied"):
            self.resume()
        self.tracker.complete = False
        with self.assertRaisesRegex(Hold, "incomplete"):
            self.resume()
        self.tracker.complete = True
        self.tracker.items_complete = False
        with self.assertRaisesRegex(Hold, "incomplete membership"):
            self.resume()
        self.assertEqual(self.tracker.effects, [])

    def test_recheck_authority_after_lost_create_and_normal_board_reply(self):
        self.tracker.interrupt = lose_reply
        with self.assertRaises(TimeoutError):
            self.resume()
        self.tracker.allowed.remove("add")
        with self.assertRaisesRegex(Hold, "authority"):
            self.resume()
        self.assertEqual(self.tracker.effects, ["create"])
        self.tracker.allowed.add("add")
        self.tracker.interrupt = lambda effect: self.tracker.allowed.remove("set")
        with self.assertRaisesRegex(Hold, "authority"):
            self.resume()
        self.assertEqual(self.tracker.effects, ["create", "add"])
        self.tracker.items.clear()
        self.tracker.allowed.add("set")
        with self.assertRaisesRegex(Hold, "membership missing"):
            self.resume()

    def test_recheck_project_read_and_human_status_after_lost_board_reply(self):
        def interrupt(effect):
            if effect == "add":
                lose_reply(effect)

        self.tracker.interrupt = interrupt
        with self.assertRaises(TimeoutError):
            self.resume()
        self.tracker.items_complete = False
        with self.assertRaisesRegex(Hold, "incomplete"):
            self.resume()
        self.tracker.items_complete = True
        self.tracker.allowed.remove("set")
        with self.assertRaisesRegex(Hold, "authority"):
            self.resume()
        self.tracker.allowed.add("set")
        self.tracker.items[0]["status"] = "In Progress"
        with self.assertRaisesRegex(Hold, "status changed"):
            self.resume()
        self.tracker.items[0]["status"] = "Todo"
        self.assertEqual(self.resume()["status"], "Todo")
        self.assertEqual(self.tracker.effects, ["create", "add"])

    def test_verified_status_and_membership_removals_are_preserved(self):
        self.resume()
        self.tracker.items[0]["status"] = None
        with self.assertRaisesRegex(Hold, "status changed"):
            self.resume()
        self.tracker.items.clear()
        with self.assertRaisesRegex(Hold, "membership missing"):
            self.resume()
        self.assertEqual(self.tracker.effects, ["create", "add", "set"])

    def test_missing_reciprocal_link_after_create_blocks_board_repair(self):
        self.tracker.interrupt = lose_reply
        with self.assertRaises(TimeoutError):
            self.resume()
        children = self.tracker.rows["root"]["subIssues"]
        children["nodes"].pop()
        children["totalCount"] -= 1
        with self.assertRaisesRegex(Hold, "hierarchy"):
            self.resume()
        self.assertEqual(self.tracker.effects, ["create"])

    def test_lost_receipt_or_mismatched_intent_cannot_reset_an_attempt(self):
        self.tracker.interrupt = lose_reply
        with self.assertRaises(TimeoutError):
            self.resume()
        with self.assertRaises(FileExistsError):
            prepare(self.folder, WORK)
        path = self.folder / "intent.json"
        intent = json.loads(path.read_text())
        intent["reference"] = "new reference"
        path.write_text(json.dumps(intent))
        with self.assertRaisesRegex(Hold, "intent changed"):
            self.resume()
        (self.folder / "receipt.json").unlink()
        with self.assertRaises(FileNotFoundError):
            self.resume()
        self.assertEqual(self.tracker.effects, ["create"])

    def test_reference_moved_to_existing_sibling_after_lost_create_cannot_target_it(
        self,
    ):
        self.tracker.interrupt = lose_reply
        with self.assertRaisesRegex(TimeoutError, "create"):
            self.resume()
        self.tracker.interrupt = lambda effect: None
        self.tracker.rows["new-2"]["reference"] = None
        self.tracker.rows["other"]["reference"] = WORK.reference
        with self.assertRaisesRegex(Hold, "issue identity"):
            self.resume()
        self.assertEqual(self.tracker.effects, ["create"])
        self.assertEqual(self.tracker.items, [])

    def test_reference_moved_to_another_new_child_after_lost_create_is_ambiguous(self):
        self.tracker.interrupt = lose_reply
        with self.assertRaisesRegex(TimeoutError, "create"):
            self.resume()
        self.tracker.interrupt = lambda effect: None
        self.tracker.rows["new-2"]["reference"] = None
        self.tracker.insert("later", WORK.reference)
        with self.assertRaisesRegex(Hold, "issue identity"):
            self.resume()
        self.assertEqual(self.tracker.effects, ["create"])
        self.assertEqual(self.tracker.items, [])

    def test_duplicate_item_id_across_issues_never_updates_another_status(self):
        self.tracker.insert("existing", WORK.reference)
        self.tracker.items = [
            dict(id="entry-1", content="other", status="Done"),
            dict(id="entry-1", content="existing", status=None),
        ]
        before = deepcopy(self.tracker.items)
        with self.assertRaisesRegex(Hold, "ambiguous membership"):
            self.resume()
        self.assertEqual(self.tracker.items, before)
        self.assertEqual(self.tracker.effects, [])

    def test_reassigned_old_item_cannot_satisfy_a_lost_add(self):
        self.tracker.insert("existing", WORK.reference)
        self.tracker.items = [dict(id="older", content="other", status="Done")]
        self.tracker.interrupt = lose_reply
        with self.assertRaisesRegex(TimeoutError, "add"):
            self.resume()
        self.tracker.interrupt = lambda effect: None
        self.tracker.items = [dict(id="older", content="existing", status=None)]
        with self.assertRaisesRegex(Hold, "item identity"):
            self.resume()
        self.assertEqual(self.tracker.effects, ["add"])
        self.assertIsNone(self.tracker.items[0]["status"])
