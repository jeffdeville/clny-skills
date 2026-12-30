#!/usr/bin/env python3
"""Build a read-only review roster and observe public checks without dispatching reviewers or authorizing merge."""
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import specialist_brief as brief

require = brief.require
POLICY = '.clny/review-roles.json'
SAFE_ERROR = 'Could not observe review roles. Check private input, trusted checkout and GitHub access.'
CONCLUSIONS = {'success', 'action_required', 'failure', 'cancelled', 'timed_out',
               'neutral', 'skipped', 'stale', 'startup_failure'}
STATUSES = {'queued', 'in_progress', 'completed', 'waiting', 'requested', 'pending'}


def decode(data):
    return json.loads(data, object_pairs_hook=brief.unique_object,
                      parse_constant=lambda _: require(False))


def positive(value):
    require(type(value) is int and value > 0)


def validate_scope(scope):
    brief.fields(scope, 'repository number target base head round criteria additional')
    require(isinstance(scope['additional'], list))
    repository = scope['repository']
    require(isinstance(repository, str))
    require(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?/[A-Za-z0-9_.-]{1,100}', repository))
    require(repository.split('/')[1] not in {'.', '..'})
    for key in ('number', 'round'):
        positive(scope[key])
    require(scope['target'] == 'main')
    for key, length in (('base', 40), ('head', 40), ('criteria', 64)):
        require(isinstance(scope[key], str))
        require(re.fullmatch('[0-9a-f]{' + str(length) + '}', scope[key]))


def checkout():
    require(brief.git('rev-parse', '--is-inside-work-tree') == b'true\n')
    require(brief.git('rev-parse', '--show-prefix') == b'\n')
    root = Path(brief.git('rev-parse', '--show-toplevel').decode().strip()).resolve()
    require(root == Path.cwd().resolve() == Path(__file__).resolve().parent.parent)
    require(not brief.git('status', '--porcelain=v1', '--untracked-files=all', '--ignore-submodules=none'))
    return brief.git('rev-parse', '--verify', 'HEAD')


def read_scope(filename):
    path = Path(filename).resolve(strict=True)
    require(not path.is_relative_to(Path.cwd().resolve()) and path.is_file())
    with path.open('rb') as stream:
        data = stream.read(65537)
    require(len(data) <= 65536)
    scope = decode(data)
    validate_scope(scope)
    return scope, data


def github_get(path):
    result = subprocess.run(
        ['gh', 'api', '--hostname', 'github.com', '--method', 'GET',
         '-H', 'Accept: application/vnd.github+json', path],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=30, check=False)
    require(result.returncode == 0)
    return decode(result.stdout)


def verify_live(scope, get):
    prefix = 'repos/' + scope['repository']
    repo = get(prefix)
    require(repo['visibility'] == 'public' and repo['private'] is False)
    require(repo['full_name'] == scope['repository'])
    positive(repo['id'])
    pr = get(prefix + '/pulls/' + str(scope['number']))
    positive(pr['number'])
    require(pr['number'] == scope['number'] and pr['state'] == 'open')
    require(pr['base']['ref'] == 'main' and pr['base']['sha'] == scope['base'])
    require(pr['base']['repo']['full_name'] == scope['repository'])
    require(type(pr['base']['repo']['id']) is int and pr['base']['repo']['id'] == repo['id'])
    require(pr['head']['sha'] == scope['head'])
    tip = get(prefix + '/git/ref/heads/main')
    require(tip['ref'] == 'refs/heads/main' and tip['object']['type'] == 'commit')
    require(tip['object']['sha'] == scope['base'])
    return repo['id']


def read_checks(scope, app_id, get):
    prefix = ('repos/' + scope['repository'] + '/commits/' + scope['head']
              + '/check-runs?filter=all&app_id=' + str(app_id) + '&per_page=100&page=')
    total, records = None, {}
    for page in range(1, 201):
        response = get(prefix + str(page))
        count, runs = response['total_count'], response['check_runs']
        require(type(count) is int and 0 <= count <= 20000)
        require(isinstance(runs, list))
        if total is None:
            total = count
        require(count == total and len(runs) == min(100, max(0, total - (page - 1) * 100)))
        for run in runs:
            positive(run['id'])
            positive(run['app']['id'])
            require(run['id'] not in records)
            require(isinstance(run['name'], str) and isinstance(run['head_sha'], str))
            require(re.fullmatch(r'[0-9a-f]{40}', run['head_sha']))
            require(run['external_id'] is None or isinstance(run['external_id'], str))
            require(run['status'] in STATUSES)
            conclusion = run['conclusion']
            require((run['status'] == 'completed' and conclusion in CONCLUSIONS)
                    or (run['status'] != 'completed' and conclusion is None))
            records[run['id']] = (run['id'], run['app']['id'], run['name'],
                                  run['head_sha'], run['external_id'], run['status'], conclusion)
        if len(records) == total:
            return sorted(records.values())
    require(False)


def roster(scope):
    base, head = brief.commit(scope['base']), brief.commit(scope['head'])
    policy_entry = brief.entry(base, POLICY)
    policy_blob = brief.blob(policy_entry)
    require(policy_blob is not None)
    policy = decode(brief.git('cat-file', 'blob', policy_blob))
    brief.fields(policy, 'repository app_id map map_blob roles')
    require(policy['repository'] == scope['repository'])
    positive(policy['app_id'])
    brief.path(policy['map'])
    require(isinstance(policy['roles'], list))
    request = dict(project=scope['repository'], agreement=scope['criteria'],
                   map=policy['map'], map_blob=policy['map_blob'],
                   roles=policy['roles'] + scope['additional'])
    brief.validate(request, 'review')
    require(len(policy['map_blob']) == len(base))
    require(all(role['paths'] == ['*'] for role in scope['additional']))
    names = {'independent provider'}
    for role in request['roles']:
        name = role['role']
        require(re.fullmatch(r'[A-Za-z][A-Za-z0-9 -]{0,59}', name))
        require(name == ' '.join(name.split()) and name.casefold() not in names)
        names.add(name.casefold())
    paths = brief.changed_paths(base=base, head=head)
    selected, _, uncovered, _ = brief.select_roles(policy, paths)
    for role in policy['roles']:
        if 'skills/' in role['paths']:
            guides = {'/'.join(p.split('/')[:2]) + '/SKILL.md' for p in paths
                      if p.startswith('skills/') and p.count('/') >= 2}
            role['guides'] = sorted(set(role['guides']) | guides)
    specialist = brief.report_for_paths('review', request, base, head, paths)
    attention = list(specialist['attention'])
    if scope['additional'] and (uncovered or not selected):
        attention.append('Additional reviewers do not resolve gaps in project policy.')
    if brief.entry(head, POLICY) != policy_entry:
        attention.append('Review role policy changed in the proposed revision.')
    roles = []
    for name in [item['role'] for item in specialist['selected']] + ['Independent provider']:
        identity = dict(scope=scope, policy_blob=policy_blob, brief_ref=specialist['ref'], role=name)
        external = 'clny-v1-' + hashlib.sha256(brief.canonical_json(identity).encode()).hexdigest()
        queued = dict(name='Colony / ' + name, head_sha=head, status='queued', external_id=external)
        roles.append(dict(role=name, id=None, state='missing', dispatch='unknown',
                          conclusion=None, queued=queued))
    return dict(scope=scope, app_id=policy['app_id'], brief=specialist,
                roles=roles, attention=attention, policy_unassigned=uncovered)


def observe(scope, app_id, get):
    repository = verify_live(scope, get)
    checks = read_checks(scope, app_id, get)
    require(checks == read_checks(scope, app_id, get))
    require(repository == verify_live(scope, get))
    return checks


def report(scope, get):
    validate_scope(scope)
    trusted = checkout()
    result = roster(scope)
    app_id = result['app_id']
    checks = observe(scope, app_id, get)
    for row in result['roles']:
        payload = row['queued']
        matches = [check for check in checks
                   if check[1] == app_id and check[4] == payload['external_id']]
        if not matches:
            continue
        reason = None
        if len(matches) > 1:
            reason = 'Duplicate assignment checks.'
        elif matches[0][2] != payload['name']:
            reason = 'Assignment check has the wrong name.'
        elif matches[0][3] != payload['head_sha']:
            reason = 'Assignment check has the wrong head.'
        if reason:
            row.update(id=None, state='conflict', dispatch='unknown', conclusion=None,
                       queued=None, reason=reason,
                       check_ids=[check[0] for check in matches[:5]],
                       check_count=len(matches))
            continue
        check_id, _, _, _, _, status, conclusion = matches[0]
        state = ('favorable' if conclusion == 'success' else
                 'changes_requested' if conclusion == 'action_required' else
                 conclusion if status == 'completed' else status)
        dispatch = 'reported' if status == 'in_progress' or conclusion in {'success', 'action_required'} else 'unknown'
        row.update(id=check_id, state=state, dispatch=dispatch, conclusion=conclusion)
    require(checkout() == trusted)
    result['observed'] = datetime.now(timezone.utc).isoformat()
    return result


def summary(result):
    scope = result['scope']
    lines = [
        f"{scope['repository']} PR {scope['number']} · round {scope['round']} · {result['observed']}",
        f"Base {scope['base']} · Head {scope['head']}",
    ]
    labels = {
        'missing': 'No matching check. Hold and reconcile the assignment. This report does not authorize retry.',
        'queued': 'Queued. Dispatch is unconfirmed.',
        'in_progress': 'Request sent. Awaiting the result.',
        'changes_requested': 'Changes requested. Review the findings.',
        'favorable': 'Favorable review reported.',
    }
    for row in result['roles']:
        label = labels.get(row['state'], f"{row['state']}. Dispatch is unconfirmed.")
        if row['state'] == 'conflict':
            ids = ', '.join(str(value) for value in row['check_ids'])
            label = (f"Conflict. {row['reason']} Check IDs {ids} "
                     f"({row['check_count']} total). Hold and reconcile the assignment.")
        link = f" https://github.com/{scope['repository']}/runs/{row['id']}" if row['id'] else ''
        lines.append(f"- {row['role']} · {label}{link}")
    if result['attention']:
        lines.append('Scope needs review. Inspect the private JSON before relying on these roles.')
    lines.append('Check provider identity, unresolved findings and merge requirements separately.')
    return '\n'.join(lines)


def main(argv):
    require(len(argv) == 1 or (len(argv) == 2 and argv[1] == '--json'))
    scope, original = read_scope(argv[0])
    result = report(scope, github_get)
    current, reread = read_scope(argv[0])
    require(current == scope and reread == original)
    output = brief.canonical_json(result) if len(argv) == 2 else summary(result)
    status = 1 if result['attention'] or any(row['state'] != 'favorable' for row in result['roles']) else 0
    print(output)
    return status


def cli(argv):
    try:
        return main(argv)
    except (ValueError, OSError, UnicodeError, RecursionError, KeyError,
            TypeError, RuntimeError, AttributeError, subprocess.SubprocessError):
        print(SAFE_ERROR, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(cli(sys.argv[1:]))
