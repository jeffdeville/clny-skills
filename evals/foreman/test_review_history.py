"""Exercise review history through its public library and command-line interfaces."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

from scripts.assignment_admission import Admission, Grant, Hold
from scripts.review_history import frozen_round, report


PROJECT = 'example/tools'
ROLES = ['Architecture', 'Behavior', 'Independent provider']


def scope(pr, number=1, criteria='c'):
    return dict(repository=PROJECT, number=pr, target='main', base='a' * 40,
                head='b' * 40, round=number, criteria=criteria * 64, additional=[])


def round_record(pr, number=1, criteria='c'):
    return dict(scope=scope(pr, number, criteria), roles=list(ROLES), origin='historical')


def extra_reviewer():
    return dict(role='Security', reason='Review trust boundaries',
                question='Can this change expose a private record?',
                paths=['*'], guides=['docs/engineering/assignment-report.md'])


def note(verdict='pass', *, stale=False, publication='published'):
    return dict(verdict=verdict, reply='observed', publication=publication,
                stale=stale, charge_micros=None)


def missing():
    return dict(verdict='unknown', reply='missing', publication='unknown',
                stale=False, charge_micros=None)


def start(attempt, role, number=1, verdict='pass'):
    return dict(run='review', attempt=attempt, native='native-' + attempt,
                round=number, role=role, annotation=note(verdict))


def history(pr=157):
    return dict(project=PROJECT, pr=pr, rounds=[round_record(pr)],
                external=[start(str(pr) + '-' + str(i), role) for i, role in enumerate(ROLES)],
                corrections=[])


def document(*histories):
    return dict(v=1, histories=list(histories or [history()]), stores=[])


def attempt_key(attempt):
    return dict(run='review', attempt=attempt)


def correction(identity, contributors, target, rechecks):
    return dict(id=identity, contributors=[attempt_key(k) for k in contributors],
                target=target, revision=None, evidence=dict(version=1, ref='repaired-review-materials'),
                rechecks=[attempt_key(k) for k in rechecks])


def release_history():
    # Both repairs changed the review materials within ONE approved round.
    h = history(118)
    h['external'] = [
        start('a', ROLES[0], verdict='incomplete'),
        start('b', ROLES[1], verdict='incomplete'),
        start('c', ROLES[0]), start('d', ROLES[1], verdict='changes_requested'),
        start('e', ROLES[0]), start('f', ROLES[1]), start('g', ROLES[2])]
    for launch, version in zip(h['external'], (1, 1, 2, 2, 3, 3, 3)):
        launch['annotation']['materials'] = dict(version=version, ref=f'packet-{version}')
    h['corrections'] = [correction('shared', ['a', 'b'], 1, ['c', 'd']),
                        correction('later', ['d'], 1, ['e', 'f'])]
    for repair, version in zip(h['corrections'], (2, 3)):
        repair['evidence'] = dict(version=version, ref=f'packet-{version}')
    return h


def cli(payload):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'private.json'
        path.write_text(payload, encoding='utf-8')
        return subprocess.run([sys.executable, '-m', 'scripts.review_history', str(path)],
                              capture_output=True, text=True, check=False)


class ReviewHistoryTests(unittest.TestCase):
    def test_three_roles_three_passes_unknown_cost(self):
        result = report(document())
        counts = result['histories'][0]['counts']
        self.assertEqual((counts['roles'], counts['requests'], counts['launches']), (3, 3, 3))
        self.assertEqual(counts['pass_count'], 3)
        self.assertEqual(counts['unknown_charges'], 3)
        self.assertEqual(counts['known_charge_micros'], 0)
        self.assertEqual(counts['missing_launches'], 0)

    def test_release_seven_launches_two_corrections_one_shared_same_head(self):
        h = release_history()
        h['external'][3]['annotation'].update(stale=True, publication='unpublished')
        result = report(document(h, history()))
        release = next(p for p in result['histories'] if p['counts']['launches'] == 7)
        counts = release['counts']
        self.assertEqual((counts['roles'], counts['launches'], counts['incomplete'],
                          counts['changes_requested'], counts['pass_count']), (3, 7, 2, 1, 4))
        self.assertEqual((counts['corrections'], counts['shared_corrections']), (2, 1))
        self.assertEqual((counts['unknown_charges'], counts['publication_gaps']), (7, 1))
        self.assertEqual(counts['observer_stale'], 1)
        rounds = release['rounds']
        self.assertEqual(len({r['head'] for r in rounds}), 1)
        self.assertEqual(len({r['comparison'] for r in rounds}), 1)
        self.assertEqual((counts['requests'], counts['missing_launches']), (3, 0))
        self.assertEqual(len(release['attempts']), 7)
        self.assertNotIn('packet-', json.dumps(result))

    def test_repeated_comparison_preserves_evidence_and_distinct_rounds(self):
        h = history()
        h['external'][0]['annotation']['charge_micros'] = 23
        before = report(document(h))
        original = copy.deepcopy(h)
        h['rounds'].append(round_record(157, 2))
        result = report(document(h))
        summary = result['histories'][0]
        first, second = summary['rounds']
        self.assertEqual(first['comparison'], second['comparison'])
        self.assertNotEqual(first['ref'], second['ref'])
        self.assertEqual(first, before['histories'][0]['rounds'][0])
        self.assertEqual(summary['attempts'], before['histories'][0]['attempts'])
        self.assertEqual(result['inventory_counts'], before['inventory_counts'])
        counts = summary['counts']
        self.assertEqual((counts['rounds'], counts['requests'],
                          counts['missing_launches'], counts['launches']), (2, 6, 3, 3))
        self.assertEqual((counts['known_charge_micros'], counts['unknown_charges']), (23, 2))
        self.assertEqual(report(document(original)), before)
        self.assertEqual(report(document(h, copy.deepcopy(h))), result)

    def test_additional_reviewer_changes_duties_not_comparison(self):
        h = history()
        second_scope = scope(157, 2)
        second_scope['additional'] = [extra_reviewer()]
        second = frozen_round(dict(
            scope=second_scope,
            roles=[dict(role=r) for r in ROLES + ['Security']]))
        h['rounds'].append(second)
        h['external'].append(start('security', 'Security', 2))
        summary = report(document(h))['histories'][0]
        first, second = summary['rounds']
        self.assertEqual(first['comparison'], second['comparison'])
        self.assertNotEqual(first['ref'], second['ref'])
        self.assertEqual(len(second['roles']), 4)
        counts = summary['counts']
        self.assertEqual((counts['rounds'], counts['roles'], counts['requests'],
                          counts['launches'], counts['missing_launches']), (2, 4, 7, 4, 3))

    def test_changed_comparison_fields_remain_distinct(self):
        for field, value in (('base', 'd' * 40), ('head', 'e' * 40),
                             ('criteria', 'f' * 64)):
            with self.subTest(field=field):
                h = history()
                second = round_record(157, 2)
                second['scope'][field] = value
                h['rounds'].append(second)
                first, second = report(document(h))['histories'][0]['rounds']
                self.assertNotEqual(first['comparison'], second['comparison'])
                self.assertNotEqual(first['ref'], second['ref'])

    def test_same_round_conflicts_still_reject_excluded_scope_fields(self):
        for field in ('additional', 'roles', 'origin', 'base', 'head', 'criteria'):
            with self.subTest(field=field):
                h = history()
                if field == 'additional':
                    h['rounds'][0]['scope']['additional'] = [extra_reviewer()]
                    h['rounds'][0]['roles'].append('Security')
                changed = copy.deepcopy(h['rounds'][0])
                if field == 'additional':
                    changed['scope']['additional'][0]['question'] = 'Are receipts private?'
                elif field == 'roles':
                    changed['roles'].append('Security')
                elif field == 'origin':
                    changed['origin'] = 'policy'
                else:
                    changed['scope'][field] = 'd' * (64 if field == 'criteria' else 40)
                for candidate in (h['rounds'][0], changed):
                    valid = copy.deepcopy(h)
                    valid['rounds'] = [candidate]
                    report(document(valid))
                h['rounds'].append(changed)
                with self.assertRaises(ValueError):
                    report(document(h))
                result = cli(json.dumps(document(h)))
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, '')

    def test_cli_frozen_extras_fail_closed_and_valid_unstarted_duty_is_counted(self):
        for origin in ('historical', 'policy'):
            for case in ('valid', 'omitted', 'case_mismatch', 'duplicate_extra',
                         'duplicate_role', 'reserved', 'paths', 'shape',
                         'reason', 'question', 'guides', 'empty_guides', 'name'):
                with self.subTest(origin=origin, case=case):
                    h = history()
                    row = h['rounds'][0]
                    row['origin'] = origin
                    row['scope']['additional'] = [extra_reviewer()]
                    row['roles'].append('Security')
                    extra = row['scope']['additional'][0]
                    if case == 'omitted':
                        row['roles'].remove('Security')
                    elif case == 'case_mismatch':
                        row['roles'][-1] = 'security'
                    elif case == 'duplicate_extra':
                        row['scope']['additional'].append(dict(extra, role='security'))
                    elif case == 'duplicate_role':
                        row['roles'].append('security')
                    elif case == 'reserved':
                        extra['role'] = 'Independent provider'
                    elif case == 'paths':
                        extra['paths'] = ['scripts/']
                    elif case == 'shape':
                        del extra['question']
                    elif case in ('reason', 'question'):
                        extra[case] = ' '
                    elif case == 'guides':
                        extra['guides'] = 'not-a-list'
                    elif case == 'empty_guides':
                        extra['guides'] = []
                    elif case == 'name':
                        extra['role'] = 'Bad/Name'
                    result = cli(json.dumps(document(history(158), h)))
                    if case == 'valid':
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(result.stderr, '')
                        counts = json.loads(result.stdout)['histories'][0]['counts']
                        self.assertEqual((counts['requests'], counts['launches'],
                                          counts['missing_launches']), (4, 3, 1))
                    else:
                        self.assertEqual(result.returncode, 2)
                        self.assertEqual(result.stdout, '')
                        self.assertEqual(result.stderr, '{"error":"invalid review history"}\n')

    def test_independent_duty_is_required_only_for_policy_and_adapter_checks_extras(self):
        for origin in ('historical', 'policy'):
            for provider in (None, 'independent provider', 'Independent provider'):
                with self.subTest(origin=origin, provider=provider):
                    h = history()
                    h['external'] = h['external'][:2]
                    row = h['rounds'][0]
                    row['origin'] = origin
                    row['roles'] = ROLES[:2] + ([] if provider is None else [provider])
                    result = cli(json.dumps(document(h)))
                    if origin == 'historical' or provider == 'Independent provider':
                        self.assertEqual(result.returncode, 0, result.stderr)
                    else:
                        self.assertEqual(result.returncode, 2)
                        self.assertEqual(result.stdout, '')
        roster = dict(scope=scope(157), roles=[dict(role=r) for r in ROLES])
        roster['scope']['additional'] = [extra_reviewer()]
        with patch('scripts.review_roles.roster', side_effect=AssertionError('discovery')):
            with self.assertRaises(ValueError):
                frozen_round(roster)
            roster['roles'].append(dict(role='Security'))
            self.assertEqual(frozen_round(roster)['roles'], ROLES + ['Security'])

    def test_changed_criteria_on_same_head_is_a_separate_round(self):
        h = history()
        h['rounds'].append(round_record(157, 2, 'f'))
        h['external'].append(start('fresh', ROLES[0], 2))
        repair = correction('new-criteria', ['157-0'], 2, ['fresh'])
        h['external'][-1]['annotation']['materials'] = repair['evidence']
        h['corrections'] = [repair]
        summary = report(document(h))['histories'][0]
        self.assertEqual(summary['counts']['missing_launches'], 2)
        self.assertEqual(summary['counts']['roles'], 3)
        self.assertNotEqual(*[r['comparison'] for r in summary['rounds']])
        repair.update(revision='b' * 40, evidence=None)
        with self.assertRaises(ValueError):
            report(document(h))

    def test_conflicting_or_unordered_materials_and_missing_reply_fail_closed(self):
        for case in ('missing', 'backwards', 'conflict', 'wrong_packet', 'missing_reply'):
            h = release_history()
            first = h['external'][0]['annotation']
            if case == 'missing':
                del first['materials']
            elif case == 'backwards':
                first['materials'] = dict(version=4, ref='later')
            elif case == 'conflict':
                first['materials']['ref'] = 'other'
            elif case == 'wrong_packet':
                h['corrections'][0]['rechecks'] = [attempt_key('g')]
            else:
                first.update(missing())
            with self.subTest(case=case), self.assertRaises(ValueError):
                report(document(h))

    def test_other_pr_cannot_supply_a_correction_or_recheck(self):
        for field in ('contributors', 'rechecks'):
            h = release_history()
            h['corrections'][0][field] = [attempt_key('157-1')]
            with self.subTest(field=field), self.assertRaises(ValueError):
                report(document(h, history()))

    def test_replay_and_later_rechecks_are_idempotent(self):
        h = release_history()
        expected = report(document(h))
        h['external'] += copy.deepcopy(h['external'])
        original = copy.deepcopy(h['corrections'][0])
        h['corrections'][0]['rechecks'] = []
        h['corrections'] += [original, copy.deepcopy(original)]
        self.assertEqual(report(document(h, copy.deepcopy(h))), expected)

    def test_roster_adapter_ignores_github_state_and_detaches_scope(self):
        roster = dict(scope=scope(157), roles=[dict(role=r, state='failure') for r in ROLES])
        with patch('scripts.review_roles.github_get', side_effect=AssertionError('network')):
            frozen = frozen_round(roster)
        roster['scope']['head'] = 'd' * 40
        self.assertEqual(frozen['scope']['head'], 'b' * 40)
        self.assertEqual(frozen['roles'], ROLES)
        self.assertEqual(frozen['origin'], 'policy')

    def test_conflicting_attempt_native_round_and_correction_are_rejected(self):
        cases = []
        d = document()
        duplicate = copy.deepcopy(d['histories'][0]['external'][0])
        duplicate['role'] = ROLES[1]
        d['histories'][0]['external'].append(duplicate)
        cases.append(d)
        d = document(history(), history(158))
        d['histories'][1]['external'][0]['native'] = d['histories'][0]['external'][0]['native']
        cases.append(d)
        d = document()
        altered = copy.deepcopy(d['histories'][0]['rounds'][0])
        altered['scope']['criteria'] = 'd' * 64
        d['histories'][0]['rounds'].append(altered)
        cases.append(d)
        h = release_history()
        duplicate = copy.deepcopy(h['corrections'][0])
        duplicate['evidence'] = dict(version=2, ref='different-repair')
        h['corrections'].append(duplicate)
        cases.append(document(h))
        h = release_history()
        h['corrections'][0]['rechecks'] = [attempt_key('a')]
        cases.append(document(h))
        h = release_history()
        h['corrections'][0]['rechecks'] = [attempt_key('g')]
        cases.append(document(h))
        for case in cases:
            with self.subTest(case=cases.index(case)), self.assertRaises(ValueError):
                report(case)

    def test_booleans_are_not_integers_and_missing_reply_is_not_pass(self):
        for field in ('charge_micros', 'stale', 'reply'):
            d = document()
            d['histories'][0]['external'][0]['annotation'][field] = {
                'charge_micros': True, 'stale': 1, 'reply': 'missing'}[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                report(d)
        d = document()
        d['v'] = True
        with self.assertRaises(ValueError):
            report(d)

    def test_known_zero_is_distinct_from_missing_and_replay_does_not_add_cost(self):
        h = history()
        h['external'][0]['annotation']['charge_micros'] = 0
        h['external'][1]['annotation']['charge_micros'] = 23
        counts = report(document(h, copy.deepcopy(h)))['inventory_counts']
        self.assertEqual((counts['known_charge_micros'], counts['unknown_charges']), (23, 1))

    def test_review_of_a_different_head_links_to_that_repair_only(self):
        h = history()
        new = round_record(157, 2)
        new['scope']['head'] = 'f' * 40
        h['rounds'].append(new)
        h['external'].append(start('fresh', ROLES[0], 2))
        repair = correction('code', ['157-0'], 2, ['fresh'])
        repair.update(revision='f' * 40, evidence=None)
        h['corrections'] = [repair]
        summary = report(document(h))['histories'][0]
        self.assertEqual(summary['corrections'][0]['target'], summary['rounds'][1]['ref'])
        repair['revision'] = 'b' * 40
        with self.assertRaises(ValueError):
            report(document(h))

    def test_missing_reply_verdict_and_publication_are_independent_gaps(self):
        h = history()
        h['external'][0]['annotation'] = missing()
        h['external'][1]['annotation'] = note('incomplete', publication='unpublished')
        counts = report(document(h))['histories'][0]['counts']
        self.assertEqual((counts['missing_replies'], counts['missing_verdicts'],
                          counts['publication_gaps'], counts['incomplete']), (1, 1, 2, 1))

    def test_cli_multiple_prs_determinism_and_no_raw_identifiers(self):
        d = document(release_history(), history())
        payload = json.dumps(d)
        first, second = cli(payload), cli(payload)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(json.loads(first.stdout), report(d))
        for private in (PROJECT, 'native-a', 'Architecture', 'repaired-review-materials', 'b' * 40):
            self.assertNotIn(private, first.stdout)
        self.assertEqual(first.stderr, '')

    def test_cli_duplicate_keys_malformed_and_late_errors_have_no_partial_stdout(self):
        bad = document()
        bad['histories'].append(dict(secret='PRIVATE-SENTINEL'))
        for payload in ('{"v":1,"v":1}', '{', 'NaN', json.dumps(bad)):
            with self.subTest(payload=payload):
                result = cli(payload)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, '')
                self.assertEqual(result.stderr, '{"error":"invalid review history"}\n')


class AdmissionInventoryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name).resolve()
        self.store = Admission.create(self.directory, project=PROJECT, run='review', root=1)
        self.d = document()
        self.d['histories'][0]['external'] = []
        self.spec = dict(directory=str(self.directory), project=PROJECT,
                         run='review', root=1, bindings=[])
        self.d['stores'] = [self.spec]

    def grant(self, attempt, issue):
        return Grant(project=PROJECT, run='review', path=((1, 'root'), (issue, 'leaf')),
                     worker='worker-' + attempt, attempt=attempt, packet='packet-' + attempt)

    def bind(self, grant, role=ROLES[0], observed=None):
        self.spec['bindings'].append(dict(grant=json.loads(json.dumps(asdict(grant))),
                                          pr=157, round=1, role=role,
                                          annotation=missing() if observed is None else observed))

    def dispatch(self, grant):
        def spawn(approved, directory):
            (directory / 'fake-spawn').write_text(approved.attempt)
            return 'native-' + approved.attempt
        return self.store.dispatch(grant, current=lambda: grant, spawn=spawn)

    def reserve_uncertain(self, grant):
        def lost_reply(approved, directory):
            (directory / 'fake-spawn').write_text(approved.attempt)
            raise RuntimeError('reply unavailable')
        with self.assertRaises(Hold):
            self.store.dispatch(grant, current=lambda: grant, spawn=lost_reply)

    def test_actual_launch_and_unmatched_stale_launch_remain_work_without_writes(self):
        bound, unmatched = self.grant('bound', 2), self.grant('unmatched', 3)
        self.dispatch(bound)
        self.dispatch(unmatched)
        self.bind(bound, observed=note(stale=True, publication='unpublished'))
        self.store.control(expected=0, action='pause', requested='now', evidence='owner')
        before = self.store.inspect()
        output = report(self.d)
        self.assertEqual(self.store.inspect(), before)
        self.assertEqual(output['inventory_counts']['launches'], 2)
        self.assertEqual(output['unmatched_counts']['launches'], 1)
        self.assertEqual(output['unmatched_counts']['store_stale'], 1)
        self.assertEqual(output['unmatched_counts']['unknown_charges'], 1)
        self.assertEqual(output['histories'][0]['counts']['publication_gaps'], 1)
        self.assertNotIn(str(self.directory), json.dumps(output))
        self.assertEqual(output, report(self.d))

    def test_settlement_native_does_not_prove_launch_and_missing_binding_is_gap(self):
        uncertain = self.grant('uncertain', 2)
        settled = self.grant('settled', 3)
        nonstart = self.grant('nonstart', 4)
        absent = self.grant('absent', 5)
        for grant in (uncertain, settled, nonstart):
            self.reserve_uncertain(grant)
            self.bind(grant)
        self.store.settle(settled, native='verified-native', outcome='finished',
                          cost='unknown', evidence='runner-confirmation', stopped=True, reconciled=True)
        # This fake callback wrote only a local marker; no worker was created.
        self.store.settle(nonstart, native=None, outcome='not_started', cost='unknown',
                          evidence='local-confirmation', stopped=True, reconciled=True)
        self.bind(absent)
        result = report(self.d)
        counts = result['inventory_counts']
        self.assertEqual((counts['launches'], counts['uncertain_reservations'],
                          counts['not_started'], counts['binding_gaps']), (0, 2, 1, 1))
        self.assertEqual(counts['unknown_charges'], 2)
        self.assertEqual((counts['inventory_entries'], counts['launches']), (4, 0))
        self.assertEqual(result['histories'][0]['counts']['missing_launches'], 3)

    def test_corroboration_retains_store_provenance_cost_and_correction_links(self):
        h = release_history()
        h['pr'] = 157
        h['rounds'] = [round_record(157)]
        self.d['histories'] = [h, history(158)]
        for issue, launch in enumerate(h['external'], 2):
            grant = self.grant(launch['attempt'], issue)
            if issue == 2:
                self.reserve_uncertain(grant)
                self.store.settle(grant, native=launch['native'], outcome='finished',
                                  cost='unknown', evidence='runner-confirmation',
                                  stopped=True, reconciled=True)
                launch['annotation']['charge_micros'] = 23
            else:
                self.dispatch(grant)
                launch['annotation']['charge_micros'] = 0
            self.bind(grant, role=launch['role'], observed=launch['annotation'])
        self.store.control(expected=0, action='pause', requested='now', evidence='owner')
        before = self.store.inspect()
        expected = report(document(h, history(158)))
        result = report(self.d)
        summary = result['histories'][0]
        self.assertEqual(summary['corrections'], expected['histories'][0]['corrections'])
        self.assertEqual(summary['counts']['launches'], 7)
        self.assertEqual(summary['counts']['uncertain_reservations'], 1)
        self.assertEqual(summary['counts']['store_stale'], 7)
        self.assertEqual((summary['counts']['known_charge_micros'],
                          summary['counts']['unknown_charges']), (23, 0))
        self.assertEqual((result['inventory_counts']['launches'],
                          result['inventory_counts']['known_charge_micros'],
                          result['inventory_counts']['unknown_charges']), (10, 23, 3))
        uncertain = next(a for a in summary['attempts'] if a['store_state'] == 'uncertain')
        self.assertEqual(uncertain['state'], 'launched')
        self.assertTrue(uncertain['external_verified'])
        self.assertTrue(uncertain['store_stale'])
        h['external'] += copy.deepcopy(h['external'])
        self.d['histories'].append(copy.deepcopy(h))
        self.d['stores'].append(copy.deepcopy(self.spec))
        self.assertEqual(report(self.d), result)
        self.assertEqual(self.store.inspect(), before)

    def test_uncertain_cost_is_independent_of_verified_start(self):
        grant = self.grant('uncertain', 2)
        self.reserve_uncertain(grant)
        self.store.settle(grant, native='native-uncertain', outcome='finished',
                          cost='unknown', evidence='runner-confirmation',
                          stopped=True, reconciled=True)
        self.bind(grant, observed=note())
        before = self.store.inspect()
        for charge in (23, None, 0):
            for verified in (False, True):
                with self.subTest(charge=charge, verified=verified):
                    d = copy.deepcopy(self.d)
                    observed = d['stores'][0]['bindings'][0]['annotation']
                    observed['charge_micros'] = charge
                    if verified:
                        launch = start('uncertain', ROLES[0])
                        launch['annotation'] = copy.deepcopy(observed)
                        d['histories'][0]['external'] = [launch, copy.deepcopy(launch)]
                    d['stores'].append(copy.deepcopy(d['stores'][0]))
                    result = report(d)
                    for counts in (result['inventory_counts'], result['histories'][0]['counts']):
                        self.assertEqual(counts['launches'], int(verified))
                        self.assertEqual(counts['uncertain_reservations'], 1)
                        self.assertEqual(counts['known_charge_micros'], charge or 0)
                        self.assertEqual(counts['unknown_charges'], int(charge is None))
                    self.assertEqual(self.store.inspect(), before)
        self.spec['bindings'] = []
        result = report(self.d)
        self.assertEqual(result['unmatched_counts']['unknown_charges'], 1)
        self.assertEqual(result['inventory_counts']['unknown_charges'], 1)

    def test_invalid_packet_version_cannot_hide_behind_a_duplicate_binding(self):
        grant = self.grant('bound', 2)
        self.dispatch(grant)
        launch = start('bound', ROLES[0])
        launch['annotation']['materials'] = dict(version=1, ref='packet-one')
        self.d['histories'][0]['external'] = [launch]
        self.bind(grant, observed=launch['annotation'])
        valid = self.spec['bindings'][0]
        for version in (True, 1.0):
            invalid = copy.deepcopy(valid)
            invalid['annotation']['materials']['version'] = version
            for index in (0, 1):
                with self.subTest(version=version, invalid_index=index):
                    self.spec['bindings'] = [valid]
                    self.spec['bindings'].insert(index, invalid)
                    result = cli(json.dumps(self.d))
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, '')

    def test_cross_source_conflicts_fail_without_partial_cli_output(self):
        grant = self.grant('bound', 2)
        self.dispatch(grant)
        observed = note()
        observed['materials'] = dict(version=1, ref='packet-one')
        self.bind(grant, observed=observed)
        launch = start('bound', ROLES[0])
        launch['annotation'] = copy.deepcopy(observed)
        self.d['histories'][0]['external'] = [launch]
        before = self.store.inspect()
        for case in ('native', 'role', 'round', 'pr', 'charge', 'materials',
                     'stale', 'reply', 'unmatched', 'reuse', 'repeated_store'):
            with self.subTest(case=case):
                d = copy.deepcopy(self.d)
                h = d['histories'][0]
                external = h['external'][0]
                if case == 'native':
                    external['native'] = 'different-native'
                elif case == 'role':
                    external['role'] = ROLES[1]
                elif case == 'round':
                    h['rounds'].append(round_record(157, 2))
                    external['round'] = 2
                elif case == 'pr':
                    other = history(158)
                    other['external'] = h.pop('external')
                    h['external'] = []
                    d['histories'].append(other)
                elif case == 'charge':
                    external['annotation']['charge_micros'] = 23
                elif case == 'materials':
                    external['annotation']['materials'] = dict(version=2, ref='packet-two')
                elif case == 'stale':
                    external['annotation']['stale'] = True
                elif case == 'reply':
                    external['annotation'].update(missing())
                elif case == 'unmatched':
                    d['stores'][0]['bindings'] = []
                elif case == 'reuse':
                    external['attempt'] = 'different-attempt'
                else:
                    changed = copy.deepcopy(d['stores'][0])
                    changed['bindings'][0]['annotation']['charge_micros'] = 23
                    d['stores'] += [changed, copy.deepcopy(d['stores'][0])]
                h['external'] += copy.deepcopy(h['external'])
                with self.assertRaises(ValueError):
                    report(d)
                result = cli(json.dumps(d))
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, '')
                self.assertEqual(result.stderr, '{"error":"invalid review history"}\n')
                self.assertEqual(self.store.inspect(), before)

    def test_missing_nonstart_and_native_less_store_cannot_corroborate(self):
        for issue, state in enumerate(('missing', 'not_started', 'uncertain'), 2):
            grant = self.grant(state, issue)
            if state != 'missing':
                self.reserve_uncertain(grant)
            if state == 'not_started':
                self.store.settle(grant, native=None, outcome='not_started', cost='unknown',
                                  evidence='local-confirmation', stopped=True, reconciled=True)
            self.bind(grant)
            launch = start(state, ROLES[0])
            launch['annotation'] = missing()
            self.d['histories'][0]['external'] = [launch]
            before = self.store.inspect()
            with self.subTest(state=state), self.assertRaises(ValueError):
                report(self.d)
            self.assertEqual(self.store.inspect(), before)

    def test_wrong_approved_grant_is_rejected(self):
        grant = self.grant('bound', 2)
        self.dispatch(grant)
        self.bind(grant)
        self.spec['bindings'][0]['grant']['packet'] = 'wrong-packet'
        with self.assertRaises(ValueError):
            report(self.d)

    def test_conflicting_grant_for_a_missing_binding_is_not_a_replay(self):
        self.bind(self.grant('absent', 2))
        changed = copy.deepcopy(self.spec)
        changed['bindings'][0]['grant']['packet'] = 'changed'
        self.d['stores'].append(changed)
        with self.assertRaises(ValueError):
            report(self.d)

    def test_cli_reads_real_inventory(self):
        grant = self.grant('bound', 2)
        self.dispatch(grant)
        self.bind(grant, observed=note())
        path = self.directory / 'input.json'
        path.write_text(json.dumps(self.d), encoding='utf-8')
        result = subprocess.run([sys.executable, '-m', 'scripts.review_history', str(path)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['inventory_counts']['launches'], 1)
        self.assertNotIn(str(self.directory), result.stdout)


if __name__ == '__main__':
    unittest.main()
