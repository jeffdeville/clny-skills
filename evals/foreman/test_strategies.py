"""Exercise competing choices through the same private recovery interface as a Foreman."""

import copy
import json
import unittest

import test_investigations as supervision


def rival(name, mechanism):
    return dict(mechanism=mechanism, advocate=name, prediction="Would miss " + name + " exceptions",
                state="open", evidence="Pilot " + name, reopen="Changed exception rate")


def comparison():
    return dict(stage="frozen", effort="high", direction="I think daily summaries might help",
                surprise="low", impact="Readers keep the same search surface", consent="",
                baseline="raw", challenge="Scout identified ranking as the missing rival",
                trial=dict(id="T1", consumer="Reader through search", cases="Blind set one",
                           rule="Most complete answers, equal totals mean no winner",
                           grader="independent", tie="defer", scout="discover", challenge="challenge",
                           runs={k: "run-" + k for k in ("raw", "daily", "rank")},
                           grade="grade", scorecard="grade.txt"),
                options=dict(raw=rival("reader", "read events"), daily=rival("analyst", "daily rollups"),
                             rank=rival("detector", "rank changes")))


def select(record, winner="rank"):
    record.update(stage="selected", choice=winner, basis="difference")
    for key, option in record["options"].items():
        option.update(state="tested", trial="T1", result="best" if key == winner else "behind",
                      evidence="Independent scorecard for " + key)


