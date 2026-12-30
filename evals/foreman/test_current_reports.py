"""Verify what the lead actually receives after an assignment changes."""

from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import threading
import time
import unittest

from evals.foreman.test_issue_handoff import SCOPE, reports_due
from scripts.assignment_admission import Admission
from scripts.current_reports import (
    Clearance, EarlierDecision, Exclusion, ExitSummary, Launch, history_ref, wake_current, wake_with_exits,
)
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
        self.briefs = []

    def history(self, *replaced):
        return tuple(EarlierDecision(
            batch=b["id"], notices=tuple(r["notice"] for r in b["returns"]),
            replaced=tuple(r["notice"] for r in b["returns"] if r["notice"] in replaced),
            original_basis=(b["corrections"] or [b])[0]["basis"],
            revision=b["deciding_revision"], action=b["decision"]["action"], basis=b["basis"],
            reason="The comparison needed both cases", evidence="reviewed observation",
            risks="A quoted answer may have changed",
        ) for b in self.store.history())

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
                         previous=self.history(), evidence="supervisor verified all sources", history=history_ref(self.store),
                         control_version=self.admission.inspect()["version"])

    def control(self, action, **kwargs):
        self.admission.control(expected=self.admission.inspect()["version"], action=action,
                               requested="today", evidence="fixture instructions", **kwargs)

    @staticmethod
    def exclusion(*notices):
        return (Exclusion(child=501, attempt=2, notices=notices or ("501-1",),
                          reason="work suspended", disposition="verified record",
                          replacement="second comparison still due"),)

    def mixed(self):
        original = self.prepare((501, ["finished"]), (502, ["finished"]))
        self.control("replace", issue=501, revision="updated")
        return replace(original, control_version=1, exclusions=self.exclusion(), excluded=collect(window=original.window)[:1])

    def lead(self, fresh, brief):
        self.briefs.append(brief)
        self.calls.append((fresh, brief.scope, brief.obligations))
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
        missing, = self.briefs[0].exclusions
        self.assertEqual((missing.child, missing.replacement), (501, "second comparison still due"))
        self.assertNotIn(cleared.excluded[0].evidence, repr(missing))
        self.confirm()
        self.store = ParentReturns(self.path, SCOPE)
        self.admission = Admission(self.directory, **self.config)
        duplicate = replace(cleared.window, deliveries=cleared.window.deliveries[::-1] * 2)
        again = replace(cleared, window=duplicate, previous=self.history(), history=history_ref(self.store))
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
        accounted = replace(before, control_version=1, exclusions=self.exclusion(), excluded=collect(window=before.window))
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

    def test_release_can_reuse_unchanged_evidence_but_never_a_replaced_branch(self):
        original = self.prepare((501, ["finished"]), (502, ["finished"]))
        first, second = original.launches
        reuse = replace(second, reuse_after_release="independent permission for 502")
        with self.assertRaises(Hold):
            self.send(replace(original, launches=(first, reuse)))
        self.control("pause")
        self.control("replace", issue=501, revision="other")
        checked = replace(original, launches=(first, reuse), control_version=2,
                          exclusions=self.exclusion(), excluded=collect(window=original.window)[:1])
        with self.assertRaises(Hold):
            self.send(checked)
        self.control("release")
        checked = replace(checked, control_version=3, evidence="reviewed after release")
        invalid = replace(first, reuse_after_release="path changed")
        with self.assertRaises(Hold):
            self.send(replace(checked, launches=(invalid, reuse), exclusions=(), excluded=()))
        with self.assertRaises(Hold):
            self.send(checked, authorized=lambda: replace(checked, launches=original.launches))
        self.assertEqual(self.calls, [])
        before = self.admission.inspect()
        self.assertTrue(all(row["stale"] for row in before["attempts"]))
        self.assertEqual(self.send(checked), "decided")
        self.confirm()
        self.admission = Admission(self.directory, **self.config)
        self.store = ParentReturns(self.path, SCOPE)
        replay = replace(checked, previous=self.history(), history=history_ref(self.store))
        self.assertEqual(self.send(replay), "covered")
        self.assertEqual(self.admission.inspect(), before)
        self.assertEqual([c[0] for c in self.calls], [collect(window=original.window)[1:]])

    def test_second_pause_interrupts_reuse_of_work_completed_during_first_pause(self):
        initial = self.prepare((501, ["finished"]), settle=False)
        self.control("pause")
        launch, = initial.launches
        self.admission.settle(initial.window.assignments[0].grant, native=launch.native,
                              outcome="finished", stopped=True, reconciled=True,
                              cost="unknown", evidence="finished during pause")
        self.control("release")
        checked = replace(initial, control_version=2,
                          launches=(replace(launch, reuse_after_release="new clearance"),))

        def paused(fresh, brief):
            answer = self.lead(fresh, brief)
            self.control("pause")
            return answer

        with self.assertRaises(Hold):
            self.send(checked, decide=paused)
        self.control("release")
        with self.assertRaises(Hold):
            self.send(checked)
        self.assertEqual(self.store.history()[0]["status"], "reserved")
        self.assertEqual(len(self.calls), 1)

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

        def concurrent(fresh, brief):
            self.admission.settle(other.window.assignments[0].grant, native=other.launches[0].native,
                                  outcome="finished", cost="unknown", evidence="another receipt",
                                  stopped=True, reconciled=True)
            return self.lead(fresh, brief)

        self.assertEqual(self.send(cleared, decide=concurrent), "decided")
        self.assertEqual(len(self.calls), 1)

    def test_control_during_decision_holds_the_reservation_without_replay(self):
        cleared = self.mixed()

        def interrupted(fresh, brief):
            response = self.lead(fresh, brief)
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
            self.send(replace(approval, control_version=1, previous=self.history("501-1"), window=altered, exclusions=self.exclusion("alias"), excluded=collect(window=altered),
                              history=history_ref(self.store)))
        self.assertEqual(len(self.calls), 1)

    def test_new_decision_invalidates_prior_clearance_for_excluded_only_work(self):
        old = self.prepare((501, ["finished"]))
        self.control("replace", issue=501, revision="edited")
        cleared = replace(old, control_version=1, exclusions=self.exclusion(), excluded=collect(window=old.window))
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
        claimed = replace(cleared.launches[0], reconciled_difference="different exit")
        with self.assertRaises(Hold):
            self.send(replace(cleared, window=other, launches=(claimed,)))
        for window in (other, wrong):
            with self.subTest(window=window), self.assertRaises(Hold):
                self.send(replace(cleared, window=window))
        self.assertEqual(self.calls, [])

    def test_no_unconfirmed_progress_can_hide_in_an_excluded_prefix(self):
        cleared = self.prepare((501, ["partial", "cancelled"]), (502, ["finished"]))
        w = cleared.window
        previous = replace(w.assignments[0], prior_recipients=("first lead",))
        snapshot = replace(w, assignments=(previous, w.assignments[1]),
                           deliveries=(replace(w.deliveries[0], recipient="first lead"),)
                           + w.deliveries[1:])
        with self.assertRaises(Hold):
            self.send(replace(cleared, window=snapshot, unused_prior=("501-1",)))
        self.control("replace", issue=501, revision="edited")
        reports = collect(window=snapshot)
        old = replace(cleared, window=snapshot, control_version=1,
                      exclusions=self.exclusion("501-1", "501-2"), excluded=reports[:2])
        for ids in ((), ("501-2",), ("501-1", "502-1"), ("501-1", "501-1")):
            with self.subTest(ids=ids), self.assertRaises(Hold):
                self.send(replace(old, unused_prior=ids))
        checked = replace(old, unused_prior=("501-1",), evidence="both journals verified no use")
        with self.assertRaises(Hold):
            self.send(checked, authorized=lambda: old)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.send(checked), "decided")
        self.assertEqual(self.calls[0][0], reports[2:])
        self.assertEqual(self.briefs[0].exclusions, old.exclusions)
        self.assertNotIn(checked.evidence, repr(self.briefs[0]))
        self.confirm()
        self.store = ParentReturns(self.path, SCOPE)
        again = replace(checked, previous=self.history(), history=history_ref(self.store))
        self.assertEqual(self.send(again), "covered")
        self.assertEqual(len(self.calls), 1)

    def test_unused_prior_cannot_clear_an_interrupted_call(self):
        progress = self.prepare((501, ["partial"]), settle=False)
        grant = progress.window.assignments[0].grant
        launch, = progress.launches
        active = replace(progress, launches=(replace(launch, active_evidence="working"),))
        sibling = self.prepare((502, ["finished"]))

        def interrupted(fresh, brief):
            self.lead(fresh, brief)
            raise RuntimeError("reply lost")

        with self.assertRaises(Hold):
            self.send(active, decide=interrupted)
        self.assertEqual(self.store.history()[0]["status"], "reserved")
        self.admission.settle(grant, native=launch.native, outcome="cancelled", stopped=True,
                              reconciled=True, cost="unknown", evidence="verified exit")
        w = reports_due((501, ["partial", "cancelled"]), (502, ["finished"]))
        earlier = replace(w.assignments[0], prior_recipients=("first lead",))
        due = replace(w, assignments=(earlier, w.assignments[1]),
                      deliveries=(replace(w.deliveries[0], recipient="first lead"),)
                      + w.deliveries[1:])
        pending = replace(sibling, window=due, launches=(launch,) + sibling.launches,
                          history=history_ref(self.store), unused_prior=("501-1",))
        self.control("replace", issue=501, revision="edited")
        with self.assertRaises(Hold):
            self.send(replace(pending, control_version=1, excluded=collect(window=due)[:2],
                              exclusions=self.exclusion("501-1", "501-2")))
        self.assertEqual(self.store.history()[0]["status"], "reserved")
        self.assertEqual(len(self.calls), 1)

    def test_all_excluded_still_requires_the_correct_parent_scope(self):
        cleared = self.prepare((501, ["finished"]))
        self.control("replace", issue=501, revision="edited")
        self.store = ParentReturns.create(self.directory / "other", replace(SCOPE, revision="other"))
        with self.assertRaises(Hold):
            self.send(replace(cleared, history=history_ref(self.store), control_version=1, exclusions=self.exclusion(),
                              excluded=collect(window=cleared.window)))
        self.assertEqual(self.store.history(), [])

    def test_previously_used_answer_is_not_sent_again_after_replacement(self):
        original = self.prepare((501, ["finished"]))
        self.assertEqual(self.send(original), "decided")
        self.confirm()
        self.control("replace", issue=501, revision="edited")
        sibling = self.prepare((502, ["finished"]))
        combined = reports_due((501, ["finished"]), (502, ["finished"]))
        approval = replace(sibling, window=combined, exclusions=self.exclusion(), previous=self.history("501-1"), launches=original.launches + sibling.launches,
                           excluded=collect(window=original.window))
        prior = self.store.history()[0]
        with self.assertRaises(Hold):
            self.send(replace(approval, previous=self.history()))
        self.assertEqual(self.send(approval), "decided")
        self.assertEqual(self.calls[1], (collect(window=sibling.window), SCOPE, ("verify launch",)))
        self.assertEqual(self.briefs[-1].previous[0].replaced, ("501-1",))
        self.assertNotIn("inspect the current result", repr(self.briefs[-1]))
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

    def silent_end(self, partial, settlement):
        original = self.prepare((501, [partial]), (502, ["finished"]), settle=False)
        first, second = original.launches
        for assignment, launch, outcome in zip(
            original.window.assignments, original.launches, (settlement, "finished")
        ):
            self.admission.settle(assignment.grant, native=launch.native, outcome=outcome,
                                  stopped=True, reconciled=True, cost="unknown", evidence="exit")
        verified = replace(first, no_final_message="reconciled worker output and journal")
        return replace(original, launches=(verified, second))

    def test_only_message_from_replaced_worker_arrived_at_the_former_inbox(self):
        cleared = self.silent_end("partial", "cancelled")
        w = cleared.window
        old, current = w.assignments
        with self.assertRaises(Hold):
            replace(old, prior_recipients=("former", "another"))
        prior = replace(old, prior_recipients=("former",))
        first, second = w.deliveries
        due = replace(w, assignments=(prior, current),
                      deliveries=(replace(first, recipient="former"), second))
        reports = collect(window=due)
        with self.assertRaises(Hold):
            self.send(replace(cleared, window=due, unused_prior=("501-1",)))
        self.control("replace", issue=501, revision="new question")
        checked = replace(cleared, window=due, control_version=1, excluded=reports[:1],
                          exclusions=self.exclusion(), evidence="no previous use or effect")
        with self.assertRaises(Hold):
            self.send(checked)
        self.assertEqual(self.store.history(), [])
        approved = replace(checked, unused_prior=("501-1",))
        self.assertEqual(self.send(approved), "decided")
        self.confirm()
        self.store = ParentReturns(self.path, SCOPE)
        self.admission = Admission(self.directory, **self.config)
        again = replace(approved, previous=self.history(), history=history_ref(self.store))
        self.assertEqual(self.send(again), "covered")
        self.assertEqual([call[0] for call in self.calls], [reports[1:]])
        self.assertEqual(self.briefs[0].exclusions, checked.exclusions)

    def test_cancelled_after_progress_preserves_partial_receipt_and_releases_sibling(self):
        cleared = self.silent_end("partial", "cancelled")
        self.control("replace", issue=501, revision="new question")
        partial, sibling = collect(window=cleared.window)
        approval = replace(cleared, control_version=1, exclusions=self.exclusion(), excluded=(partial,))
        unverified = replace(approval.launches[0], no_final_message=None)
        with self.assertRaises(Hold):
            self.send(replace(approval, launches=(unverified, approval.launches[1])))
        self.assertEqual(self.send(approval), "decided")
        self.assertEqual(self.calls[0][0], (sibling,))
        self.assertEqual(partial.outcome, "partial")
        self.assertEqual([s.last_notice for s in self.briefs[0].settlements], ["502-1"])

    def test_blocker_and_later_failure_reach_lead_as_separate_facts(self):
        cleared = self.silent_end("stuck", "failed")
        self.assertEqual(self.send(cleared), "decided")
        self.assertEqual(self.calls[0][0][0].outcome, "stuck")
        self.assertEqual(self.calls[0][0][0].blocker, "no time")
        status = self.briefs[0].settlements[0]
        self.assertEqual((status.last_notice, status.outcome), ("501-1", "failed"))

    def test_verified_silence_cannot_establish_a_successful_final_result(self):
        with self.assertRaises(Hold):
            self.send(self.silent_end("partial", "finished"))
        self.assertEqual(self.calls, [])

    def test_only_reviewed_prior_reason_and_effective_action_reach_next_lead(self):
        prior = self.prepare((501, ["finished"]))
        self.send(prior)
        row = self.store.history()[0]
        fields = row["decision"]
        original = Decision(**{**fields, "notices": tuple(fields["notices"])})
        corrected = replace(original, action="redirect", reason="private material")
        self.store.supersede(row["id"], version=1, expected=original, replacement=corrected,
                             evidence="private reason", current=lambda: SCOPE)
        self.confirm()
        later = self.prepare((502, ["failed"]))
        earlier = later.previous[0]
        with self.assertRaises(Hold):
            self.send(replace(later, previous=()))
        with self.assertRaises(Hold):
            self.send(replace(later, previous=(replace(earlier, action=original.action),)))
        with self.assertRaises(Hold):
            self.send(replace(later, previous=(replace(earlier, original_basis="supervisor"),)))
        change = replace(later, previous=(replace(earlier, reason="revised summary"),))
        with self.assertRaises(Hold):
            self.send(later, authorized=lambda: change)
        self.assertEqual(self.send(later), "decided")
        summary, = self.briefs[-1].previous
        self.assertEqual(summary.original_basis, "lead")
        self.assertEqual((summary.basis, summary.action), ("supervisor", "redirect"))
        self.assertEqual(summary.reason, "The comparison needed both cases")
        self.assertEqual(summary.notices, ("501-1",))
        self.assertNotIn("private material", repr(self.briefs[-1]))
        self.assertEqual(len(self.calls), 2)

    def test_covered_progress_does_not_call_the_lead_again_for_a_silent_cancellation(self):
        active = self.prepare((501, ["partial"]), settle=False)
        progress = active.window
        live = replace(active.launches[0], active_evidence="verified working")
        self.assertEqual(self.send(replace(active, launches=(live,))), "decided")
        self.confirm()
        launch = active.launches[0]
        self.admission.settle(progress.assignments[0].grant, native=launch.native, stopped=True,
                              reconciled=True, cost="unknown", evidence="exit", outcome="cancelled")
        checked = replace(active, launches=(replace(launch, no_final_message="verified exit"),),
                          previous=self.history(), history=history_ref(self.store))
        self.assertEqual(self.send(checked), "covered")
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.store.history()[0]["returns"][0]["outcome"], "partial")

    def test_confirmed_supervisor_response_is_covered_even_if_the_lead_never_started(self):
        initial = self.prepare((501, ["partial"]), settle=False)
        launch = initial.launches[0]
        self.admission.settle(initial.window.assignments[0].grant, native=launch.native,
                              stopped=True, reconciled=True, outcome="cancelled",
                              evidence="confirmed exit", cost="unknown")
        checked = replace(initial, launches=(replace(launch, no_final_message="verified"),))

        # The first five refreshes include the two checks inside and before
        # reservation. Simulate withdrawal on the next read, before admission.
        approvals = iter([checked] * 10)

        def until_reserved():
            return next(approvals, None)

        with self.assertRaises(Hold):
            self.send(checked, authorized=until_reserved)
        batch, = self.store.history()
        self.assertEqual(batch["status"], "not_started")
        supervisor = Decision(action="continue", reason="preserve open work", notices=("501-1",),
                              obligations="verify launch", follow_up="review cancellation")
        self.store.resolve(batch["id"], supervisor, current=lambda: SCOPE,
                           evidence="verified non-start", basis="supervisor")
        self.store.supersede(batch["id"], version=1, expected=supervisor,
                             replacement=replace(supervisor, reason="keep the outstanding blocker"),
                             evidence="correction", current=lambda: SCOPE)
        self.confirm()
        self.store = ParentReturns(self.path, SCOPE)
        self.admission = Admission(self.directory, **self.config)
        again = replace(checked, previous=self.history(), history=history_ref(self.store))
        self.assertEqual(self.send(again), "covered")
        self.assertEqual(self.store.history()[0]["basis"], "supervisor")
        self.assertEqual(self.calls, [])
        self.assertEqual(self.send(self.prepare((502, ["finished"]))), "decided")
        prior, = self.briefs[-1].previous
        self.assertEqual((prior.original_basis, prior.basis), ("supervisor", "supervisor"))
        self.assertEqual(len(self.calls), 1)

    def test_replacement_requires_one_matching_explanation_before_sibling_can_proceed(self):
        cleared = self.mixed()
        for exclusions in ((), cleared.exclusions * 2,
                           (replace(cleared.exclusions[0], child=502),)):
            with self.assertRaises(Hold):
                self.send(replace(cleared, exclusions=exclusions))
        self.assertEqual(self.calls, [])

    def test_live_blocker_then_completion_after_restart_only_presents_the_new_notice(self):
        pending = self.prepare((501, ["stuck"]), settle=False)
        with self.assertRaises(Hold):
            self.send(pending)
        launch = pending.launches[0]
        live = replace(launch, active_evidence="verified active worker")
        self.assertEqual(self.send(replace(pending, launches=(live,))), "decided")
        self.assertEqual([a.last_notice for a in self.briefs[0].active], ["501-1"])
        self.assertEqual(self.briefs[0].settlements, ())
        self.confirm()
        self.store = ParentReturns(self.path, SCOPE)
        self.admission = Admission(self.directory, **self.config)
        self.admission.settle(pending.window.assignments[0].grant, native=launch.native,
                              outcome="finished", cost="unknown", evidence="verified worker exit",
                              stopped=True, reconciled=True)
        completed = replace(pending, window=reports_due((501, ["stuck", "finished"])),
                            previous=self.history(), history=history_ref(self.store))
        self.assertEqual(self.send(completed), "decided")
        self.assertEqual([[r.ordinal for r in call[0]] for call in self.calls], [[1], [2]])
        self.assertEqual(self.briefs[-1].active, ())

    def test_replaced_worker_still_running_does_not_lose_its_slot_or_block_a_sibling(self):
        ongoing = self.prepare((501, ["partial"]), (502, ["finished"]), settle=False)
        old, other = ongoing.launches
        self.admission.settle(ongoing.window.assignments[1].grant, native=other.native,
                              outcome="finished", cost="unknown", evidence="exit",
                              stopped=True, reconciled=True)
        self.control("replace", issue=501, revision="new instructions")
        checked = replace(ongoing, launches=(replace(old, active_evidence="verified live"), other),
                          exclusions=self.exclusion(), excluded=collect(window=ongoing.window)[:1],
                          control_version=1)
        self.assertEqual(self.send(checked), "decided")
        self.assertEqual([a.last_notice for a in self.briefs[0].active], ["501-1"])
        self.assertEqual(self.calls[0][0][0].child, 502)
        self.assertEqual(len(self.calls[0][0]), 1)
        self.assertIsNone(self.admission.inspect()["attempts"][0]["settled"])

    def test_short_unrelated_launch_during_decision_does_not_lose_the_answer(self):
        cleared = self.mixed()
        entered = threading.Event()
        outside = []

        def start(grant, directory):
            entered.set()
            # Cross the normal 200 ms writer timeout during the post-call inspection.
            time.sleep(0.38)
            return "unrelated-launch"

        def submit():
            grant = reports_due((811, ["finished"])).assignments[0].grant
            outside.append(self.admission.dispatch(grant, current=lambda: grant, spawn=start))

        worker = threading.Thread(target=submit)

        def decide(fresh, brief):
            worker.start()
            self.assertTrue(entered.wait(2))
            return self.lead(fresh, brief)

        try:
            self.assertEqual(self.send(cleared, decide=decide), "decided")
        finally:
            if worker.ident is not None:
                worker.join(3)
        self.assertEqual(outside, ["unrelated-launch"])
        self.assertEqual(len(self.calls), 1)

    def test_exit_during_review_preserves_the_sibling_answer_without_repeating_the_call(self):
        due = self.prepare((501, ["partial"]), (502, ["finished"]), settle=False)
        old, sibling = due.launches
        self.admission.settle(due.window.assignments[1].grant, native=sibling.native,
                              outcome="finished", stopped=True, reconciled=True,
                              evidence="sibling exit", cost="unknown")
        self.control("replace", issue=501, revision="changed")
        active = replace(old, active_evidence="confirmed live")
        checked = replace(due, control_version=1, launches=(active, sibling),
                          excluded=collect(window=due.window)[:1], exclusions=self.exclusion())
        journal = []

        def interrupted(fresh, brief):
            journal.append(self.lead(fresh, brief))
            self.admission.settle(due.window.assignments[0].grant, native=old.native,
                                  outcome="cancelled", stopped=True, reconciled=True,
                                  evidence="old worker exited", cost="unknown")
            return journal[0]

        with self.assertRaises(Hold):
            self.send(checked, decide=interrupted)
        self.store = ParentReturns(self.path, SCOPE)
        batch, = self.store.history()
        self.assertEqual(batch["status"], "reserved")
        self.assertEqual(journal[0].notices, ("502-1",))
        self.store.resolve(batch["id"], journal[0], current=lambda: SCOPE,
                           evidence="verified saved answer", basis="recovered")
        self.confirm()
        stopped = replace(old, no_final_message="verified cancellation without a message")
        after = replace(checked, launches=(stopped, sibling), history=history_ref(self.store),
                        previous=self.history(), evidence="verified exit and reviewed answer")
        self.assertEqual(self.send(after), "covered")
        self.assertEqual(self.store.history()[0]["basis"], "recovered")
        self.assertEqual(len(self.calls), 1)

    def test_cancellation_of_covered_progress_names_the_issue_with_an_opaque_notice(self):
        def opaque(window):
            patch = dict(notice="opaque-id")
            assignment = replace(window.assignments[0], notices=("opaque-id",))
            return replace(window, assignments=(assignment,) + window.assignments[1:],
                           reports=(replace(window.reports[0], **patch),) + window.reports[1:],
                           deliveries=(replace(window.deliveries[0], **patch),) + window.deliveries[1:])

        first = self.prepare((501, ["partial"]), settle=False)
        launch = first.launches[0]
        live = replace(launch, active_evidence="verified live")
        self.send(replace(first, window=opaque(first.window), launches=(live,)))
        self.confirm()
        self.admission.settle(first.window.assignments[0].grant, native=launch.native,
                              outcome="cancelled", stopped=True, reconciled=True,
                              cost="unknown", evidence="verified cancellation")
        sibling = self.prepare((502, ["finished"]))
        combined = opaque(reports_due((501, ["partial"]), (502, ["finished"])))
        silent = replace(launch, no_final_message="verified no terminal message")
        approval = replace(sibling, window=combined, launches=(silent, sibling.launches[0]))
        self.assertEqual(self.send(approval), "decided")
        self.assertEqual([r.child for r in self.calls[-1][0]], [502])
        cancelled, finished = self.briefs[-1].settlements
        self.assertEqual((cancelled.last_notice, cancelled.outcome), ("opaque-id", "cancelled"))
        self.assertEqual((cancelled.child, cancelled.attempt), (501, 2))
        self.assertEqual((finished.child, finished.attempt), (502, 2))
        active, = self.briefs[0].active
        self.assertEqual((active.child, active.attempt, active.last_notice), (501, 2, "opaque-id"))

    def test_cancelled_after_answer_requires_explicit_reconciliation_for_exclusion(self):
        self.check_replaced_exit("finished", "cancelled")

    def test_successful_exit_after_only_progress_cannot_create_a_finished_answer(self):
        self.check_replaced_exit("partial", "finished")

    def check_replaced_exit(self, last, exit_status):
        due = self.prepare((501, [last]), (502, ["finished"]), settle=False)
        self.control("replace", issue=501, revision="new instructions")
        for assignment, launch, outcome in zip(
            due.window.assignments, due.launches, (exit_status, "finished")
        ):
            self.admission.settle(assignment.grant, native=launch.native, outcome=outcome,
                                  stopped=True, reconciled=True, cost="unknown", evidence="exit")
        original, sibling = collect(window=due.window)
        approved = replace(due, control_version=1, excluded=(original,), exclusions=self.exclusion())
        with self.assertRaises(Hold):
            self.send(approved)
        recorded = replace(due.launches[0], reconciled_difference="verified exit and report")
        self.assertEqual(self.send(replace(approved, launches=(recorded, due.launches[1]))), "decided")
        self.assertEqual(self.calls[0][0], (sibling,))
        self.assertEqual([s.child for s in self.briefs[0].settlements], [502])
        self.assertEqual(original.outcome, last)
        self.assertEqual(self.admission.inspect()["attempts"][0]["outcome"], exit_status)

    @staticmethod
    def exit_summary(last_notice):
        return ExitSummary(last_notice=last_notice, evidence="receipt in issue 501",
                           contrary="weak sample", cost="unknown", blocker="worker stopped",
                           remaining="check the missing invoice", proposed="ask accounting")

    def stopped_after_progress(self, *outcomes, exit_outcome="cancelled"):
        active = self.prepare((501, list(outcomes)), settle=False)
        launch, = active.launches
        live = replace(launch, active_evidence="supervisor saw a running worker")
        self.assertEqual(self.send(replace(active, launches=(live,))), "decided")
        self.confirm()
        self.admission.settle(active.window.assignments[0].grant, native=launch.native,
                              stopped=True, reconciled=True, outcome=exit_outcome,
                              cost="private price", evidence="private receipt")
        stopped = replace(launch, no_final_message="private journal check",
                          exit_unanswered="private review of prior effects",
                          exit_summary=self.exit_summary(active.window.assignments[0].notices[-1]))
        return replace(active, launches=(stopped,), previous=self.history(), history=history_ref(self.store))

    def check_exits(self, approval, *, decide=None, authorized=None):
        return wake_with_exits(admission=self.admission, store=self.store, clearance=approval,
                               authorized=authorized or (lambda: approval), decide=decide or self.lead)

    def test_confirmed_progress_then_silent_stop_gets_one_new_decision_after_restart(self):
        stopped = self.stopped_after_progress("partial")
        original, = self.store.history()
        self.store = ParentReturns(self.path, SCOPE)
        self.admission = Admission(self.directory, **self.config)
        self.assertEqual(self.check_exits(stopped), "decided")
        before, response = self.store.history()
        self.assertEqual(before, original)
        self.assertEqual(response["status"], "decided")
        observation, = self.calls[-1][0]
        self.assertTrue(observation.is_exit)
        self.assertEqual((observation.child, observation.attempt, observation.outcome), (501, 2, "cancelled"))
        self.assertNotEqual(observation.notice, "501-1")
        settlement, = self.briefs[-1].settlements
        self.assertEqual(settlement.summary, self.exit_summary("501-1"))
        self.assertNotIn("receipt present", repr((observation, self.briefs[-1])))
        self.assertEqual(response["decision"]["notices"], [observation.notice])
        public = repr((observation, self.briefs[-1]))
        for secret in ("private price", "private receipt", "private review", "private journal"):
            self.assertNotIn(secret, public)
        with self.assertRaises(Hold):
            self.check_exits(stopped)
        self.confirm()
        self.store = ParentReturns(self.path, SCOPE)
        self.admission = Admission(self.directory, **self.config)
        replay = replace(stopped, previous=self.history(), history=history_ref(self.store))
        self.assertEqual(self.check_exits(replay), "covered")
        self.assertEqual(len(self.calls), 2)

    def test_fresh_lead_gets_the_approved_account_once_even_when_launch_order_differs(self):
        stopped = self.stopped_after_progress("partial", "stuck")
        sibling = self.prepare((502, ["finished"]))
        both = replace(sibling, launches=sibling.launches + stopped.launches,
                       window=reports_due((501, ["partial", "stuck"]), (502, ["finished"])))

        def respond(fresh, brief):
            observation, = (item for item in fresh if item.is_exit)
            settled, = (s for s in brief.settlements if s.exit_notice == observation.notice)
            account = settled.summary
            return replace(self.lead(fresh, brief), reason=account.contrary,
                           obligations=account.remaining, follow_up=account.proposed)

        self.assertEqual(self.check_exits(both, decide=respond), "decided")
        self.confirm()
        decision = self.store.history()[-1]["decision"]
        self.assertEqual((decision["reason"], decision["obligations"], decision["follow_up"]),
                         ("weak sample", "check the missing invoice", "ask accounting"))
        later = self.prepare((503, ["finished"]))
        again = replace(later, launches=stopped.launches + later.launches,
                        window=reports_due((501, ["partial", "stuck"]), (503, ["finished"])))
        self.assertEqual(self.check_exits(again), "decided")
        self.assertTrue(all(s.summary is None for s in self.briefs[-1].settlements))

    def test_missing_crossed_or_withdrawn_exit_evidence_holds_before_the_call(self):
        stopped = self.stopped_after_progress("partial", "stuck")
        launch, = stopped.launches
        for summary in (None, self.exit_summary("501-1")):
            with self.assertRaises(Hold):
                self.check_exits(replace(stopped, launches=(replace(launch, exit_summary=summary),)))
        revised = replace(launch, exit_summary=replace(launch.exit_summary, cost="revised"))
        with self.assertRaises(Hold):
            self.check_exits(stopped, authorized=lambda: replace(stopped, launches=(revised,)))
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(len(self.store.history()), 1)

    def test_an_exit_with_an_uncertain_response_is_never_retried(self):
        stopped = self.stopped_after_progress("stuck", exit_outcome="failed")
        def lost(fresh, brief):
            self.lead(fresh, brief)
            raise RuntimeError("response lost")

        with self.assertRaises(Hold):
            self.check_exits(stopped, decide=lost)
        self.store = ParentReturns(self.path, SCOPE)
        self.assertEqual(self.store.history()[-1]["status"], "reserved")
        with self.assertRaises(Hold):
            self.check_exits(stopped)
        self.assertEqual(len(self.calls), 2)

    def test_sibling_and_unanswered_exit_share_one_decision_after_prior_progress(self):
        stopped = self.stopped_after_progress("stuck", exit_outcome="failed")
        sibling = self.prepare((502, ["finished"]))
        both = replace(sibling, launches=stopped.launches + sibling.launches,
                       window=reports_due((501, ["stuck"]), (502, ["finished"])))
        self.assertEqual(self.check_exits(both), "decided")
        worker, exit_record = self.calls[-1][0]
        self.assertEqual((worker.notice, exit_record.child, exit_record.outcome), ("502-1", 501, "failed"))
        self.assertEqual(self.briefs[-1].settlements[0].exit_notice, exit_record.notice)
        self.assertEqual(self.store.history()[-1]["decision"]["notices"], ["502-1", exit_record.notice])
        self.confirm()
        self.control("replace", issue=501, revision="changed")
        another = self.prepare((503, ["finished"]))
        replaced = replace(another, launches=stopped.launches + another.launches,
                           window=reports_due((501, ["stuck"]), (503, ["finished"])),
                           excluded=collect(window=stopped.window), exclusions=self.exclusion(),
                           previous=self.history("501-1"))
        with self.assertRaises(Hold):
            self.check_exits(replaced)
        current = replace(replaced, previous=self.history("501-1", exit_record.notice))
        late = reports_due((501, ["stuck", "failed"]), (503, ["finished"]))
        new_claim = replace(current.launches[0], no_final_message=None, exit_unanswered=None)
        conflict = replace(current, window=late, launches=(new_claim, current.launches[1]),
                           excluded=collect(window=late)[:2], exclusions=self.exclusion("501-1", "501-2"))
        for route in (self.send, self.check_exits):
            with self.assertRaises(Hold):
                route(conflict)
        self.assertEqual(self.check_exits(current), "decided")
        self.assertEqual([r.notice for r in self.calls[-1][0]], ["503-1"])

    def test_previous_sibling_might_have_answered_exit_so_no_call_without_reconciliation(self):
        stopped = self.stopped_after_progress("partial")
        sibling = self.prepare((502, ["finished"]))
        unknown = replace(stopped.launches[0], exit_unanswered=None)
        both = replace(sibling, launches=(unknown,) + sibling.launches,
                       window=reports_due((501, ["partial"]), (502, ["finished"])))
        self.assertEqual(self.send(both), "decided")
        self.confirm()
        with self.assertRaises(Hold):
            self.check_exits(replace(both, previous=self.history(), history=history_ref(self.store)))
        self.assertEqual(len(self.calls), 2)

    def test_omitted_progress_and_a_pause_each_hold_the_exit(self):
        stopped = self.stopped_after_progress("partial", "stuck")
        shorter = replace(stopped, window=reports_due((501, ["partial"])))
        with self.assertRaises(Hold):
            self.check_exits(shorter)
        self.control("pause")
        with self.assertRaises(Hold):
            self.check_exits(stopped)
        self.assertEqual(len(self.store.history()), 1)

    def test_confirmation_covers_exit_even_without_another_unanswered_attestation(self):
        stopped = self.stopped_after_progress("partial")
        self.check_exits(stopped)
        self.confirm()
        launch = replace(stopped.launches[0], exit_unanswered=None, no_final_message="second verification",
                         exit_summary=None)
        again = replace(stopped, launches=(launch,), previous=self.history(), history=history_ref(self.store))
        self.assertEqual(self.check_exits(again), "covered")
        later = collect(window=reports_due((501, ["partial", "cancelled"])))[-1]
        with self.assertRaises(Hold):
            self.store.wake((later,), current=lambda: SCOPE, decide=self.lead)
        changed = replace(SCOPE, revision="next")
        self.store.handover(changed, current=lambda: changed, evidence="change", obligations="retain work")
        with self.assertRaises(Hold):
            ParentReturns(self.path, changed).accept_late(
                later, Decision(action="stop", reason="too late", notices=(later.notice,),
                                obligations="retain", follow_up="verify"),
                current=lambda: changed, evidence="late reply")
        self.assertEqual(len(self.calls), 2)

    def test_exit_and_new_progress_commit_together_and_later_progress_keeps_version_four(self):
        original = self.prepare((501, ["stuck"]), settle=False)
        launch = replace(original.launches[0], no_final_message="reconciled",
                         exit_unanswered="no prior response", exit_summary=self.exit_summary("501-1"))
        self.admission.settle(original.window.assignments[0].grant, native=launch.native,
                              outcome="failed", cost="unknown", evidence="verified", stopped=True,
                              reconciled=True)
        stopped = replace(original, launches=(launch,))
        with sqlite3.connect(self.path) as db:
            db.execute("""CREATE TRIGGER fail_exit BEFORE INSERT ON receipts WHEN NEW.ordinal=0
                          BEGIN SELECT RAISE(ABORT, 'interrupted'); END""")
            with self.assertRaises(Hold):
                self.check_exits(stopped)
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (2,))
            self.assertEqual(self.store.history(), [])
            db.execute("DROP TRIGGER fail_exit")
        self.assertEqual(self.check_exits(stopped), "decided")
        self.assertEqual([r.is_exit for r in self.calls[0][0]], [False, True])
        self.confirm()
        partial = self.prepare((502, ["partial"]), settle=False)
        live = replace(partial.launches[0], active_evidence="still working")
        self.assertEqual(self.check_exits(replace(partial, launches=(live,))), "decided")
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (4,))
