"""A supervisor reconciles a real decision with the lead's narrower summary."""

import json
import unittest
from dataclasses import replace
from scripts.foreman_decisions import (
    Batch,
    Evidence,
    check_history,
    resume,
    Hold,
    Mandate,
    Proposal,
    Report,
    continuation,
    commission,
    decide,
    handover,
    late_decision,
    require_reconciled,
    project,
    recover,
)

RESEARCH = Mandate(
    project="sample/tools",
    run="delivery",
    path=(1, 2),
    revision="r1",
    mode="research",
    role="lead",
    authority="approved research brief",
    outcome="Change one worker's instructions without losing other work",
    comparisons=("local supervisor", "runner control"),
    obligations=("local start", "runner observation"),
    duties=(
        ("question", "Can we prevent duplicate starts?"),
        ("alternatives", "local and runner"),
        ("evidence", "observe actual processes"),
        ("allocation", "two isolated starts"),
    ),
)
BUILD = replace(
    RESEARCH,
    mode="implementation",
    revision="r2",
    authority="approval for local start",
    duties=(
        ("accepted behavior", "reject uncertain retries"),
        ("dependencies", "local store"),
        ("verification", "crash before launch reply"),
        ("review", "independent provider"),
        ("documentation", "recovery steps"),
    ),
)
START = Report(
    notice="launch",
    child=3,
    revision="r1",
    evidence="two starts held before release",
    outcome="finished",
    blocker="none",
)
GAP = Report(
    notice="inside",
    child=4,
    revision="r1",
    evidence="an existing process can start inference",
    outcome="stuck",
    blocker="no acknowledgement inside the runner",
)
EXPECTED = Batch(
    scope=RESEARCH, children=(3, 4), reports=(START, GAP), triggers=("success", "blocker")
)
CHOICE = Proposal(
    action="redirect",
    reason="local launch control does not cover delayed inference",
    responses=(
        ("inside", "accept", "inspect the later boundary"),
        ("launch", "accept", "retain the check"),
    ),
    closed=(("local start", "process monitor confirms no start before release"),),
    next_step="ask for a runner acknowledgement",
    rival="test more local retries",
    reversal="the runner already observes every pause before inference",
)


def record():
    return decide(batch=EXPECTED, proposal=CHOICE)


