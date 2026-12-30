#!/usr/bin/env python3
"""Validate a private assignment history and summarize its outcomes without raw identifiers."""
import hashlib
import json
import sys


class InvalidEvidence(ValueError):
    def __init__(self, line=None):
        super().__init__()
        self.line = line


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
FIELDS['late_return'] = FIELDS['return']
TEXT = {
    'opportunity': ('feature', 'rule', 'reason', 'context'),
    'skip': ('reason',),
    'start': ('attempt', 'role', 'intended'),
    'return': ('attempt',),
    'late_return': ('attempt',),
    'decision': ('attempt', 'reason', 'revision'),
    'verify': ('decision', 'revision'),
}
ERRORS = (OSError, ValueError, TypeError, RecursionError, OverflowError)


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
    elif kind in ('return', 'late_return'):
        require(row['observed'] is None or nonblank(row['observed']))
        require(row['status'] in ('completed', 'failed', 'interrupted', 'stale'))
        if kind == 'late_return':
            require(row['status'] != 'interrupted')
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


def merge_receipts(original, late):
    merged = dict(late)
    for field in ('observed', *METRICS):
        previous, incoming = original[field], late[field]
        require(previous is None or incoming is None or previous == incoming)
        merged[field] = incoming if previous is None else previous
    merged['manual'] = original['manual'] or late['manual']
    return merged


def record_receipt(row, attempt):
    kind = row['kind']
    facts = {field: row[field] for field in FIELDS[kind]}
    previous = attempt['receipts'].get(kind)
    if previous is not None:
        require(previous['status'] == facts['status'])
        attempt['receipts'][kind] = merge_receipts(previous, facts)
        # An earlier receipt can fill gaps without reverting a later status.
        attempt['return'] = merge_receipts(facts, attempt['return'])
        return
    if kind == 'return':
        require(attempt['return'] is None)
        merged = dict(facts)
    else:
        original = attempt['receipts'].get('return')
        require(original is not None and original['status'] == 'interrupted')
        merged = merge_receipts(original, facts)
    attempt['receipts'][kind] = facts
    attempt['return'] = merged
    attempt['statuses'].append(facts['status'])
    attempt['decision'] = None


def record_decision(row, run, attempt):
    require(attempt['return'] is not None)
    status = attempt['return']['status']
    require(row['choice'] != 'accept' or status == 'completed')
    decision = {'choice': row['choice'], 'revision': row['revision'],
                'status': status, 'results': []}
    attempt['decisions'].append(decision)
    attempt['decision'] = decision
    run['decisions'][row['event']] = (attempt, decision)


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
        require(not attempts or attempts[-1]['return'] is not None)
        require(row['attempt'] not in run['attempts'])
        attempt = {'owner': key, 'return': None, 'receipts': {},
                   'decision': None, 'decisions': [], 'statuses': []}
        run['attempts'][row['attempt']] = attempt
        attempts.append(attempt)
    elif kind in ('return', 'late_return', 'decision'):
        require(row['attempt'] in run['attempts'])
        attempt = run['attempts'][row['attempt']]
        require(attempt['owner'] == key)
        if kind == 'decision':
            record_decision(row, run, attempt)
        else:
            record_receipt(row, attempt)
    elif kind == 'verify':
        require(row['decision'] in run['decisions'])
        attempt, decision = run['decisions'][row['decision']]
        require(attempt['owner'] == key)
        require(row['revision'] == decision['revision'])
        decision['results'].append(row['result'])


def safe_history(attempts):
    return [
        {'statuses': list(attempt['statuses']),
         'decisions': [
             {'choice': decision['choice'], 'status': decision['status'],
              'results': list(decision['results'])}
             for decision in attempt['decisions']]}
        for attempt in attempts
    ]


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
        decision = latest['decision']
        if decision is not None:
            disposition = 'decided'
            choice = decision['choice']
            if decision['results']:
                disposition = 'verified'
                result = decision['results'][-1]
    elif state['skip'] is not None:
        disposition = state['skip']
    return {
        'ref': hashlib.sha256(canonical(list(key)).encode('ascii')).hexdigest()[:16],
        'eligible': eligible, 'disposition': disposition,
        'attempts': len(attempts), **attempt_totals(attempts),
        'last_status': status, 'choice': choice, 'result': result,
        'prior_skip': state['skip'], 'history': safe_history(attempts),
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
        for number, line in enumerate(stream, 1):
            try:
                require(line.endswith(b'\n'))
                row = json.loads(line.decode('utf-8'), object_pairs_hook=unique_fields,
                                 parse_constant=reject_constant)
                validate(row)
                ingest(row, runs, assignments)
            except ERRORS:
                raise InvalidEvidence(number) from None
    require(bool(assignments))
    return {'assignments': [summarize(key, state) for key, state in assignments.items()]}


def main():
    try:
        require(len(sys.argv) == 2)
        output = canonical(read_evidence(sys.argv[1]))
    except ERRORS as error:
        safe_error = {'error': 'invalid evidence'}
        if isinstance(error, InvalidEvidence) and error.line is not None:
            safe_error['line'] = error.line
        sys.stderr.write(canonical(safe_error) + '\n')
        return 2
    sys.stdout.write(output + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
