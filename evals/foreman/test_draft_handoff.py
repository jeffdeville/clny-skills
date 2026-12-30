"""Local effect-counting examples; these do not establish live Brood behavior."""

from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

from scripts.assignment_admission import Admission, Grant, Hold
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


class DraftFixture(unittest.TestCase):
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


class ReservedDispatchTests(DraftFixture):
    corrected_round = False

    def setUp(self):
        super().setUp()
        self.identity = dict(project=self.plan.project, run='reviews', root=10)
        self.admission_dir = self.directory.parent / 'admission'
        self.admission_dir.mkdir(mode=0o700)
        self.admission = Admission.create(self.admission_dir, **self.identity)
        self.active_plan = self.plan
        if self.corrected_round:
            self.run_handoff()
            self.adapter.receipts = [replace(r, settled=True) for r in self.adapter.receipts]
            self.active_plan = replace(self.plan, round=2, adopt_pr=17,
                comparison=replace(self.plan.comparison, head='1' * 40))
            self.adapter.approved = self.active_plan
            self.adapter.drafts = (replace(self.adapter.drafts[0],
                comparison=self.active_plan.comparison),)
            self.adapter.authorize_recheck = lambda a, b, e: (
                (a, b, e) == (self.plan, self.active_plan, 'f' * 64))
        self.baseline = len(self.adapter.launches)
        self.saved = []
        self.effects = []
        self.shared_worker = False
        self.serial = 0
        self.ambiguous = False
        self.adapter.request_review = self.forbidden

    def forbidden(self, request):
        self.fail('Original request_review used on supervised path')

    def invoke(self, dispatch=None):
        from scripts.draft_handoff import recheck_draft
        args = dict(directory=self.directory, checkout=self.checkout,
                    plan=self.active_plan, adapter=self.adapter,
                    supervised_dispatch=dispatch or self.dispatch)
        if self.corrected_round:
            return recheck_draft(previous=self.plan, evidence='f' * 64, **args)
        return handoff_draft(**args)

    def dispatch(self, request, claim):
        self.saved.append(claim)
        self.serial += 1
        index = self.active_plan.roster.index(request.role)
        grant = Grant(
            project=self.identity['project'], run=self.identity['run'],
            path=((10, 'root'), (15 + (index if self.shared_worker else 0), 'scope')),
            worker='same' if self.shared_worker else 'worker-' + str(index),
            attempt='attempt-' + str(self.serial), packet=request.identity)

        def current():
            if self.adapter.authorize(request.plan) != request.plan:
                return None
            if self.corrected_round and not self.adapter.authorize_recheck(
                    self.plan, request.plan, 'f' * 64):
                return None
            return grant

        def spawn(approved, record):
            claim()
            if current() != approved:
                raise Hold('Local authority withdrawn')
            self.effects.append(request.identity)
            native = 'reserved-' + str(len(self.effects))
            if self.ambiguous:
                raise OSError('Unknown outcome after effect')
            self.adapter.receipts.append(Receipt(identity=request.identity, native=native))
            return native

        return self.admission.dispatch(grant, current=current, spawn=spawn)

    def claims(self):
        with closing(sqlite3.connect(self.database)) as db:
            return dict(db.execute('SELECT identity,native FROM requests'))

    def reopen(self):
        self.admission = Admission(self.admission_dir, **self.identity)

    def test_busy_worker_on_different_issues_resumes_after_settlement(self):
        self.shared_worker = True
        self.check_contention()

    def test_busy_issue_with_different_workers_resumes_after_settlement(self):
        self.check_contention()

    def check_contention(self):
        ids = [Request(pr=17, plan=self.active_plan, role=r).identity
               for r in self.active_plan.roster]
        with self.assertRaisesRegex(Hold, 'active'):
            self.invoke()
        self.assertEqual(self.effects, ids[:1])
        self.assertEqual(len(self.claims()), self.baseline + 1)
        self.assertNotIn(ids[1], self.claims())
        self.reopen()
        with self.assertRaisesRegex(Hold, 'active'):
            self.invoke()
        self.assertEqual(self.effects, ids[:1])
        (row,) = self.admission.inspect()['attempts']
        self.admission.settle(Grant.from_record(row['grant']), native=row['native'],
            outcome='finished', cost='unknown', stopped=True, reconciled=True,
            evidence='Local counted effect reconciled')
        self.adapter.receipts = [replace(r, settled=True) for r in self.adapter.receipts]
        self.reopen()
        result = self.invoke()
        self.assertEqual([r.identity for r in result.receipts], ids)
        self.assertEqual(self.effects, ids)
        self.assertEqual(len(self.claims()), self.baseline + 2)
        self.reopen()
        self.assertEqual(self.invoke(), result)
        self.assertEqual(self.effects, ids)
        self.assertEqual(len(self.admission.inspect()['attempts']), 2)
        self.assertEqual(self.adapter.creates, 1)
        self.assertEqual(len(self.adapter.launches), self.baseline)
        for claim in self.saved:
            with self.assertRaises(Hold):
                claim()
        self.assertEqual(len(self.claims()), self.baseline + 2)

    def test_ambiguous_claim_is_never_cleared_or_resent(self):
        self.ambiguous = True
        with self.assertRaises(Hold):
            self.invoke()
        claims = self.claims()
        self.assertEqual(len(claims), self.baseline + 1)
        self.assertIsNone(claims[self.effects[0]])
        self.reopen()
        with self.assertRaisesRegex(Hold, 'Review claim unresolved'):
            self.invoke()
        self.assertEqual(self.claims(), claims)
        self.assertEqual(len(self.effects), 1)
        (row,) = self.admission.inspect()['attempts']
        self.assertIsNone(row['outcome'])
        self.assertIsNone(row['native'])
        with self.assertRaises(Hold):
            self.saved[0]()

    def test_missing_claim_and_saved_claim_cannot_launch(self):
        def save(request, claim):
            self.saved.append(claim)
        with self.assertRaises(Hold):
            self.invoke(save)
        with self.assertRaises(Hold):
            self.saved[0]()
        self.assertEqual(len(self.claims()), self.baseline)
        self.assertEqual(self.effects, [])
        self.assertEqual(self.admission.inspect()['attempts'], [])

    def test_caught_duplicate_still_fails_closed(self):
        def duplicate(request, claim):
            claim()
            with self.assertRaises(Hold):
                claim()
        with self.assertRaises(Hold):
            self.invoke(duplicate)
        self.assertEqual(len(self.claims()), self.baseline + 1)
        with self.assertRaisesRegex(Hold, 'Review claim unresolved'):
            self.invoke()
        self.assertEqual(self.effects, [])

    def test_wrong_thread_poisoned_claim_cannot_be_reused(self):
        def dispatch(request, claim):
            failures = []
            def worker():
                try:
                    claim()
                except Hold as error:
                    failures.append(error)
            thread = threading.Thread(target=worker)
            thread.start()
            thread.join(5)
            self.assertFalse(thread.is_alive())
            self.assertEqual(len(failures), 1)
            with self.assertRaises(Hold):
                claim()
        with self.assertRaises(Hold):
            self.invoke(dispatch)
        self.assertEqual(len(self.claims()), self.baseline)
        self.assertEqual(self.effects, [])

    def test_live_authority_checked_after_inventory_before_dispatch(self):
        original = self.adapter.verified_receipts
        entered = []
        def withdraw(plan, pr):
            if self.corrected_round:
                self.adapter.authorize_recheck = lambda *args: False
            else:
                self.adapter.approved = None
            return original(plan, pr)
        self.adapter.verified_receipts = withdraw
        with self.assertRaises(Hold):
            self.invoke(lambda request, claim: entered.append(request))
        self.assertEqual(entered, [])
        self.assertEqual(len(self.claims()), self.baseline)


