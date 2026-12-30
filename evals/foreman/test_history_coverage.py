"""Exercise the private review command at its public boundary."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


COMMAND = Path(__file__).resolve().parents[2] / "scripts/history_coverage.py"


def ref(value):
    return f"{value:016x}"


def opportunity(value, eligible=True):
    return dict(id=ref(value), feature=ref(10), version=ref(11), task=ref(12),
                difficulty="high", risk="medium", conditions=ref(13), eligible=eligible)


def example():
    """Two reviewers found one defect. A third expected check has no evidence."""
    observed = [dict(id=ref(i), state="used", followup="open") for i in [1, 2]]
    effort = dict(id=ref(20), contributors=[ref(1), ref(2)], provider=ref(21),
                  model=ref(22), charge_micros=45)
    retry = dict(id=ref(23), contributors=[ref(1)], provider=ref(24),
                 model=None, charge_micros=None)
    outcome = dict(id=ref(30), contributors=[ref(1), ref(2)], decision=ref(31),
                   revision=ref(32), effect="beneficial")
    return dict(project=ref(40), coverage="partial",
                inventory=[opportunity(1), opportunity(2), opportunity(3),
                           opportunity(4, False), opportunity(5, None)],
                observations=observed, efforts=[effort, retry], outcomes=[outcome])


class CoverageTests(unittest.TestCase):
    def invoke(self, *projects, raw=None, valid=True):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-name"
            content = raw if raw is not None else json.dumps(dict(v=1, projects=projects)).encode()
            path.write_bytes(content)
            result = subprocess.run([sys.executable, "-I", COMMAND, path], capture_output=True)
            self.assertEqual(path.read_bytes(), content)
            self.assertEqual(list(path.parent.iterdir()), [path])
        if valid:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, b"")
            return json.loads(result.stdout)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        self.assertNotIn(b"private", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        return result.stderr

    def test_replay_is_stable_and_conflicts_reject_whole_report(self):
        expected = self.invoke(example())
        for section in ("inventory", "observations", "efforts", "outcomes"):
            with self.subTest(section=section):
                project = example()
                repeated = project[section][0].copy()
                project[section].append(repeated)
                project[section].reverse()
                result = self.invoke(project)
                counts = {"inventory": "opportunities", "observations": "observation_counts",
                          "efforts": "effort_counts", "outcomes": "outcome_counts"}
                stats = result[0][counts[section]]
                self.assertEqual(stats["replays_collapsed"], 1)
                stats["replays_collapsed"] = 0
                self.assertEqual(result, expected)
                field, value = {"inventory": ("eligible", False),
                                "observations": ("followup", "closed"),
                                "efforts": ("charge_micros", 0),
                                "outcomes": ("effect", "reversed")}[section]
                repeated[field] = value
                self.invoke(dict(example(), project=ref(45)), project, valid=False)

    def test_rejects_untrusted_values_without_echo(self):
        message = self.invoke(raw=b'{"v":1,"v":1,"projects":[]}', valid=False)
        for raw in [b'\xff', b'{"v":true,"projects":[]}', b'{"v":1.0,"projects":[]}',
                    b'{"v":NaN,"projects":[]}', b'{"private-secret":1}', b'[' * 2000]:
            self.assertEqual(self.invoke(raw=raw, valid=False), message)
        for section, key, value in [
                ("inventory", "eligible", 1), ("inventory", "risk", "private"),
                ("inventory", "task", "private-name"), ("efforts", "charge_micros", True),
                ("efforts", "charge_micros", -1), ("observations", "id", ref(90)),
                ("outcomes", "contributors", [ref(3)]), ("efforts", "contributors", []),
                ("efforts", "contributors", [ref(1)] * 2),
                ("outcomes", "decision", "private-secret")]:
            with self.subTest(section=section, key=key):
                project = example()
                project[section][0][key] = value
                self.assertEqual(self.invoke(project, valid=False), message)
        self.invoke(example(), example(), valid=False)

    def test_gap_is_not_a_skip_and_retry_does_not_add_an_opportunity(self):
        result, = self.invoke(example())
        self.assertEqual(result["coverage"], "partial")
        self.assertEqual(result["opportunities"]["by_eligibility"],
                         {"eligible": 3, "unknown": 1, "inapplicable": 1})
        eligible = result["opportunities"]["eligible"]
        self.assertEqual(eligible["gap_ids"], [ref(3)])
        self.assertEqual(eligible["observed_count"], 2)
        self.assertEqual(eligible["observed_states"]["unused"], 0)
        self.assertEqual(result["open_followup_ids"], [ref(1), ref(2)])
        group, = result["groups"]
        self.assertEqual(len(group["eligible"]), 3)
        self.assertEqual(group["attempts"], [
            dict(provider=ref(21), model=ref(22), efforts=[ref(20)]),
            dict(provider=ref(24), model=None, efforts=[ref(23)])])
        costs = result["effort_counts"]
        self.assertEqual(costs["known_charge_micros_sum"], 45)
        self.assertEqual(costs["missing_charge_count"], 1)
        self.assertEqual(costs["shared_count"], 1)
        self.assertEqual(result["outcome_counts"]["effects"]["beneficial"], 1)

    def test_same_ids_in_distinct_projects_and_shared_effect_across_conditions(self):
        second = example()
        second["project"] = ref(45)
        second["inventory"][1]["conditions"] = ref(500)
        second["outcomes"][0]["effect"] = "reversed"
        second["efforts"][1]["charge_micros"] = 0
        earlier, later = self.invoke(second, example())
        self.assertEqual(earlier["project"], ref(40))
        self.assertEqual(earlier["outcome_counts"]["effects"]["beneficial"], 1)
        self.assertEqual(later["outcome_counts"]["effects"]["beneficial"], 0)
        self.assertEqual(later["outcome_counts"]["effects"]["reversed"], 1)
        self.assertEqual([g["linked_outcome_ids"] for g in later["groups"]], [[ref(30)], [ref(30)]])
        self.assertEqual(later["outcome_counts"]["multiple_observation_count"], 1)
        self.assertEqual(later["effort_counts"]["missing_charge_count"], 0)

    def test_unknown_inventory_and_explicitly_unused_are_distinct(self):
        project = example()
        project["coverage"] = "unknown"
        project["observations"].append(dict(id=ref(3), state="unused", followup="unknown"))
        result, = self.invoke(project)
        self.assertEqual(result["coverage"], "unknown")
        self.assertEqual(result["opportunities"]["eligible"]["missing_count"], 0)
        self.assertEqual(result["opportunities"]["eligible"]["observed_states"]["unused"], 1)
        self.assertEqual(result["opportunities"]["missing_observation_ids"], [ref(4), ref(5)])

    def test_no_attempts_does_not_mean_cost_coverage(self):
        project = example()
        project["efforts"] = []
        project["coverage"] = "complete"
        project["observations"].extend([
            dict(id=ref(3), state="unavailable", followup="closed"),
            dict(id=ref(4), state="interrupted", followup="unknown"),
            dict(id=ref(5), state="failed", followup="open")])
        result, = self.invoke(project)
        self.assertEqual(result["effort_counts"]["missing_charge_count"], 0)
        self.assertEqual(result["missing_effort_ids"], [ref(i) for i in (1, 2, 4, 5)])
        self.assertEqual(self.invoke(example())[0]["missing_effort_ids"], [])

    def test_harm_after_a_skip_preserves_the_skip_and_no_attempt(self):
        for state in ("unused", "bypassed", "unavailable"):
            with self.subTest(state=state):
                project = example()
                project["efforts"] = []
                project["observations"][0]["state"] = state
                project["outcomes"][0].update(contributors=[ref(1)], effect="harmful")
                report, = self.invoke(project)
                association, = report["outcome_associations"]
                linked = association["observation_ids_by_reported_state"]
                self.assertEqual(linked[state], [ref(1)])
                self.assertEqual(linked["used"], [])
                self.assertFalse(association["has_mixed_reported_states"])
                self.assertEqual(report["outcome_counts"]["effects"]["harmful"], 1)
                self.assertEqual(report["effort_counts"]["count"], 0)
                self.assertEqual(report["observation_counts"]["without_linked_outcome_ids"],
                                 [ref(2)])

    def test_one_benefit_linked_to_use_and_nonuse_across_features(self):
        project = example()
        project["inventory"][1]["feature"] = ref(90)
        project["observations"][1]["state"] = "unused"
        project["efforts"] = [project["efforts"][1]]
        report, = self.invoke(project)
        association, = report["outcome_associations"]
        linked = association["observation_ids_by_reported_state"]
        self.assertEqual(linked["used"], [ref(1)])
        self.assertEqual(linked["unused"], [ref(2)])
        self.assertTrue(association["has_mixed_reported_states"])
        self.assertEqual(association["outcome_id"], ref(30))
        self.assertEqual(report["outcome_counts"]["effects"]["beneficial"], 1)
        self.assertEqual(report["outcome_counts"]["observation_links"], 2)
        self.assertNotIn("shared_count", report["outcome_counts"])
        self.assertEqual([group["linked_outcome_ids"] for group in report["groups"]],
                         [[ref(30)], [ref(30)]])

    def test_missing_outcome_differs_from_unknown_and_measured_no_effect(self):
        project = example()
        project["observations"].extend([
            dict(id=ref(3), state="unknown", followup="open"),
            dict(id=ref(4), state="failed", followup="closed"),
            dict(id=ref(5), state="interrupted", followup="unknown")])
        outcome = project["outcomes"][0]
        outcome.update(effect="no_effect", contributors=[ref(1)])
        project["outcomes"].append(dict(outcome, id=ref(36), effect="unknown",
                                        contributors=[ref(3), ref(4), ref(5)]))
        report, = self.invoke(project)
        self.assertEqual(report["observation_counts"]["without_linked_outcome_ids"],
                         [ref(2)])
        effects = report["outcome_counts"]["effects"]
        self.assertEqual((effects["no_effect"], effects["unknown"]), (1, 1))
        linked = report["outcome_associations"][1]["observation_ids_by_reported_state"]
        self.assertEqual(linked["unknown"], [ref(3)])
        self.assertEqual(linked["failed"], [ref(4)])
        self.assertEqual(linked["interrupted"], [ref(5)])

    def test_never_started_cannot_claim_an_attempt(self):
        for state in ("unused", "bypassed", "unavailable"):
            project = example()
            project["observations"][0]["state"] = state
            self.invoke(project, valid=False)
