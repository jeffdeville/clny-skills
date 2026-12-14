"""Exercise the installed transition check through its documented command line."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[2] / "skills" / "clny-deliver-outcome"


class TransitionTest(unittest.TestCase):
    def check(self, status, message="", **changes):
        example = (SKILL / "journal.md").read_text().split("```json\n")[1].split("```")[0]
        snapshot = json.loads(example)
        snapshot.update(changes)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "proposal.json"
            path.write_text(json.dumps(snapshot))
            result = subprocess.run(
                [sys.executable, str(SKILL / "check_transition.py"), str(path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, status, result.stdout + result.stderr)
            self.assertIn(message, result.stdout + result.stderr)

    def test_documented_delivery_is_consistent(self):
        self.check(0)

    def test_repeated_answer_keeps_one_application_across_iterations(self):
        self.check(1, "decision", applied=["D1/r1", "D1/r1"])
        self.check(1, "decision", applied=[])
        self.check(0, answered=["D1/r1", "D1/r2"], applied=["D1/r1", "D1/r2"])

    def test_replacement_cannot_dispatch_held_work(self):
        for control in ("paused", "cancelled"):
            self.check(1, "not active", control=control, proposal="dispatch", ready=["copy"])

    def test_dispatch_respects_remaining_1400_after_commitments(self):
        self.check(0, proposal="dispatch", ready=["repair"], next_cost=1400)
        self.check(1, "cap", proposal="dispatch", ready=["repair"], next_cost=1800)
        self.check(2, "bounded", proposal="dispatch", ready=["repair"], next_cost=None)

    def test_sibling_commitment_blocks_delivery_over_cap_but_allows_limit_stop(self):
        self.check(1, "cap", spent=8000, committed=2400)
        self.check(1, "cap", spent=11000)
        self.check(0, proposal="limit", open=["overrun"], spent=11000)

    def test_stale_or_missing_acceptance_and_open_repairs_prevent_delivery(self):
        self.check(1, "acceptance", revision="new", challenge="new")
        self.check(1, "acceptance", required=["C1"])
        self.check(1, "criterion challenge", challenged=["journey"])
        self.check(1, "acceptance", accepted={"journey": "v1/tree3/input2"})
        self.check(1, "open obligations", open=["repair"])

    def test_blockers_cannot_hide_ready_work_or_bypass_stop_review(self):
        for proposal in ("await", "exhausted", "limit"):
            self.check(0, proposal=proposal, open=["gap"])
            self.check(1, "ready work", proposal=proposal, open=["gap"], ready=["other"])
            self.check(1, "challenge", proposal=proposal, open=["gap"], challenge=None)


if __name__ == "__main__":
    unittest.main()
