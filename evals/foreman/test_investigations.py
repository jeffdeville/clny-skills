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
        self.tree = self.policy["investigations"] = {root: manager("coordinator")}
        self.policy["operations"] = {}
        self.save()
        self.change("--adopt")
        self.tree[root]["decision"] = decision("coordinator", "Delegate narrower questions")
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

    def finish(self, key, content=None):
        proof = self.root / (key + ".txt")
        proof.write_text(content or "Confirmed " + key)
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

    def test_pending_claim_loses_effect_authority_but_can_still_report(self):
        self.start_tree()
        self.change("--claim", "read")
        self.revise("edition", "Redirect after finding a gap", plan=["more"])
        self.record()
        self.assertEqual(self.inspect()["operations"]["read"], "unplanned")
        self.revise("edition", "Investigate the error", plan=["read"])
        self.revise("type", "Finished", state="returned")
        self.record()
        self.assertEqual(self.inspect()["operations"]["read"], "strategy")
        self.finish("read")
        self.assertFalse(self.inspect()["pending"])

    def test_a_terminal_disposition_cannot_silently_reauthorize_stale_evidence(self):
        self.start_tree()
        self.change("--claim", "late")
        self.revise("dependent", "Different catalog", epoch=2, premise="Recheck the old match")
        self.record()
        self.finish("late")
        self.assertEqual(self.inspect()["operations"]["late"], "reassess")
        self.tree["dependent"].update(state="returned", accepted=["late"])
        self.save()
        self.reject("--record", "Accept earlier evidence without judging it")
        self.revise("dependent", "The original edition is identified in the scan")
        self.record()
        self.assertEqual(self.inspect()["operations"]["late"], "returned")

    def test_replacing_the_lead_needs_a_supervisor_and_a_new_premise_binding(self):
        self.start_tree()
        node = self.tree["edition"]
        node.update(lead="replacement", decision=decision("replacement"))
        self.save()
        self.reject("--record", "No delegation")
        node["epoch"] = 2
        self.save()
        self.reject("--record", "No supervisor")
        self.revise("type", "Delegate the comparison to a replacement")
        self.record()
        self.assertEqual(self.inspect()["operations"]["late"], "strategy")
        self.revise("edition", "New topic", question="Can we change the deadline?")
        self.save()
        self.reject("--record", "Change scope in place")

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
