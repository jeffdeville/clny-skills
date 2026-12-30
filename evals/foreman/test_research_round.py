"""A lead compares two ways to hold a report without losing it."""

import unittest
from dataclasses import replace
from scripts.research_round import Attempt, Choice, Hold, Line, Study, Trigger, assess

INBOX = Line(
    issue=2,
    parent=1,
    revision="a",
    name="queue",
    origin="owner",
    owner="inbox lead",
    question="Can we hold the notice?",
    test="pause, deliver and resume, then count calls and inspect the first released input",
    prediction="keep the queue only if the first call waits for release and sees the report",
    stop="any earlier call",
    limit=2,
)
MODEL = replace(
    INBOX,
    issue=3,
    name="provider",
    origin="lead",
    owner="runner lead",
    test="block model calls during the hold and check for the report on release",
    prediction="retain the model check if the report survives without a call during the hold",
)
DEEP = replace(
    INBOX,
    issue=4,
    parent=2,
    name="restart",
    owner="restart investigator",
    test="stop and reopen, then compare the saved notice ID and sender",
    prediction="drop the queue option if the original identity is lost",
    limit=1,
)
STUDY = Study(
    project="sample/tools",
    run="root",
    root=1,
    question="Where should a hold take effect?",
    baseline="late reports wake the parent",
    limit=3,
    required=("provider", "queue"),
    lines=(INBOX, MODEL, DEEP),
)
ROOT = ((1, "root"),)
FIRST = Attempt(token="A", worker="inbox", path=ROOT + ((2, "a"),), state="requested")
SECOND = replace(FIRST, token="B", worker="provider", path=ROOT + ((3, "a"),))
FOLLOW = replace(FIRST, token="C", worker="restart", path=FIRST.path + ((4, "a"),))
SUCCESS = Trigger(key="notice-held", kind="success", evidence="no model call")
REDIRECT = Choice(
    key=SUCCESS.key,
    action="redirect",
    reason="test durable delivery",
    rival="repeat in memory",
    combination="check queue plus model guard",
    reversal="loss after restart",
    fund=("C",),
)


def observed(item, start=10, end=20):
    return replace(item, state="ran", start=start, end=end, evidence="verified interval")


def check(history=(), requests=(), study=STUDY, triggers=(), choices=()):
    if requests and not triggers and not choices:
        triggers = (replace(SUCCESS, kind="resources"),)
        choices = (replace(REDIRECT, fund=tuple(i.token for i in requests)),)
    return assess(
        study=study, history=history, requests=requests, triggers=triggers, choices=choices
    )


