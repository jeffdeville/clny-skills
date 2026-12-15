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
        self.rows = self.data["iterations"]

    def render(self, expected, *, markdown=False):
        path = self.example
        if not markdown:
            path = self.output.with_suffix(".json")
            path.write_text(json.dumps(self.data))
        result = subprocess.run(
            [sys.executable, str(SKILL / "replay.py"), str(path), str(self.output), "--check"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        return result.stdout

    def test_material_finding_needs_its_own_decision(self):
        self.assertIn("Seven accepted", self.render(1, markdown=True))
        self.assertIn('"gap": true', self.output.read_text())
        self.rows[-1]["findings"][0]["reason"] = "The owner withdrew this collection."
        self.render(0)
        self.assertNotIn('"gap": true', self.output.read_text())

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
