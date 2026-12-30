"""Verify what the lead actually receives after an assignment changes."""

from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from evals.foreman.test_issue_handoff import SCOPE, reports_due
from scripts.assignment_admission import Admission
from scripts.current_reports import Clearance, Launch, history_ref, wake_current
from scripts.issue_handoff import collect
from scripts.parent_returns import Decision, Hold, ParentReturns


class CurrentReports(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name).resolve()
        self.config = dict(project=SCOPE.project, run=SCOPE.run, root=SCOPE.path[0])
        self.admission = Admission.create(self.directory, **self.config)
        self.path = self.directory / "lead"
        self.store = ParentReturns.create(self.path, SCOPE)
        self.calls = []

    def prepare(self, *groups, settle=True):
        window = reports_due(*groups)
        launches = []
        for assignment in window.assignments:
            grant = assignment.grant
            native = self.admission.dispatch(
                grant, current=lambda: grant, spawn=lambda g, folder: "job/" + g.attempt
            )
            launches.append(Launch(attempt=grant.attempt, sender=assignment.sender, native=native))
            if settle:
                final = next(r for r in window.reports if r.notice == assignment.notices[-1])
                self.admission.settle(grant, native=native, outcome=final.outcome, cost="unknown",
                                      evidence="local receipt", stopped=True, reconciled=True)
        return Clearance(window=window, launches=tuple(launches), excluded=(),
                         evidence="supervisor verified all sources", history=history_ref(self.store),
                         control_version=self.admission.inspect()["version"])

    def control(self, action, **kwargs):
        self.admission.control(expected=self.admission.inspect()["version"], action=action,
                               requested="today", evidence="fixture instructions", **kwargs)

    def mixed(self):
        original = self.prepare((501, ["finished"]), (502, ["finished"]))
        self.control("replace", issue=501, revision="updated")
        return replace(original, control_version=1, excluded=collect(window=original.window)[:1])

    def lead(self, fresh, scope, obligations):
        self.calls.append((fresh, scope, obligations))
        return Decision(action="continue", reason="inspect the current result",
                        notices=tuple(r.notice for r in fresh), obligations="verify launch",
                        follow_up="check current result")

    def send(self, approval, *, authorized=None, decide=None):
        return wake_current(admission=self.admission, store=self.store, clearance=approval,
                            authorized=authorized or (lambda: approval), decide=decide or self.lead)

    def confirm(self):
        row = self.store.history()[-1]
        decision = row["decision"]
        value = Decision(**{**decision, "notices": tuple(decision["notices"])})
        self.store.confirm(row["id"], value, current=lambda: SCOPE, tracker="verified readback")

    def test_replace_after_settlement_leaves_one_current_answer_even_after_restart(self):
        cleared = self.mixed()
        self.assertEqual(self.send(cleared), "decided")
        self.assertEqual(self.calls, [(collect(window=cleared.window)[1:], SCOPE, ("verify launch",))])
        self.assertEqual(self.store.history()[0]["decision"]["notices"], ["502-1"])
        self.assertEqual(cleared.excluded[0].cost, "unknown")
        self.confirm()
        self.store = ParentReturns(self.path, SCOPE)
        self.admission = Admission(self.directory, **self.config)
        duplicate = replace(cleared.window, deliveries=cleared.window.deliveries[::-1] * 2)
        again = replace(cleared, window=duplicate, history=history_ref(self.store))
        self.assertEqual(self.send(again), "covered")
        self.assertEqual(len(self.calls), 1)

    def test_exclusion_cannot_drop_current_work_or_hide_changed_cost_or_missing_message(self):
        cleared = self.mixed()
        old, current = collect(window=cleared.window)
        for wrong in ((), (current,), (old, current), (replace(old, cost="free"),)):
            with self.subTest(wrong=wrong), self.assertRaises(Hold):
                self.send(replace(cleared, excluded=wrong))
        incomplete = replace(cleared.window, deliveries=cleared.window.deliveries[1:])
        with self.assertRaises(Hold):
            self.send(replace(cleared, window=incomplete))
        self.assertEqual(self.calls, [])
        self.assertEqual(self.store.history(), [])

    def test_pause_and_release_do_not_restore_old_permission(self):
        before = self.prepare((501, ["finished"]))
        self.control("pause")
        accounted = replace(before, control_version=1, excluded=collect(window=before.window))
        with self.assertRaises(Hold):
            self.send(accounted)
        self.control("release")
        with self.assertRaises(Hold):
            self.send(before)
        with self.assertRaises(Hold):
            self.send(accounted)
        after = replace(accounted, control_version=2, evidence="reviewed after release")
        self.assertEqual(self.send(after), "excluded")
        self.assertEqual(self.calls, [])
        self.assertEqual(self.store.history(), [])

    def test_unconfirmed_launch_and_crossed_native_identity_hold(self):
        waiting = self.prepare((501, ["finished"]), settle=False)
        with self.assertRaises(Hold):
            self.send(waiting)
        cleared = self.prepare((502, ["finished"]))
        with self.assertRaises(Hold):
            self.send(replace(cleared, launches=waiting.launches))
        for change in ({"native": "wrong job"}, {"sender": "wrong sender"}):
            crossed = replace(cleared.launches[0], **change)
            with self.assertRaises(Hold):
                self.send(replace(cleared, launches=(crossed,)))
        self.assertEqual(self.calls, [])

    def test_terminal_failure_preserves_earlier_progress_and_blocker(self):
        cleared = self.prepare((501, ["partial", "stuck", "failed"]))
        self.assertEqual(self.send(cleared), "decided")
        self.assertEqual([r.outcome for r in self.calls[0][0]], ["partial", "stuck", "failed"])
        self.assertEqual(self.calls[0][0][-1].blocker, "no time")


    def test_unrelated_worker_finishing_during_decision_does_not_strand_the_answer(self):
        other = self.prepare((777, ["finished"]), settle=False)
        cleared = self.mixed()

        def concurrent(fresh, scope, obligations):
            self.admission.settle(other.window.assignments[0].grant, native=other.launches[0].native,
                                  outcome="finished", cost="unknown", evidence="another receipt",
                                  stopped=True, reconciled=True)
            return self.lead(fresh, scope, obligations)

        self.assertEqual(self.send(cleared, decide=concurrent), "decided")
        self.assertEqual(len(self.calls), 1)

    def test_control_during_decision_holds_the_reservation_without_replay(self):
        cleared = self.mixed()

        def interrupted(fresh, scope, obligations):
            response = self.lead(fresh, scope, obligations)
            self.control("pause")
            return response

        with self.assertRaises(Hold):
            self.send(cleared, decide=interrupted)
        self.assertEqual(self.store.history()[0]["status"], "reserved")
        self.control("release")
        after = replace(cleared, control_version=3, history=history_ref(self.store),
                        excluded=collect(window=cleared.window))
        with self.assertRaises(Hold):
            self.send(after)
        self.assertEqual(len(self.calls), 1)

    def test_changed_approval_blocks_first_contact_even_if_current_sibling_stays_the_same(self):
        cleared = self.mixed()

        def withdrawn():
            return replace(cleared, evidence="different instructions")

        with self.assertRaises(Hold):
            self.send(cleared, authorized=withdrawn)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.store.history(), [])

    def test_replaced_answer_cannot_collide_with_confirmed_delivery_under_another_notice(self):
        approval = self.prepare((501, ["finished"]))
        self.assertEqual(self.send(approval), "decided")
        self.confirm()
        self.control("replace", issue=501, revision="edited")
        w = approval.window
        altered = replace(w, assignments=(replace(w.assignments[0], notices=("alias",)),),
                          reports=(replace(w.reports[0], notice="alias"),),
                          deliveries=(replace(w.deliveries[0], notice="alias"),))
        with self.assertRaises(Hold):
            self.send(replace(approval, control_version=1, window=altered, excluded=collect(window=altered),
                              history=history_ref(self.store)))
        self.assertEqual(len(self.calls), 1)

    def test_new_decision_invalidates_prior_clearance_for_excluded_only_work(self):
        old = self.prepare((501, ["finished"]))
        self.control("replace", issue=501, revision="edited")
        cleared = replace(old, control_version=1, excluded=collect(window=old.window))
        self.assertEqual(self.send(self.prepare((502, ["finished"]))), "decided")
        self.confirm()
        with self.assertRaises(Hold):
            self.send(cleared)
        self.assertEqual(len(self.calls), 1)

    def test_wrong_terminal_outcome_or_packet_cannot_replace_the_original_receipt(self):
        cleared = self.prepare((501, ["finished"]))
        other = reports_due((501, ["failed"]))
        w = cleared.window
        changed = replace(w.assignments[0].grant, packet="alternative task")
        wrong = replace(w, assignments=(replace(w.assignments[0], grant=changed),),
                        reports=(replace(w.reports[0], expected=replace(w.reports[0].expected,
                                                                      grant=changed)),))
        for window in (other, wrong):
            with self.subTest(window=window), self.assertRaises(Hold):
                self.send(replace(cleared, window=window))
        self.assertEqual(self.calls, [])

    def test_no_unconfirmed_progress_can_hide_in_an_excluded_prefix(self):
        cleared = self.prepare((501, ["partial", "cancelled"]), (502, ["finished"]))
        self.control("replace", issue=501, revision="edited")
        w = cleared.window
        previous = replace(w.assignments[0], prior_recipients=("first lead",))
        snapshot = replace(w, assignments=(previous, w.assignments[1]),
                           deliveries=(replace(w.deliveries[0], recipient="first lead"),)
                           + w.deliveries[1:])
        with self.assertRaises(Hold):
            self.send(replace(cleared, window=snapshot, control_version=1,
                              excluded=collect(window=snapshot)[:2]))
        self.assertEqual(self.calls, [])

    def test_all_excluded_still_requires_the_correct_parent_scope(self):
        cleared = self.prepare((501, ["finished"]))
        self.control("replace", issue=501, revision="edited")
        self.store = ParentReturns.create(self.directory / "other", replace(SCOPE, revision="other"))
        with self.assertRaises(Hold):
            self.send(replace(cleared, history=history_ref(self.store), control_version=1,
                              excluded=collect(window=cleared.window)))
        self.assertEqual(self.store.history(), [])

    def test_previously_used_answer_is_not_sent_again_after_replacement(self):
        original = self.prepare((501, ["finished"]))
        self.assertEqual(self.send(original), "decided")
        self.confirm()
        self.control("replace", issue=501, revision="edited")
        sibling = self.prepare((502, ["finished"]))
        combined = reports_due((501, ["finished"]), (502, ["finished"]))
        approval = replace(sibling, window=combined, launches=original.launches + sibling.launches,
                           excluded=collect(window=original.window))
        prior = self.store.history()[0]
        self.assertEqual(self.send(approval), "decided")
        self.assertEqual(self.calls[1], (collect(window=sibling.window), SCOPE, ("verify launch",)))
        self.assertEqual(prior, self.store.history()[0])

    def test_withdrawn_authority_during_refresh_never_calls_the_lead(self):
        cleared = self.mixed()
        requests = []

        def withdraw():
            requests.append(1)
            return cleared if len(requests) == 1 else None

        with self.assertRaises(Hold):
            self.send(cleared, authorized=withdraw)
        self.assertEqual(self.calls, [])
