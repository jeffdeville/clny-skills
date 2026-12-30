"""Exercise a supervised lead across fresh processes, repeated deliveries and pauses."""

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from scripts.parent_returns import Decision, Hold, ParentReturns, Return, Scope


SCOPE = Scope(project="example/project", run="first", path=(1, 2),
              mode="research", revision="a")
FIRST = Return(notice="a", child=3, attempt=1, ordinal=1, evidence="See report A",
               contrary="Missed one case", cost="unknown", remaining="Check omissions",
               proposed="Compare both reports", completed="2026-12-29T12:00:00Z")
SECOND = replace(FIRST, notice="b", child=4)
NEXT = replace(FIRST, notice="c", attempt=2)


def combine(fresh, prior):
    return Decision(action="combine", reason="Both sources miss a case",
                    notices=tuple(r.notice for r in fresh), obligations="Audit gaps",
                    follow_up="Ask the lead to check omissions")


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
        row, = self.restart().history()
        self.restart().confirm(row["id"], combine(pair, []), current=self.current)

    def test_replay_two_notices_after_one_decision_then_new_attempt(self):
        self.accept_pair()
        for item in (FIRST, SECOND):
            self.assertEqual(self.restart().wake((item,), current=self.current,
                                                 decide=self.unexpected), "covered")
        calls = []

        def lead(fresh, prior):
            calls.append(fresh)
            row, = json.loads(json.dumps(prior))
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
        row, = self.restart().history()
        self.assertIsNone(row["decision"])
        self.assertEqual(row["returns"][0]["notice"], "a")

    def test_wait_for_exact_readback_even_after_pause(self):
        def pause(fresh, prior):
            self.current = lambda: None
            return combine(fresh, prior)

        with self.assertRaises(Hold):
            self.store.wake((FIRST,), current=lambda: self.current(), decide=pause)
        row, = self.restart().history()
        actual = combine((FIRST,), [])
        self.assertEqual(row["decision"]["reason"], actual.reason)
        for readback, scope in ((actual, None), (replace(actual, reason="other"), SCOPE)):
            with self.assertRaises(Hold):
                self.restart().confirm(row["id"], readback, current=lambda: scope)
        with self.assertRaises(Hold):
            self.restart().wake((SECOND,), current=lambda: SCOPE, decide=self.unexpected)
        for _ in range(2):
            self.restart().confirm(row["id"], actual, current=lambda: SCOPE)
        self.assertEqual(self.restart().wake((SECOND,), current=lambda: SCOPE,
                                             decide=combine), "decided")

    def test_reject_conflicts_even_if_mixed_with_new_work(self):
        self.accept_pair()
        for bad in (replace(FIRST, notice="new"), replace(FIRST, ordinal=2),
                    replace(FIRST, remaining="changed"), replace(NEXT, child=1)):
            with self.subTest(bad=bad), self.assertRaises(Hold):
                self.restart().wake((NEXT, bad), current=self.current, decide=self.unexpected)
        self.assertEqual(len(self.store.history()), 1)

    def test_incomplete_response_cannot_consume_a_batch(self):
        with self.assertRaises(Hold):
            self.store.wake((FIRST, SECOND), current=self.current,
                            decide=lambda *_: combine((FIRST,), []))
        self.assertIsNone(self.restart().history()[0]["decision"])

    def test_wrong_scope_or_pause_cannot_start_work(self):
        for scope in (None, replace(SCOPE, revision="b"),
                      replace(SCOPE, mode="implementation")):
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
        for record, changes in ((NEXT, dict(attempt=True)), (NEXT, dict(cost=" ")),
                                (SCOPE, dict(path=(1, True))),
                                (combine((FIRST,), []), dict(notices=("a", "a")))):
            with self.subTest(record=record), self.assertRaises(Hold):
                replace(record, **changes)

    def test_recheck_after_reservation_before_calling_the_provider(self):
        def active():
            return None if self.restart().history() else SCOPE

        with self.assertRaises(Hold):
            self.store.wake((FIRST,), current=active, decide=self.unexpected)
        self.assertEqual(self.restart().history()[0]["status"], "reserved")
