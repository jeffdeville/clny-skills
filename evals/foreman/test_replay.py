"""Exercise the installed replay command against the published journal example."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[2] / "skills" / "clny-deliver-outcome"


class Replay(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.output = Path(temp.name) / "report.html"
        self.example = SKILL / "example.md"
        self.data = json.loads(self.example.read_text().split("```clny-replay\n")[1].split("```")[0])
        self.review = json.loads((SKILL / "example-review.json").read_text())
        self.rows = self.data["iterations"]

    def render(self, expected, *, markdown=False, options=()):
        path = self.example
        if not markdown:
            path = self.output.with_suffix(".json")
            path.write_text(json.dumps(self.data))
        extra = []
        if self.review is not None:
            review = self.output.with_name("review.json")
            review.write_text(json.dumps(self.review))
            extra = ["--review", str(review)]
        result = subprocess.run(
            [sys.executable, str(SKILL / "replay.py"), str(path), str(self.output), "--check", *extra, *options],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        return result.stdout

    def checkpoint(self, head, reason=None, expected=1):
        options = ["--history", self.output.with_name("history"), "--head", head]
        if reason:
            options.extend(["--record", reason])
        result = self.render(expected, options=options)
        if expected != 2:
            return result.splitlines()[0].split()[-1]

    def test_assignment_history_survives_reassignment_and_review(self):
        self.review = None
        head = self.checkpoint("start", "First assignment")
        self.assertEqual(head, self.checkpoint("start", "First assignment"))
        first = self.output.with_name("history") / "00000001.json"
        saved = first.read_bytes()
        self.rows.append(dict(self.rows[-1], id="retry", title="Repair import", findings=[],
                              start=self.rows[-1]["end"]))
        del self.rows[-2]["repairs"]
        self.rows[1]["findings"][0]["action"] = "retry"
        self.rows[-2].update(title="Renamed", role="Next team")
        new = self.checkpoint(head, "Recheck against older donations")
        self.assertNotEqual(head, new)
        self.assertEqual(first.read_bytes(), saved)
        self.assertEqual(new, self.checkpoint(new))
        data = json.loads(self.output.read_text().split('id="data">')[1].split("</script>")[0])
        self.assertEqual(len(data["history"]), 2)
        move, = [e for e in data["history"][1]["events"] if e["kind"] == "Reassigned"]
        self.assertEqual((move["prior"], move["owner"]), ("audit-1", "retry"))
        self.assertIn("Catalog reviewer", move["assignedFrom"])
        self.assertNotIn("Renamed", move["assignedFrom"])
        self.rows[-2]["findings"].clear()
        self.checkpoint(new, "Drop original issue", 2)

    def test_edits_truncation_and_stale_writers_fail_closed(self):
        first = self.checkpoint("start", "Trial")
        self.data["summary"] = "Revised account"
        self.checkpoint(first, expected=2)
        last = self.checkpoint(first, "Clarification")
        self.checkpoint(first, "Competing writer", 2)
        directory = self.output.with_name("history")
        a, b = sorted(directory.iterdir())
        raw = a.read_bytes()
        a.write_bytes(raw + b" ")
        self.checkpoint(last, expected=2)
        a.write_bytes(raw)
        b.unlink()
        self.checkpoint(last, "Attempted extension", 2)
        self.assertFalse(b.exists())

    def test_review_and_reopening_are_distinct_decisions(self):
        self.close()
        head = self.checkpoint("start", "Accepted after review", 0)
        self.review["findings"][0].update(verdict="reopened", check="Retest older donations")
        head = self.checkpoint(head, "Reopened on conflicting evidence")
        self.assertIn('"kind": "Reopened"', self.output.read_text())
        self.checkpoint(head)

    def test_preserve_omitted_issue_and_explicit_posting_time(self):
        omitted = self.rows[-1]["findings"].pop()
        head = self.checkpoint("start", "Inventory")
        self.render(2, options=["--history", self.output.with_name("history"), "--head", head,
                                "--record", "Inventory", "--at", "2020-01-01T00:00:00Z"])
        self.rows[-1]["findings"].append(dict(omitted, text="Unrelated finding"))
        self.checkpoint(head, "Replaced", 2)
        self.rows[-1]["findings"] = [omitted]
        self.checkpoint(head, "Restored original")

    def test_material_finding_needs_its_own_decision(self):
        self.assertIn("Seven accepted", self.render(1, markdown=True))
        self.assertIn('"gap": true', self.output.read_text())
        self.rows[-1]["findings"][0]["reason"] = "The owner withdrew this collection."
        self.render(1)

    def close(self):
        self.rows[0].update(end=self.rows[-1]["end"], result="Decision recorded")
        decision = "Owner excluded donations pending catalog rights."
        self.rows[-1]["findings"][0]["reason"] = decision
        self.review["journey"] = "sample"
        self.review["findings"][1].update(verdict="limitation", decision=decision,
                                          authority="Owner amendment 2", check="Verified scope change")
        self.render(0)
        self.assertNotIn('"gap": true', self.output.read_text())

    def test_lantern_mutations(self):
        self.close()
        source = self.rows[1]["findings"][0]
        for change in ("decision", "omission", "receipt", "dismissal", "changed"):
            with self.subTest(change=change):
                action = source.pop("action")
                receipt = self.rows[-1]["repairs"].pop()
                if change != "receipt":
                    self.rows[-1]["repairs"].append(receipt)
                if change == "omission":
                    self.rows[1]["findings"].clear()
                if change in ("receipt", "changed"):
                    source["action"] = action
                if change == "changed":
                    receipt["evidence"] = "Unrelated check"
                if change == "dismissal":
                    source["reason"] = "Documented."
                    self.rows[-1]["repairs"].clear()
                self.render(2 if change == "decision" else 1)
                receipt["evidence"] = self.review["findings"][0]["evidence"]
                self.rows[-1]["repairs"] = [receipt]
                self.rows[1]["findings"] = [source]
                source.pop("reason", None)
                source["action"] = action

    def test_current_independent_inventory_required(self):
        self.close()
        review = self.review
        self.review = None
        self.render(1)
        self.review = review
        for field, value in [("revision", "previous"), ("criteria", ["Speed"]), ("findings", [])]:
            self.review = dict(review, **{field: value})
            self.render(1)
        self.review = review
        item = review["findings"][0]
        for state in ("blocked", "reopened", "open"):
            item.update(verdict=state)
            self.render(1)
        item.update(verdict="verified", check="")
        self.render(2)

    def test_journey_and_omitted_findings_remain_visible(self):
        self.close()
        self.review["journey"] = "donations"
        self.assertIn("integrated journey", self.render(1))
        self.review["journey"] = "sample"
        self.rows[-1]["findings"].clear()
        self.assertIn("Omitted finding", self.render(1))
        self.assertIn('"state": "Omitted"', self.output.read_text())

    def test_same_round_check_and_legacy(self):
        self.close()
        row = self.rows[-1]
        row["findings"][0].pop("reason")
        row["repairs"].append(dict(id="donations", evidence="Restored seven titles"))
        self.review["findings"][1].update(verdict="verified", iteration=row["id"],
                                          evidence="Restored seven titles", check="Found all ten titles")
        self.render(0)
        row["findings"][0].pop("id")
        self.render(1)

    def test_follow_up_must_address_the_returned_problem(self):
        self.rows[1]["findings"][0]["criterion"] = "Speed"
        self.render(2)
        self.rows[1]["findings"][0]["criterion"] = "Coverage"
        self.rows[1].update(end=None, result=None)
        self.render(2)

    def test_untrusted_label_cannot_end_the_script(self):
        self.data["title"] = "</script><script>alert(1)</script>"
        self.render(1)
        self.assertNotIn("</script><script>", self.output.read_text())

    def test_inconsistent_journal_does_not_replace_existing_replay(self):
        self.output.write_text("previous")
        for field, bad in [
            ("parent", "absent"), ("parent", "audit-1"), ("id", "catalog-1"),
            ("start", "2026-12-14T10:00:00Z"), ("end", None), ("start", "0001-01-01T00:00:00+01:00"),
            ("evidence", [{"title": "Open", "url": "javascript:alert(1)"}]),
            ("findings", [{"text": "Failed", "action": "absent"}]),
            ("findings", [{"text": "Failed", "action": "catalog-1"}]),
            ("criteria", ["Unrelated"]),
        ]:
            with self.subTest(field=field, bad=bad):
                original = self.rows[-1][field]
                self.rows[-1][field] = bad
                self.render(2)
                self.assertEqual(self.output.read_text(), "previous")
                self.rows[-1][field] = original
