"""Local effect-counting examples; these do not establish live Brood behavior."""

from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

from scripts.assignment_admission import Hold
from scripts.draft_handoff import (
    Comparison, Draft, Observation, Plan, Receipt, Request, Role, handoff_draft, provision,
)


class LocalAdapter:
    def __init__(self, plan):
        self.approved = plan
        self.drafts = ()
        self.receipts = []
        self.creates = 0
        self.launches = []
        self.lose_create = False
        self.lose_launch = False
        self.omit_receipt = False
        self.complete = True
        self.before_create = None
        self.after_launch = None

    def authorize(self, plan):
        return self.approved

    def observe(self, plan):
        return Observation(complete=self.complete, drafts=self.drafts)

    def verified_receipts(self, plan, pr):
        return tuple(self.receipts)

    def create_draft(self, plan, identity):
        if self.before_create:
            self.before_create()
        self.creates += 1
        self.drafts = (Draft(number=17, repository=plan.repository,
                             branch=plan.branch, target='main',
                             comparison=plan.comparison, state='open', draft=True,
                             creation_identity=identity),)
        if self.lose_create:
            raise OSError('reply lost after remote creation')
        return 'untrusted acknowledgement'

    def request_review(self, request):
        self.launches.append(request.identity)
        if not self.omit_receipt:
            self.receipts.append(Receipt(identity=request.identity,
                                         native='worker-' + str(len(self.launches))))
        if self.after_launch:
            self.after_launch()
        if self.lose_launch:
            raise OSError('reply lost after launch')
        return 'untrusted acknowledgement'


class DraftHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name).resolve()
        self.checkout = root / 'checkout'
        self.checkout.mkdir()
        self.directory = root / 'private'
        self.directory.mkdir(mode=0o700)
        self.plan = Plan(
            project='public-fixture', repository='example/project', branch='feature',
            comparison=Comparison(base='a' * 40, head='b' * 40,
                                  diff_sha256='c' * 64, criteria_sha256='d' * 64,
                                  guides_sha256='e' * 64),
            round=1, authors=('openai',),
            roster=(Role(name='independent', provider='anthropic', purpose='independent'),
                    Role(name='recovery', provider='openai', purpose='specialist')),
        )
        self.database = self.directory / 'handoff.sqlite3'
        provision(directory=self.directory, checkout=self.checkout, project=self.plan.project)
        self.adapter = LocalAdapter(self.plan)

    def run_handoff(self, plan=None):
        return handoff_draft(directory=self.directory, checkout=self.checkout,
                             plan=plan or self.plan, adapter=self.adapter)

    def assert_required_role_receipts(self, result, *, settled=False):
        independent = Request(
            pr=17, plan=self.plan,
            role=Role(name='independent', provider='anthropic', purpose='independent'),
        ).identity
        recovery = Request(
            pr=17, plan=self.plan,
            role=Role(name='recovery', provider='openai', purpose='specialist'),
        ).identity
        self.assertEqual(result.pr, 17)
        self.assertCountEqual(result.receipts, [
            Receipt(identity=independent, native='worker-1', settled=settled),
            Receipt(identity=recovery, native='worker-2', settled=settled),
        ])
        # Count actual callbacks per identity, not just the total launches.
        self.assertCountEqual(self.adapter.launches, [independent, recovery])

    def test_happy_path_and_settled_retry_do_not_repeat_effects(self):
        result = self.run_handoff()
        self.assert_required_role_receipts(result)
        self.assertEqual(self.adapter.creates, 1)
        self.adapter.receipts = [replace(r, settled=True) for r in self.adapter.receipts]
        recovered = self.run_handoff()
        self.assert_required_role_receipts(recovered, settled=True)
        self.assertEqual(self.adapter.creates, 1)

    def test_lost_create_reply_recovers_same_draft(self):
        self.adapter.lose_create = True
        with self.assertRaises(Hold):
            self.run_handoff()
        self.assertEqual(self.adapter.launches, [])
        self.assertEqual(self.adapter.creates, 1)
        recovered = self.run_handoff()
        self.assert_required_role_receipts(recovered)
        self.assertEqual(self.adapter.creates, 1)

    def test_lost_create_then_absence_never_recreates(self):
        self.adapter.lose_create = True
        with self.assertRaises(Hold):
            self.run_handoff()
        self.adapter.drafts = ()
        for _ in range(2):
            with self.assertRaises(Hold):
                self.run_handoff()
        self.assertEqual(self.adapter.creates, 1)
        self.assertEqual(self.adapter.launches, [])

    def test_lost_launch_reply_recovers_independent_receipt_without_resend(self):
        self.adapter.lose_launch = True
        with self.assertRaises(Hold):
            self.run_handoff()
        independent = Request(
            pr=17, plan=self.plan,
            role=Role(name='independent', provider='anthropic', purpose='independent'),
        ).identity
        self.assertEqual(self.adapter.launches, [independent])
        self.assertEqual(self.adapter.creates, 1)
        self.adapter.lose_launch = False
        recovered = self.run_handoff()
        self.assert_required_role_receipts(recovered)
        self.assertEqual(self.adapter.creates, 1)

    def test_successful_callback_without_receipt_does_not_prove_launch(self):
        self.adapter.omit_receipt = True
        for _ in range(2):
            with self.assertRaises(Hold):
                self.run_handoff()
        self.assertEqual(len(self.adapter.launches), 1)

    def test_concurrent_resume_cannot_enter_effect_callback(self):
        entered, release = threading.Event(), threading.Event()
        outcomes = []

        def block_create():
            entered.set()
            if not release.wait(5):
                raise RuntimeError('test synchronization timeout')

        def first_resume():
            try:
                outcomes.append(self.run_handoff())
            except Exception as error:
                outcomes.append(error)

        self.adapter.before_create = block_create
        thread = threading.Thread(target=first_resume)
        thread.start()
        try:
            self.assertTrue(entered.wait(5))
            with self.assertRaises(Hold):
                self.run_handoff()
        finally:
            release.set()
            thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(len(outcomes), 1)
        self.assertFalse(isinstance(outcomes[0], Exception))
        self.assert_required_role_receipts(outcomes[0])
        self.assertEqual(self.adapter.creates, 1)
        recovered = self.run_handoff()
        self.assert_required_role_receipts(recovered)
        self.assertEqual(self.adapter.creates, 1)

    def test_authorization_revoked_after_claim_consumes_creation(self):
        original = self.adapter.observe
        observations = 0

        def revoke_after_initial_observation(plan):
            nonlocal observations
            observations += 1
            result = original(plan)
            if observations == 1:
                self.adapter.approved = None
            return result

        self.adapter.observe = revoke_after_initial_observation
        with self.assertRaises(Hold):
            self.run_handoff()
        self.adapter.approved = self.plan
        with self.assertRaises(Hold):
            self.run_handoff()
        self.assertEqual(self.adapter.creates, 0)
        self.assertEqual(self.adapter.launches, [])

    def test_earlier_approval_with_identical_diff_but_other_commits_is_denied(self):
        earlier = replace(self.plan.comparison, base='1' * 40, head='2' * 40)
        self.adapter.approved = replace(self.plan, comparison=earlier)
        with self.assertRaises(Hold):
            self.run_handoff()
        self.assertEqual(self.adapter.creates, 0)

    def test_changed_comparison_or_round_holds_and_preserves_records(self):
        self.run_handoff()
        with sqlite3.connect(self.database) as db:
            before = db.execute('SELECT * FROM requests ORDER BY identity').fetchall()
        for changed in (
            replace(self.plan, comparison=replace(self.plan.comparison, base='1' * 40)),
            replace(self.plan, round=2),
            replace(self.plan, roster=self.plan.roster[::-1]),
        ):
            self.adapter.approved = changed
            with self.assertRaises(Hold):
                self.run_handoff(changed)
        with sqlite3.connect(self.database) as db:
            self.assertEqual(before, db.execute('SELECT * FROM requests ORDER BY identity').fetchall())
        self.assertEqual(self.adapter.creates, 1)
        self.assertEqual(len(self.adapter.launches), 2)

    def test_duplicate_other_role_receipt_blocks_next_launch(self):
        def duplicate_receipt():
            self.adapter.receipts.append(self.adapter.receipts[0])
        self.adapter.after_launch = duplicate_receipt
        with self.assertRaises(Hold):
            self.run_handoff()
        self.assertEqual(len(self.adapter.launches), 1)

    def test_mismatched_or_missing_verified_receipt_blocks_resume(self):
        self.run_handoff()
        original = list(self.adapter.receipts)
        for receipts in (
            [replace(original[0], native='different-worker'), original[1]],
            [original[1]],
            [replace(original[0], identity='old-round'), original[1]],
        ):
            self.adapter.receipts = receipts
            with self.assertRaises(Hold):
                self.run_handoff()
        self.assertEqual(len(self.adapter.launches), 2)

    def test_closed_replaced_stale_and_unclear_observations_hold(self):
        self.run_handoff()
        draft = self.adapter.drafts[0]
        for invalid in (
            replace(draft, state='closed'),
            replace(draft, number=18),
            replace(draft, comparison=replace(draft.comparison, head='1' * 40)),
        ):
            self.adapter.drafts = (invalid,)
            with self.assertRaises(Hold):
                self.run_handoff()
        self.adapter.drafts = (draft,)
        self.adapter.complete = False
        with self.assertRaises(Hold):
            self.run_handoff()
        self.assertEqual(len(self.adapter.launches), 2)

    def test_existing_draft_requires_explicit_adoption(self):
        self.adapter.create_draft(self.plan, 'external-creation')
        self.adapter.creates = 0
        with self.assertRaises(Hold):
            self.run_handoff()
        self.assertEqual(self.adapter.launches, [])
        self.assertEqual(self.adapter.creates, 0)

    def test_authorized_existing_draft_is_adopted_without_creation(self):
        self.plan = replace(self.plan, adopt_pr=17)
        self.adapter.approved = self.plan
        self.adapter.create_draft(self.plan, 'external-creation')
        self.adapter.creates = 0
        self.assertEqual(self.run_handoff().pr, 17)
        self.assertEqual(self.adapter.creates, 0)
        self.assertEqual(len(self.adapter.launches), 2)

    def test_reprovisioning_cannot_wipe_existing_claims(self):
        self.run_handoff()
        with self.assertRaises(Hold):
            provision(directory=self.directory, checkout=self.checkout, project=self.plan.project)
        self.run_handoff()
        self.assertEqual(self.adapter.creates, 1)
        self.assertEqual(len(self.adapter.launches), 2)

    def test_missing_store_is_not_reinitialized(self):
        self.database.unlink()
        with self.assertRaises(Hold):
            self.run_handoff()
        self.assertFalse(self.database.exists())
        self.assertEqual(self.adapter.creates, 0)

    def test_invalid_plan_types_and_nonindependent_roster_are_rejected(self):
        for fields in (
            dict(round=True), dict(roster=list(self.plan.roster)),
            dict(authors=('openai', 'anthropic')), dict(target='release'),
        ):
            with self.assertRaises(Hold):
                replace(self.plan, **fields)
        with self.assertRaises(Hold):
            self.run_handoff({'project': 'unapproved'})
        self.assertEqual(self.adapter.creates, 0)


    def test_withdrawal_during_last_creation_lookup_stops_publication(self):
        original = self.adapter.observe
        reads = 0

        def withdraw(plan):
            nonlocal reads
            reads += 1
            if reads == 2:
                self.adapter.approved = None
            return original(plan)

        self.adapter.observe = withdraw
        with self.assertRaises(Hold):
            self.run_handoff()
        self.assertEqual(self.adapter.creates, 0)

    def test_withdrawal_during_receipt_lookup_stops_launch_after_claim(self):
        original = self.adapter.verified_receipts
        reads = 0

        def withdraw(plan, pr):
            nonlocal reads
            reads += 1
            if reads == 2:
                self.adapter.approved = None
            return original(plan, pr)

        self.adapter.verified_receipts = withdraw
        with self.assertRaises(Hold):
            self.run_handoff()
        self.assertEqual(self.adapter.creates, 1)
        self.assertEqual(self.adapter.launches, [])

    def test_unapproved_discovery_allows_later_authorized_adoption(self):
        self.adapter.create_draft(self.plan, 'external')
        with self.assertRaises(Hold):
            self.run_handoff()
        approved = replace(self.plan, adopt_pr=17)
        self.adapter.approved = approved
        self.assertEqual(self.run_handoff(approved).pr, 17)
        self.assertEqual(self.adapter.creates, 1)
        self.assertEqual(len(self.adapter.launches), 2)

    def test_ambiguous_draft_inventory_stops_before_publication(self):
        self.adapter.create_draft(self.plan, 'external')
        draft, = self.adapter.drafts
        self.adapter.drafts = (draft, replace(draft, number=18))
        with self.assertRaises(Hold):
            self.run_handoff()
        self.assertEqual(self.adapter.creates, 1)
        self.assertEqual(self.adapter.launches, [])

    def test_receipt_from_another_round_cannot_clear_a_new_request(self):
        prior = replace(self.plan, round=1)
        self.plan = replace(self.plan, round=2, adopt_pr=17)
        self.adapter.approved = self.plan
        self.adapter.create_draft(prior, 'external')
        old = Request(pr=17, plan=prior, role=prior.roster[0])
        self.adapter.receipts = [Receipt(identity=old.identity, native='prior', settled=True)]
        with self.assertRaises(Hold):
            self.run_handoff()
        self.assertEqual(self.adapter.launches, [])

    def test_noncanonical_provider_cannot_disguise_same_provider_review(self):
        with self.assertRaises(Hold):
            replace(self.plan.roster[0], provider='openai ')


if __name__ == '__main__':
    unittest.main()