class ResearchRound(unittest.TestCase):
    def test_two_plans_are_not_parallel_work(self):
        result = check(requests=(FIRST, SECOND))
        self.assertEqual(result["proposed"][1], 2)
        self.assertEqual(result["spent"][1], 0)
        self.assertEqual(result["remaining"][1], 1)
        self.assertEqual(result["overlap_ms"], {})

    def test_observed_work_with_a_deeper_probe_charges_each_ancestor(self):
        result = check(
            (observed(SECOND, 14, 26), observed(FIRST), observed(FIRST)),
            (FOLLOW,),
            triggers=(SUCCESS,),
            choices=(REDIRECT,),
        )
        self.assertEqual(result["overlap_ms"], {("A", "B"): 6})
        self.assertEqual(result["remaining"], {1: 0, 2: 0, 3: 1, 4: 0})
        self.assertEqual(result["spent"], {1: 2, 2: 1, 3: 1, 4: 0})

    def test_ancestor_limit_can_reject_individually_affordable_siblings(self):
        with self.assertRaises(Hold):
            check(requests=(FIRST, SECOND), study=replace(STUDY, limit=1))
        child = replace(FOLLOW, token="retry", worker="new")
        with self.assertRaises(Hold):
            check((observed(FIRST), observed(FOLLOW, 25, 35)), (child,))
        with self.assertRaises(Hold):
            check(
                (observed(FIRST),),
                (FOLLOW,),
                study=replace(STUDY, lines=(replace(INBOX, limit=1), MODEL, DEEP)),
            )

    def test_verified_nonstart_has_no_cost_but_cannot_reuse_identity(self):
        stopped = replace(FIRST, state="not_started", evidence="process never ran")
        self.assertEqual(check((stopped,))["remaining"][1], 3)
        with self.assertRaises(Hold):
            check((stopped,), (FIRST,))

    def test_unknown_and_retry_cannot_spend_the_same_turn(self):
        for state in ("unknown", "reserved"):
            uncertain = replace(FIRST, state=state)
            self.assertEqual(check((uncertain,))["reserved"][2], 1)
            for retry in (replace(FIRST, token="retry"), replace(SECOND, worker=FIRST.worker)):
                with self.assertRaises(Hold):
                    check((uncertain,), (retry,))
        with self.assertRaises(Hold):
            check(requests=(FIRST, FIRST))

    def test_superseded_ancestors_retain_charges_but_prove_no_current_overlap(self):
        older = replace(FOLLOW, path=ROOT + ((2, "old"), (4, "a")))
        data = check((observed(older), observed(SECOND, 12, 24)))
        self.assertEqual(data["overlap_ms"], {})
        self.assertEqual(data["remaining"][2], 1)
        with self.assertRaises(Hold):
            check(requests=(older,))

    def test_parking_preserves_rivals_and_blocks_descendants(self):
        archived = replace(INBOX, parked="lost report", reopen="new runner hook")
        with self.assertRaises(Hold):
            check(requests=(FOLLOW,), study=replace(STUDY, lines=(archived, MODEL, DEEP)))
        with self.assertRaises(Hold):
            check(study=replace(STUDY, lines=(INBOX, DEEP, replace(MODEL, name="other"))))

    def test_overlap_excludes_unknown_time_and_same_branch(self):
        unknown = replace(observed(FIRST), start=None, end=None)
        self.assertEqual(check((unknown, observed(SECOND)))["overlap_ms"], {})
        self.assertEqual(check((observed(FIRST), observed(FOLLOW)))["overlap_ms"], {})
        self.assertEqual(check((observed(FIRST), observed(SECOND, 20, 30)))["overlap_ms"], {})
        with self.assertRaises(Hold):
            check((observed(FIRST), observed(replace(SECOND, worker=FIRST.worker))))

    def test_each_reconsideration_must_cover_the_actual_request(self):
        for kind in ("success", "blocker", "contrary", "resources"):
            cause = replace(SUCCESS, kind=kind)
            with self.assertRaises(Hold):
                check(requests=(FOLLOW,), triggers=(cause,))
            with self.assertRaises(Hold):
                check(requests=(SECOND,), triggers=(cause,), choices=(REDIRECT,))
            with self.assertRaises(Hold):
                check(
                    requests=(FOLLOW,),
                    triggers=(cause,),
                    choices=(replace(REDIRECT, action="stop"),),
                )
            check(triggers=(cause,), choices=(replace(REDIRECT, action="escalate", fund=()),))
            check(
                requests=(FOLLOW,),
                triggers=(cause,),
                choices=(replace(REDIRECT, action="continue"),),
            )

    def test_reject_ambiguous_attempts_and_invalid_paths(self):
        with self.assertRaises(Hold):
            check(
                (observed(FIRST), observed(SECOND), replace(observed(FIRST), evidence="different"))
            )
        for path in (ROOT + ((4, "a"),), ((True, "root"), (2, "a")), ROOT + ((2, "a"), (2, "a"))):
            with self.assertRaises(Hold):
                check(requests=(replace(FIRST, path=path),))
        with self.assertRaises(Hold):
            check(study=replace(STUDY, lines=(INBOX, MODEL, replace(DEEP, parent=4))))

    def test_an_unreviewed_request_cannot_be_smuggled_into_history(self):
        with self.assertRaises(Hold):
            check((FIRST,))
        with self.assertRaises(Hold):
            assess(study=STUDY, history=(), requests=(FIRST,), triggers=(), choices=())

    def test_parent_deliberation_costs_a_root_turn_only(self):
        parent = replace(FIRST, token="decision", worker="lead", path=ROOT)
        result = check((observed(FIRST), observed(SECOND)), (parent,))
        self.assertEqual(result["remaining"], {1: 0, 2: 1, 3: 1, 4: 1})
        with self.assertRaises(Hold):
            check((observed(FIRST), observed(SECOND)), (parent, FOLLOW))

    def test_parking_requires_a_way_back_and_distinct_trigger_decisions(self):
        with self.assertRaises(Hold):
            replace(INBOX, parked="fails on restart")
        cause = replace(SUCCESS, key="timeout", kind="blocker")
        with self.assertRaises(Hold):
            check(triggers=(SUCCESS, cause), choices=(replace(REDIRECT, fund=()),))
        with self.assertRaises(Hold):
            check(triggers=(cause,), choices=(replace(REDIRECT, fund=()),))

    def test_one_stopped_branch_allows_an_approved_sibling_followup(self):
        cause = replace(SUCCESS, key="provider-blocked", kind="blocker")
        queue = replace(REDIRECT, scope=FIRST.path)
        for action in ("stop", "escalate"):
            paused = replace(
                REDIRECT,
                scope=SECOND.path,
                key=cause.key,
                action=action,
                reason="provider cannot change the decision",
                fund=(),
            )
            result = check(
                (observed(FIRST), observed(SECOND)),
                (FOLLOW,),
                triggers=(SUCCESS, cause),
                choices=(queue, paused),
            )
            self.assertEqual(result["remaining"][1], 0)
            self.assertEqual(result["proposed"], {1: 1, 2: 1, 3: 0, 4: 1})
            for path in ((), ROOT, FIRST.path, FOLLOW.path):
                with self.assertRaises(Hold):
                    check(
                        requests=(FOLLOW,),
                        triggers=(SUCCESS, cause),
                        choices=(queue, replace(paused, scope=path)),
                    )

    def test_independent_choices_still_share_the_parent_allowance(self):
        provider = replace(SUCCESS, key="provider")
        branches = dict(
            triggers=(SUCCESS, provider),
            choices=(
                replace(REDIRECT, scope=FIRST.path, fund=("A",)),
                replace(REDIRECT, key=provider.key, scope=SECOND.path, fund=("B",)),
            ),
        )
        self.assertEqual(check(requests=(FIRST, SECOND), **branches)["remaining"][1], 1)
        with self.assertRaises(Hold):
            check(requests=(FIRST, SECOND), study=replace(STUDY, limit=1), **branches)
        with self.assertRaises(Hold):
            check(requests=(FIRST, SECOND), triggers=(SUCCESS,), choices=branches["choices"][:1])

    def test_every_applicable_decision_must_cover_the_request(self):
        ancestor = replace(SUCCESS, key="parent")
        for scope in ((), ROOT, FIRST.path):
            with self.assertRaises(Hold):
                check(
                    requests=(FOLLOW,),
                    triggers=(SUCCESS, ancestor),
                    choices=(REDIRECT, replace(REDIRECT, key=ancestor.key, scope=scope, fund=())),
                )
        with self.assertRaises(Hold):
            check(
                requests=(FOLLOW,),
                triggers=(SUCCESS,),
                choices=(replace(REDIRECT, scope=SECOND.path),),
            )

    def test_even_an_unfunded_stop_needs_current_ancestry(self):
        for scope in (
            ((1, "old"), (2, "a")),
            ROOT + ((2, "old"), (4, "a")),
            ROOT + ((4, "a"),),
            ROOT + ((5, "a"),),
            ((True, "root"),),
            (("1", "root"),),
            ((),),
            (1,),
            None,
        ):
            with self.assertRaises(Hold):
                check(
                    triggers=(SUCCESS,),
                    choices=(replace(REDIRECT, action="stop", fund=(), scope=scope),),
                )
