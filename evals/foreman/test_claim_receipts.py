"""Exercise one private store with synthetic mandates, Brood identities and replies."""

from dataclasses import replace
import multiprocessing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from evals.brood.claim_receipts import Blocked, Observation, Receipts, Reply
from evals.brood.issue_contract import Binding, Mandate, resolve
from evals.foreman.test_issue_contract import issue, link


PARENTS = dict(root=None, lead="root", leaf="lead", sibling="root")
MANDATE = Mandate("owner", "museum", "draft A", "report", "1", False)
PRIOR = {
    key: Binding(link(key)["url"], parent, MANDATE) for key, parent in PARENTS.items()
}
REPLY = Reply(agent_id="a", issue="leaf", version="1", criteria="draft A", text="Green")


def observe():
    rows = {
        key: issue(key, parent, [k for k, p in PARENTS.items() if p == key])
        for key, parent in PARENTS.items()
    }
    tree = resolve(
        dict(data=dict(repository=rows)),
        inventory={key: row["url"] for key, row in rows.items()},
        root="root",
    )
    return Observation(tree, dict.fromkeys(rows, MANDATE), PARENTS.copy())


def contend(directory, gate, slot, target):
    store = Receipts(directory, observe)
    gate.wait(timeout=10)
    try:
        store.claim(slot=slot, issue=target, prior=PRIOR)
    except Blocked:
        return
    raise SystemExit(42)  # Count only confirmed claims.


