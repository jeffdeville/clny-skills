"""Validate an approved local history snapshot and report project-level coverage, shared effort and outcomes without assigning value or authority."""

import json
import re
import sys


STATES = ('unused', 'unavailable', 'bypassed', 'interrupted', 'failed', 'used', 'unknown')
EFFECTS = ('beneficial', 'harmful', 'no_effect', 'unknown', 'reversed')


def require(condition):
    if not condition:
        raise ValueError('invalid snapshot')


def opaque(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{16}', value) is not None


def choice(*values):
    return lambda value: isinstance(value, str) and value in values


def optional_id(value):
    return value is None or opaque(value)


def charge(value):
    return value is None or (type(value) is int and value >= 0)


def contributors(value):
    return (type(value) is list and bool(value)
            and all(opaque(item) for item in value)
            and len(value) == len(set(value)))


LEVEL = choice('low', 'medium', 'high', 'unknown')
SCHEMAS = {
    'inventory': {
        'id': opaque, 'feature': opaque, 'version': opaque, 'task': opaque,
        'difficulty': LEVEL, 'risk': LEVEL, 'conditions': opaque,
        'eligible': lambda value: value is None or type(value) is bool,
    },
    'observations': {
        'id': opaque, 'state': choice(*STATES),
        'followup': choice('open', 'closed', 'unknown'),
    },
    'efforts': {
        'id': opaque, 'contributors': contributors, 'provider': optional_id,
        'model': optional_id, 'charge_micros': charge,
    },
    'outcomes': {
        'id': opaque, 'contributors': contributors, 'decision': opaque,
        'revision': opaque, 'effect': choice(*EFFECTS),
    },
}


def exact_keys(value, keys):
    require(type(value) is dict and set(value) == set(keys))


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def reject_number(value):
    raise ValueError('invalid snapshot')


def normalize_rows(rows, schema):
    require(type(rows) is list)
    indexed = {}
    for row in rows:
        exact_keys(row, schema)
        for key, validator in schema.items():
            require(validator(row[key]))
        row_id = row['id']
        if row_id in indexed:
            require(indexed[row_id] == row)
        else:
            indexed[row_id] = row
    normalized = []
    for row_id in sorted(indexed):
        row = dict(indexed[row_id])
        if 'contributors' in row:
            row['contributors'] = sorted(row['contributors'])
        normalized.append(row)
    return normalized, len(rows) - len(normalized)


def shared_counts(rows, replays):
    links = sum(len(row['contributors']) for row in rows)
    return {
        'count': len(rows),
        'shared_count': sum(len(row['contributors']) > 1 for row in rows),
        'contributor_links': links,
        'additional_shared_links_not_counted_as_records': links - len(rows),
        'replays_collapsed': replays,
    }


def comparison_groups(rows):
    """Keep opportunities together even when attempts use different providers."""
    dimensions = ('feature', 'version', 'task', 'difficulty', 'risk', 'conditions')
    groups = {}
    membership = {}
    for item in rows['inventory']:
        key = tuple(item[name] for name in dimensions)
        membership[item['id']] = key
        group = groups.setdefault(key, dict(zip(dimensions, key), opportunities=[],
                                             eligible=[], linked_outcome_ids=[], attempts={}))
        group['opportunities'].append(item['id'])
        if item['eligible'] is True:
            group['eligible'].append(item['id'])
    for outcome in rows['outcomes']:
        for key in {membership[ref] for ref in outcome['contributors']}:
            groups[key]['linked_outcome_ids'].append(outcome['id'])
    for effort in rows['efforts']:
        model = (effort['provider'], effort['model'])
        for key in {membership[ref] for ref in effort['contributors']}:
            groups[key]['attempts'].setdefault(model, []).append(effort['id'])
    result = []
    for key, group in sorted(groups.items()):
        group['attempts'] = [
            dict(provider=provider, model=model, efforts=ids)
            for (provider, model), ids in group['attempts'].items()
        ]
        result.append(group)
    return result


def summarize_outcomes(outcomes, replayed, observations):
    """Keep each decision result once, with links to the reported states."""
    outcome_links = sum(len(row['contributors']) for row in outcomes)
    outcome_counts = {
        'count': len(outcomes),
        'multiple_observation_count': sum(
            len(row['contributors']) > 1 for row in outcomes),
        'observation_links': outcome_links,
        'additional_observation_links': outcome_links - len(outcomes),
        'replays_collapsed': replayed,
    }
    effect_counts = dict.fromkeys(EFFECTS, 0)
    outcome_associations = []
    linked_outcome_observations = set()
    for row in outcomes:
        effect_counts[row['effect']] += 1
        by_state = {state: [] for state in STATES}
        for ref in row['contributors']:
            by_state[observations[ref]['state']].append(ref)
            linked_outcome_observations.add(ref)
        # Report snapshot states only: even 'used' may follow an earlier skip.
        # Links establish neither timing nor credit for features or providers.
        outcome_associations.append({
            'outcome_id': row['id'],
            'decision': row['decision'],
            'revision': row['revision'],
            'effect': row['effect'],
            'observation_ids_by_reported_state': by_state,
            'has_mixed_reported_states': sum(bool(ids) for ids in by_state.values()) > 1,
        })
    outcome_counts['effects'] = effect_counts
    missing = sorted(set(observations) - linked_outcome_observations)
    return outcome_counts, outcome_associations, missing


def report_project(project):
    exact_keys(project, ('project', 'coverage', *SCHEMAS))
    require(opaque(project['project']))
    require(choice('complete', 'partial', 'unknown')(project['coverage']))
    rows = {}
    replays = {}
    for name, schema in SCHEMAS.items():
        rows[name], replays[name] = normalize_rows(project[name], schema)

    inventory = {row['id']: row for row in rows['inventory']}
    observations = {row['id']: row for row in rows['observations']}
    require(set(observations) <= set(inventory))
    for name in ('efforts', 'outcomes'):
        for row in rows[name]:
            require(all(item in observations for item in row['contributors']))

    eligibility = {'eligible': 0, 'inapplicable': 0, 'unknown': 0}
    eligible_states = dict.fromkeys(STATES, 0)
    eligible_gaps = []
    all_gaps = []
    for row_id, row in inventory.items():
        eligible = row['eligible']
        label = 'unknown' if eligible is None else ('eligible' if eligible else 'inapplicable')
        eligibility[label] += 1
        observation = observations.get(row_id)
        if observation is None:
            all_gaps.append(row_id)
        if eligible is True:
            if observation is None:
                eligible_gaps.append(row_id)
            else:
                eligible_states[observation['state']] += 1

    linked = {item for effort in rows['efforts'] for item in effort['contributors']}
    require(all(observations[item]['state'] not in ('unused', 'unavailable', 'bypassed')
                for item in linked))
    missing_effort = sorted(item for item, observed in observations.items()
                            if item not in linked
                            and observed['state'] in ('used', 'failed', 'interrupted'))
    effort_counts = shared_counts(rows['efforts'], replays['efforts'])
    known_charges = [row['charge_micros'] for row in rows['efforts']
                     if row['charge_micros'] is not None]
    effort_counts.update({
        'known_charge_micros_sum': sum(known_charges),
        'known_charge_count': len(known_charges),
        'missing_charge_count': len(rows['efforts']) - len(known_charges),
    })
    outcome_counts, outcome_associations, missing_outcomes = summarize_outcomes(
        rows['outcomes'], replays['outcomes'], observations)

    return {
        'project': project['project'],
        'coverage': project['coverage'],
        'opportunities': {
            'count': len(inventory),
            'by_eligibility': eligibility,
            'replays_collapsed': replays['inventory'],
            'missing_observation_ids': sorted(all_gaps),
            'eligible': {
                'missing_count': len(eligible_gaps),
                'observed_count': sum(eligible_states.values()),
                'observed_states': eligible_states,
                'gap_ids': sorted(eligible_gaps),
            },
        },
        'observation_counts': {
            'count': len(observations),
            'replays_collapsed': replays['observations'],
            'without_linked_outcome_ids': missing_outcomes,
        },
        'open_followup_ids': sorted(row['id'] for row in rows['observations']
                                    if row['followup'] == 'open'),
        'missing_effort_ids': missing_effort,
        'effort_counts': effort_counts,
        'outcome_counts': outcome_counts,
        'outcome_associations': outcome_associations,
        'groups': comparison_groups(rows),
        **rows,
    }


def build_report(snapshot):
    exact_keys(snapshot, ('v', 'projects'))
    require(type(snapshot['v']) is int and snapshot['v'] == 1)
    require(type(snapshot['projects']) is list)
    result = []
    seen = set()
    for project in snapshot['projects']:
        report = report_project(project)
        require(report['project'] not in seen)
        seen.add(report['project'])
        result.append(report)
    return sorted(result, key=lambda item: item['project'])


def main():
    try:
        require(len(sys.argv) == 2)
        with open(sys.argv[1], 'r', encoding='utf-8') as source:
            snapshot = json.load(source, object_pairs_hook=unique_object,
                                 parse_constant=reject_number,
                                 parse_float=reject_number)
        output = json.dumps(build_report(snapshot), sort_keys=True,
                            separators=(',', ':'), allow_nan=False)
    except (ValueError, TypeError, OSError, RecursionError, OverflowError):
        sys.stderr.write('history_coverage: invalid input\n')
        return 2
    sys.stdout.write(output + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
