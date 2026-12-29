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
        self.assertEqual(result.stderr, b'{"error":"invalid evidence"}\n')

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
            [OFFER, dict(START, attempt="b"), RETURN],
            [OFFER, START, dict(RETURN, assignment="other")],
            [OFFER, START, RETURN, dict(RETURN, input=99)],
            [OFFER, START, RETURN, dict(RETURN, event="again", seq=4, input=99)],
            [OFFER, START, dict(RETURN, status="failed"), DECIDE],
            [OFFER, START, RETURN, DECIDE, dict(VERIFY, revision="v3")],
            [dict(OFFER, eligible=False), START],
            [dict(OFFER, eligible=None), event(2, "skip", disposition="blocked", reason="login")],
            [dict(OFFER, eligible=False), event(2, "skip", disposition="disabled", reason="policy")],
            [OFFER, event(2, "skip", disposition="blocked", reason="login"), dict(START, event="e3", seq=3)],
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
