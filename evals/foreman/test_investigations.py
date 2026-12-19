"""Exercise the documented supervision contract across independent recovery processes."""

import json
import unittest

import test_recovery as recovery
import test_transition as transition


def decision(lead, evidence="The deadline applies to every edition"):
    return dict(by=lead, evidence=evidence, choice="Trace one earlier edition",
                alternative="Retune the title matcher", reason="The missing records predate a change",
                until="Return if two editions have the same gap")


def manager(key, parent=None, **changes):
    node = dict(lead=key, question="Which evidence would resolve " + key + "?",
                mode="discovery", state="active", premise="A reader can see the accession",
                epoch=1, uses={parent: 1} if parent else {}, limit=6,
                allowance="One hour including returns", plan=[], accepted=[], decision=decision(key))
    return dict(node, **changes)


class Dispatch(unittest.TestCase):
    check = transition.TransitionTest.check

    def test_investigation_choice_requires_evidence_and_a_real_alternative(self):
        self.check(0, proposal="dispatch", ready=["read"], strategy=decision("lead"))
        for bad in ("", "Trace one earlier edition"):
            self.check(1, "alternative", proposal="dispatch", ready=["read"],
                       strategy=dict(decision("lead"), alternative=bad))


class Supervision(unittest.TestCase):
    setUp = recovery.Recovery.setUp
    cli = recovery.Recovery.cli
    save = recovery.Recovery.save
    change = recovery.Recovery.change
    reject = recovery.Recovery.reject
    inspect = recovery.Recovery.inspect

    def start_tree(self):
        root = "catalog-1"
        self.change("--adopt")
        self.tree = self.policy["investigations"] = {root: manager("coordinator")}
        parent = root
        children = []
        for name in ("quality", "identity", "old", "type", "edition"):
            children.append((name, parent))
            parent = name
        children.extend([("dependent", root), ("sibling", root)])
        for i, (key, parent) in enumerate(children, 1):
            self.journal["iterations"].append(dict(self.journal["iterations"][0],
                id=key, parent=parent, start=f"2026-12-14T09:0{i}:00Z"))
            self.tree[key] = manager(key, parent)
        self.index.write_text(json.dumps(self.journal))
        self.policy["basis"] = self.inspect("--basis")["basis"]
        self.tasks = self.policy["operations"] = {}
        for op, owner in [("read", "edition"), ("more", "edition"), ("compare", "dependent"),
                          ("parallel", "sibling"), ("late", "dependent")]:
            self.tasks[op] = recovery.task(owner, attempt=op)
            if op != "more":
                self.tree[owner]["plan"].append(op)
        self.tree["dependent"]["uses"]["edition"] = 1
        self.tasks["compare"]["depends_on"] = ["late"]
        self.record()

    def record(self):
        self.save()
        self.change("--record", "Review evidence and remaining work")

    def finish(self, key):
        proof = self.root / (key + ".txt")
        proof.write_text("Confirmed " + key)
        op = self.tasks[key]
        receipt = key + ".json"
        (self.root / receipt).write_text(json.dumps(dict(run="demo", operation=key,
            assignment=op["assignment"], attempt=key, verified_by="coordinator",
            evidence={proof.name: recovery.sha(proof)})))
        self.change("--finish", key, receipt)

    def revise(self, key, finding, **changes):
        self.tree[key].update(changes, decision=decision(key, finding))

    def test_contradiction_blocks_dependents_across_restart_and_late_receipt(self):
        self.start_tree()
        self.change("--claim", "late")
        self.change("--claim", "read")
        self.finish("read")
        self.revise("old", "Scans lack IDs", epoch=2, premise="Images require a lookup")
        self.record()
        self.reject("--claim", "late")
        self.reject("--brief", "compare")
        self.finish("late")
        self.reject("--claim", "compare")
        status = self.inspect()
        self.assertEqual(status["operations"]["parallel"], "eligible")
        self.assertEqual(status["strategy"]["catalog-1"]["used"], 2)
        self.assertEqual(status["strategy"]["dependent"]["status"], "stale")
        for key, parent in [("type", "old"), ("edition", "type"), ("dependent", "edition")]:
            self.revise(key, "Review " + parent, epoch=2)
            self.tree[key]["uses"][parent] = 2
            self.record()
            self.reject("--claim", "compare")
        self.revise("dependent", "Late count independently checked", accepted=["late"])
        self.record()
        self.assertEqual(self.inspect()["operations"]["compare"], "eligible")
        self.assertNotIn("strategy", self.inspect("--brief", "compare"))
        self.change("--claim", "compare")
        self.reject("--claim", "compare")

    def test_lead_can_redirect_within_envelope_but_cannot_self_renew(self):
        self.start_tree()
        self.reject("--brief", "more")
        self.change("--claim", "read")
        self.finish("read")
        self.tree["edition"]["plan"].append("more")
        self.save()
        self.reject("--record", "Repeat")
        self.revise("edition", "Given the reader result, compare the older card")
        self.record()
        self.change("--claim", "more")
        self.tree["edition"]["limit"] += 1
        self.save()
        self.reject("--record", "Self renewal")
        self.revise("type", "New evidence warrants another attempt", limit=7)
        self.save()
        self.reject("--record", "Parent exceeds ancestor")
        self.tree["type"]["limit"] = 6
        self.tree["edition"]["limit"] = 6
        self.tasks["parallel"]["mandate"] = "Different task"
        self.save()
        self.reject("--record", "Reusing an approved identity")

    def test_cross_branch_hold_stops_the_question_using_that_premise(self):
        self.start_tree()
        self.policy["holds"].append("identity")
        self.record()
        self.reject("--brief", "late")
        self.reject("--claim", "late")
        self.assertEqual(self.inspect()["operations"]["parallel"], "eligible")

    def test_cannot_hide_a_stale_premise_or_reuse_old_approval(self):
        self.start_tree()
        self.revise("old", "New contradiction", premise="Missing statement")
        self.save()
        self.reject("--record", "Omitted revision")
        self.tree["old"]["epoch"] = 2
        self.record()
        self.reject("--claim", "read")
        self.revise("old", "Undo", epoch=1)
        self.save()
        self.reject("--record", "Roll back")
        self.tree["old"]["epoch"] = 3
        self.tree["old"]["uses"]["dependent"] = 1
        self.save()
        self.reject("--record", "Cycle")
        self.tree["old"]["uses"] = {}
        self.save()
        self.reject("--record", "Remove parent premise")

    def test_local_renewal_needs_parent_choice_and_retains_prior_spending(self):
        self.start_tree()
        self.change("--claim", "read")
        self.finish("read")
        self.revise("edition", "One attempt was enough", limit=1)
        self.record()
        self.revise("edition", "Check a competing label", limit=2, plan=["more"])
        self.save()
        self.reject("--record", "Self renewal inside parent cap")
        self.revise("type", "Label seen on the earlier edition, compare it")
        self.record()
        self.change("--claim", "more")
        memory = self.inspect()["strategy"]
        self.assertEqual(memory["edition"]["used"], 2)
        self.assertEqual(memory["catalog-1"]["used"], 2)
        self.assertEqual(memory["sibling"]["used"], 0)

    def test_pause_review_and_cumulative_claims_cannot_be_bypassed(self):
        self.start_tree()
        self.policy["state"] = "paused"
        self.record()
        self.reject("--claim", "read")
        self.policy["state"] = "active"
        self.tree["identity"]["state"] = "review"
        self.record()
        self.reject("--claim", "read")
        self.assertEqual(self.inspect()["operations"]["parallel"], "eligible")
        self.revise("identity", "Earlier receipts checked", state="active")
        for node in self.tree.values():
            node["limit"] = 1
            node["decision"] = decision(node["lead"], "Only one more claim across branches")
        self.record()
        self.change("--claim", "read")
        self.reject("--claim", "parallel")
        self.finish("read")
        self.reject("--claim", "parallel")
        del self.policy["investigations"]
        self.save()
        self.reject("--record", "Drop oversight")


if __name__ == "__main__":
    unittest.main()
