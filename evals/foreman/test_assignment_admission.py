"""Check the supervisor's dispatch boundary with disposable local processes."""

import multiprocessing
import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from scripts.assignment_admission import Admission, Grant, Hold


ROOT = dict(project="example/tools", run="work", root=1)
BRANCH = ((1, "root"), (2, "plan"))
CHILD = Grant(
    project=ROOT["project"],
    run=ROOT["run"],
    path=BRANCH + ((3, "leaf"),),
    worker="alice",
    attempt="one",
    packet="digest",
)
SIBLING = replace(CHILD, path=((1, "root"), (4, "other")), worker="bob", attempt="two")


def started(grant, state):
    (state / "invoked").write_text(grant.attempt)
    return "job-" + grant.attempt


def contender(directory, grant, ready):
    store = Admission(directory, **ROOT)
    ready.wait(timeout=15)
    try:
        store.dispatch(grant, current=lambda: grant, spawn=started)
    except Hold:
        return
    (directory / ("winner-" + grant.attempt)).touch()


def after_effect(directory):
    def interrupt(grant, state):
        started(grant, state)
        os._exit(17)

    Admission(directory, **ROOT).dispatch(CHILD, current=lambda: CHILD, spawn=interrupt)


class SupervisedDispatch(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name).resolve(strict=True)
        self.store = Admission.create(self.directory, **ROOT)

    def reopen(self):
        return Admission(self.directory, **ROOT)

    def control(self, expected, action, **fields):
        return self.reopen().control(
            expected=expected,
            action=action,
            requested="2026-12-30T01:00:00Z",
            evidence="Owner decision",
            **fields,
        )

    def dispatch(self, grant):
        return self.reopen().dispatch(grant, current=lambda: grant, spawn=started)

    def settle(self, grant, **overrides):
        params = dict(
            native="job-" + grant.attempt,
            outcome="finished",
            cost="unknown",
            evidence="Verified terminal response",
            stopped=True,
            reconciled=True,
        )
        self.reopen().settle(grant, **dict(params, **overrides))

    def count(self):
        return len(list(self.directory.rglob("invoked")))

    def run_processes(self, target, args):
        ctx = multiprocessing.get_context("spawn")
        jobs = [ctx.Process(target=target, args=arg) for arg in args]
        try:
            for job in jobs:
                job.start()
            for job in jobs:
                job.join(20)
            return [job.exitcode for job in jobs]
        finally:
            for job in jobs:
                if job.is_alive():
                    job.terminate()
                    job.join()

    def race(self, other):
        ready = multiprocessing.get_context("spawn").Barrier(2)
        results = self.run_processes(contender, [(self.directory, g, ready) for g in (CHILD, other)])
        self.assertEqual(results, [0, 0])
        self.assertEqual(len(list(self.directory.glob("winner-*"))), 1)
        self.assertEqual(self.count(), 1)
        self.assertEqual(len(self.reopen().inspect()["attempts"]), 1)

    def test_two_workers_claim_one_issue(self):
        self.race(replace(CHILD, attempt="second", worker="bob"))

    def test_one_worker_claims_two_issues(self):
        self.race(replace(SIBLING, worker=CHILD.worker))

    def test_restart_after_process_exit_keeps_both_reservations(self):
        self.assertEqual(self.run_processes(after_effect, [(self.directory,)]), [17])
        (row,) = self.reopen().inspect()["attempts"]
        self.assertIsNone(row["native"])
        self.assertIsNone(row["outcome"])
        self.control(0, "pause")
        self.control(1, "release")
        for retry in (
            CHILD,
            replace(SIBLING, worker=CHILD.worker),
            replace(CHILD, worker="new", attempt="retry"),
        ):
            with self.assertRaises(Hold):
                self.dispatch(retry)
        for invalid in (dict(reconciled=False), dict(stopped=False), dict(cost=" "), dict(stopped=1)):
            with self.assertRaises(Hold):
                self.settle(CHILD, **invalid)
        self.assertEqual(self.count(), 1)
        self.settle(CHILD, outcome="failed")
        self.assertTrue(self.reopen().inspect()["attempts"][0]["stale"])
        with self.assertRaises(Hold):
            self.dispatch(CHILD)
        self.dispatch(replace(CHILD, attempt="retry"))
        self.assertEqual(self.count(), 2)

    def test_pause_and_release_in_gap_cannot_revive_prior_reservation(self):
        checks = []

        def current():
            checks.append(True)
            if len(checks) == 2:
                self.control(0, "pause")
                self.control(1, "release")
            return CHILD

        with self.assertRaises(Hold):
            self.store.dispatch(CHILD, current=current, spawn=started)
        self.assertEqual(self.count(), 0)
        self.assertEqual(self.reopen().inspect()["version"], 2)
        self.settle(CHILD, outcome="not_started", native=None, evidence="Stopped before callback")
        self.dispatch(replace(CHILD, attempt="retry"))
        self.assertEqual(self.count(), 1)

    def test_pause_rejects_all_paths_and_old_control_replays(self):
        self.dispatch(CHILD)
        self.control(0, "pause")
        self.settle(CHILD)
        for item in (replace(CHILD, attempt="retry"), SIBLING):
            with self.assertRaises(Hold):
                self.dispatch(item)
        with self.assertRaises(Hold):
            self.control(0, "release")
        self.control(1, "release")
        self.dispatch(SIBLING)
        data = self.reopen().inspect()
        self.assertTrue(data["attempts"][0]["stale"])
        self.assertEqual(
            [e["action"] for e in data["events"] if e["kind"] == "control"], ["pause", "release"]
        )
        self.assertEqual(self.count(), 2)

    def test_replacing_branch_keeps_sibling_and_late_cost(self):
        self.dispatch(CHILD)
        self.control(0, "replace", issue=2, revision="revised")
        self.dispatch(SIBLING)
        replacement = replace(CHILD, path=((1, "root"), (2, "revised"), (3, "leaf")), attempt="retry")
        with self.assertRaises(Hold):
            self.dispatch(replacement)
        self.settle(CHILD, cost="17 output tokens")
        with self.assertRaises(Hold):
            self.dispatch(replace(CHILD, attempt="retry"))
        with self.assertRaises(Hold):
            self.control(1, "replace", issue=2, revision="plan")
        self.settle(SIBLING)
        self.dispatch(replacement)
        old, other, new = self.reopen().inspect()["attempts"]
        self.assertTrue(old["stale"])
        self.assertEqual(old["cost"], "17 output tokens")
        self.assertFalse(other["stale"])
        self.assertFalse(new["stale"])
        self.assertEqual(self.count(), 3)

    def test_missing_or_changed_authority_never_launches(self):
        for observed in (None, replace(CHILD, packet="other"), replace(CHILD, worker="mallory")):
            with self.assertRaises(Hold):
                self.store.dispatch(CHILD, current=lambda: observed, spawn=started)
        with self.assertRaises(Hold):
            self.dispatch(replace(CHILD, path=((7, "other"),)))
        self.assertEqual(self.count(), 0)

    def test_a_stale_acknowledgement_never_frees_a_slot(self):
        self.dispatch(CHILD)
        for bad in (dict(native="other"), dict(native=None, outcome="not_started")):
            with self.assertRaises(Hold):
                self.settle(CHILD, **bad)
        with self.assertRaises(Hold):
            self.dispatch(replace(SIBLING, worker=CHILD.worker))
        self.settle(CHILD)
        with self.assertRaises(Hold):
            self.settle(CHILD, outcome="cancelled")
        self.assertEqual(self.count(), 1)

    def test_uncertain_or_stale_final_authorization_keeps_reservation(self):
        final = iter([CHILD, CHILD, replace(CHILD, path=((1, "root"), (3, "leaf")))])
        with self.assertRaises(Hold):
            self.store.dispatch(CHILD, current=lambda: next(final), spawn=started)
        with self.assertRaises(Hold):
            self.dispatch(replace(CHILD, attempt="other"))
        self.assertEqual(self.count(), 0)
        (row,) = self.reopen().inspect()["attempts"]
        self.assertIsNone(row["outcome"])
        self.assertIsNone(row["native"])

    def test_recovery_needs_existing_store_and_matching_project(self):
        with self.assertRaises(Hold):
            Admission.create(self.directory, **ROOT)
        with self.assertRaises(Hold):
            Admission(self.directory, **dict(ROOT, project="other/repo"))
        with self.assertRaises(Hold):
            Admission(self.directory, **dict(ROOT, run="new"))
        with self.assertRaises(Hold):
            self.dispatch(replace(CHILD, project="other/repo"))
        with self.assertRaises(Hold):
            self.dispatch(replace(CHILD, path=((1, "root"), (1, "again"))))
        with self.assertRaises(Hold):
            self.dispatch(replace(CHILD, path=((True, "root"),)))
        with tempfile.TemporaryDirectory() as other:
            with self.assertRaises(Hold):
                Admission(Path(other).resolve(), **ROOT)
            self.assertEqual(list(Path(other).iterdir()), [])

    def test_manager_keeps_its_issue_while_child_runs(self):
        manager = replace(CHILD, worker="manager", attempt="lead", path=BRANCH)
        self.dispatch(manager)
        self.dispatch(CHILD)
        with self.assertRaises(Hold):
            self.dispatch(replace(SIBLING, worker="manager"))
        self.settle(CHILD)
        self.settle(CHILD)
        self.assertEqual(self.count(), 2)
        self.assertEqual(
            len([e for e in self.reopen().inspect()["events"] if e["kind"] == "settled"]), 1
        )

    def test_changed_ancestor_must_wait_for_replacement(self):
        self.dispatch(CHILD)
        other = replace(SIBLING, path=((1, "root"), (2, "v2"), (4, "other")))
        with self.assertRaises(Hold):
            self.dispatch(other)
        self.control(0, "replace", issue=2, revision="v2")
        self.dispatch(other)
        self.settle(CHILD)
        first, second = self.store.inspect()["attempts"]
        self.assertTrue(first["stale"])
        self.assertFalse(second["stale"])
        self.assertEqual(self.count(), 2)

    def test_root_revision_cannot_drift_after_release(self):
        self.dispatch(CHILD)
        self.settle(CHILD)
        self.control(0, "pause")
        self.control(1, "release")
        with self.assertRaises(Hold):
            self.dispatch(replace(SIBLING, path=((1, "new"), (4, "other"))))
        self.dispatch(SIBLING)
        result = self.store.inspect()
        self.assertTrue(result["attempts"][0]["stale"])
        self.assertFalse(next(e for e in result["events"] if e["kind"] == "settled")["stale"])

    def test_recover_from_store_after_retiring_the_root(self):
        self.assertEqual(self.run_processes(after_effect, [(self.directory,)]), [17])
        self.control(0, "pause")
        (row,) = self.reopen().inspect()["attempts"]
        grant = Grant.from_record(row["grant"])
        state = Path(row["state_dir"])
        self.assertEqual((state / "invoked").read_text(), grant.attempt)
        self.settle(grant, outcome="failed", evidence="observed file and exit")
        result = self.reopen().inspect()
        self.assertTrue(result["paused"])
        self.assertTrue(result["events"][-1]["stale"])
        with self.assertRaises(Hold):
            Grant.from_record(dict(row["grant"], path=["12"]))
