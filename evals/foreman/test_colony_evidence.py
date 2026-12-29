"""Check the private assignment report through the maintainer's command."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/colony_evidence.py"


def event(seq, kind, **fields):
    return dict(v=1, project="private-example", run="first", assignment="plan",
                seq=seq, event=f"e{seq}", kind=kind, **fields)


OFFER = event(1, "opportunity", issue_path=[65, 68, 83], feature="review",
              rule="v1", reason="new change", context="private context", eligible=True)
START = event(2, "start", attempt="a", role="reviewer", intended="private model")
RETURN = event(3, "return", attempt="a", status="completed", observed="private model",
               manual=True, input=13, cached=5, output=0, duration_ms=10, charge_micros=None)
DECIDE = event(4, "decision", attempt="a", choice="accept", reason="checked", revision="v2")
VERIFY = event(5, "verify", decision="e4", revision="v2", result="refuted")


def lines(*rows):
    return b"".join(json.dumps(row).encode() + b"\n" for row in rows)


class AssignmentReport(unittest.TestCase):
    def invoke(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-events"
            path.write_bytes(content)
            result = subprocess.run([sys.executable, SCRIPT, path], capture_output=True)
            self.assertEqual(path.read_bytes(), content)
            return result

    def report(self, *rows):
        result = self.invoke(lines(*rows))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertNotIn(b"private", result.stdout)
        return json.loads(result.stdout)["assignments"]

    def reject(self, content):
        result = self.invoke(content)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        expected = {"error": "invalid evidence"}
        if content:
            expected["line"] = len(content.splitlines())
        self.assertEqual(json.loads(result.stderr), expected)

    def test_eligible_but_unstarted_is_distinct_from_unknown_and_disabled(self):
        other = dict(OFFER, run="second", eligible=None)
        disabled = dict(OFFER, project="second")
        skip = event(2, "skip", reason="owner choice", disposition="disabled")
        assignments = self.report(OFFER, other, disabled, dict(skip, project="second"),
                                  dict(OFFER, run="third", eligible=False))
        self.assertEqual([a["disposition"] for a in assignments],
                         ["pending", "unknown", "disabled", "ineligible"])
        self.assertEqual(len({a["ref"] for a in assignments}), 4)
        self.assertEqual(assignments[0]["attempts"], 0)

    def test_replay_after_an_interrupted_attempt_does_not_replace_a_new_result(self):
        interrupted = dict(RETURN, status="interrupted", observed=None)
        retry = event(4, "start", attempt="b", role="reviewer", intended="another")
        finished = dict(RETURN, attempt="b", event="e5", seq=5, manual=False, charge_micros=0)
        late = dict(interrupted, seq=6, event="late")
        row, = self.report(OFFER, START, interrupted, retry, finished, START, late)
        self.assertEqual((row["attempts"], row["returns"], row["manual_returns"]), (2, 2, 1))
        self.assertEqual((row["disposition"], row["last_status"]), ("returned", "completed"))
        self.assertEqual(row["usage"]["charge_micros"], {"known": 0, "missing": 1})
        self.assertEqual(row["usage"]["input"], {"known": 26, "missing": 0})
        self.assertEqual(row["usage"]["cached"], {"known": 10, "missing": 0})
        self.assertIsNone(row["choice"])

    def test_missing_reply_has_unknown_usage_and_no_decision(self):
        row, = self.report(OFFER, START)
        self.assertEqual(row["disposition"], "started")
        self.assertEqual(row["usage"]["output"], {"known": 0, "missing": 1})
        self.assertIsNone(row["last_status"])

    def test_verification_can_refute_an_accepted_change(self):
        row, = self.report(OFFER, START, RETURN, DECIDE, VERIFY)
        self.assertEqual((row["choice"], row["result"]), ("accept", "refuted"))
        self.assertEqual(row["disposition"], "verified")

    def test_reject_unrelated_out_of_order_or_conflicting_history(self):
        for rows in [
            [OFFER, RETURN],
            [OFFER, dict(RETURN, seq=2)],
            [OFFER, dict(START, attempt="b"), RETURN],
            [OFFER, START, dict(RETURN, assignment="other")],
            [OFFER, START, RETURN, dict(RETURN, input=99)],
            [OFFER, START, RETURN, dict(RETURN, event="again", seq=4, input=99)],
            [OFFER, START, dict(RETURN, status="failed"), DECIDE],
            [OFFER, START, RETURN, DECIDE, dict(VERIFY, revision="v3")],
            [dict(OFFER, eligible=None), event(2, "skip", disposition="blocked", reason="login")],
            [dict(OFFER, eligible=False), event(2, "skip", disposition="disabled", reason="policy")],
        ]:
            with self.subTest(events=[r["kind"] for r in rows]):
                self.reject(lines(*rows))

    def test_no_partial_output_or_private_diagnostics_on_damaged_input(self):
        for content in [
            b"", lines(OFFER).rstrip(), lines(OFFER) + b"\xff\n",
            lines(dict(OFFER, v=True)), lines(dict(OFFER, eligible=1)),
            lines(dict(OFFER, issue_path=[1, True])),
            lines(dict(OFFER, extra="sensitive")), lines(OFFER, START, dict(RETURN, output=-1)),
            lines(OFFER).replace(b'"v": 1', b'"v": 1, "v": 1'),
            lines(OFFER, START, dict(RETURN, input=float("nan"))),
        ]:
            self.reject(content)

    def test_late_charge_is_counted_once_and_does_not_displace_the_retry(self):
        interrupted = dict(RETURN, status="interrupted", observed=None, output=None)
        retry = dict(START, attempt="b", seq=4, event="e4")
        finished = dict(RETURN, attempt="b", seq=5, event="e5", status="failed")
        late = dict(RETURN, kind="late_return", seq=6, event="e6", manual=False,
                    input=None, output=8, charge_micros=250)
        rows = [OFFER, START, interrupted, retry, finished, late]
        row, = self.report(*rows, dict(interrupted, seq=7, event="copy"),
                           dict(late, seq=8, event="copy2"))
        self.assertEqual((row["attempts"], row["returns"], row["manual_returns"]), (2, 2, 2))
        self.assertEqual(row["last_status"], "failed")
        self.assertEqual(row["usage"]["charge_micros"], {"known": 250, "missing": 1})
        self.assertEqual(row["usage"]["input"], {"known": 26, "missing": 0})
        self.assertEqual(row["usage"]["output"], {"known": 8, "missing": 0})
        self.assertEqual(row["history"][0]["statuses"], ["interrupted", "completed"])
        self.reject(lines(*rows, dict(late, seq=7, event="conflict", charge_micros=300)))
        self.reject(lines(*rows[:-1], dict(late, input=20)))
        self.reject(lines(OFFER, START, RETURN, dict(late, seq=4)))

    def test_interrupt_decision_does_not_verify_late_work(self):
        interrupted = dict(RETURN, status="interrupted")
        deferred = dict(DECIDE, choice="defer")
        late = dict(RETURN, kind="late_return", seq=6, event="late")
        rows = [OFFER, START, interrupted, deferred, VERIFY, late]
        row, = self.report(*rows)
        self.assertEqual(row["disposition"], "returned")
        self.assertIsNone(row["choice"])
        self.assertIsNone(row["result"])
        row, = self.report(*rows, dict(DECIDE, seq=7, event="accepted"),
                           dict(late, seq=8, event="copy"))
        self.assertEqual(row["choice"], "accept")
        self.assertIsNone(row["result"])
        self.assertEqual(row["history"][0]["decisions"][0]["status"], "interrupted")

    def test_revised_decisions_and_later_defects_remain_visible_after_a_retry(self):
        rows = [OFFER, START, RETURN, dict(DECIDE, choice="defer"),
                dict(DECIDE, seq=5, event="accepted"),
                dict(VERIFY, seq=6, event="pending", decision="accepted", result="inconclusive"),
                dict(VERIFY, seq=7, event="ok", decision="accepted", result="confirmed"),
                dict(VERIFY, seq=8, event="defect", decision="accepted"),
                dict(VERIFY, seq=9, event="older", result="confirmed")]
        row, = self.report(*rows)
        self.assertEqual((row["choice"], row["result"]), ("accept", "refuted"))
        row, = self.report(*rows, dict(START, seq=10, event="retry", attempt="b"))
        self.assertEqual(row["disposition"], "started")
        first, second = row["history"][0]["decisions"]
        self.assertEqual(first["results"], ["confirmed"])
        self.assertEqual(second["results"], ["inconclusive", "confirmed", "refuted"])

    def test_actual_work_is_visible_even_if_unexpected_or_previously_blocked(self):
        for eligible in (False, None):
            row, = self.report(dict(OFFER, eligible=eligible), START, RETURN)
            self.assertIs(row["eligible"], eligible)
            self.assertEqual(row["usage"]["input"]["known"], 13)
        row, = self.report(OFFER, event(2, "skip", disposition="blocked", reason="login"),
                           dict(START, seq=3, event="e3"))
        self.assertEqual((row["prior_skip"], row["disposition"]), ("blocked", "started"))

    def test_partial_measurements_stay_unknown_until_the_final_receipt(self):
        interrupted = dict(RETURN, status="interrupted", duration_ms=None, output=None)
        row, = self.report(OFFER, START, interrupted)
        self.assertEqual(row["usage"]["duration_ms"], {"known": 0, "missing": 1})
        final = dict(RETURN, kind="late_return", seq=4, event="final", duration_ms=50)
        row, = self.report(OFFER, START, interrupted, final)
        self.assertEqual(row["usage"]["duration_ms"], {"known": 50, "missing": 0})
        self.reject(lines(OFFER, START, dict(interrupted, duration_ms=10), final))

    def test_billing_and_manual_redelivery_fill_gaps_without_reopening_a_decision(self):
        automatic = dict(RETURN, manual=False)
        relayed = dict(RETURN, seq=5, event="relay")
        bill = dict(automatic, seq=6, event="bill", charge_micros=250)
        rows = [OFFER, START, automatic, DECIDE, relayed, bill]
        row, = self.report(*rows, dict(automatic, seq=7, event="copy"))
        self.assertEqual((row["returns"], row["manual_returns"], row["choice"]), (1, 1, "accept"))
        self.assertEqual(row["usage"]["charge_micros"], {"known": 250, "missing": 0})
        self.reject(lines(*rows, dict(bill, seq=7, event="contradiction", charge_micros=251)))
