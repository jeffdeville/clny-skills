"""Route the held-out pull requests and compare them with their author's key."""

from pathlib import Path
import sys
import tempfile
import unittest

FIXTURE = Path(__file__).resolve().parents[1] / "review-lanes"
sys.path.insert(0, str(FIXTURE))
from route_fixture import replay


class ReviewLaneFixture(unittest.TestCase):
    def test_each_change_takes_its_intended_lane_and_no_defect_relies_on_checks_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            rows = replay(Path(folder), FIXTURE)
        self.assertEqual(len(rows), 12)
        self.assertEqual({r["pr"]: r["lane"] for r in rows}, {r["pr"]: r["expected"] for r in rows})
        self.assertEqual(sum(bool(r["defect"]) for r in rows), 4)
        self.assertNotIn(1, [r["lane"] for r in rows if r["defect"]])


if __name__ == "__main__":
    unittest.main()
