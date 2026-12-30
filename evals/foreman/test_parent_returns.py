"""Exercise a supervised lead across reopened stores, repeated deliveries and pauses."""

import json
import sqlite3
from contextlib import closing
import tempfile
import unittest
from dataclasses import asdict, replace
from pathlib import Path

from scripts.parent_returns import Decision, Hold, ParentReturns, Return, Scope


SCOPE = Scope(project="example/project", run="first", path=(1, 2), mode="research", revision="a")
FIRST = Return(
    revision="a",
    outcome="stuck",
    blocker="Missing source",
    notice="a",
    child=3,
    attempt=1,
    ordinal=1,
    evidence="See report A",
    contrary="Missed one case",
    cost="unknown",
    remaining="Check omissions",
    proposed="Compare both reports",
    completed="2026-12-29T12:00:00Z",
)
SECOND = replace(FIRST, notice="b", child=4)
NEXT = replace(FIRST, notice="c", attempt=2)


def combine(fresh, prior):
    return Decision(
        action="combine",
        reason="Both sources miss a case",
        notices=tuple(r.notice for r in fresh),
        obligations="Audit gaps",
        follow_up="Ask the lead to check omissions",
    )


class ParentTest(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.path = Path(private.name) / "receipt.db"
        self.store = ParentReturns.create(self.path, SCOPE)
        self.current = lambda: SCOPE

    def restart(self):
        return ParentReturns(self.path, SCOPE)

    def unexpected(self, *args):
        self.fail("Unexpected provider request")

    def accept_pair(self):
        pair = (FIRST, SECOND)
        self.assertEqual(self.store.wake(pair, current=self.current, decide=combine), "decided")
        (row,) = self.restart().history()
        self.restart().confirm(row["id"], combine(pair, []), tracker="tracker/1", current=self.current)

    def test_replay_two_notices_after_one_decision_then_new_attempt(self):
        self.accept_pair()
        for item in (FIRST, SECOND):
            self.assertEqual(
                self.restart().wake((item,), current=self.current, decide=self.unexpected), "covered"
            )
        calls = []

        def lead(fresh, prior):
            calls.append(fresh)
            (row,) = json.loads(json.dumps(prior))["batches"]
            self.assertEqual(row["returns"][0]["contrary"], FIRST.contrary)
            self.assertEqual(row["decision"]["obligations"], "Audit gaps")
            for field in ("received", "decided", "confirmed"):
                self.assertTrue(row[field])
            return combine(fresh, prior)

        self.restart().wake((SECOND, NEXT, NEXT), current=self.current, decide=lead)
        self.assertEqual(calls, [(NEXT,)])

    def test_ambiguous_provider_effect_survives_restart_and_excludes_races(self):
        def interrupted(fresh, prior):
            with self.assertRaises(Hold):
                self.restart().wake((SECOND,), current=self.current, decide=self.unexpected)
            raise TimeoutError

        with self.assertRaises(TimeoutError):
            self.store.wake((FIRST,), current=self.current, decide=interrupted)
        with self.assertRaises(Hold):
            self.restart().wake((FIRST,), current=self.current, decide=self.unexpected)
        (row,) = self.restart().history()
        self.assertIsNone(row["decision"])
        self.assertEqual(row["returns"][0]["notice"], "a")

    def test_wait_for_exact_readback_even_after_pause(self):
        def pause(fresh, prior):
            self.current = lambda: None
            return combine(fresh, prior)

        with self.assertRaises(Hold):
            self.store.wake((FIRST,), current=lambda: self.current(), decide=pause)
        (row,) = self.restart().history()
        actual = combine((FIRST,), [])
        self.assertEqual(row["decision"]["reason"], actual.reason)
        for readback, scope in ((actual, None), (replace(actual, reason="other"), SCOPE)):
            with self.assertRaises(Hold):
                self.restart().confirm(row["id"], readback, tracker="tracker/1", current=lambda: scope)
        with self.assertRaises(Hold):
            self.restart().wake((SECOND,), current=lambda: SCOPE, decide=self.unexpected)
        for _ in range(2):
            self.restart().confirm(row["id"], actual, tracker="tracker/1", current=lambda: SCOPE)
        self.assertEqual(
            self.restart().wake((SECOND,), current=lambda: SCOPE, decide=combine), "decided"
        )

    def test_reject_conflicts_even_if_mixed_with_new_work(self):
        self.accept_pair()
        for bad in (
            replace(FIRST, notice="new"),
            replace(FIRST, ordinal=2),
            replace(FIRST, remaining="changed"),
            replace(NEXT, child=1),
        ):
            with self.subTest(bad=bad), self.assertRaises(Hold):
                self.restart().wake((NEXT, bad), current=self.current, decide=self.unexpected)
        self.assertEqual(len(self.store.history()), 1)

    def test_incomplete_response_cannot_consume_a_batch(self):
        with self.assertRaises(Hold):
            self.store.wake(
                (FIRST, SECOND), current=self.current, decide=lambda *_: combine((FIRST,), [])
            )
        self.assertIsNone(self.restart().history()[0]["decision"])

    def test_wrong_scope_or_pause_cannot_start_work(self):
        for scope in (None, replace(SCOPE, revision="b"), replace(SCOPE, mode="implementation")):
            with self.subTest(scope=scope), self.assertRaises(Hold):
                self.store.wake((FIRST,), current=lambda: scope, decide=self.unexpected)
        self.assertEqual(self.store.history(), [])
        with self.assertRaises(Hold):
            ParentReturns(self.path, replace(SCOPE, run="second"))

    def test_never_recreate_an_absent_or_existing_ledger(self):
        with self.assertRaises((OSError, Hold)):
            ParentReturns.create(self.path, SCOPE)
        missing = self.path.with_name("missing")
        with self.assertRaises((FileNotFoundError, Hold)):
            ParentReturns(missing, SCOPE).history()
        self.assertFalse(missing.exists())

    def test_reject_malformed_records_before_a_callback(self):
        for record, changes in (
            (NEXT, dict(attempt=True)),
            (NEXT, dict(cost=" ")),
            (SCOPE, dict(path=(1, True))),
            (combine((FIRST,), []), dict(notices=("a", "a"))),
        ):
            with self.subTest(record=record), self.assertRaises(Hold):
                replace(record, **changes)

    def test_recheck_after_reservation_before_calling_the_provider(self):
        def active():
            return None if self.restart().history() else SCOPE

        with self.assertRaises(Hold):
            self.store.wake((FIRST,), current=active, decide=self.unexpected)
        (row,) = self.restart().history()
        self.assertEqual(row["status"], "not_started")
        answer = replace(combine((FIRST,), []), action="escalate", reason="Paused")
        with self.assertRaises(Hold):
            self.restart().resolve(
                row["id"], answer, current=self.current, evidence="No provider call", basis="recovered"
            )
        self.restart().resolve(
            row["id"],
            answer,
            current=self.current,
            evidence="Verified stop before call",
            basis="supervisor",
        )
        self.restart().confirm(row["id"], answer, tracker="tracker/1", current=self.current)

        def replacement(fresh, prior):
            (batch,) = prior["batches"]
            self.assertEqual((batch["original_basis"], batch["basis"]), ("supervisor", "supervisor"))
            return combine(fresh, prior)

        self.assertEqual(
            self.restart().wake((NEXT,), current=self.current, decide=replacement), "decided"
        )

    def test_handover_keeps_answered_notices_and_fences_old_handle(self):
        self.accept_pair()
        scope = replace(SCOPE, revision="b", mode="implementation")
        current = lambda: scope
        self.store.handover(
            scope, current=current, evidence="Review complete", obligations="Carry audit gaps"
        )
        reopened = ParentReturns(self.path, scope)
        fresh = replace(NEXT, revision="b", outcome="stuck", blocker="Missing approval")
        calls = []

        def lead(items, prior):
            calls.append(items)
            self.assertEqual(prior["batches"][0]["decision"]["obligations"], "Audit gaps")
            self.assertEqual(prior["handovers"][-1]["obligations"], "Carry audit gaps")
            self.assertEqual(items[0].blocker, "Missing approval")
            return combine(items, prior)

        with self.assertRaises(Hold):
            self.store.wake((fresh,), current=self.current, decide=self.unexpected)
        self.assertEqual(
            reopened.wake((FIRST, SECOND), current=current, decide=self.unexpected), "covered"
        )
        self.assertEqual(reopened.wake((SECOND, fresh, FIRST), current=current, decide=lead), "decided")
        self.assertEqual(calls, [(fresh,)])
        self.assertEqual(reopened.history()[-1]["returns"][0]["blocker"], "Missing approval")

    def test_supervisor_resolves_abandoned_reservation_under_new_mandate(self):
        def interrupted(fresh, prior):
            raise TimeoutError("Caller exited")

        with self.assertRaises(TimeoutError):
            self.store.wake((FIRST,), current=self.current, decide=interrupted)
        (row,) = self.restart().history()
        scope = replace(SCOPE, revision="b", mode="implementation")
        current = lambda: scope
        evidence = "Synchronous caller exited. No old caller remains active"
        self.store.handover(
            scope, current=current, evidence=evidence, obligations="Recover reserved work"
        )
        reopened = ParentReturns(self.path, scope)
        with self.assertRaises(Hold):
            reopened.wake((FIRST,), current=current, decide=self.unexpected)
        decision = combine((FIRST,), {})
        reopened.resolve(row["id"], decision, current=current, evidence=evidence, basis="supervisor")
        (recorded,) = reopened.history()
        self.assertEqual((recorded["revision"], recorded["deciding_revision"]), ("a", "b"))
        self.assertEqual((recorded["basis"], recorded["evidence"]), ("supervisor", evidence))
        with self.assertRaises(Hold):
            reopened.resolve(
                row["id"],
                replace(decision, reason="Conflicting ruling"),
                current=current,
                evidence=evidence,
                basis="supervisor",
            )
        reopened.resolve(row["id"], decision, current=current, evidence=evidence, basis="supervisor")
        self.assertEqual(reopened.history(), [recorded])
        reopened.confirm(row["id"], decision, tracker="tracker/1", current=current)
        self.assertEqual(reopened.wake((FIRST,), current=current, decide=self.unexpected), "covered")

    def test_zero_batch_handover_rejects_unseen_stale_without_losing_obligations(self):
        scope = replace(SCOPE, revision="b")
        current = lambda: scope
        self.store.handover(
            scope,
            current=current,
            evidence="Mandate changed before delivery",
            obligations="Check missing inputs",
        )
        reopened = ParentReturns(self.path, scope)
        fresh = replace(NEXT, revision="b", outcome="finished", blocker="none")
        with self.assertRaises(Hold):
            reopened.wake((FIRST, fresh), current=current, decide=self.unexpected)
        self.assertEqual(reopened.history(), [])
        calls = []

        def lead(items, prior):
            calls.append(items)
            self.assertEqual(prior["batches"], [])
            self.assertEqual(len(prior["handovers"]), 2)
            self.assertEqual(prior["handovers"][-1]["obligations"], "Check missing inputs")
            return combine(items, prior)

        self.assertEqual(reopened.wake((fresh,), current=current, decide=lead), "decided")
        self.assertEqual(calls, [(fresh,)])
        self.assertEqual(len(reopened.history()), 1)

    def test_hand_over_with_unconfirmed_answer_and_confirm_as_history(self):
        self.store.wake((FIRST,), current=self.current, decide=combine)
        (row,) = self.store.history()
        scope = replace(SCOPE, revision="b")
        current = lambda: scope
        self.store.handover(scope, current=current, evidence="Changed plan", obligations="Audit")
        replacement = ParentReturns(self.path, scope)
        replacement.confirm(row["id"], combine((FIRST,), {}), tracker="tracker/1", current=current)
        (recorded,) = replacement.history()
        self.assertEqual((recorded["deciding_revision"], recorded["confirming_revision"]), ("a", "b"))
        with self.assertRaises(Hold):
            replacement.handover(SCOPE, current=self.current, evidence="Reused", obligations="Audit")

    def test_late_answer_cannot_override_the_replacement_lead(self):
        scope = replace(SCOPE, revision="b")
        current = lambda: scope

        receipt = self.path.with_name("private-response")

        def late(fresh, prior):
            self.store.handover(
                scope, current=current, evidence="New owner decision", obligations="Audit"
            )
            answer = combine(fresh, prior)
            receipt.write_text(json.dumps(dict(scope=asdict(SCOPE), answer=asdict(answer))))
            return answer

        with self.assertRaises(Hold):
            self.store.wake((FIRST,), current=self.current, decide=late)
        replacement = ParentReturns(self.path, scope)
        (row,) = replacement.history()
        self.assertEqual(row["status"], "reserved")
        saved = json.loads(receipt.read_text())
        self.assertEqual(saved["scope"]["revision"], row["revision"])
        answer = saved["answer"]
        answer["notices"] = tuple(answer["notices"])
        answer = Decision(**answer)
        replacement.resolve(
            row["id"], answer, current=current, evidence="Verified original reply", basis="recovered"
        )
        replacement.confirm(row["id"], answer, tracker="tracker/1", current=current)
        self.assertEqual(replacement.history()[0]["deciding_revision"], "a")

    def test_late_evidence_is_retained_and_new_reports_get_through(self):
        new = replace(SCOPE, revision="b")
        current = lambda: new
        self.store.handover(new, current=current, evidence="Stopped caller", obligations="Audit")
        store = ParentReturns(self.path, new)
        decision = combine((FIRST,), {})

        def record(report):
            return store.accept_late(report, decision, current=current, evidence="Checked source")

        for invalid in (replace(FIRST, revision="unknown"), replace(FIRST, revision="b")):
            with self.assertRaises(Hold):
                record(invalid)
        bid = record(FIRST)
        self.assertEqual(record(FIRST), bid)
        with self.assertRaises(Hold):
            record(replace(FIRST, contrary="changed"))
        store.confirm(bid, decision, current=current, tracker="issue/2")
        self.assertEqual(record(FIRST), bid)
        (row,) = store.history()
        self.assertEqual((row["revision"], row["deciding_revision"]), ("a", "b"))
        self.assertEqual(row["returns"][0]["contrary"], FIRST.contrary)
        self.assertEqual(row["tracker"], "issue/2")
        fresh = replace(NEXT, revision="b")

        def lead(items, prior):
            self.assertEqual(items, (fresh,))
            (batch,) = prior["batches"]
            self.assertEqual((batch["original_basis"], batch["basis"]), ("late", "late"))
            return combine(items, prior)

        self.assertEqual(store.wake((FIRST, fresh), current=current, decide=lead), "decided")

    def test_correct_private_reason_before_publication_and_reject_stale_edits(self):
        self.store.wake((FIRST,), current=self.current, decide=combine)
        original = combine((FIRST,), {})
        public = replace(original, reason="Check the missing case")
        (row,) = self.restart().history()

        def correct(before, after, version):
            self.restart().supersede(
                row["id"],
                expected=before,
                replacement=after,
                version=version,
                current=self.current,
                evidence="Tracker checked, safe summary approved",
            )

        correct(original, public, 1)
        correct(public, original, 2)
        with self.assertRaises(Hold):
            correct(original, public, 1)
        correct(original, public, 3)
        self.store.confirm(row["id"], public, current=self.current, tracker="issue/3")
        with self.assertRaises(Hold):
            correct(public, original, 4)
        (final,) = self.store.history()
        self.assertEqual(final["corrections"][0]["decision"]["reason"], original.reason)
        self.assertEqual(final["decision"]["reason"], public.reason)
        self.assertEqual(len(final["corrections"]), 3)

    def test_reject_unversioned_draft_before_reserving_or_calling(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("PRAGMA user_version=0")
            with self.assertRaises(Hold):
                self.restart()
            with self.assertRaises(Hold):
                self.store.wake((FIRST,), current=self.current, decide=self.unexpected)
            self.assertEqual(db.execute("SELECT count(*) FROM batches").fetchone(), (0,))

    def test_handover_before_admission_preserves_non_start(self):
        scope = replace(SCOPE, revision="b")

        def switch():
            if self.restart().history():
                self.store.handover(
                    scope, current=lambda: scope, evidence="Changed", obligations="Audit"
                )
                return scope
            return SCOPE

        with self.assertRaises(Hold):
            self.store.wake((FIRST,), current=switch, decide=self.unexpected)
        current = ParentReturns(self.path, scope)
        (row,) = current.history()
        self.assertEqual(row["status"], "not_started")
        with self.assertRaises(Hold):
            current.resolve(
                row["id"],
                combine((FIRST,), {}),
                current=lambda: scope,
                basis="recovered",
                evidence="Wrong attribution",
            )

    def test_only_effective_decision_and_obligations_reach_the_adapter(self):
        private = replace(combine((FIRST,), {}), reason="private-original")
        self.store.wake((FIRST,), current=self.current, decide=lambda *_: private)
        (row,) = self.store.history()
        safe = replace(private, reason="safe summary")
        self.store.supersede(
            row["id"],
            expected=private,
            version=1,
            replacement=safe,
            evidence="private-authority",
            current=self.current,
        )
        self.store.confirm(row["id"], safe, tracker="private-tracker", current=self.current)
        self.assertIn("private-original", json.dumps(self.store.context()))

        def adapter(fresh, prior):
            self.assertNotIn("private-", json.dumps(prior))
            (batch,) = prior["batches"]
            self.assertEqual((batch["original_basis"], batch["basis"]), ("lead", "supervisor"))
            self.assertEqual(prior["batches"][0]["decision"]["reason"], "safe summary")
            return combine(fresh, prior)

        self.assertEqual(self.store.wake((NEXT,), current=self.current, decide=adapter), "decided")

    def assert_store_version(self, expected):
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], expected)

    def test_partial_and_cancelled_survive_reopen_and_replay(self):
        self.assert_store_version(2)
        self.assertEqual(self.restart().history(), [])
        pair = (replace(FIRST, outcome="partial"), replace(SECOND, outcome="cancelled"))

        def lead(fresh, prior):
            self.assertEqual(fresh, pair)
            self.assertEqual(prior["batches"], [])
            self.assert_store_version(3)
            return combine(fresh, prior)

        self.assertEqual(self.store.wake(pair, current=self.current, decide=lead), "decided")
        (row,) = self.restart().history()
        self.assertEqual(row["returns"], [asdict(item) for item in pair])
        self.restart().confirm(row["id"], combine(pair, []), tracker="issue/72", current=self.current)
        later = replace(pair[0], notice="later", ordinal=2, outcome="finished", blocker="none")

        def next_lead(fresh, prior):
            self.assertEqual(fresh, (later,))
            (batch,) = prior["batches"]
            self.assertTrue(batch["confirmed"])
            self.assertEqual(batch["returns"], [asdict(item) for item in pair])
            return combine(fresh, prior)

        self.assertEqual(
            self.restart().wake(pair + (later, later), current=self.current, decide=next_lead),
            "decided",
        )
        rows = self.restart().history()
        self.assertEqual(len(rows), 2)
        row = next(row for row in rows if row["returns"] == [asdict(later)])
        self.restart().confirm(
            row["id"], combine((later,), []), tracker="issue/66", current=self.current
        )
        for item in pair + (later,):
            self.assertEqual(
                self.restart().wake((item,), current=self.current, decide=self.unexpected), "covered"
            )
        self.assertEqual(len(self.restart().history()), 2)
        self.assert_store_version(3)

    def test_late_cancellation_upgrades_version(self):
        new = replace(SCOPE, revision="b")
        current = lambda: new
        self.store.handover(new, current=current, evidence="Stopped caller", obligations="Audit")
        self.assert_store_version(2)
        report = replace(FIRST, outcome="cancelled")
        decision = combine((report,), [])
        bid = ParentReturns(self.path, new).accept_late(
            report, decision, current=current, evidence="Checked source"
        )
        self.assert_store_version(3)
        store = ParentReturns(self.path, new)
        store.confirm(bid, decision, current=current, tracker="issue/66")
        self.assertEqual(
            store.accept_late(report, decision, current=current, evidence="Checked source"), bid
        )
        (row,) = ParentReturns(self.path, new).history()
        self.assertEqual(row["returns"], [asdict(report)])
        self.assertEqual((row["revision"], row["deciding_revision"]), ("a", "b"))
        self.assertTrue(row["confirmed"])
        self.assert_store_version(3)

    def test_aborted_new_outcomes_roll_back_version_and_receipts(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute(
                "CREATE TRIGGER abort_receipt BEFORE INSERT ON receipts "
                "WHEN NEW.notice='b' BEGIN SELECT RAISE(ABORT, 'synthetic abort'); END"
            )
            db.commit()
        pair = (replace(FIRST, outcome="partial"), replace(SECOND, outcome="cancelled"))
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.wake(pair, current=self.current, decide=self.unexpected)
        self.assert_store_version(2)
        self.assertEqual(self.restart().history(), [])
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0], 0)

    def test_late_cancellation_between_reservation_and_admission_stops_the_call(self):
        new = replace(SCOPE, revision="b")
        current = lambda: new
        self.store.handover(new, current=current, evidence="Owner change", obligations="Open")
        store = ParentReturns(self.path, new)
        cancellation = replace(FIRST, outcome="cancelled")
        decision = replace(combine((cancellation,), {}), action="escalate")
        checks = []

        def observe():
            checks.append(True)
            if len(checks) == 3:
                other = ParentReturns(self.path, new)
                bid = other.accept_late(
                    cancellation, decision, current=current, evidence="Late cancellation"
                )
                other.confirm(bid, decision, current=current, tracker="tracker/late")
            return new

        with self.assertRaises(Hold):
            store.wake((replace(SECOND, revision="b"),), current=observe, decide=self.unexpected)
        pending, late = store.history()
        self.assertEqual(pending["status"], "not_started")
        self.assertEqual(late["decision"]["action"], "escalate")
        self.assertEqual(late["status"], "confirmed")
