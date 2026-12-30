"""Exercise supervised reports through a real, reopened parent decision store."""

from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from scripts.assignment_admission import Grant
from scripts.child_delivery import Batch, Delivery, Expected, match
from scripts.issue_handoff import Assignment, Report, Window, collect, wake
from scripts.parent_returns import Decision, Hold, ParentReturns, Scope


LINEAGE = ((911, "a"), (48, "b"), (402, "c"), (13, "d"))
SCOPE = Scope(project="sample", run="first", path=(911, 48, 402, 13),
              revision="d", mode="research")


def reports_due(*groups, lineage=LINEAGE, scope=SCOPE):
    assignments, reports, messages = [], [], []
    for issue, outcomes in groups:
        grant = Grant(project=scope.project, run=scope.run, path=lineage + ((issue, "child"),),
                      worker=f"worker-{issue}", attempt=f"job-{issue}", packet=f"brief-{issue}")
        sender = f"agent-{issue}"
        notices = tuple(f"{issue}-{i+1}" for i in range(len(outcomes)))
        assignments.append(Assignment(grant=grant, sender=sender, attempt=2, notices=notices))
        for ordinal, (outcome, notice) in enumerate(zip(outcomes, notices), 1):
            data = dict(issue=issue, action="redirect", evidence="receipt present",
                        reason="consider both", contrary="weak sample", remaining="launch",
                        reversal="missing receipt", next_step="check again")
            if outcome != "finished":
                data.update(outcome=outcome, blocker="no time")
            body = json.dumps(data)
            expected = Expected(grant=grant, sender=sender, attempt=2, ordinal=ordinal,
                                body=body, cost="unknown", completed="today")
            reports.append(Report(expected=expected, notice=notice, outcome=outcome,
                                  blocker=data.get("blocker", "none")))
            messages.append(Delivery.from_enqueued(
                recipient="lead", event=dict(event="inbox.enqueued",
                                              inbox=dict(sender=sender, id=notice, text=body))))
    return Window(scope=scope, lineage=lineage, recipient="lead",
                  obligations=("verify launch",), assignments=tuple(assignments),
                  reports=tuple(reports), deliveries=tuple(messages))