class Comparisons(unittest.TestCase):
    setUp = supervision.Supervision.setUp
    cli = supervision.Supervision.cli
    save = supervision.Supervision.save
    change = supervision.Supervision.change
    reject = supervision.Supervision.reject
    inspect = supervision.Supervision.inspect
    start_tree = supervision.Supervision.start_tree
    record = supervision.Supervision.record
    revise = supervision.Supervision.revise
    finish = supervision.Supervision.finish

    def test_strategy_cannot_skip_comparison_or_relabel_a_child(self):
        self.start_tree()
        for mode in ("strategy", "experiment"):
            self.revise("old", "Try the preferred route", mode=mode)
            self.refuse_record()

    def test_expanding_open_discovery_through_a_child_needs_a_fresh_review(self):
        self.start_tree()
        card = comparison()
        card["stage"] = "open"
        del card["trial"]
        self.revise("old", "Explore the archive", evaluation=card)
        self.record()
        self.change("--claim", "read")
        self.finish("read")
        self.tasks["extension"] = supervision.recovery.task("edition", attempt="extension", depends_on=["read"])
        self.revise("edition", "Try another refinement", plan=["extension"])
        self.record()
        self.reject("--brief", "extension")
        self.reject("--claim", "extension")
        self.tasks["check"] = supervision.recovery.task("old", attempt="check", role="Strategy reviewer")
        self.revise("old", "Malformed review", evaluation=dict(card, review={"operation": "check"}))
        self.refuse_record()
        self.revise("old", "Preapprove", plan=["check"], evaluation=dict(card, review="check"))
        self.refuse_record()
        self.revise("old", "Ask whether a retry is useful", plan=["check"], evaluation=card)
        self.record()
        self.change("--claim", "check")
        self.finish("check")
        self.reject("--claim", "extension")
        self.revise("old", "Accept the independent challenge", evaluation=dict(card, review="check"))
        self.record()
        self.change("--claim", "extension")

    def test_restarting_the_same_question_cannot_reset_its_review_requirement(self):
        self.start_tree()
        card = comparison()
        card["stage"] = "open"
        del card["trial"]
        self.revise("old", "Explore", evaluation=card)
        self.record()
        self.change("--claim", "read")
        self.finish("read")
        self.revise("edition", "Extend", plan=["more"])
        self.record()
        self.reject("--claim", "more")
        self.revise("old", "Reopen", epoch=2)
        for key, parent in (("type", "old"), ("edition", "type")):
            self.revise(key, "Rebind", epoch=2, uses={parent: 2})
        self.record()
        self.reject("--claim", "more")

    def test_a_freeze_requires_discovery_and_challenge_returns(self):
        self.start_tree()
        self.revise("old", "Use labels only", evaluation=comparison())
        self.refuse_record()

    def test_unreturned_advocates_or_mismatched_grade_cannot_pick_a_winner(self):
        self.setUpComparison()
        self.reject("--claim", "grade")
        attempt = copy.deepcopy(self.card)
        select(attempt)
        self.revise("old", "Skip advocates", evaluation=attempt)
        self.refuse_record()
        self.revise("old", "Freeze comparative protocol", mode="strategy", evaluation=self.card)
        self.save()
        self.grade("daily")
        self.revise("old", "Choose against the grade", evaluation=attempt)
        self.refuse_record()

    def test_a_recycled_or_shared_trial_mandate_is_rejected(self):
        self.start_tree()
        self.discover()
        self.revise("old", "Freeze", evaluation=self.card)
        trial = self.card["trial"]
        trial["runs"]["raw"] = "run-rank"
        self.refuse_record()
        trial["runs"]["raw"] = "run-raw"
        self.tasks["grade"]["depends_on"] = []
        self.refuse_record()

    def test_changed_proof_suspends_dependent_claim_but_allows_a_pause(self):
        self.setUpComparison()
        self.grade("rank")
        select(self.card)
        self.revise("old", "Ranking led")
        self.record()
        (self.root / "run-raw.txt").write_text("Changed result")
        self.reject("--brief", "read")
        self.reject("--claim", "read")
        self.assertEqual(self.inspect()["operations"]["parallel"], "eligible")
        self.policy["state"] = "paused"
        self.record()

    def discover(self):
        for key in ("catalog-1", "quality", "identity", "old"):
            self.revise(key, "Allow discovery and the full trial", limit=16)
        self.tree["catalog-1"]["decision"]["by"] = "coordinator"
        self.card = comparison()
        trial = self.card["trial"]
        roles = {"discover": "scout", "challenge": "reviewer", "grade": trial["grader"]}
        roles.update({op: self.card["options"][k]["advocate"] for k, op in trial["runs"].items()})
        for op, role in roles.items():
            self.tasks[op] = supervision.recovery.task("old", attempt=op, role=role, mandate="Research " + op)
        self.tasks["grade"]["depends_on"] = list(trial["runs"].values())
        self.tree["old"]["plan"] = ["discover", "challenge"]
        self.record()
        for op in ("discover", "challenge"):
            self.change("--claim", op)
            self.finish(op)
        self.tree["old"]["plan"] = list(roles)

    def grade(self, winner):
        results = {}
        for name, op in self.card["trial"]["runs"].items():
            self.change("--claim", op)
            self.finish(op)
            results[op] = "best" if name == winner or (isinstance(winner, tuple) and name in winner) else "behind"
        self.change("--claim", "grade")
        self.finish("grade", json.dumps(dict(decision="old", epoch=1, trial="T1", results=results)))

    def setUpComparison(self):
        self.start_tree()
        self.discover()
        self.revise("old", "Freeze comparative protocol", mode="strategy", evaluation=self.card)
        self.revise("edition", "Await selection", mode="delivery")
        self.record()

    def refuse_record(self):
        self.save()
        self.reject("--record", "Unsupported decision")

    def test_freeze_survives_restart_and_evidence_can_reverse_preference(self):
        self.setUpComparison()
        self.reject("--claim", "read")
        self.assertEqual(self.inspect()["operations"]["parallel"], "eligible")
        self.assertEqual(self.inspect()["strategy"]["old"]["evaluation"], self.card)
        self.grade("rank")
        select(self.card)
        self.revise("old", "Ranking beat daily summaries")
        self.record()
        self.assertNotIn("evaluation", str(self.inspect("--brief", "read")))
        self.change("--claim", "read")
        self.card = comparison()
        self.card["stage"] = "open"
        del self.card["trial"]
        self.card["options"]["new"] = rival("scout", "calendar joins")
        self.revise("old", "New alternative", evaluation=self.card)
        self.refuse_record()
        self.revise("old", "Reopen comparison", epoch=2, mode="discovery")
        self.record()
        self.finish("read")
        self.assertEqual(self.inspect()["strategy"]["edition"]["status"], "stale")
        self.reject("--brief", "compare")

    def test_unfrozen_decision_and_dropped_rival_do_not_survive_recording(self):
        self.start_tree()
        record = comparison()
        select(record)
        self.revise("old", "Pick now", evaluation=record)
        self.refuse_record()
        del self.tree["old"]["evaluation"]
        self.discover()
        record = comparison()
        self.revise("old", "Freeze", evaluation=record)
        self.record()
        del record["options"]["rank"]
        self.revise("old", "Ignore the late rival", epoch=2)
        self.refuse_record()

    def test_common_evidence_independence_consent_and_ties(self):
        self.setUpComparison()
        self.grade("daily")
        for change in (
            lambda c: c["options"]["rank"].update(trial="other"),
            lambda c: c["options"]["daily"].update(state="parked"),
            lambda c: c["options"]["raw"].update(result="best"),
            lambda c: c["options"]["daily"].update(state="weak"),
            lambda c: c.update(surprise="high"),
            lambda c: c.update(basis="tiebreak"),
            lambda c: c["trial"].update(rule="Change the standard"),
            lambda c: c.update(effort="none"),
        ):
            attempt = copy.deepcopy(self.card)
            select(attempt, "daily")
            change(attempt)
            self.revise("old", "Choose", evaluation=attempt)
            self.refuse_record()
        select(self.card, "daily")
        self.revise("old", "Daily won", evaluation=self.card)
        self.record()
        self.assertEqual(self.inspect()["operations"]["read"], "eligible")

    def test_duplicates_and_self_grading_rejected_before_comparison(self):
        self.start_tree()
        for change in (
            lambda c: c["trial"].update(grader="reader"),
            lambda c: c["options"]["rank"].update(mechanism=" Daily   rollups "),
            lambda c: c["options"]["rank"].update(advocate="analyst"),
        ):
            record = comparison()
            change(record)
            self.revise("old", "Freeze", evaluation=record)
            self.refuse_record()

    def test_tie_requires_frozen_rule_and_surprising_choice_needs_owner_response(self):
        self.start_tree()
        self.discover()
        card = comparison()
        card.update(surprise="high", impact="Reader must leave the application")
        card["trial"]["tie"] = "Fewest calls among tied leaders"
        self.revise("old", "Freeze", evaluation=card)
        self.record()
        self.grade(("daily", "rank"))
        select(card)
        card["options"]["daily"]["result"] = "best"
        card.update(basis="tiebreak", surprise="low")
        self.revise("old", "Post-hoc downgrade")
        self.refuse_record()
        card.update(surprise="high", consent="Owner reply 6 accepts leaving the application")
        self.revise("old", "Fewer calls in audit 3 and accepted interface")
        self.record()
        self.assertEqual(self.inspect()["strategy"]["old"]["evaluation"], card)

    def test_relabeling_an_untested_rival_as_excluded_cannot_rescue_a_comparison(self):
        self.setUpComparison()
        select(self.card)
        self.card["options"]["daily"] = dict(rival("analyst", "daily rollups"), state="excluded")
        self.revise("old", "Drop a comparison after grading")
        self.refuse_record()

    def test_restart_cannot_regrade_the_same_tie_or_reuse_its_trial_id(self):
        self.setUpComparison()
        self.card["stage"] = "open"
        self.revise("old", "Withdraw freeze")
        self.refuse_record()
        self.card["stage"] = "frozen"
        self.revise("old", "Freeze comparative protocol")
        self.save()
        self.grade(("raw", "daily", "rank"))
        self.card.update(stage="inconclusive")
        for o in self.card["options"].values():
            o.update(state="tested", trial="T1", result="best")
        self.revise("old", "No winner")
        self.record()
        new = comparison()
        new["trial"]["tie"] = "Prefer daily"
        self.revise("old", "Choose after seeing scores", evaluation=new)
        self.refuse_record()
        self.revise("old", "New study", epoch=2)
        self.refuse_record()
        new["trial"]["id"] = "T2"
        self.refuse_record()  # earlier evidence cannot count as new discovery
        new["stage"] = "open"
        del new["trial"]
        self.record()
        self.assertEqual(self.inspect()["strategy"]["edition"]["status"], "stale")
        self.reject("--claim", "read")

    def test_renaming_delivery_does_not_unblock_its_operations(self):
        self.setUpComparison()
        self.revise("edition", "Same operation but call it research", mode="experiment")
        self.refuse_record()

    def test_recorded_delivery_stays_delivery_even_before_the_first_comparison(self):
        self.start_tree()
        self.revise("edition", "Deliver the chosen method", mode="delivery")
        self.record()
        self.revise("edition", "Treat delivery as a pilot", mode="experiment")
        self.refuse_record()
        self.revise("edition", "Keep delivery", mode="delivery")
        self.discover()
        self.revise("edition", "Wait for evidence", mode="delivery")
        self.revise("old", "Freeze the test", evaluation=comparison())
        self.record()
        self.reject("--claim", "read")

    def test_owner_direction_needs_no_trial_but_cannot_supply_unverified_scores(self):
        self.start_tree()
        card = comparison()
        select(card)
        card.update(stage="directed", consent="Use ranking for this question")
        del card["basis"]
        self.revise("old", "Choose without a trial", evaluation=card)
        self.refuse_record()
        card["options"] = comparison()["options"]
        del card["trial"]
        self.record()
        self.assertEqual(self.inspect()["strategy"]["old"]["evaluation"], card)

    def test_new_direction_cannot_rewrite_a_previous_grade(self):
        self.setUpComparison()
        self.grade("rank")
        select(self.card)
        self.revise("old", "Ranking won")
        self.record()
        select(self.card, "raw")
        self.card.update(stage="directed", consent="Prefer raw for this question")
        del self.card["basis"]
        self.revise("old", "Choose raw", epoch=2)
        self.refuse_record()

    def test_new_epoch_does_not_resolve_owner_question(self):
        self.setUpComparison()
        self.card.update(surprise="high", impact="Requires leaving the application")
        self.revise("old", "Consumer mismatch discovered")
        self.record()
        self.card["trial"]["id"] = "T2"
        self.card.update(surprise="low")
        self.revise("old", "Same impact without consent", epoch=2)
        self.refuse_record()

    def test_effort_has_no_package_quota_and_cannot_override_a_real_limit(self):
        self.start_tree()
        card = comparison()
        card.update(effort="medium", stage="open")
        del card["trial"]
        for key, node in self.tree.items():
            self.revise(key, "Allow thirteen claims across the entire study", limit=13)
        self.tree["catalog-1"]["decision"]["by"] = "coordinator"
        self.revise("edition", "Test every relevant exception", evaluation=card)
        for index in range(14):
            key = f"exception-{index}"
            self.tasks[key] = supervision.recovery.task("edition", attempt=key)
            self.tree["edition"]["plan"].append(key)
        self.record()
        for index in range(13):
            self.change("--claim", f"exception-{index}")
            self.finish(f"exception-{index}")
        card["effort"] = "high"
        self.revise("edition", "Deeper challenge")
        self.record()
        self.assertEqual(self.inspect()["operations"]["exception-13"], "allowance")
        self.reject("--claim", "exception-13")

    def test_ceiling_is_inconclusive_and_owner_direction_is_scoped(self):
        self.setUpComparison()
        self.grade(("raw", "daily", "rank"))
        select(self.card)
        for option in self.card["options"].values():
            option["result"] = "best"
        self.card.update(stage="inconclusive")
        del self.card["choice"], self.card["basis"]
        self.revise("old", "Three way tie")
        self.record()
        self.reject("--claim", "read")
        self.card.update(stage="directed", choice="raw", effort="none", consent="Use raw for this question only",
                         direction="Skip research on the read method", surprise="high")
        self.revise("old", "Respect explicit choice", epoch=2)
        self.record()
        self.assertEqual(self.inspect()["operations"]["parallel"], "eligible")
        self.assertEqual(self.inspect()["strategy"]["type"]["status"], "stale")