class LeadDecision(unittest.TestCase):
    def test_fresh_lead_sees_the_open_question(self):
        saved = json.loads(json.dumps(record()))
        self.assertEqual(saved["remaining"], ["runner observation"])
        decision = project(saved)
        self.assertEqual(decision["notices"], ("launch", "inside"))
        self.assertIn(CHOICE.next_step, decision["follow_up"])
        recovered = recover(batch=EXPECTED, record=saved, decision=decision)
        self.assertEqual(recovered["notification"], "pending")
        self.assertEqual(recovered["next_step"], CHOICE.next_step)
        self.assertEqual(recovered["remaining"], ["runner observation"])
        self.assertEqual(
            recover(batch=EXPECTED, record=saved, decision=decision, notified="parent receipt 17")[
                "notification"
            ],
            "parent receipt 17",
        )

    def test_rejected_evidence_still_needs_a_reason(self):
        for answers in (
            CHOICE.responses[1:],
            CHOICE.responses * 2,
            (("inside", "decline", " "), CHOICE.responses[1]),
            (("unknown", "defer", "later"), CHOICE.responses[1]),
        ):
            with self.assertRaises(Hold):
                decide(batch=EXPECTED, proposal=replace(CHOICE, responses=answers))

    def test_leaf_cannot_decide_and_research_cannot_omit_its_question(self):
        for bad in (
            dict(role="leaf"),
            dict(duties=BUILD.duties),
            dict(path=(1, True)),
            dict(path=(1, 2, 1)),
        ):
            with self.assertRaises(Hold):
                decide(batch=replace(EXPECTED, scope=replace(RESEARCH, **bad)), proposal=CHOICE)

    def test_stale_and_unassigned_children_cannot_supply_the_decision(self):
        for bad in (dict(child=2), dict(child=99), dict(revision="old"), dict(notice="inside")):
            with self.assertRaises(Hold):
                decide(
                    batch=replace(EXPECTED, reports=(replace(START, **bad), GAP)), proposal=CHOICE
                )
        with self.assertRaises(Hold):
            decide(batch=replace(EXPECTED, triggers=("success",)), proposal=CHOICE)

    def test_continuation_requires_a_reason_to_reconsider(self):
        for trigger in ("success", "blocker", "contrary", "resources"):
            batch = replace(EXPECTED, reports=(START,), triggers=(trigger,))
            keep = replace(
                CHOICE,
                action="continue",
                responses=CHOICE.responses[1:],
                closed=(),
                reason="verify restart before relying on local control",
            )
            self.assertEqual(
                decide(batch=batch, proposal=keep)["remaining"], list(RESEARCH.obligations)
            )
            for bad in (dict(reversal=" "), dict(rival=""), dict(no_rival="none")):
                with self.assertRaises(Hold):
                    decide(batch=batch, proposal=replace(keep, **bad))
            decide(
                batch=batch,
                proposal=replace(keep, rival="", no_rival="only the agreed fix is in scope"),
            )

    def test_stop_cannot_silently_erase_open_work(self):
        stop = replace(CHOICE, action="stop", closed=())
        self.assertEqual(
            decide(batch=EXPECTED, proposal=stop)["remaining"], list(RESEARCH.obligations)
        )
        for closure in ((("unknown", "checked"),), CHOICE.closed * 2, (("local start", " "),)):
            with self.assertRaises(Hold):
                decide(batch=EXPECTED, proposal=replace(stop, closed=closure))

    def test_replacement_requires_the_effective_decision_and_full_record(self):
        saved = record()
        summary = project(saved)
        for key in summary:
            with self.assertRaises(Hold):
                recover(batch=EXPECTED, record=saved, decision=dict(summary, **{key: "corrected"}))
        for bad in (None, {}, dict(saved, remaining=[]), dict(saved, extra=True)):
            with self.assertRaises(Hold):
                recover(batch=EXPECTED, record=bad, decision=summary)
        other = replace(EXPECTED, reports=(replace(START, evidence="changed"), GAP))
        with self.assertRaises(Hold):
            recover(batch=other, record=saved, decision=summary)

    def test_only_an_authorized_handoff_can_change_the_mandate(self):
        handover(
            pending_late=(),
            prior=RESEARCH,
            new=BUILD,
            approval=BUILD.authority,
            affected=("local start",),
        )
        revisit = replace(RESEARCH, revision="r3", authority="reopen runner question")
        handover(
            pending_late=(),
            prior=BUILD,
            new=revisit,
            approval=revisit.authority,
            affected=("runner observation",),
        )
        for bad in (
            dict(revision="r1"),
            dict(path=(1, 5)),
            dict(project="other/tools"),
            dict(comparisons=("local supervisor",)),
            dict(obligations=("local start",)),
            dict(role="leaf"),
        ):
            with self.assertRaises(Hold):
                handover(
                    pending_late=(),
                    prior=RESEARCH,
                    new=replace(BUILD, **bad),
                    approval=BUILD.authority,
                    affected=("local start",),
                )
        for approval, affected in [
            ("prototype passed", ("local start",)),
            (BUILD.authority, ()),
            (BUILD.authority, ("unrelated",)),
        ]:
            with self.assertRaises(Hold):
                handover(
                    pending_late=(), prior=RESEARCH, new=BUILD, approval=approval, affected=affected
                )

    def test_one_child_can_report_twice_while_another_is_working(self):
        follow = replace(START, notice="second", evidence="restart replay held")
        batch = replace(EXPECTED, reports=(START, follow), triggers=("success",))
        proposal = replace(
            CHOICE, responses=(CHOICE.responses[1], ("second", "defer", "verify costs"))
        )
        self.assertEqual(
            project(decide(batch=batch, proposal=proposal))["notices"], ("launch", "second")
        )
        with self.assertRaises(Hold):
            decide(batch=batch, proposal=replace(proposal, responses=proposal.responses[:1]))

    def test_mode_change_cannot_smuggle_in_extra_work(self):
        with self.assertRaises(Hold):
            handover(
                pending_late=(),
                prior=RESEARCH,
                new=replace(BUILD, obligations=BUILD.obligations + ("release",)),
                approval=BUILD.authority,
                affected=("local start",),
            )

    def test_supervisor_carries_forward_only_verified_outstanding_work(self):
        saved = record()
        remaining = tuple(
            recover(batch=EXPECTED, record=saved, decision=project(saved))["remaining"]
        )
        self.assertEqual(remaining, ("runner observation",))
        handover(
            pending_late=(),
            prior=replace(RESEARCH, obligations=remaining),
            new=replace(
                BUILD,
                obligations=remaining,
                authority="approved runner check",
                duties=(("accepted behavior", "verify observed pause"),) + BUILD.duties[1:],
            ),
            approval="approved runner check",
            affected=remaining,
        )

    def test_two_decisions_do_not_restore_closed_work(self):
        first = record()
        inputs = dict(batch=EXPECTED, record=first, decision=project(first))
        current = continuation(pending_late=(), active=RESEARCH, history=(Evidence(**inputs),))
        self.assertEqual(current.obligations, ("runner observation",))
        follow = replace(GAP, notice="runner check", evidence="observed wake after pause")
        second = replace(EXPECTED, scope=current, reports=(follow,), triggers=("blocker",))
        answer = replace(CHOICE, responses=(("runner check", "accept", "keep manual"),), closed=())
        saved = decide(batch=second, proposal=answer)
        self.assertEqual(saved["remaining"], ["runner observation"])
        later = Evidence(batch=second, record=saved, decision=project(saved))
        first_step = Evidence(**inputs)
        self.assertEqual(
            continuation(pending_late=(), active=RESEARCH, history=(first_step, later)), current
        )
        for history in (
            (),
            (later,),
            (first_step, replace(later, batch=EXPECTED)),
            (replace(first_step, decision=dict(inputs["decision"], reason="replaced")), later),
        ):
            with self.assertRaises(Hold):
                continuation(pending_late=(), active=RESEARCH, history=history)

    def test_cancelled_and_partial_keep_their_exact_outcomes(self):
        cancelled = replace(GAP, outcome="cancelled", blocker="authority revoked")
        partial = replace(START, outcome="partial")
        batch = replace(EXPECTED, reports=(partial, cancelled))
        result = decide(batch=batch, proposal=replace(CHOICE, closed=()))
        self.assertEqual(
            [r["outcome"] for r in result["batch"]["reports"]], ["partial", "cancelled"]
        )
        with self.assertRaises(Hold):
            replace(batch, triggers=("success",))

    def test_completed_research_requires_separate_exact_delivery_approval(self):
        complete = replace(
            CHOICE,
            action="stop",
            closed=CHOICE.closed + (("runner observation", "wake confirmed"),),
        )
        saved = decide(batch=EXPECTED, proposal=complete)
        source = dict(batch=EXPECTED, record=saved, decision=project(saved))
        self.assertIsNone(
            continuation(pending_late=(), active=RESEARCH, history=(Evidence(**source),))
        )
        origin = dict(active=RESEARCH, history=(Evidence(**source),))
        delivery = replace(BUILD, obligations=("preserve notification",))
        commission(pending_late=(), **origin, approved=delivery, proposed=delivery)
        with self.assertRaises(Hold):
            continuation(pending_late=(), active=delivery, history=(Evidence(**source),))
        copied = replace(delivery, authority=RESEARCH.authority)
        with self.assertRaises(Hold):
            commission(pending_late=(), **origin, approved=copied, proposed=copied)
        with self.assertRaises(Hold):
            commission(pending_late=(), **origin, approved=None, proposed=delivery)
        with self.assertRaises(Hold):
            commission(
                pending_late=(),
                **origin,
                approved=delivery,
                proposed=replace(delivery, obligations=("release",)),
            )
        for bad in (
            dict(comparisons=()),
            dict(revision="r1"),
            dict(path=(1, 7)),
            dict(role="leaf"),
        ):
            changed = replace(delivery, **bad)
            with self.assertRaises(Hold):
                commission(pending_late=(), **origin, approved=changed, proposed=changed)
        partial = record()
        with self.assertRaises(Hold):
            commission(
                pending_late=(),
                active=RESEARCH,
                history=(Evidence(batch=EXPECTED, record=partial, decision=project(partial)),),
                approved=delivery,
                proposed=delivery,
            )

    def test_research_permission_is_not_delivery_approval(self):
        copied = replace(BUILD, authority=RESEARCH.authority)
        with self.assertRaises(Hold):
            handover(
                pending_late=(),
                prior=RESEARCH,
                new=copied,
                approval=RESEARCH.authority,
                affected=("local start",),
            )

    def test_restart_before_first_delivery_decision_keeps_new_mandate(self):
        prior = record()
        source = dict(batch=EXPECTED, record=prior, decision=project(prior))
        current = continuation(pending_late=(), active=RESEARCH, history=(Evidence(**source),))
        delivery = replace(BUILD, obligations=current.obligations)
        handover(
            pending_late=(),
            prior=current,
            new=delivery,
            approval=delivery.authority,
            affected=current.obligations,
        )
        with self.assertRaises(Hold):
            continuation(pending_late=(), active=delivery, history=(Evidence(**source),))
        follow = replace(GAP, revision=delivery.revision, notice="after switch")
        batch = Batch(scope=delivery, children=(4,), reports=(follow,), triggers=("blocker",))
        proposal = replace(CHOICE, responses=(("after switch", "accept", "pause"),), closed=())
        saved = decide(batch=batch, proposal=proposal)
        restored = continuation(
            pending_late=(),
            active=delivery,
            history=(Evidence(batch=batch, record=saved, decision=project(saved)),),
        )
        self.assertEqual(restored, delivery)

    def test_stop_and_escalation_keep_unresolved_work_on_hold_after_restart(self):
        for action in ("stop", "escalate"):
            choice = replace(CHOICE, action=action, closed=())
            saved = decide(batch=EXPECTED, proposal=choice)
            source = dict(
                batch=EXPECTED, record=json.loads(json.dumps(saved)), decision=project(saved)
            )
            with self.assertRaises(Hold):
                continuation(pending_late=(), active=RESEARCH, history=(Evidence(**source),))
            status = recover(**source)
            self.assertEqual(status["action"], action)
            self.assertEqual(status["reason"], choice.reason)
            self.assertEqual(status["remaining"], list(RESEARCH.obligations))

    def test_second_report_cannot_restart_or_finish_work_while_held(self):
        later = replace(GAP, notice="second", evidence="another observation")
        batch = replace(EXPECTED, reports=(later,), triggers=("blocker",))
        reply = replace(CHOICE, responses=(("second", "defer", "await permission"),), closed=())
        for action in ("stop", "escalate"):
            first = evidence(EXPECTED, replace(CHOICE, action=action, closed=()))
            for attempt in (
                replace(reply, action="continue"),
                replace(reply, action="stop", closed=CHOICE.closed),
                replace(
                    reply, action="stop", closed=tuple((o, "proof") for o in RESEARCH.obligations)
                ),
            ):
                history = (first, evidence(batch, attempt))
                with self.assertRaises(Hold):
                    continuation(pending_late=(), active=RESEARCH, history=history)
                with self.assertRaises(Hold):
                    commission(
                        pending_late=(),
                        active=RESEARCH,
                        history=history,
                        approved=BUILD,
                        proposed=BUILD,
                    )

    def test_late_decision_remains_held_until_exact_same_mode_approval(self):
        first = evidence(EXPECTED, replace(CHOICE, action="escalate"))
        open_work = replace(RESEARCH, obligations=("runner observation",))
        later = replace(GAP, notice="second", evidence="another observation")
        batch = replace(EXPECTED, scope=open_work, reports=(later,), triggers=("blocker",))
        reply = replace(
            CHOICE, action="stop", responses=(("second", "accept", "use on restart"),), closed=()
        )
        history = (first, evidence(batch, reply))
        self.assertEqual(check_history(active=RESEARCH, history=history), (open_work, True))
        with self.assertRaises(Hold):
            continuation(pending_late=(), active=RESEARCH, history=history)
        approved = replace(open_work, revision="r3", authority="owner response to escalation")
        for changed in (
            replace(approved, revision="r1"),
            replace(approved, authority=RESEARCH.authority),
            replace(approved, obligations=RESEARCH.obligations),
            replace(approved, comparisons=()),
            replace(approved, duties=tuple(reversed(approved.duties))),
            replace(BUILD, obligations=open_work.obligations),
        ):
            with self.assertRaises(Hold):
                resume(
                    pending_late=(),
                    active=RESEARCH,
                    history=history,
                    approved=changed,
                    proposed=changed,
                )
        for missing in (None, replace(approved, revision="r4")):
            with self.assertRaises(Hold):
                resume(
                    pending_late=(),
                    active=RESEARCH,
                    history=history,
                    approved=missing,
                    proposed=approved,
                )
        resume(
            pending_late=(), active=RESEARCH, history=history, approved=approved, proposed=approved
        )
        resumed = replace(
            batch, scope=approved, reports=(replace(later, notice="new", revision="r3"),)
        )
        proceed = replace(reply, action="continue", responses=(("new", "accept", "verify"),))
        self.assertEqual(
            continuation(pending_late=(), active=approved, history=(evidence(resumed, proceed),)),
            approved,
        )

    def test_correction_retains_the_original_hold_and_remaining_work(self):
        stop = replace(CHOICE, action="stop")
        first = evidence(EXPECTED, stop)
        amended = evidence(EXPECTED, replace(stop, reason="missing approval"), superseded=(first,))
        history = (amended,)
        remaining, held = check_history(active=RESEARCH, history=history)
        self.assertTrue(held)
        self.assertEqual(remaining.obligations, ("runner observation",))
        for correction in (CHOICE, replace(stop, closed=())):
            revised = evidence(EXPECTED, correction, superseded=(first,))
            with self.assertRaises(Hold):
                check_history(active=RESEARCH, history=(revised,))

    def test_history_rejects_duplicate_and_post_completion_reports(self):
        active = evidence(EXPECTED, replace(CHOICE, closed=()))
        finished = evidence(
            EXPECTED, replace(CHOICE, closed=tuple((o, "proof") for o in RESEARCH.obligations))
        )
        for history in ((active, active), (finished, active)):
            with self.assertRaises(Hold):
                check_history(active=RESEARCH, history=history)

    def test_post_completion_report_waits_for_an_authorized_answer(self):
        done = tuple((o, "proof") for o in RESEARCH.obligations)
        history = (evidence(EXPECTED, replace(CHOICE, action="stop", closed=done)),)
        batch, reply = contrary_report()
        record = late_decision(active=RESEARCH, history=history, batch=batch, proposal=reply)
        self.assertEqual(record["remaining"], [])
        self.assertEqual(project(record)["notices"], ("unseen",))
        self.assertEqual(check_history(active=RESEARCH, history=history), (None, False))
        with self.assertRaises(Hold):
            recover(batch=batch, record=record, decision=project(record))
        delivery = dict(active=RESEARCH, history=history, approved=BUILD, proposed=BUILD)
        with self.assertRaises(Hold):
            commission(**delivery, pending_late=("unseen",))
        # The supervisor independently verifies the owner's answer against this exact record.
        commission(**delivery, pending_late=())
        for invalid in (replace(reply, action="continue"), replace(reply, closed=done)):
            with self.assertRaises(Hold):
                late_decision(active=RESEARCH, history=history, batch=batch, proposal=invalid)
        with self.assertRaises(Hold):
            late_decision(active=RESEARCH, history=(), batch=batch, proposal=reply)

    def test_late_report_preserves_the_history_used_for_handover_and_commission(self):
        batch, reply = contrary_report()
        partial = (evidence(EXPECTED, CHOICE),)
        prior = continuation(active=RESEARCH, history=partial, pending_late=())
        delivery = replace(BUILD, obligations=prior.obligations)
        transition = dict(
            prior=prior, new=delivery, approval=delivery.authority, affected=prior.obligations
        )
        with self.assertRaises(Hold):
            handover(**transition, pending_late=("unseen",))
        handover(**transition, pending_late=())
        done = tuple((o, "proof") for o in RESEARCH.obligations)
        finished = (evidence(EXPECTED, replace(CHOICE, action="stop", closed=done)),)
        commission(
            active=RESEARCH, history=finished, approved=BUILD, proposed=BUILD, pending_late=()
        )
        for active in (delivery, BUILD):
            record = late_decision(active=active, history=(), batch=batch, proposal=reply)
            self.assertEqual(record["batch"]["scope"]["revision"], RESEARCH.revision)
            self.assertEqual(record["deciding_mandate"]["revision"], active.revision)
            self.assertEqual(record["remaining"], list(active.obligations))
            with self.assertRaises(Hold):
                require_reconciled(pending_late=("unseen",))
            with self.assertRaises(Hold):
                late_decision(
                    active=active, history=(), batch=batch, proposal=replace(reply, closed=done)
                )
        self.assertEqual(check_history(active=RESEARCH, history=partial), (prior, False))
        self.assertEqual(check_history(active=RESEARCH, history=finished), (None, False))

    def test_supervisor_resolves_an_interrupted_pair_under_new_instructions(self):
        from dataclasses import asdict
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from scripts.parent_returns import Decision, ParentReturns, Return, Scope

        def scope(mandate):
            return Scope(**{k: getattr(mandate, k) for k in Scope.__dataclass_fields__})

        def interrupted(fresh, prior):
            raise TimeoutError

        old, new = scope(RESEARCH), scope(BUILD)
        pair = tuple(
            Return(
                **asdict(report),
                attempt=1,
                ordinal=1,
                contrary="check the runner",
                cost="unknown",
                remaining="investigate",
                proposed="pause",
                completed="2026-12-30T01:00:00Z",
            )
            for report in EXPECTED.reports
        )
        with TemporaryDirectory() as folder:
            path = Path(folder) / "returns.db"
            store = ParentReturns.create(path, old)
            with self.assertRaises(TimeoutError):
                store.wake(pair, current=lambda: old, decide=interrupted)
            (row,) = store.history()
            self.assertEqual(row["status"], "reserved")
            store.handover(
                new,
                current=lambda: new,
                evidence=BUILD.authority,
                obligations=json.dumps(BUILD.obligations),
            )
            current = ParentReturns(path, new)
            reply = replace(CHOICE, action="escalate", closed=())
            record = late_decision(active=BUILD, history=(), batch=EXPECTED, proposal=reply)
            decision = Decision(**project(record))
            current.resolve(
                row["id"],
                decision,
                current=lambda: new,
                basis="supervisor",
                evidence="both reports verified, original caller stopped without an answer",
            )
            current.confirm(row["id"], decision, current=lambda: new, tracker="issue/2")
            reopened = ParentReturns(path, new)
            (saved,) = reopened.history()
            self.assertEqual(saved["decision"], json.loads(json.dumps(asdict(decision))))
            self.assertEqual(saved["decision"]["notices"], ["launch", "inside"])
            self.assertEqual(saved["deciding_revision"], BUILD.revision)
            self.assertEqual(saved["status"], "confirmed")
            self.assertEqual(
                reopened.wake(pair, current=lambda: new, decide=interrupted), "covered"
            )

    def test_late_clearance_cannot_release_an_ordinary_escalation(self):
        held = (evidence(EXPECTED, replace(CHOICE, action="escalate", closed=())),)
        new = replace(RESEARCH, revision="next", authority="owner response")
        with self.assertRaises(Hold):
            resume(
                active=RESEARCH, history=held, approved=new, proposed=new, pending_late=("unseen",)
            )
        with self.assertRaises(Hold):
            continuation(active=RESEARCH, history=held, pending_late=())


