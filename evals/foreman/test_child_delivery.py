"""Check the transfer from pinned assignments to a real parent decision store."""

from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from scripts.assignment_admission import Grant
from scripts.child_delivery import Batch, Delivery, Expected, Window, match, wake
from scripts.parent_returns import Decision, Hold, ParentReturns, Scope


def pair(issue):
    name = str(issue)
    grant = Grant(project="sample", run="day", path=((1, "a"), (2, "b"), (issue, "c")),
                  worker="worker-" + name, attempt="job-" + name, packet="packet-" + name)
    body = json.dumps(dict(issue=issue, action="continue", evidence="found a late reply",
                           contrary="no cost record", reason="one receipt", remaining="price",
                           reversal="another response", next_step="check receipt"))
    result = Expected(grant=grant, sender="agent-" + name, attempt=2, ordinal=1, body=body,
                      cost="unknown", completed="2026-12-30T03:00:00Z")
    delivery = Delivery(recipient="parent", sender=result.sender, body=body, notice="id-" + name)
    return result, delivery


class ChildDelivery(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name).resolve() / "lead.db"
        self.scope = Scope(project="sample", run="day", path=(1, 2), mode="research", revision="b")
        self.store = ParentReturns.create(self.path, self.scope)
        self.first, self.one = pair(3)
        self.second, self.two = pair(4)
        self.batch = Batch(scope=self.scope, lineage=((1, "a"), (2, "b")), recipient="parent",
                           expected=(self.second, self.first))
        self.calls = []

    def decide(self, fresh, prior):
        self.calls.append(tuple(item.child for item in fresh))
        return Decision(action="combine", reason="both observations apply",
                        notices=tuple(item.notice for item in fresh),
                        obligations="price", follow_up="compare with receipt")

    def send(self, *deliveries, batch=None, authorized=None, decide=None):
        request = self.batch if batch is None else batch
        return wake(store=self.store, batch=request, deliveries=deliveries,
                    authorized=authorized or (lambda: Window(batch=request, deliveries=deliveries)),
                    decide=decide or self.decide)

    def test_one_decision_after_reordered_replay_and_restart(self):
        self.assertEqual(self.send(self.two, self.one, self.two), "decided")
        self.assertEqual(self.calls, [(3, 4)])
        self.store = ParentReturns(self.path, self.scope)
        with self.assertRaises(Hold):
            self.send(self.one, self.two)
        record, = self.store.history()
        self.store.confirm(record["id"], Decision(**dict(record["decision"],
                           notices=tuple(record["decision"]["notices"]))),
                           current=lambda: self.scope, tracker="read-back")
        self.store = ParentReturns(self.path, self.scope)
        self.assertEqual(self.send(self.one, self.two), "covered")
        just_one = replace(self.batch, expected=(self.first,))
        self.assertEqual(self.send(self.one, batch=just_one), "covered")
        self.assertEqual(self.calls, [(3, 4)])
        self.assertEqual(self.store.history()[0]["status"], "confirmed")

    def test_mixed_bad_batches_never_reserve_or_invoke(self):
        with self.assertRaises(Hold):
            replace(self.two, sender="parent")
        _, extra = pair(5)
        for messages in [(), (self.one,), (self.one, self.two, extra),
                         (self.one, replace(self.two, recipient="sibling")),
                         (self.one, replace(self.two, body=self.one.body)),
                         (self.one, replace(self.two, notice=self.one.notice)),
                         (self.one, self.two, replace(self.one, notice="alias"))]:
            with self.subTest(messages=len(messages)), self.assertRaises(Hold):
                self.send(*messages)
        self.assertEqual(self.store.history(), [])
        self.assertEqual(self.calls, [])

    def test_matching_copies_cannot_override_assignment(self):
        for bad in [self.two.body.replace('"issue": 4', '"issue": 3'),
                    self.two.body.replace('"issue": 4', '"issue": true'),
                    '{"issue": 3,' + self.two.body[1:],
                    self.two.body.replace('"continue"', '"approve"'),
                    self.two.body.replace('"price"', 'NaN'),
                    self.two.body.replace('"price"', '" "'),
                    '{"debug":"private",' + self.two.body[1:]]:
            with self.assertRaises(Hold) as error:
                wrong = replace(self.second, body=bad)
                self.send(self.one, replace(self.two, body=bad),
                          batch=replace(self.batch, expected=(self.first, wrong)))
            self.assertNotIn("private", str(error.exception))
        self.assertEqual(self.calls, [])
        self.assertEqual(self.store.history(), [])

    def test_native_envelope_preserves_delivery_and_structured_evidence(self):
        event = dict(event="inbox.enqueued", inbox=dict(sender="agent-3", id="id-3",
                     text=self.first.body, hops=8, lane="steer"))
        message = Delivery.from_enqueued(recipient="parent", event=event)
        self.assertEqual(message, self.one)
        a, b = match(batch=self.batch, deliveries=(message, self.two))
        self.assertEqual((a.child, a.attempt, a.ordinal, a.revision), (3, 2, 1, "b"))
        self.assertEqual((a.contrary, a.remaining, a.cost), ("no cost record", "price", "unknown"))
        self.assertEqual(json.loads(a.evidence)["reason"], "one receipt")
        self.assertEqual(json.loads(b.proposed)["reversal"], "another response")
        for change in [dict(event="message"), dict(inbox={}), dict(inbox=None)]:
            with self.assertRaises(Hold):
                Delivery.from_enqueued(recipient="parent", event=event | change)

    def test_wrong_store_and_changed_grant_stop_before_decision(self):
        for scope in [replace(self.scope, run="other"), replace(self.scope, path=(1, 7)),
                      replace(self.scope, mode="implementation")]:
            with self.assertRaises(Hold):
                lineage = tuple(zip(scope.path, ("a", "b")))
                assignments = tuple(replace(item, grant=replace(
                    item.grant, run=scope.run, path=lineage + item.grant.path[-1:]))
                    for item in self.batch.expected)
                self.send(self.one, self.two, batch=replace(
                    self.batch, lineage=lineage, expected=assignments, scope=scope))
        for pin in (0, 2):
            grant = self.first.grant
            path = list(grant.path)
            path[pin] = (path[pin][0], "replaced")
            with self.assertRaises(Hold):
                changed = replace(self.first, grant=replace(grant, path=tuple(path)))
                self.send(self.one, self.two, authorized=lambda: Window(
                    batch=replace(self.batch, expected=(self.second, changed)),
                    deliveries=(self.one, self.two)))
        self.assertEqual(self.calls, [])
        self.assertEqual(self.store.history(), [])

    def test_pause_after_reservation_keeps_callback_unstarted(self):
        def authority():
            return None if self.store.history() else Window(
                batch=self.batch, deliveries=(self.one, self.two))

        with self.assertRaises(Hold):
            self.send(self.one, self.two, authorized=authority)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.store.history()[0]["status"], "not_started")

    def test_no_second_call_after_lost_reply_and_recovery(self):
        recovered = []

        def lose_reply(fresh, prior):
            recovered.append(self.decide(fresh, prior))
            raise RuntimeError("unknown effect")

        with self.assertRaises(Hold):
            self.send(self.one, self.two, decide=lose_reply)
        self.store = ParentReturns(self.path, self.scope)
        with self.assertRaises(Hold):
            self.send(self.two, self.one)
        row, = self.store.history()
        self.assertEqual(row["status"], "reserved")
        self.store.resolve(row["id"], recovered[0], current=lambda: self.scope,
                           basis="recovered", evidence="independent receipt")
        self.store.confirm(row["id"], recovered[0], current=lambda: self.scope, tracker="decision")
        self.assertEqual(self.send(self.one, self.two), "covered")
        changed = replace(self.first, grant=replace(self.first.grant, packet="different"))
        with self.assertRaises(Hold):
            self.send(self.one, self.two, batch=replace(self.batch, expected=(changed, self.second)))
        self.assertEqual(self.calls, [(3, 4)])

    def test_two_active_assignments_cannot_share_a_worker_or_sender(self):
        for attr in ("worker", "attempt"):
            with self.assertRaises(Hold):
                grant = replace(self.second.grant, **{attr: getattr(self.first.grant, attr)})
                replace(self.batch, expected=(self.first, replace(self.second, grant=grant)))
        with self.assertRaises(Hold):
            replace(self.batch, expected=(self.first, replace(self.second, sender=self.first.sender)))
        for path in [((1, "old"), (2, "b"), (4, "c")),
                     ((1, "a"), (2, "b"), (3, "c"), (4, "d"))]:
            with self.assertRaises(Hold):
                other = replace(self.second, grant=replace(self.second.grant, path=path))
                replace(self.batch, expected=(self.first, other))

    def test_only_terminal_reports_enter_this_path(self):
        for change in [dict(outcome="cancelled"), dict(action="partial"), dict(issue=False)]:
            report = json.loads(self.first.body) | change
            with self.assertRaises(Hold):
                replace(self.first, body=json.dumps(report))
        with self.assertRaises(Hold):
            replace(self.first, attempt=True)
        self.assertEqual(self.store.history(), [])

    def test_refresh_must_match_the_original_notice(self):
        def refresh():
            return Window(batch=self.batch, deliveries=(self.two, self.one))

        with self.assertRaises(Hold):
            self.send(replace(self.one, notice="unverified"), self.two, authorized=refresh)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.store.history(), [])

    def test_notice_changes_between_reservation_and_admission(self):
        def refresh():
            message = replace(self.one, notice="other") if self.store.history() else self.one
            return Window(batch=self.batch, deliveries=(self.two, message))

        with self.assertRaises(Hold):
            self.send(self.one, self.two, authorized=refresh)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.store.history()[0]["status"], "not_started")