class ReservedRecheckDispatchTests(ReservedDispatchTests):
    corrected_round = True


class DraftHandoffTests(DraftFixture):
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
        with closing(sqlite3.connect(self.database)) as db:
            before = db.execute('SELECT * FROM requests ORDER BY identity').fetchall()
        for changed in (
            replace(self.plan, comparison=replace(self.plan.comparison, base='1' * 40)),
            replace(self.plan, round=2),
            replace(self.plan, roster=self.plan.roster[::-1]),
        ):
            self.adapter.approved = changed
            with self.assertRaises(Hold):
                self.run_handoff(changed)
        with closing(sqlite3.connect(self.database)) as db:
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


class RecheckTests(DraftFixture):
    """The same supervisor may approve a new comparison after reconciling the old one."""

    def setUp(self):
        super().setUp()
        self.first = self.run_handoff()
        self.first_ids = self.adapter.launches.copy()
        self.corrected = replace(
            self.plan, round=2, adopt_pr=17,
            comparison=replace(self.plan.comparison, head='1' * 40, diff_sha256='2' * 64),
            roster=(replace(self.plan.roster[1], name='tests'), self.plan.roster[0]))
        self.approve(self.plan, self.corrected)
        self.old = tuple(self.adapter.receipts)

    def approve(self, previous, plan):
        self.adapter.approved = plan
        self.adapter.drafts = (replace(self.adapter.drafts[0], comparison=plan.comparison),)
        self.adapter.receipts = [replace(r, settled=True) for r in self.adapter.receipts]
        self.adapter.authorize_recheck = lambda a, b, evidence: (
            (a, b, evidence) == (previous, plan, 'f' * 64))

    def recheck(self, previous=None, plan=None, evidence='f' * 64):
        from scripts.draft_handoff import recheck_draft
        return recheck_draft(directory=self.directory, checkout=self.checkout,
                             previous=previous or self.plan, plan=plan or self.corrected,
                             evidence=evidence, adapter=self.adapter)

    def requests(self, plan):
        return [Request(pr=17, plan=plan, role=r).identity for r in plan.roster]

    def test_lost_first_recheck_reply_recovers_only_new_roles_on_original_pr(self):
        self.adapter.lose_launch = True
        with self.assertRaises(Hold):
            self.recheck()
        current = self.requests(self.corrected)
        self.assertEqual(self.adapter.launches, self.first_ids + current[:1])
        self.adapter.lose_launch = False
        result = self.recheck()
        self.assertEqual(result.pr, self.first.pr)
        self.assertEqual(result.receipts, (
            Receipt(identity=current[0], native='worker-3'),
            Receipt(identity=current[1], native='worker-4')))
        self.assertEqual(self.recheck(), result)
        self.assertEqual(tuple(self.adapter.receipts[:2]), self.old)
        self.assertEqual(self.adapter.launches, self.first_ids + current)
        self.assertEqual(self.adapter.creates, 1)
        with closing(sqlite3.connect(self.database)) as db:
            self.assertNotEqual(db.execute('SELECT version FROM scope').fetchone(), (1,))
            self.assertEqual(dict(db.execute('SELECT identity,native FROM requests')),
                             {r.identity: r.native for r in self.adapter.receipts})

    def test_prior_inventory_must_be_complete_unique_settled_and_bound(self):
        first, second = self.old
        for receipts in ([first], [first, first], [first, second, second],
                         [replace(first, settled=False), second],
                         [replace(first, native='unexpected'), second],
                         [first, replace(second, native=first.native)]):
            with self.subTest(receipts=receipts), self.assertRaises(Hold):
                self.adapter.receipts = receipts
                self.recheck()
        self.assertEqual(self.adapter.launches, self.first_ids)
        self.adapter.receipts = list(self.old)
        self.assertEqual(self.recheck().pr, 17)

    def test_new_author_cannot_replace_the_previous_author_in_the_provider_check(self):
        # A supervisor accidentally listed only the author of the correction.
        roles = (self.corrected.roster[0], replace(self.corrected.roster[1], provider='openai'))
        incomplete = replace(self.corrected, authors=('anthropic',), roster=roles)
        self.approve(self.plan, incomplete)
        with self.assertRaises(Hold):
            self.recheck(plan=incomplete)
        self.assertEqual(self.adapter.launches, self.first_ids)
        roles = (roles[0], replace(roles[1], provider='third'))
        complete = replace(incomplete, authors=('openai', 'anthropic'), roster=roles)
        self.approve(self.plan, complete)
        self.assertEqual(self.recheck(plan=complete).pr, 17)
        self.assertEqual(self.adapter.launches, self.first_ids + self.requests(complete))

    def test_rename_revert_skip_and_wrong_pr_cannot_reopen_work(self):
        for change in [dict(comparison=self.plan.comparison), dict(round=3),
                       dict(adopt_pr=None), dict(adopt_pr=18), dict(branch='other')]:
            invalid = replace(self.corrected, **change)
            self.approve(self.plan, invalid)
            with self.subTest(change=change), self.assertRaises(Hold):
                self.recheck(plan=invalid)
        self.assertEqual(self.adapter.launches, self.first_ids)
        self.approve(self.plan, self.corrected)
        self.recheck()
        reverted = replace(self.corrected, round=3, comparison=self.plan.comparison)
        self.approve(self.corrected, reverted)
        with self.assertRaises(Hold):
            self.recheck(self.corrected, reverted)
        self.assertEqual(self.adapter.launches, self.first_ids + self.requests(self.corrected))
        self.assertEqual(self.adapter.creates, 1)

    def test_history_loss_in_third_round_and_old_transition_replay_hold(self):
        self.recheck()
        third = replace(self.corrected, round=3, comparison=replace(
            self.corrected.comparison, base='3' * 40, criteria_sha256='4' * 64))
        self.approve(self.corrected, third)
        result = self.recheck(self.corrected, third)
        self.assertEqual([r.identity for r in result.receipts], self.requests(third))
        removed = self.adapter.receipts.pop(0)
        with self.assertRaises(Hold):
            self.recheck(self.corrected, third)
        self.adapter.receipts.insert(0, removed)
        self.approve(self.plan, self.corrected)
        with self.assertRaises(Hold):
            self.recheck()
        self.assertEqual(self.adapter.launches, self.first_ids + self.requests(
            self.corrected) + self.requests(third))

    def test_no_bypass_on_partial_recheck_or_changed_evidence(self):
        self.adapter.lose_launch = True
        with self.assertRaises(Hold):
            self.recheck()
        self.adapter.lose_launch = False
        self.adapter.authorize_recheck = lambda *args: True
        with self.assertRaises(Hold):
            self.run_handoff(self.corrected)
        with self.assertRaises(Hold):
            self.recheck(evidence='1' * 64)
        self.adapter.receipts.pop(0)
        with self.assertRaises(Hold):
            self.recheck()
        self.assertEqual(self.adapter.launches, self.first_ids + self.requests(self.corrected)[:1])

    def test_unacknowledged_new_claim_without_receipt_is_never_resent(self):
        self.adapter.omit_receipt = True
        with self.assertRaises(Hold):
            self.recheck()
        self.adapter.omit_receipt = False
        with self.assertRaises(Hold):
            self.recheck()
        self.assertEqual(self.adapter.launches, self.first_ids + self.requests(self.corrected)[:1])

    def test_withdrawal_during_inventory_blocks_next_effect_and_final_return(self):
        original = self.adapter.verified_receipts

        def withdraw(plan, pr):
            self.adapter.authorize_recheck = lambda *args: False
            return original(plan, pr)

        self.adapter.verified_receipts = withdraw
        with self.assertRaises(Hold):
            self.recheck()
        self.assertEqual(self.adapter.launches, self.first_ids)
        self.adapter.verified_receipts = original
        self.approve(self.plan, self.corrected)
        self.recheck()
        self.adapter.verified_receipts = withdraw
        with self.assertRaises(Hold):
            self.recheck()
        self.assertEqual(self.adapter.launches, self.first_ids + self.requests(self.corrected))

    def test_two_supervisors_cannot_launch_the_same_recheck(self):
        started = threading.Event()
        resume = threading.Event()
        results = []

        def pause():
            started.set()
            if not resume.wait(5):
                raise TimeoutError

        def first():
            try:
                results.append(self.recheck())
            except Exception as error:
                results.append(error)

        self.adapter.after_launch = pause
        worker = threading.Thread(target=first)
        worker.start()
        try:
            self.assertTrue(started.wait(5))
            with self.assertRaises(Hold):
                self.recheck()
        finally:
            resume.set()
            worker.join(5)
        self.assertFalse(worker.is_alive())
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0], self.recheck())
        self.assertEqual(self.adapter.launches, self.first_ids + self.requests(self.corrected))

    def test_failed_activation_keeps_original_store_usable(self):
        with closing(sqlite3.connect(self.database)) as db:
            db.execute("CREATE TRIGGER refuse_upgrade BEFORE UPDATE ON scope "
                       "BEGIN SELECT RAISE(ABORT, 'interrupted'); END")
        with self.assertRaises(Hold):
            self.recheck()
        with closing(sqlite3.connect(self.database)) as db:
            self.assertEqual(db.execute('SELECT version FROM scope').fetchall(), [(1,)])
            self.assertIsNone(db.execute(
                "SELECT name FROM sqlite_master WHERE name='rounds'").fetchone())
            db.execute('DROP TRIGGER refuse_upgrade')
        self.assertEqual(self.adapter.launches, self.first_ids)
        self.assertEqual(self.recheck().pr, 17)
        self.assertEqual(self.adapter.launches, self.first_ids + self.requests(self.corrected))

    def test_authorization_lost_after_activation_can_resume_before_first_claim(self):
        original = self.adapter.authorize_recheck

        def deny_after_commit(previous, plan, evidence):
            with closing(sqlite3.connect(self.database)) as db:
                return db.execute('SELECT version FROM scope').fetchone() == (1,)

        self.adapter.authorize_recheck = deny_after_commit
        with self.assertRaises(Hold):
            self.recheck()
        self.assertEqual(self.adapter.launches, self.first_ids)
        with self.assertRaises(Hold):
            self.run_handoff(self.corrected)
        self.adapter.authorize_recheck = original
        self.assertEqual(self.recheck().pr, 17)
        self.assertEqual(self.adapter.launches, self.first_ids + self.requests(self.corrected))

    def test_partial_predecessor_cannot_be_backfilled_on_new_head(self):
        # A supervisor lost the final callback before recording the native ID.
        with closing(sqlite3.connect(self.database)) as db:
            db.execute('UPDATE requests SET native=NULL WHERE identity=?', (self.first_ids[1],))
            db.commit()
        with self.assertRaises(Hold):
            self.recheck()
        with closing(sqlite3.connect(self.database)) as db:
            self.assertEqual(db.execute('SELECT version FROM scope').fetchall(), [(1,)])
            self.assertEqual(db.execute('SELECT native FROM requests WHERE identity=?',
                                        (self.first_ids[1],)).fetchone(), (None,))
        self.assertEqual(self.adapter.launches, self.first_ids)

    def test_earlier_worker_identity_cannot_count_as_new_review(self):
        def recycle():
            self.adapter.receipts[-1] = replace(self.adapter.receipts[-1], native='worker-1')
        self.adapter.after_launch = recycle
        with self.assertRaises(Hold):
            self.recheck()
        self.assertEqual(self.adapter.launches, self.first_ids + self.requests(self.corrected)[:1])

    def test_draft_changed_after_first_recheck_blocks_remaining_roles(self):
        def close():
            self.adapter.drafts = (replace(self.adapter.drafts[0], state='closed'),)
        self.adapter.after_launch = close
        with self.assertRaises(Hold):
            self.recheck()
        self.assertEqual(self.adapter.launches, self.first_ids + self.requests(self.corrected)[:1])
        self.assertEqual(self.adapter.creates, 1)


if __name__ == '__main__':
    unittest.main()