class ClaimReceipts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name) / "trial"
        self.current = observe()
        self.store = Receipts(self.directory, lambda: self.current)
        self.store.create()

    def test_process_races_allow_one_active_claim_per_issue_and_slot(self):
        context = multiprocessing.get_context("spawn")
        for other in [("two", "leaf"), ("one", "sibling")]:
            with self.subTest(other=other), tempfile.TemporaryDirectory() as tmp:
                store = Receipts(Path(tmp) / "trial", observe)
                store.create()
                gate = context.Barrier(2)
                contenders = [
                    context.Process(target=contend, args=(store.directory, gate, *pair))
                    for pair in [("one", "leaf"), other]
                ]
                for process in contenders:
                    process.start()
                for process in contenders:
                    process.join(timeout=15)
                self.assertCountEqual([p.exitcode for p in contenders], [0, 42])
                self.assertEqual(len(store.inspect()), 1)

    def test_missing_store_cannot_be_recreated_on_recovery(self):
        self.store.claim(slot="one", issue="leaf", prior=PRIOR)
        self.store.database.unlink()
        with self.assertRaises(sqlite3.OperationalError):
            Receipts(self.directory, observe).claim(
                slot="one", issue="leaf", prior=PRIOR
            )
        with self.assertRaises(FileExistsError):
            self.store.create()
        self.assertFalse(self.store.database.exists())

    def test_lost_launch_reply_and_uncertain_effect_keep_both_reservations(self):
        self.store.claim(slot="one", issue="leaf", prior=PRIOR)
        recovered = Receipts(self.directory, observe)
        (launch,) = recovered.inspect()
        self.assertTrue(launch.state.is_dir())
        self.assertIsNone(launch.agent_id)
        with self.assertRaises(Blocked):
            recovered.finish(launch.id, reply=REPLY, settled=True)
        with self.assertRaises(Blocked):
            recovered.bind(launch.id, observed_state=self.directory, agent_id="a")
        recovered.bind(launch.id, observed_state=launch.state, agent_id="a")
        with self.assertRaises(Blocked):
            recovered.finish(launch.id, reply=REPLY, settled=False)
        for field in ("agent_id", "issue", "version", "criteria"):
            with self.subTest(field=field), self.assertRaises(Blocked):
                recovered.finish(
                    launch.id, reply=replace(REPLY, **{field: "other"}), settled=True
                )
        for slot, target in [("one", "sibling"), ("two", "leaf"), ("ONE", "sibling")]:
            with self.assertRaises(Blocked):
                recovered.claim(slot=slot, issue=target, prior=PRIOR)
        (receipt,) = recovered.inspect()
        self.assertIsNone(receipt.response)
        self.assertFalse(receipt.effect)

    def test_replayed_completion_after_lost_reply_and_reused_agent_are_refused(self):
        launch = self.store.claim(slot="one", issue="leaf", prior=PRIOR)
        self.store.bind(launch.id, observed_state=launch.state, agent_id="a")
        self.store.finish(launch.id, reply=REPLY, settled=True)
        recovered = Receipts(self.directory, observe)
        with self.assertRaises(Blocked):
            recovered.finish(launch.id, reply=REPLY, settled=True)
        with self.assertRaises(Blocked):
            recovered.claim(slot="two", issue="leaf", prior=PRIOR)
        second = recovered.claim(slot="one", issue="sibling", prior=PRIOR)
        self.assertNotEqual(launch.state, second.state)
        with self.assertRaises(Blocked):
            recovered.bind(second.id, observed_state=second.state, agent_id="a")
        self.assertEqual(
            [r.response for r in recovered.inspect() if r.effect], ["Green"]
        )

    def test_held_ancestor_blocks_launch_and_late_reply_only_counts_as_evidence(self):
        self.current.mandates["root"] = replace(MANDATE, held=True)
        with self.assertRaises(Blocked):
            self.store.claim(slot="one", issue="leaf", prior=PRIOR)
        self.current = observe()
        launch = self.store.claim(slot="one", issue="leaf", prior=PRIOR)
        self.store.bind(launch.id, observed_state=launch.state, agent_id="a")
        self.current.mandates["lead"] = replace(MANDATE, held=True)
        self.store.finish(launch.id, reply=REPLY, settled=True)
        self.current = observe()
        with self.assertRaises(Blocked):
            self.store.finish(launch.id, reply=REPLY, settled=True)
        (stale,) = self.store.inspect()
        self.assertEqual(stale.response, REPLY.text)
        self.assertFalse(stale.effect)

    def test_replacement_waits_for_old_work_even_with_a_current_new_version(self):
        old = self.store.claim(slot="one", issue="leaf", prior=PRIOR)
        self.store.bind(old.id, observed_state=old.state, agent_id="a")
        revised = replace(MANDATE, version="2")
        self.current.mandates["leaf"] = revised
        prior = dict(PRIOR, leaf=replace(PRIOR["leaf"], mandate=revised))
        with self.assertRaises(Blocked):
            self.store.claim(slot="two", issue="leaf", prior=prior)
        self.store.finish(old.id, reply=REPLY, settled=True)
        new = self.store.claim(slot="two", issue="leaf", prior=prior)
        self.store.bind(new.id, observed_state=new.state, agent_id="b")
        with self.assertRaises(Blocked):
            self.store.finish(old.id, reply=REPLY, settled=True)
        self.store.finish(
            new.id, reply=replace(REPLY, version="2", agent_id="b"), settled=True
        )
        self.assertEqual([r.id for r in self.store.inspect() if r.effect], [new.id])

    def test_tracker_move_and_execution_parent_mismatch_each_prevent_effect(self):
        for target in ("leaf", "sibling"):
            launch = self.store.claim(slot="one", issue=target, prior=PRIOR)
            self.store.bind(launch.id, observed_state=launch.state, agent_id=target)
            self.current.execution_parents[target] = (
                "root" if target == "leaf" else None
            )
            if target == "leaf":
                self.current.tree["records"]["leaf"]["path"] = ["root", "leaf"]
            reply = replace(REPLY, agent_id=target, issue=target)
            self.store.finish(launch.id, reply=reply, settled=True)
        self.assertFalse(any(r.effect for r in self.store.inspect()))

    def test_distinct_claims_can_overlap_but_agent_identity_cannot(self):
        first = self.store.claim(slot="one", issue="leaf", prior=PRIOR)
        other = self.store.claim(slot="two", issue="sibling", prior=PRIOR)
        self.store.bind(first.id, observed_state=first.state, agent_id="a")
        with self.assertRaises(Blocked):
            self.store.bind(other.id, observed_state=other.state, agent_id="a")
        with self.assertRaises(Blocked):
            self.store.bind(first.id, observed_state=first.state, agent_id="b")
        self.store.bind(other.id, observed_state=other.state, agent_id="b")
        self.assertCountEqual([r.agent_id for r in self.store.inspect()], ["a", "b"])
