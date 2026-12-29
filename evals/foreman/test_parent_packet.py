"""Read a fresh parent's private packet after mixed direct returns."""

from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from evals.brood.claim_receipts import Blocked, Receipts
from evals.brood.parent_packet import parent_packet
from evals.foreman.test_claim_receipts import PRIOR, REPLY, observe, rejection


class ParentPacket(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name) / "claims"
        self.current = observe()
        self.store = Receipts(self.directory, lambda: self.current)
        self.store.create()
        self.prior = PRIOR.copy()
        for issue, question in (("lead", "Which shelf?"), ("sibling", "Which date?")):
            mandate = replace(self.current.mandates[issue], scope=question)
            self.current.mandates[issue] = mandate
            self.prior[issue] = replace(PRIOR[issue], mandate=mandate)
        self.work = [(issue, self.prior[issue]) for issue in ("lead", "sibling")]

    def claim(self, issue, slot="one"):
        return self.store.claim(slot=slot, issue=issue, prior=self.prior)

    def packet(self, *, receipts=None, decisions=None):
        reopened = Receipts(self.directory, lambda: self.current)
        packet = parent_packet(
            parent="root", commissions=self.work, current=self.current,
            receipts=reopened.inspect() if receipts is None else receipts,
            dispositions=decisions or {},
        )
        return json.loads(json.dumps(packet))["direct_children"]

    def test_rejected_worker_is_identifiable_while_sibling_is_unresolved(self):
        failed = self.claim("lead")
        pending = self.claim("sibling", "two")
        self.store.bind(failed.id, observed_state=failed.state, agent_id="a")
        self.store.reject(failed.id, **rejection(failed))
        rows = self.packet()
        self.assertEqual(rows[0]["issue"], "lead")
        self.assertEqual(rows[0]["question"], "Which shelf?")
        self.assertEqual(rows[0]["attempt"], "rejected")
        self.assertIsNone(rows[0]["disposition"])
        self.assertEqual(rows[1]["question"], "Which date?")
        self.assertEqual(rows[1]["attempt"], "unresolved")
        self.assertEqual(rows[1]["launch"], pending.id)
        self.assertNotIn("Exit 1", json.dumps(rows))
        self.assertNotIn(str(self.directory), json.dumps(rows))
        self.assertEqual(self.packet(decisions={failed.id: "Replace"})[0]["disposition"], "Replace")
        self.assertEqual(len(self.store.inspect()), 2)

    def test_changed_scope_cannot_erase_an_unresolved_attempt(self):
        self.claim("lead")
        newer = replace(self.prior["lead"].mandate, version="2", criteria="draft B")
        self.current.mandates["lead"] = newer
        self.work.append(("lead", replace(self.prior["lead"], mandate=newer)))
        old, sibling, new = self.packet()
        self.assertEqual(old["attempt"], "unresolved")
        self.assertFalse(old["current"])
        self.assertEqual(new["attempt"], "unknown")
        self.assertEqual(new["criteria"], "draft B")
        self.assertIsNone(sibling["launch"])

    def test_stale_return_and_later_hold_never_expose_an_answer(self):
        launch = self.claim("lead")
        self.store.bind(launch.id, observed_state=launch.state, agent_id="a")
        self.current.mandates["root"] = replace(self.current.mandates["root"], held=True)
        self.store.finish(launch.id, reply=replace(REPLY, issue="lead"), settled=True)
        self.current = observe()
        self.current.mandates["lead"] = self.prior["lead"].mandate
        row = self.packet()[0]
        self.assertTrue(row["current"])
        self.assertEqual(row["attempt"], "withheld")
        self.assertNotIn(REPLY.text, json.dumps(row))

    def test_prior_effect_is_distinct_from_present_authority(self):
        launch = self.claim("lead")
        self.store.bind(launch.id, observed_state=launch.state, agent_id="a")
        self.store.finish(launch.id, reply=replace(REPLY, issue="lead"), settled=True)
        self.assertEqual(self.packet()[0]["attempt"], "returned")
        self.current.execution_parents["lead"] = "elsewhere"
        row = self.packet()[0]
        self.assertFalse(row["current"])
        self.assertEqual(row["attempt"], "returned")
        self.assertNotIn(REPLY.text, json.dumps(row))

    def test_replay_conflicts_and_missing_commissions(self):
        launch = self.claim("lead")
        [receipt] = self.store.inspect()
        self.assertEqual(self.packet(receipts=[receipt, receipt]), self.packet())
        with self.assertRaises(Blocked):
            self.packet(receipts=[receipt, replace(receipt, id="other")])
        with self.assertRaises(Blocked):
            self.packet(decisions={launch.id: "Assume success"})
        self.work.pop(0)
        with self.assertRaises(Blocked):
            self.packet()

    def test_altered_question_and_indirect_commission_are_refused(self):
        self.claim("lead")
        self.work[0] = ("lead", PRIOR["lead"])
        with self.assertRaises(Blocked):
            self.packet()
        self.work[0] = ("leaf", PRIOR["leaf"])
        with self.assertRaises(Blocked):
            self.packet()

    def test_unrelated_claim_stays_private_but_a_moved_assignment_conflicts(self):
        old = self.claim("leaf")
        self.assertNotIn(old.id, json.dumps(self.packet()))
        moved = replace(self.prior["leaf"], parent="root")
        self.work.append(("leaf", moved))
        with self.assertRaises(Blocked) as error:
            self.packet()
        self.assertNotIn(old.id, str(error.exception))
