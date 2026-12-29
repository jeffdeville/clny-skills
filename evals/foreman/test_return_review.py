"""Exercise the private worker and lead interfaces across a ledger restart."""

from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from evals.brood.claim_receipts import Blocked, Receipts
from evals.brood.parent_packet import parent_packet
from evals.brood.return_review import (
    Progress, check_readback, decisions, lead_brief, review_batch, settle_return, worker_brief,
)
from evals.foreman.test_claim_receipts import PRIOR, observe, rejection


class ReturnReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.current = observe()
        self.store = Receipts(Path(tmp.name) / "ledger", lambda: self.current)
        self.store.create()
        self.work = [(name, PRIOR[name]) for name in ("lead", "sibling")]

    def start(self, issue):
        launch = self.store.claim(slot="one", issue=issue, prior=PRIOR)
        brief = worker_brief(self.store, launch=launch.id)
        self.store.bind(launch.id, observed_state=launch.state, agent_id=issue)
        return launch, brief["reference"]

    def settle(self, launch, response, **overrides):
        args = dict(launch=launch.id, observed_state=launch.state, agent_id=launch.issue,
                    raw=response, evidence="private/response", stopped=True, reconciled=True)
        settle_return(self.store, **(args | overrides))

    def review(self, *, recorded=None):
        reopened = Receipts(self.store.directory, self.store.observe)
        packet = parent_packet(parent="root", commissions=self.work, current=self.current,
                               receipts=reopened.inspect(), dispositions={})
        return review_batch(packet, recorded=recorded or {})

    def test_two_rejections_need_separate_decisions_even_after_restart(self):
        first, a = self.start("lead")
        self.settle(first, json.dumps(dict(reference=a + "1", answer={"private": "draft-only-content"})))
        second, b = self.start("sibling")
        self.settle(second, '{"answer":{},"reference":"bad","reference":"' + b + '"}')
        rows = self.review()
        self.assertEqual([row["failure"] for row in rows],
                         ["Reference mismatch", "Invalid response format"])
        self.assertNotIn("draft-only-content", json.dumps(rows))
        self.assertNotIn("private/response", json.dumps(rows))
        self.assertNotIn(str(first.state), json.dumps(rows))
        escalate = dict(action="escalate", reason="Mismatch", remaining="Review binding")
        retry = dict(action="retry", reason="Duplicate field", remaining="Validate output")
        with self.assertRaises(Blocked):
            decisions(rows, raw=json.dumps({a: escalate}))
        with self.assertRaises(Blocked):
            decisions(rows, raw=json.dumps({a: escalate, b: retry}))
        retry["change"] = "The provider now checks the response schema"
        proposed = decisions(rows, raw=json.dumps({a: escalate, b: retry}))
        self.assertEqual(proposed, {first.id: escalate, second.id: retry})
        with self.assertRaises(Blocked):
            check_readback(proposed, recorded={first.id: escalate})
        check_readback(proposed, recorded=proposed.copy())
        partial = self.review(recorded={first.id: escalate})
        self.assertEqual(partial[0]["disposition"], escalate)
        self.assertEqual(decisions(partial, raw=json.dumps({b: retry})), {second.id: retry})
        self.assertEqual(len(self.store.inspect()), 2)

    def test_wrong_origin_and_unsettled_answers_do_not_release_slot(self):
        launch, ref = self.start("lead")
        good = json.dumps(dict(reference=ref, answer={"result": "supported"}))
        for change in [dict(agent_id="wrong"), dict(observed_state=Path("/")),
                       dict(stopped=False), dict(reconciled=False)]:
            with self.subTest(change=change), self.assertRaises(Blocked):
                self.settle(launch, good, **change)
        self.assertEqual(self.review()[0]["attempt"], "unresolved")
        self.settle(launch, good)
        with self.assertRaises(Blocked):
            self.settle(launch, good)
        self.assertEqual(self.review()[0]["attempt"], "returned")
        self.assertEqual(self.store.inspect()[0].response, good)
        accept = dict(action="accept", reason="Source agrees", remaining="Final review")
        self.assertEqual(decisions(self.review(), raw=json.dumps({ref: accept})),
                         {launch.id: accept})

    def test_hold_and_unknown_rejection_do_not_expose_or_accept_answers(self):
        failed, a = self.start("lead")
        self.store.reject(failed.id, **(rejection(failed) | {"agent_id": "lead",
                                                            "reason": "private detail"}))
        stale, b = self.start("sibling")
        self.current.mandates["root"] = replace(self.current.mandates["root"], held=True)
        self.settle(stale, json.dumps(dict(reference=b, answer={"result": "private answer"})))
        rows = self.review()
        self.assertEqual(rows[0]["failure"], "Unspecified rejection")
        self.assertEqual(rows[1]["attempt"], "withheld")
        self.assertNotIn("private", json.dumps(rows))
        choice = dict(action="accept", reason="Looks fine", remaining="None")
        with self.assertRaises(Blocked):
            decisions(rows, raw=json.dumps({a: choice, b: choice}))
        with self.assertRaises(Blocked):
            self.review(recorded={failed.id: "Already handled"})

    def test_deceptive_or_extra_identity_fields_do_not_count_as_a_return(self):
        launch, ref = self.start("lead")
        self.settle(launch, json.dumps(dict(reference=ref, issue="sibling", answer={"x": 1})))
        self.assertEqual(self.review()[0]["failure"], "Invalid response format")
        self.assertFalse(self.store.inspect()[0].effect)

    def test_prefix_collision_cannot_hide_recovery_or_choose_a_worker(self):
        launch, ref = self.start("lead")
        other = replace(launch, id=ref + "f" * 24, issue="sibling", prior=PRIOR)
        packet = parent_packet(parent="root", commissions=self.work, current=self.current,
                               receipts=[launch, other], dispositions={})
        with self.assertRaises(Blocked):
            review_batch(packet, recorded={})
        self.assertEqual(packet["direct_children"][1]["launch"], other.id)
        self.assertIsNone(self.store.inspect()[0].response)

    def test_readback_and_proposals_cannot_skip_a_failure(self):
        launch, ref = self.start("lead")
        self.settle(launch, "{}")
        rows = self.review()
        choice = dict(action="escalate", reason="Review failure", remaining="Address error")
        obj = json.dumps({ref: choice})
        for value in ("{}", obj[:-1] + "," + obj[1:], json.dumps({"unrelated": choice}),
                      json.dumps({ref: choice | {"reason": "  "}}),
                      json.dumps({ref: choice | {"action": "accept"}})):
            with self.subTest(value=value), self.assertRaises(Blocked):
                decisions(rows, raw=value)
        proposed = decisions(rows, raw=obj)
        with self.assertRaises(Blocked):
            check_readback(proposed, recorded={launch.id: choice | {"reason": "different"}})
        handled = self.review(recorded=proposed)
        self.assertEqual(decisions(handled, raw="{}"), {})
        with self.assertRaises(Blocked):
            decisions(handled, raw=obj)

    def test_authority_loss_before_brief_and_after_return(self):
        launch = self.store.claim(slot="one", issue="lead", prior=PRIOR)
        self.current.mandates["root"] = replace(self.current.mandates["root"], held=True)
        with self.assertRaises(Blocked):
            worker_brief(self.store, launch=launch.id)
        self.current = observe()
        ref = worker_brief(self.store, launch=launch.id)["reference"]
        self.store.bind(launch.id, observed_state=launch.state, agent_id="lead")
        self.settle(launch, json.dumps(dict(reference=ref, answer={"finding": "supported"})))
        self.current.execution_parents["lead"] = "other"
        choice = dict(action="accept", reason="Source agrees", remaining="Review")
        with self.assertRaises(Blocked):
            decisions(self.review(), raw=json.dumps({ref: choice}))

    def test_lead_sees_work_separately_from_the_failed_decision(self):
        failed, ref = self.start("lead")
        self.store.reject(failed.id, **(rejection(failed) | {"agent_id": "lead",
                                                           "reason": "private validation details"}))
        other, second = self.start("sibling")
        self.settle(other, json.dumps(dict(reference=second, answer={"x": "private draft"})))
        rows = self.review()
        facts = {failed.id: Progress(earlier_turns=1, narrower_launches=1,
                                    diagnosis="missing_retry_change")}
        brief = lead_brief(rows, verified=facts)
        for secret in (failed.id, other.id, "private", "Exit 1"):
            self.assertNotIn(secret, json.dumps(brief))
        self.assertEqual(set(brief["decide_now"]), {ref, second})
        first = brief["history"][0]
        self.assertEqual(first["reference"], ref)
        self.assertEqual(first["attempt"], "rejected")
        self.assertEqual((first["earlier_turns"], first["narrower_launches"]), (1, 1))
        self.assertIn("change", first["failure"])
        self.assertIsNone(brief["history"][1]["narrower_launches"])
        self.assertNotIn("accept", brief["decide_now"][ref])
        self.assertIn("accept", brief["decide_now"][second])
        self.assertEqual(brief["decide_now"][ref]["retry"],
                         ["action", "reason", "remaining", "change"])

        retry = dict(action="retry", reason="Recheck inventory", remaining="Count displays")
        accept = dict(action="accept", reason="List verified", remaining="None")
        with self.assertRaises(Blocked):
            decisions(rows, raw=json.dumps({ref: retry, second: accept}))
        retry["change"] = "The curator supplied a dated count"
        with self.assertRaises(Blocked):
            decisions(rows, raw=json.dumps({failed.id: retry, second: accept}))
        proposed = decisions(rows, raw=json.dumps({ref: retry, second: accept}))
        self.assertEqual(proposed, {failed.id: retry, other.id: accept})
        partial = self.review(recorded={other.id: accept})
        updated = lead_brief(partial, verified=facts)
        self.assertEqual(set(updated["decide_now"]), {ref})
        self.assertEqual(updated["history"][1]["disposition"], accept)
        updated["history"][1]["disposition"]["action"] = "retry"
        self.assertEqual(partial[1]["disposition"]["action"], "accept")
        self.assertEqual(len(self.store.inspect()), 2)

    def test_unknown_progress_and_stale_authority_cannot_authorize_work(self):
        failed, ref = self.start("lead")
        self.settle(failed, "{}")
        waiting, _ = self.start("sibling")
        self.current.mandates["root"] = replace(self.current.mandates["root"], held=True)
        rows = self.review()
        brief = lead_brief(rows, verified={failed.id: Progress(narrower_launches=0)})
        self.assertEqual(brief["history"][0]["narrower_launches"], 0)
        self.assertIsNone(brief["history"][0]["earlier_turns"])
        self.assertEqual(brief["history"][1]["attempt"], "unresolved")
        self.assertEqual(set(brief["decide_now"]), {ref})
        self.assertEqual(set(brief["decide_now"][ref]), {"stop", "escalate"})
        for facts in ({"unknown": Progress()}, {waiting.id: Progress()},
                      {failed.id: Progress(earlier_turns=-1)},
                      {failed.id: Progress(narrower_launches=True)},
                      {failed.id: Progress(diagnosis="private cause")},
                      {failed.id: Progress(diagnosis="wrong_decision_keys")}):
            with self.subTest(facts=facts), self.assertRaises(Blocked):
                lead_brief(rows, verified=facts)
