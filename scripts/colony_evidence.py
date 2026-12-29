#!/usr/bin/env python3
"""Read private evidence and emit an summary without raw identifiers."""
import hashlib
import json
import sys


class InvalidEvidence(ValueError):
    pass


METRICS = ('input', 'cached', 'output', 'duration_ms', 'charge_micros')
BASE = {'v', 'project', 'run', 'seq', 'event', 'assignment', 'kind'}
FIELDS = {
    'opportunity': {'issue_path', 'feature', 'rule', 'reason', 'context', 'eligible'},
    'skip': {'reason', 'disposition'},
    'start': {'attempt', 'role', 'intended'},
    'return': {'attempt', 'observed', 'status', 'manual', *METRICS},
    'decision': {'attempt', 'reason', 'choice', 'revision'},
    'verify': {'decision', 'revision', 'result'},
}
TEXT = {
    'opportunity': ('feature', 'rule', 'reason', 'context'),
    'skip': ('reason',),
    'start': ('attempt', 'role', 'intended'),
    'return': ('attempt',),
    'decision': ('attempt', 'reason', 'revision'),
    'verify': ('decision', 'revision'),
}


def require(condition):
    if not condition:
        raise InvalidEvidence()


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def integer(value, minimum):
    return type(value) is int and value >= minimum


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(',', ':'), allow_nan=False)


def unique_fields(items):
    result = {}
    for key, value in items:
        require(key not in result)
        result[key] = value
    return result


def reject_constant(value):
    raise InvalidEvidence()


def validate(row):
    require(type(row) is dict)
    kind = row.get('kind')
    require(isinstance(kind, str) and kind in FIELDS)
    require(set(row) == BASE | FIELDS[kind])
    require(type(row['v']) is int and row['v'] == 1)
    require(integer(row['seq'], 1))
    for key in ('project', 'run', 'event', 'assignment', *TEXT[kind]):
        require(nonblank(row[key]))
    if kind == 'opportunity':
        path = row['issue_path']
        require(type(path) is list and bool(path))
        require(all(integer(item, 1) for item in path))
        require(len(set(path)) == len(path))
        require(row['eligible'] is None or type(row['eligible']) is bool)
    elif kind == 'skip':
        require(row['disposition'] in ('blocked', 'bypassed', 'disabled'))
    elif kind == 'return':
        require(row['observed'] is None or nonblank(row['observed']))
        require(row['status'] in ('completed', 'failed', 'interrupted', 'stale'))
        require(type(row['manual']) is bool)
        for key in METRICS:
            require(row[key] is None or integer(row[key], 0))
    elif kind == 'decision':
        require(row['choice'] in ('accept', 'redirect', 'defer', 'stop', 'continue'))
    elif kind == 'verify':
        require(row['result'] in ('confirmed', 'refuted', 'inconclusive'))


def ingest(row, runs, assignments):
    run_key = (row['project'], row['run'])
    run = runs.setdefault(run_key, {
        'seq': 0, 'events': {}, 'attempts': {}, 'decisions': {}})
    fingerprint = canonical(row)
    event = row['event']
    if event in run['events']:
        require(run['events'][event] == fingerprint)
        return
    require(row['seq'] == run['seq'] + 1)
    run['seq'] = row['seq']
    run['events'][event] = fingerprint
    record_assignment(row, run, assignments)


def record_assignment(row, run, assignments):
    key = (row['project'], row['run'], row['assignment'])
    kind = row['kind']
    if kind == 'opportunity':
        require(key not in assignments)
        assignments[key] = {'eligible': row['eligible'], 'skip': None, 'attempts': []}
        return
    require(key in assignments)
    state = assignments[key]
    attempts = state['attempts']
    if kind == 'skip':
        require(state['eligible'] is True and not attempts and state['skip'] is None)
        state['skip'] = row['disposition']
    elif kind == 'start':
        require(state['eligible'] is True and state['skip'] is None)
        require(not attempts or attempts[-1]['return'] is not None)
        require(row['attempt'] not in run['attempts'])
        attempt = {'owner': key, 'return': None, 'decision': None, 'verify': None}
        run['attempts'][row['attempt']] = attempt
        attempts.append(attempt)
    elif kind in ('return', 'decision'):
        require(row['attempt'] in run['attempts'])
        attempt = run['attempts'][row['attempt']]
        require(attempt['owner'] == key)
        if kind == 'return':
            facts = {field: row[field] for field in FIELDS['return']}
            if attempt['return'] is not None:
                require(canonical(attempt['return']) == canonical(facts))
                return
            attempt['return'] = facts
        else:
            require(attempt['return'] is not None and attempt['decision'] is None)
            require(row['choice'] != 'accept' or
                    attempt['return']['status'] == 'completed')
            attempt['decision'] = {'choice': row['choice'], 'revision': row['revision']}
            run['decisions'][row['event']] = attempt
    elif kind == 'verify':
        require(row['decision'] in run['decisions'])
        attempt = run['decisions'][row['decision']]
        require(attempt['owner'] == key and attempt['verify'] is None)
        require(row['revision'] == attempt['decision']['revision'])
        attempt['verify'] = row['result']


def summarize(key, state):
    attempts = state['attempts']
    eligible = state['eligible']
    disposition = 'unknown' if eligible is None else ('pending' if eligible else 'ineligible')
    status = choice = result = None
    if attempts:
        latest = attempts[-1]
        disposition = 'started'
        if latest['return'] is not None:
            disposition = 'returned'
            status = latest['return']['status']
        if latest['decision'] is not None:
            disposition = 'decided'
            choice = latest['decision']['choice']
        if latest['verify'] is not None:
            disposition = 'verified'
            result = latest['verify']
    if state['skip'] is not None:
        disposition = state['skip']
    return {
        'ref': hashlib.sha256(canonical(list(key)).encode('ascii')).hexdigest()[:16],
        'eligible': eligible, 'disposition': disposition,
        'attempts': len(attempts), **attempt_totals(attempts),
        'last_status': status, 'choice': choice, 'result': result,
    }


def attempt_totals(attempts):
    usage = {metric: {'known': 0, 'missing': 0} for metric in METRICS}
    returns = manual = 0
    for attempt in attempts:
        returned = attempt['return']
        if returned is not None:
            returns += 1
            manual += int(returned['manual'])
        for metric in METRICS:
            value = None if returned is None else returned[metric]
            if value is None:
                usage[metric]['missing'] += 1
            else:
                usage[metric]['known'] += value
    return {'returns': returns, 'manual_returns': manual, 'usage': usage}


def read_evidence(path):
    runs, assignments = {}, {}
    with open(path, 'rb') as stream:
        for line in stream:
            require(line.endswith(b'\n'))
            row = json.loads(line.decode('utf-8'), object_pairs_hook=unique_fields,
                             parse_constant=reject_constant)
            validate(row)
            ingest(row, runs, assignments)
    require(bool(assignments))
    return {'assignments': [summarize(key, state) for key, state in assignments.items()]}


def main():
    try:
        require(len(sys.argv) == 2)
        output = canonical(read_evidence(sys.argv[1]))
    except (OSError, ValueError, TypeError, RecursionError, OverflowError):
        sys.stderr.write('{"error":"invalid evidence"}\n')
        return 2
    sys.stdout.write(output + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