class IntegrationDecision(unittest.TestCase):
    def setUp(self):
        from scripts import foreman_decisions as api
        self.api = api
        self.opportunity = api.Opportunity(notice="launch", step="exercise the parent handoff")
        report = replace(
            START, revision=BUILD.revision,
            evidence="patch passes locally, parent receipt still needed manual relay",
        )
        self.batch = Batch(
            scope=BUILD, children=(3,), reports=(report,), triggers=(),
            opportunity=self.opportunity,
        )
        self.plan = api.IntegrationPlan(
            opportunity=self.opportunity, check="parent records one receipt for the ordinary change",
        )
        self.proposal = Proposal(
            action="continue", reason="the working patch still needs a handoff test",
            responses=(("launch", "accept", "exercise the parent receipt"),),
            next_step="send the next approved ordinary change through the parent handoff",
            integration=self.plan,
        )

    def saved(self, proposal=None):
        saved = decide(batch=self.batch, proposal=proposal or self.proposal)
        return dict(batch=self.batch, record=saved, decision=project(saved))

    def test_integration_plans_reject_full_closure(self):
        blocked = replace(
            self.plan, check="", intended=self.proposal.next_step,
            blocker="runner offline", owner="runner maintainer", revisit="runner online",
        )
        for plan in (self.plan, blocked):
            with self.subTest(plan=plan):
                proposal = replace(
                    self.proposal, integration=plan,
                    closed=tuple((o, "verified") for o in BUILD.obligations),
                )
                with self.assertRaisesRegex(Hold, "integration plan requires an open obligation"):
                    decide(batch=self.batch, proposal=proposal)

    def test_partial_integration_closure_allows_later_report_to_complete(self):
        blocked = replace(
            self.plan, check="", intended=self.proposal.next_step,
            blocker="runner offline", owner="runner maintainer", revisit="runner online",
        )
        for plan in (self.plan, blocked):
            with self.subTest(plan=plan):
                first = evidence(
                    self.batch, replace(
                        self.proposal, integration=plan,
                        closed=(("local start", "local launch verified"),),
                    ),
                )
                before = json.dumps(first.record, sort_keys=True)
                history = (first,)
                current = continuation(pending_late=(), active=BUILD, history=history)
                self.assertEqual(current.obligations, ("runner observation",))
                self.assertEqual(check_history(active=BUILD, history=history), (current, False))
                report = replace(
                    self.batch.reports[0], notice="receipt verified",
                    evidence="runner online and parent recorded one receipt",
                )
                batch = replace(
                    self.batch, scope=current, reports=(report,), opportunity=None,
                )
                proposal = replace(
                    self.proposal, action="stop", integration=None,
                    responses=(("receipt verified", "accept", "handoff verified"),),
                    closed=(("runner observation", "parent receipt verified"),),
                    next_step="notify the parent of completion",
                )
                history += (evidence(batch, proposal),)
                self.assertEqual(check_history(active=BUILD, history=history), (None, False))
                self.assertIsNone(continuation(pending_late=(), active=BUILD, history=history))
                self.assertEqual(json.dumps(first.record, sort_keys=True), before)

    def test_separate_late_blocked_plan_keeps_completed_history_closed(self):
        batch = replace(self.batch, opportunity=None)
        proposal = replace(
            self.proposal, action="stop", integration=None,
            closed=tuple((o, "verified") for o in BUILD.obligations),
            next_step="notify the parent of completion",
        )
        first = evidence(batch, proposal)
        history = (first,)
        before = json.dumps(first.record, sort_keys=True)
        opportunity = replace(self.opportunity, notice="late handoff")
        late_batch = replace(
            self.batch, opportunity=opportunity,
            reports=(replace(self.batch.reports[0], notice=opportunity.notice),),
        )
        plan = self.api.IntegrationPlan(
            opportunity=opportunity, intended=self.proposal.next_step,
            blocker="new scope approval needed", owner="supervisor",
            revisit="owner decides the scope",
        )
        reply = replace(
            self.proposal, action="escalate", integration=plan,
            responses=((opportunity.notice, "defer", "await scope approval"),),
        )
        saved = late_decision(active=BUILD, history=history, batch=late_batch, proposal=reply)
        self.assertEqual(saved["kind"], "late")
        self.assertEqual(saved["remaining"], [])
        self.assertEqual(saved["proposal"]["integration"]["owner"], "supervisor")
        self.assertEqual(
            late_decision(active=BUILD, history=history, batch=late_batch, proposal=reply), saved
        )
        self.assertEqual(check_history(active=BUILD, history=history), (None, False))
        self.assertIsNone(continuation(pending_late=(), active=BUILD, history=history))
        self.assertEqual(json.dumps(first.record, sort_keys=True), before)

    def test_green_patch_requires_handoff_plan_with_or_without_triggers(self):
        for triggers in ((), ("success",), ("blocker",), ("contrary",), ("resources",)):
            with self.subTest(triggers=triggers):
                batch = replace(self.batch, triggers=triggers)
                proposal = replace(
                    self.proposal, no_rival="the approved handoff is the next bounded task",
                    reversal="a verified receipt already covers this handoff",
                )
                saved = decide(batch=batch, proposal=proposal)
                status = recover(batch=batch, record=saved, decision=project(saved))
                self.assertEqual(status["integration"]["opportunity"]["step"], self.opportunity.step)
                self.assertEqual(status["next_step"], proposal.next_step)
                self.assertEqual(status["remaining"], list(BUILD.obligations))
                with self.assertRaises(Hold):
                    decide(batch=batch, proposal=replace(proposal, integration=None))

    def test_rejects_orphan_missing_stale_and_unrelated_opportunities(self):
        for batch, proposal in (
            (replace(self.batch, opportunity=None), self.proposal),
            (self.batch, replace(self.proposal, integration=None)),
            (self.batch, replace(self.proposal, integration=replace(
                self.plan, opportunity=replace(self.opportunity, step="another step")))),
            (self.batch, replace(self.proposal, integration=replace(
                self.plan, opportunity=replace(self.opportunity, notice="other")))),
        ):
            with self.assertRaises(Hold):
                decide(batch=batch, proposal=proposal)
        for changes in (
            dict(opportunity=replace(self.opportunity, notice="unrelated")),
            dict(opportunity={"notice": "launch", "step": "handoff"}),
            dict(scope=RESEARCH, reports=(START,)),
            dict(reports=(replace(self.batch.reports[0], revision="stale"),)),
        ):
            with self.assertRaises(Hold):
                replace(self.batch, **changes)
        for changes in (dict(notice=" "), dict(step=""), dict(step=3)):
            with self.assertRaises(Hold):
                replace(self.opportunity, **changes)

    def test_immediate_plan_cannot_stop_defer_decline_or_be_late(self):
        for changes in (
            dict(action="stop"), dict(action="escalate"),
            dict(responses=(("launch", "defer", "later"),)),
            dict(responses=(("launch", "decline", "skip"),)),
        ):
            with self.assertRaises(Hold):
                decide(batch=self.batch, proposal=replace(self.proposal, **changes))
        active = replace(BUILD, revision="r3", authority="new approval")
        for action in ("continue", "stop", "escalate"):
            with self.assertRaises(Hold):
                late_decision(
                    active=active, history=(), batch=self.batch,
                    proposal=replace(self.proposal, action=action),
                )

    def test_blocked_plan_recovers_intention_owner_and_return_trigger(self):
        plan = self.api.IntegrationPlan(
            opportunity=self.opportunity, intended=self.proposal.next_step,
            blocker="parent runner unavailable", owner="runner maintainer",
            revisit="runner health check succeeds",
        )
        proposal = replace(self.proposal, action="escalate", integration=plan)
        inputs = self.saved(proposal)
        status = recover(**inputs)
        self.assertEqual(status["integration"]["intended"], self.proposal.next_step)
        self.assertEqual(status["integration"]["owner"], "runner maintainer")
        self.assertEqual(status["integration"]["revisit"], "runner health check succeeds")
        self.assertEqual(check_history(active=BUILD, history=(Evidence(**inputs),)), (BUILD, True))
        for changes in (
            dict(check="also run now"), dict(intended=""), dict(blocker=" "),
            dict(owner=""), dict(revisit=""), dict(check=None), dict(owner=7),
        ):
            with self.assertRaises(Hold):
                replace(plan, **changes)
        with self.assertRaises(Hold):
            self.api.IntegrationPlan(opportunity=self.opportunity)
        with self.assertRaises(Hold):
            replace(self.proposal, integration={})

    def test_recovery_rejects_malformed_nested_json_and_changed_evidence(self):
        inputs = self.saved()
        for nested in (None, [], "plan", {}, {"opportunity": []},
                       {"opportunity": {"notice": "launch", "step": 1}},
                       {"opportunity": {"notice": "launch", "step": "handoff"}, "check": True}):
            saved = json.loads(json.dumps(inputs["record"]))
            saved["proposal"]["integration"] = nested
            with self.assertRaises(Hold):
                recover(batch=self.batch, record=saved, decision=project(saved))
        for section, field, value in (
            ("batch", "opportunity", []),
            ("batch", "opportunity", None),
            ("proposal", "integration", {"extra": "unexpected"}),
        ):
            saved = json.loads(json.dumps(inputs["record"]))
            saved[section][field] = value
            with self.assertRaises(Hold):
                recover(batch=self.batch, record=saved, decision=project(saved))
        changed = replace(self.batch, opportunity=replace(self.opportunity, step="changed"))
        with self.assertRaises(Hold):
            recover(**dict(inputs, batch=changed))
        changed_record = decide(
            batch=self.batch,
            proposal=replace(self.proposal, integration=replace(self.plan, check="different receipt")),
        )
        self.assertNotEqual(project(changed_record)["follow_up"], inputs["decision"]["follow_up"])
        with self.assertRaises(Hold):
            recover(**dict(inputs, record=changed_record))

    def test_absent_fields_preserve_legacy_bytes_digest_and_recovery(self):
        import hashlib
        from dataclasses import asdict

        # Rebuild the legacy record using only fields present before this change.
        batch_data = asdict(EXPECTED)
        proposal_data = asdict(CHOICE)
        batch_data.pop("opportunity", None)
        proposal_data.pop("integration", None)
        legacy = {
            "batch": batch_data, "proposal": proposal_data,
            "remaining": ["runner observation"],
        }
        def canonical(value):
            return json.dumps(value, ensure_ascii=True, sort_keys=True,
                              separators=(",", ":"), allow_nan=False)
        old_bytes = canonical(legacy).encode("utf-8")
        saved = record()
        self.assertEqual(canonical(saved).encode("utf-8"), old_bytes)
        self.assertNotIn("opportunity", saved["batch"])
        self.assertNotIn("integration", saved["proposal"])
        self.assertEqual(
            project(saved)["follow_up"],
            CHOICE.next_step + "\nrecord-sha256:" + hashlib.sha256(old_bytes).hexdigest(),
        )
        self.assertNotIn("integration", recover(batch=EXPECTED, record=saved, decision=project(saved)))

    def test_interruption_without_new_report_is_bound_to_original_action_and_digest(self):
        import hashlib

        inputs = self.saved()
        before = json.dumps(inputs["record"], sort_keys=True)
        details = dict(
            effect="parent handoff attempt 1", blocker="runner disconnected before receipt",
            owner="runner maintainer", revisit="runner reconnects",
        )
        interrupted = self.api.interrupted_plan(**inputs, **details)
        canonical = json.dumps(inputs["record"], ensure_ascii=True, sort_keys=True,
                               separators=(",", ":"), allow_nan=False)
        self.assertEqual(interrupted, dict(
            details, intended=self.proposal.next_step, check=self.plan.check,
            digest=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        ))
        self.assertEqual(before, json.dumps(inputs["record"], sort_keys=True))
        self.assertEqual(interrupted, self.api.interrupted_plan(**inputs, **details))
        self.assertEqual(recover(**inputs)["integration"]["check"], self.plan.check)
        for field in details:
            for value in ("", " ", None, 1):
                with self.assertRaises(Hold):
                    self.api.interrupted_plan(**inputs, **dict(details, **{field: value}))
        with self.assertRaises(Hold):
            self.api.interrupted_plan(**dict(inputs, decision=dict(inputs["decision"], reason="stale")), **details)
        legacy = record()
        with self.assertRaises(Hold):
            self.api.interrupted_plan(batch=EXPECTED, record=legacy, decision=project(legacy), **details)
        blocked = replace(self.plan, check="", intended=self.proposal.next_step,
                          blocker="offline", owner="maintainer", revisit="online")
        with self.assertRaises(Hold):
            self.api.interrupted_plan(**self.saved(replace(self.proposal, integration=blocked)), **details)

    def test_corrections_keep_history_rules_and_require_current_interruption_digest(self):
        first = evidence(self.batch, self.proposal)
        corrected = evidence(
            self.batch, replace(self.proposal, reason="verified the manual relay evidence"),
            superseded=(first,),
        )
        self.assertEqual(check_history(active=BUILD, history=(corrected,)), (BUILD, False))
        details = dict(effect="handoff", blocker="offline", owner="maintainer", revisit="online")
        original = self.api.interrupted_plan(
            batch=first.batch, record=first.record, decision=first.decision, **details,
        )
        current = self.api.interrupted_plan(
            batch=corrected.batch, record=corrected.record, decision=corrected.decision, **details,
        )
        self.assertNotEqual(original["digest"], current["digest"])
        with self.assertRaises(Hold):
            self.api.interrupted_plan(
                batch=first.batch, record=first.record, decision=corrected.decision, **details,
            )
        changed_closure = evidence(
            self.batch, replace(self.proposal, closed=(("local start", "proof"),)),
            superseded=(first,),
        )
        with self.assertRaises(Hold):
            check_history(active=BUILD, history=(changed_closure,))


def contrary_report():
    later = replace(GAP, notice="unseen", evidence="the launch count omitted a second process")
    batch = replace(EXPECTED, reports=(later,), triggers=("contrary", "blocker"))
    reply = replace(
        CHOICE, action="escalate", closed=(), responses=(("unseen", "accept", "verify the count"),)
    )
    return batch, reply


def evidence(batch, proposal, *, superseded=()):
    saved = json.loads(json.dumps(decide(batch=batch, proposal=proposal)))
    return Evidence(batch=batch, record=saved, decision=project(saved), superseded=superseded)
