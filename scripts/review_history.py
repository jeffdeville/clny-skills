"""Summarize frozen review duties, verified starts and supervisor annotations without granting review authority.

Input v1: {v, histories, stores}. Each history has project, pr, rounds,
external and corrections. A round has scope, roles and origin. External
starts have run, attempt, native, round, role and annotation. An annotation
has verdict, reply, publication, stale, charge_micros and optional materials. Stores have
absolute directory, project, run, root and bindings; each binding has the
exact approved grant record, pr, round, role and annotation.

Corrections have id, contributors, target, revision, evidence and rechecks.
Contributor/recheck keys are {run, attempt}. Target is a round number;
revision must match its head. Unchanged code requires versioned evidence.
Repeated correction records may add rechecks, but cannot change other facts.
All inputs are trusted supervisor assertions, not authenticated receipts.
Output references are reproducible hashes, not anonymization; keep it private.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from . import colony_evidence as evidence
from . import review_roles, specialist_brief
from .assignment_admission import Admission, Grant, Hold

require = evidence.require
canonical = evidence.canonical
VERDICTS = ('pass', 'changes_requested', 'incomplete', 'unknown')


def fields(value, names):
    require(type(value) is dict and set(value) == set(names.split()))


def text(value):
    require(evidence.nonblank(value))
    return value


def positive(value):
    require(evidence.integer(value, 1))
    return value


def sequence(value):
    require(type(value) is list)
    return value


def ref(kind, *values):
    return hashlib.sha256(canonical([kind, *values]).encode('ascii')).hexdigest()


def role_name(value):
    text(value)
    require(re.fullmatch(r'[A-Za-z][A-Za-z0-9 -]{0,59}', value) is not None)
    require(value == ' '.join(value.split()))
    return value


def frozen_round(roster):
    """Project an already computed review_roles.roster(scope); never observe GitHub."""
    require(type(roster) is dict)
    result = dict(scope=roster['scope'], roles=[r['role'] for r in roster['roles']],
                  origin='policy')
    validate_round(result)
    return json.loads(canonical(result))


def validate_round(row):
    fields(row, 'scope roles origin')
    review_roles.validate_scope(row['scope'])
    require(row['origin'] in ('policy', 'historical'))
    roles = sequence(row['roles'])
    require(bool(roles))
    names = [role_name(name).casefold() for name in roles]
    require(len(names) == len(set(names)))
    extra_names = {'independent provider'}
    for extra in row['scope']['additional']:
        fields(extra, 'role reason question paths guides')
        name = role_name(extra['role'])
        require(name.casefold() not in extra_names)
        extra_names.add(name.casefold())
        require(name in roles)
        text(extra['reason'])
        text(extra['question'])
        require(extra['paths'] == ['*'])
        specialist_brief.string_list(extra['guides'], specialist_brief.path)
    if row['origin'] == 'policy':
        require('Independent provider' in roles)
    canonical(row)


def annotation(row):
    require(type(row) is dict)
    fields(row, 'verdict reply publication stale charge_micros' +
           (' materials' if 'materials' in row else ''))
    require(row['verdict'] in VERDICTS)
    require(row['reply'] in ('observed', 'missing'))
    require(row['publication'] in ('published', 'unpublished', 'unknown'))
    require(row['stale'] is None or type(row['stale']) is bool)
    require(row['charge_micros'] is None or evidence.integer(row['charge_micros'], 0))
    require(row['reply'] != 'missing' or
            (row['verdict'] == 'unknown' and row['publication'] != 'published'))
    return dict(row)


def key_record(row, project):
    fields(row, 'run attempt')
    return project, text(row['run']), text(row['attempt'])


def insert(mapping, key, value):
    require(key not in mapping or mapping[key] == value)
    mapping[key] = value


class History:
    """Keep validation and reconciliation local to one report invocation."""

    def __init__(self):
        self.histories = {}
        self.attempts = {}
        self.natives = {}
        self.corrections = {}
        self.materials = {}
        self.store_identities = {}
        self.grants = {}
        self.sources = {}

    def target(self, project, pr, round_number, role):
        positive(pr)
        positive(round_number)
        role_name(role)
        owner = project, pr
        require(owner in self.histories)
        rounds = self.histories[owner]['rounds']
        require(round_number in rounds and role in rounds[round_number]['roles'])
        return owner, round_number, role

    def bind_materials(self, owner, number, packet):
        if packet is None:
            return
        fields(packet, 'version ref')
        version, identifier = positive(packet['version']), text(packet['ref'])
        # One frozen bundle per version within a single PR round.
        insert(self.materials, (owner, number, version), identifier)
        insert(self.materials, (owner, number, identifier), version)

    def add_attempt(self, key, *, target, native, state, observed, store_stale=None,
                    external=False):
        if native is not None:
            text(native)
            insert(self.natives, native, key)
        if target is not None:
            self.bind_materials(target[0], target[1], observed.get('materials'))
        row = dict(target=target, native=native, state=state,
                   annotation=observed, store_stale=store_stale,
                   store_state=None if external else state,
                   external_verified=external)
        # Validate each source independently before combining corroboration.
        insert(self.sources, (key, external), row)
        other = self.sources.get((key, not external))
        if other is not None:
            stored = other if external else row
            require(stored['store_state'] in ('launched', 'uncertain'))
            require(target is not None and native is not None)
            require(all(row[name] == other[name]
                        for name in ('target', 'native', 'annotation')))
            row = dict(stored, state='launched', external_verified=True)
        self.attempts[key] = row

    def add_history(self, row):
        fields(row, 'project pr rounds external corrections')
        project, pr = text(row['project']), positive(row['pr'])
        rounds = {}
        for item in sequence(row['rounds']):
            validate_round(item)
            scope = item['scope']
            require((scope['repository'], scope['number']) == (project, pr))
            if scope['round'] in rounds:
                require(canonical(rounds[scope['round']]) == canonical(item))
            rounds[scope['round']] = item
        require(bool(rounds))
        owner = project, pr
        if owner in self.histories:
            require(canonical(self.histories[owner]['rounds']) == canonical(rounds))
        else:
            self.histories[owner] = dict(rounds=rounds)
        for item in sequence(row['external']):
            fields(item, 'run attempt native round role annotation')
            key = project, text(item['run']), text(item['attempt'])
            target = self.target(project, pr, item['round'], item['role'])
            self.add_attempt(key, target=target, native=text(item['native']),
                             state='launched', observed=annotation(item['annotation']),
                             external=True)
        for item in sequence(row['corrections']):
            self.add_correction(owner, item)

    def add_correction(self, owner, item):
        fields(item, 'id contributors target revision evidence rechecks')
        identity = owner, text(item['id'])
        positive(item['target'])
        require(item['target'] in self.histories[owner]['rounds'])
        revision, repair_evidence = item['revision'], item['evidence']
        require(revision is None or evidence.nonblank(revision))
        self.bind_materials(owner, item['target'], repair_evidence)
        require(revision is not None or repair_evidence is not None)
        if revision is not None:
            require(revision == self.histories[owner]['rounds'][item['target']]['scope']['head'])
        contributors = {key_record(k, owner[0]) for k in sequence(item['contributors'])}
        rechecks = {key_record(k, owner[0]) for k in sequence(item['rechecks'])}
        require(bool(contributors))
        fixed = dict(contributors=contributors, target=item['target'],
                     revision=revision, evidence=repair_evidence)
        if identity in self.corrections:
            previous = self.corrections[identity]
            require(previous['fixed'] == fixed)
            previous['rechecks'].update(rechecks)
        else:
            self.corrections[identity] = dict(fixed=fixed, rechecks=rechecks)

    def add_store(self, spec):
        fields(spec, 'directory project run root bindings')
        project, run = text(spec['project']), text(spec['run'])
        root = positive(spec['root'])
        directory = Path(text(spec['directory']))
        require(directory.is_absolute())
        insert(self.store_identities, (project, run), (root, directory))
        bindings = {}
        for binding in sequence(spec['bindings']):
            fields(binding, 'grant pr round role annotation')
            grant = Grant.from_record(binding['grant'])
            require((grant.project, grant.run, grant.path[0][0]) == (project, run, root))
            owner, number, _ = self.target(project, binding['pr'], binding['round'], binding['role'])
            # Validate every packet before Python can equate True or 1.0 with version 1.
            self.bind_materials(owner, number, annotation(binding['annotation']).get('materials'))
            insert(self.grants, (project, run, grant.attempt), grant)
            insert(bindings, grant.attempt, binding)
        # Admission owns store validation and consistent inventory observation.
        # Its inspect uses an existing read/write connection and transaction lock,
        # but this caller never invokes a mutator or writes reporting records.
        inventory = Admission(directory, project=project, run=run, root=root).inspect()
        self.reconcile_inventory(inventory, project, run, root, bindings)

    def reconcile_inventory(self, inventory, project, run, root, bindings):
        launches, nonstarts = {}, {}
        for event in inventory['events']:
            if event['kind'] == 'launched':
                require(event['attempt'] not in launches)
                insert(launches, event['attempt'], text(event['native']))
            elif event['kind'] == 'settled' and event['outcome'] == 'not_started':
                require(event['native'] is None and event['stopped'] is True
                        and event['reconciled'] is True)
                insert(nonstarts, event['attempt'], True)
        seen = set()
        for row in inventory['attempts']:
            grant = Grant.from_record(row['grant'])
            require((grant.project, grant.run, grant.path[0][0]) == (project, run, root))
            require(row['attempt'] == grant.attempt and grant.attempt not in seen)
            require(row['worker'] == grant.worker and row['issue'] == grant.path[-1][0])
            insert(self.grants, (project, run, grant.attempt), grant)
            seen.add(grant.attempt)
            native = row['native']
            launched = grant.attempt in launches
            require(launched == (row['launched'] is not None))
            require((row['outcome'] == 'not_started') == (grant.attempt in nonstarts))
            if launched:
                require(text(row['launched']) and native == launches[grant.attempt])
                require(grant.attempt not in nonstarts)
                state = 'launched'
            elif row['outcome'] == 'not_started':
                require(native is None and grant.attempt in nonstarts)
                state = 'not_started'
            else:
                state = 'uncertain'
            binding = bindings.get(grant.attempt)
            target = observed = None
            if binding is not None:
                require(binding['grant'] == row['grant'])
                target = self.target(project, binding['pr'], binding['round'], binding['role'])
                observed = annotation(binding['annotation'])
            if state == 'not_started' and observed is not None:
                require(observed['reply'] == 'missing' and observed['charge_micros'] is None)
            require(type(row['stale']) is bool)
            self.add_attempt((project, run, grant.attempt), target=target, native=native,
                             state=state, observed=observed, store_stale=row['stale'])
        require(set(launches) <= seen and set(nonstarts) <= seen)
        for attempt in sorted(set(bindings) - seen):
            binding = bindings[attempt]
            self.add_attempt((project, run, attempt), native=None, state='missing',
                             target=self.target(project, binding['pr'], binding['round'], binding['role']),
                             observed=annotation(binding['annotation']))

    def safe_corrections(self, owner):
        result = []
        for identity, correction in sorted(self.corrections.items()):
            if identity[0] != owner:
                continue
            fixed = correction['fixed']
            contributors, rechecks = fixed['contributors'], correction['rechecks']
            require(not contributors & rechecks)
            for key in contributors | rechecks:
                require(key in self.attempts)
                attempt = self.attempts[key]
                require(attempt['state'] == 'launched' and attempt['target'] is not None)
                target_owner, round_number, _ = attempt['target']
                require(target_owner == owner)
                packet = attempt['annotation'].get('materials')
                target = fixed['target']
                if key in contributors:
                    require(attempt['annotation']['reply'] == 'observed')
                    require(round_number <= target)
                    rounds = self.histories[owner]['rounds']
                    if rounds[round_number]['scope']['head'] == rounds[target]['scope']['head']:
                        require(fixed['evidence'] is not None)
                    if round_number == target:
                        require(packet is not None and
                                packet['version'] < fixed['evidence']['version'])
                else:
                    require(round_number == target)
                    if fixed['evidence'] is not None:
                        require(packet == fixed['evidence'])
            result.append(dict(
                ref=ref('correction', identity),
                target=ref('round', owner, fixed['target']),
                repair=ref('repair', fixed['revision'], fixed['evidence']),
                contributors=sorted(ref('attempt', k) for k in contributors),
                rechecks=sorted(ref('attempt', k) for k in rechecks),
                shared=len(contributors) > 1))
        return result

    def summarize(self):
        histories = []
        for owner, history in sorted(self.histories.items()):
            attempts = [(key, row) for key, row in sorted(self.attempts.items())
                        if row['target'] is not None and row['target'][0] == owner]
            rounds, roles = [], set()
            missing_launches = 0
            for number, row in sorted(history['rounds'].items()):
                roles.update(row['roles'])
                started = {a['target'][2] for _, a in attempts
                           if a['target'][1] == number and a['state'] == 'launched'}
                missing = set(row['roles']) - started
                missing_launches += len(missing)
                scope = row['scope']
                rounds.append(dict(
                    ref=ref('round', owner, number), origin=row['origin'],
                    comparison=ref('comparison', {
                        key: scope[key] for key in
                        ('repository', 'number', 'target', 'base', 'head', 'criteria')}),
                    head=ref('head', owner[0], scope['head']),
                    criteria=ref('criteria', scope['criteria']),
                    roles=sorted(ref('role', owner, r) for r in row['roles']),
                    missing_roles=sorted(ref('role', owner, r) for r in missing)))
            corrections = self.safe_corrections(owner)
            counts = totals(attempts)
            counts.update(roles=len(roles), rounds=len(rounds),
                          requests=sum(len(r['roles']) for r in rounds),
                          missing_launches=missing_launches,
                          corrections=len(corrections),
                          shared_corrections=sum(c['shared'] for c in corrections))
            histories.append(dict(ref=ref('pr', owner), rounds=rounds,
                                  attempts=[safe_attempt(k, a) for k, a in attempts],
                                  corrections=corrections, counts=counts))
        unmatched = [(k, a) for k, a in sorted(self.attempts.items()) if a['target'] is None]
        return dict(v=1, histories=histories,
                    unmatched=[safe_attempt(k, a) for k, a in unmatched],
                    unmatched_counts=totals(unmatched),
                    inventory_counts=totals(list(self.attempts.items())))


def safe_attempt(key, row):
    target = row['target']
    observed = row['annotation']
    if observed is not None:
        observed = dict(observed)
        packet = observed.pop('materials', None)
        if packet is not None:
            observed['materials'] = ref('materials', target[:2], packet)
    return dict(
        ref=ref('attempt', key), state=row['state'],
        round=None if target is None else ref('round', target[0], target[1]),
        role=None if target is None else ref('role', target[0], target[2]),
        native=None if row['native'] is None else ref('native', row['native']),
        store_state=row['store_state'], store_stale=row['store_stale'],
        external_verified=row['external_verified'], annotation=observed)


def totals(attempts):
    counts = dict(inventory_entries=len(attempts), launches=0, uncertain_reservations=0,
                  not_started=0, binding_gaps=0, missing_annotations=0,
                  missing_replies=0, missing_verdicts=0, publication_gaps=0,
                  observer_stale=0, store_stale=0, pass_count=0,
                  changes_requested=0, incomplete=0, known_charge_micros=0,
                  unknown_charges=0)
    for _, row in attempts:
        state, observed = row['state'], row['annotation']
        counts['store_stale'] += row['store_stale'] is True
        counts['missing_annotations'] += observed is None
        counts['observer_stale'] += observed is not None and observed['stale'] is True
        counts['uncertain_reservations'] += row['store_state'] == 'uncertain'
        if state in ('launched', 'uncertain'):
            charge = None if observed is None else observed['charge_micros']
            if charge is None:
                counts['unknown_charges'] += 1
            else:
                counts['known_charge_micros'] += charge
        if state != 'launched':
            if state in ('missing', 'not_started'):
                counts['binding_gaps' if state == 'missing' else 'not_started'] += 1
            continue
        counts['launches'] += 1
        counts['missing_replies'] += observed is None or observed['reply'] == 'missing'
        counts['missing_verdicts'] += observed is None or observed['verdict'] == 'unknown'
        counts['publication_gaps'] += observed is None or observed['publication'] != 'published'
        if observed is not None and observed['verdict'] != 'unknown':
            counts['pass_count' if observed['verdict'] == 'pass' else observed['verdict']] += 1
    return counts


def report(document):
    """Read explicit review-only stores and return a sanitized, deterministic report."""
    # Detach mutable caller objects and reject non-JSON values before observation.
    document = json.loads(canonical(document), object_pairs_hook=evidence.unique_fields)
    fields(document, 'v histories stores')
    require(type(document['v']) is int and document['v'] == 1)
    state = History()
    for history in sequence(document['histories']):
        state.add_history(history)
    require(bool(state.histories))
    for spec in sequence(document['stores']):
        state.add_store(spec)
    return state.summarize()


def read_report(path):
    with open(path, encoding='utf-8') as stream:
        document = json.load(stream, object_pairs_hook=evidence.unique_fields,
                             parse_constant=evidence.reject_constant)
    return report(document)


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    try:
        require(len(args) == 1)
        output = canonical(read_report(args[0]))
    except (OSError, ValueError, TypeError, LookupError, OverflowError, RecursionError, Hold):
        # Dependency errors can contain private paths, grants or identifiers.
        # The library retains meaningful exceptions; only the CLI masks them.
        sys.stderr.write('{"error":"invalid review history"}\n')
        return 2
    sys.stdout.write(output + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
