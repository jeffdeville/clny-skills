import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from investigation_eval import blind, digest, read_cases, write_packets


class HistoricalDecisions(unittest.TestCase):
    def test_limit_evidence_at_each_cutoff_and_verify_even_later_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / "decisions/v2"
            dest.mkdir(parents=True)
            previous = "start"
            for i, fact in enumerate(("A", "B"), 1):
                entry = dict(previous=previous, control=dict(state="paused", holds=["H"]),
                             snapshot=dict(iterations=[dict(id="Q", end="closed", result=fact,
                                                            next="secret proposal")]))
                raw = json.dumps(entry).encode()
                (dest / f"{i:08}.json").write_bytes(raw)
                previous = digest(raw)
            (root / "recovery.head").write_text(previous)
            case = dict(at=1, evidence={"Q": ["A"]}, question="Why?", instructions="Stay offline")
            packets = read_cases(root, previous, {"one": case})
            self.assertEqual(packets["one"], dict(facts=["A"], state="paused", holds=["H"],
                                                  question="Why?", instructions="Stay offline"))
            with self.assertRaisesRegex(ValueError, "absent"):
                read_cases(root, previous, {"one": dict(case, evidence={"Q": ["B"]})})
            selection = root / "selection.json"
            selection.write_text(json.dumps({"later": dict(case, at=2, evidence={"Q": ["B"]}),
                                             "first": case}))
            with tempfile.TemporaryDirectory() as workspace:
                output = Path(workspace) / "participant"
                subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("investigation_eval.py")),
                                str(root), previous, str(selection), str(output)], check=True)
                self.assertEqual(json.loads((output / "exercise-1.json").read_text())["facts"], ["B"])
                self.assertEqual(json.loads((output / "exercise-2.json").read_text())["facts"], ["A"])
            (dest / "00000002.json").write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "receipt"):
                read_cases(root, previous, {"one": case})

    def test_each_participant_file_contains_one_decision_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sealed"
            write_packets(target, {"earlier": {"facts": ["early"]}, "later": {"facts": ["later"]}})
            self.assertEqual(json.loads((target / "exercise-1.json").read_text()), {"facts": ["early"]})
            self.assertEqual(len(list(target.iterdir())), 2)

    def test_grader_can_compare_every_answer_without_arm_names(self):
        arms = {"red": {"one": "stop"}, "blue": {"one": "test"}}
        grade, keys = blind({"one": {}}, arms, 7)
        self.assertNotIn("red", json.dumps(grade))
        for label, name in keys["one"].items():
            self.assertEqual(grade["one"]["answers"][label], arms[name]["one"])
        with self.assertRaises(ValueError):
            blind({"two": {}}, arms, 7)