class IssueHandoff(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name).resolve() / "parent.db"
        self.store = ParentReturns.create(self.path, SCOPE)
        self.calls = []

    def lead(self, fresh, context):
        self.calls.append((fresh, context))
        return Decision(action="redirect", reason="inspect " + fresh[0].evidence,
                        notices=tuple(r.notice for r in fresh), obligations="verify launch",
                        follow_up="check receipts")

    def send(self, w, *, decide=None, authorized=None):
        return wake(store=self.store, window=w, authorized=authorized or (lambda: w),
                    decide=decide or self.lead)

    def confirm(self):
        row = self.store.history()[-1]
        fields = row["decision"].copy()
        fields["notices"] = tuple(fields["notices"])
        self.store.confirm(row["id"], Decision(**fields), current=lambda: SCOPE,
                           tracker="test readback")

    def test_existing_success_keeps_exact_identity(self):
        w = reports_due((501, ["finished"]))
        batch = Batch(scope=w.scope, lineage=w.lineage, recipient=w.recipient,
                      expected=(w.reports[0].expected,))
        self.assertEqual(collect(window=w), match(batch=batch, deliveries=w.deliveries))
        # Recorded on 8d3b35a before either reader shared the conversion code.
        self.assertEqual(json.loads(collect(window=w)[0].evidence)["reference"],
                         "child-delivery-1:sha256:"
                         "3b40b20e3310863590012b974bdde113e48170269f6abbd00b8bba65212454c8")

    def test_non_success_cannot_pass_the_old_success_path(self):
        w = reports_due((501, ["partial"]))
        batch = Batch(scope=w.scope, lineage=w.lineage, recipient=w.recipient,
                      expected=(w.reports[0].expected,))
        with self.assertRaises(Hold):
            match(batch=batch, deliveries=w.deliveries)

    def test_unfinished_reports_retain_each_blocker_and_outstanding_work(self):
        kinds = ["failed", "stuck", "partial", "cancelled"]
        w = reports_due(*[(600+i, [kind]) for i, kind in enumerate(kinds)])
        self.assertEqual(self.send(w), "decided")
        saved = self.store.history()[0]
        self.assertEqual([r["outcome"] for r in saved["returns"]], kinds)
        for r in saved["returns"]:
            self.assertEqual((r["blocker"], r["cost"], r["remaining"], r["contrary"]),
                             ("no time", "unknown", "launch", "weak sample"))

    def test_full_prefix_after_restart_only_calls_for_new_reports(self):
        w = reports_due((501, ["partial"]))
        self.assertEqual(self.send(w), "decided")
        self.confirm()
        self.store = ParentReturns(self.path, SCOPE)
        more = reports_due((512, ["stuck"]), (501, ["partial", "finished"]))
        self.assertEqual(self.send(more), "decided")
        self.assertEqual([(r.child, r.ordinal) for r in self.calls[-1][0]], [(501, 2), (512, 1)])
        self.confirm()
        again = replace(more, deliveries=more.deliveries[::-1] + more.deliveries)
        self.assertEqual(self.send(again), "covered")
        self.assertEqual(len(self.calls), 2)

    def test_terminal_report_cannot_be_reopened_as_success(self):
        self.send(reports_due((501, ["cancelled"])))
        self.confirm()
        self.store = ParentReturns(self.path, SCOPE)
        for kind in ("cancelled", "failed", "finished"):
            with self.subTest(kind=kind), self.assertRaises(Hold):
                self.send(reports_due((501, [kind, "finished"])))
        self.assertEqual(len(self.store.history()), 1)
        self.assertEqual(len(self.calls), 1)

    def test_founding_scope_is_not_an_instruction_change(self):
        # This was the live supervisor's first-call guard. Use the actual
        # starting obligations, even though the store's first row has none.
        def first_call(fresh, context):
            if context.handovers or context.batches:
                raise Hold("first call requires no earlier work")
            self.assertEqual(context.founding_scope, SCOPE)
            self.assertEqual(context.obligations, ("verify launch",))
            return self.lead(fresh, context)

        self.assertEqual(self.send(reports_due((807, ["partial"])), decide=first_call),
                         "decided")
        self.confirm()
        new = replace(SCOPE, revision="updated", mode="implementation")
        self.store.handover(new, current=lambda: new, evidence="approved correction",
                            obligations="keep the launch check")
        self.store = ParentReturns(self.path, new)
        w = reports_due((920, ["finished"]), scope=new,
                        lineage=LINEAGE[:-1] + ((13, "updated"),))
        self.assertEqual(self.send(w), "decided")
        _, context = self.calls[-1]
        self.assertEqual(context.scope, new)
        self.assertEqual(context.founding_scope, SCOPE)
        self.assertEqual(len(context.handovers), 1)
        self.assertEqual(context.handovers[0]["obligations"], "keep the launch check")
        self.assertEqual(context.batches[0]["returns"][0]["child"], 807)
        self.assertEqual(context.batches[0]["status"], "confirmed")

    def test_missing_or_crossed_report_holds_the_whole_due_set(self):
        w = reports_due((501, ["partial", "finished"]), (512, ["stuck"]))
        one, two = w.assignments
        partial, final, stuck = w.reports
        first, second, third = w.deliveries
        wrong = replace(stuck.expected.grant, packet="different")
        for fields in [
            dict(deliveries=(first, second)), dict(reports=(partial, final)),
            dict(reports=w.reports + (stuck,)),
            dict(assignments=(replace(one, notices=(second.notice,)), two),
                 reports=(final, stuck), deliveries=(second, third)),
            dict(assignments=(replace(one, notices=one.notices[::-1]), two)),
            dict(assignments=(one, replace(two, grant=wrong))),
            dict(assignments=(one, replace(two, attempt=3))),
            dict(lineage=((911, "other"),) + LINEAGE[1:]),
            dict(assignments=(one, one)),
            dict(deliveries=(first, second, replace(third, sender=first.sender))),
            dict(deliveries=w.deliveries + (replace(first, body="foreign"),)),
            dict(reports=(partial, final, replace(stuck, blocker="other"))),
            dict(reports=(partial, final, replace(stuck, outcome="finished"))),
            dict(reports=(partial, replace(final, outcome="failed"), stuck)),
            dict(obligations=()),
        ]:
            with self.subTest(fields=tuple(fields)), self.assertRaises(Hold):
                self.send(replace(w, **fields))
        self.assertEqual(self.store.history(), [])
        self.assertEqual(self.calls, [])

    def test_authority_change_while_reserved_stops_lead(self):
        w = reports_due((501, ["failed"]))

        def corrected():
            if self.store.history():
                return replace(w, obligations=("different",))
            return w

        with self.assertRaises(Hold):
            self.send(w, authorized=corrected)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.store.history()[0]["status"], "not_started")

    def test_interrupted_answer_survives_reconciliation_without_a_second_decision(self):
        w = reports_due((501, ["partial"]), (512, ["cancelled"]))
        answers = []

        def interrupt(fresh, context):
            answers.append(self.lead(fresh, context))
            raise ConnectionError("private callback error")

        with self.assertRaises(Hold) as error:
            self.send(w, decide=interrupt)
        self.assertNotIn("private", str(error.exception))
        self.store = ParentReturns(self.path, SCOPE)
        row, = self.store.history()
        self.assertEqual(row["status"], "reserved")
        with self.assertRaises(Hold):
            self.send(w)
        self.store.resolve(row["id"], answers[0], basis="recovered",
                           evidence="verified original response", current=lambda: SCOPE)
        with self.assertRaises(Hold):
            self.send(w)
        self.confirm()
        self.assertEqual(self.send(w), "covered")
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.store.history()[0]["basis"], "recovered")

    def test_pause_after_lead_replied_preserves_unconfirmed_result(self):
        w = reports_due((501, ["stuck"]))
        with self.assertRaises(Hold):
            self.send(w, authorized=lambda: None if self.calls else w)
        self.store = ParentReturns(self.path, SCOPE)
        self.assertEqual(self.store.history()[0]["status"], "decided")
        with self.assertRaises(Hold):
            self.send(w)
        self.assertEqual(len(self.calls), 1)

    def moved(self):
        w = reports_due((501, ["partial", "finished"]))
        first, last = w.deliveries
        return replace(w, recipient="replacement",
                       assignments=(replace(w.assignments[0], prior_recipients=("lead",)),),
                       deliveries=(first, replace(last, recipient="replacement")))

    def test_new_inbox_preserves_confirmed_progress_and_decides_only_the_final(self):
        self.send(reports_due((501, ["partial"])))
        self.confirm()
        self.store = ParentReturns(self.path, SCOPE)
        old, = self.store.history()
        self.assertEqual(self.send(self.moved()), "decided")
        fresh, _ = self.calls[-1]
        self.assertEqual([(r.ordinal, r.outcome) for r in fresh], [(2, "finished")])
        self.confirm()
        self.assertEqual(self.send(self.moved()), "covered")
        self.assertEqual(self.store.history()[0], old)
        self.assertEqual(len(self.calls), 2)

    def test_old_inbox_needs_a_confirmed_report_before_reservation(self):
        w = self.moved()
        with self.assertRaises(Hold):
            self.send(w)
        self.assertEqual(self.store.history(), [])
        self.send(reports_due((501, ["partial"])))
        with self.assertRaises(Hold):
            self.send(w)
        self.confirm()
        partial, final = w.reports
        changed = replace(partial, expected=replace(partial.expected, cost="different"))
        with self.assertRaises(Hold):
            self.send(replace(w, reports=(changed, final)))
        with self.assertRaises(Hold):
            self.send(w, authorized=lambda: None)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(len(self.store.history()), 1)

    def test_an_inbox_cannot_be_relabelled_without_changing_the_original_report(self):
        self.send(reports_due((501, ["partial"])))
        self.confirm()
        w = self.moved()
        old, new = w.deliveries
        with self.assertRaises(Hold):
            self.send(replace(w, assignments=(replace(w.assignments[0], prior_recipients=()),),
                              deliveries=(replace(old, recipient=w.recipient), new)))
        with self.assertRaises(Hold):
            self.send(replace(w, assignments=(replace(w.assignments[0], prior_recipients=("other",)),)))
        self.assertEqual(len(self.calls), 1)
