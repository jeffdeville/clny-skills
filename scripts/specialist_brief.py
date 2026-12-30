#!/usr/bin/env python3
"""Build private specialist briefs and explicitly allowed review materials from pinned Git sources without dispatching reviewers or granting approval."""

import hashlib
import json
import os
import re
import subprocess
import sys


class Invalid(ValueError):
    pass


def require(condition):
    if not condition:
        raise Invalid('Invalid request or repository state.')


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def nonblank(value):
    require(isinstance(value, str) and bool(value.strip()))
    value.encode('utf-8')


def path(value, selector=False):
    nonblank(value)
    if selector and value == '*':
        return
    require(not value.startswith('/') and '\\' not in value and '\x00' not in value)
    require(not re.match(r'^[A-Za-z]:', value))
    literal = value[:-1] if selector and value.endswith('/') else value
    require(all(part not in ('', '.', '..') for part in literal.split('/')))


def string_list(value, validator):
    require(isinstance(value, list) and bool(value))
    for item in value:
        validator(item)
    require(len(set(value)) == len(value))


def fields(value, expected):
    require(isinstance(value, dict) and set(value) == set(expected.split()))


def object_id(value):
    require(isinstance(value, str) and re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', value))


def validate(request, phase):
    keys = 'project agreement map map_blob roles'
    fields(request, keys + (' planned' if phase == 'plan' else ''))
    for key in ('project', 'agreement'):
        nonblank(request[key])
    path(request['map'])
    object_id(request['map_blob'])
    require(isinstance(request['roles'], list))
    names = set()
    for role in request['roles']:
        fields(role, 'role reason question paths guides')
        for key in ('role', 'reason', 'question'):
            nonblank(role[key])
        require(role['role'] not in names)
        names.add(role['role'])
        string_list(role['paths'], lambda item: path(item, selector=True))
        string_list(role['guides'], path)
    if phase == 'plan':
        string_list(request['planned'], path)


def git(*args, ancestry=False):
    env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    env.update(GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0')
    command = ['git', '--no-replace-objects', '--literal-pathspecs',
               '-c', 'protocol.allow=never', *args]
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            stdin=subprocess.DEVNULL, env=env, check=False)
    if ancestry and result.returncode == 1:
        return False
    if result.returncode != 0:
        raise Invalid('Git operation failed.')
    return True if ancestry else result.stdout


def commit(value):
    object_id(value)
    require(git('cat-file', '-t', value) == b'commit\n')
    canonical = git('rev-parse', '--verify', value + '^{commit}').decode('ascii').strip()
    require(canonical == value)
    return canonical


def entry(revision, filename):
    if revision is None:
        return None
    data = git('ls-tree', '-z', '--full-tree', revision, '--', filename)
    for record in data.split(b'\x00'):
        if not record:
            continue
        metadata, name = record.split(b'\t', 1)
        if name == filename.encode('utf-8'):
            mode, kind, oid = metadata.decode('ascii').split()
            object_id(oid)
            if mode in ('100644', '100755') and kind == 'blob':
                require(git('cat-file', '-t', oid) == b'blob\n')
            return mode, kind, oid
    return None


def blob(item):
    return item[2] if item and item[0] in ('100644', '100755') and item[1] == 'blob' else None


def matches(selector, filename):
    return selector == '*' or (filename.startswith(selector) if selector.endswith('/')
                               else filename == selector)


def canonical_json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False)


def read_json(filename):
    with open(filename, encoding='utf-8') as stream:
        return json.load(stream, object_pairs_hook=unique_object,
                         parse_constant=lambda _: require(False))


def read_request(argv):
    require(len(argv) in (3, 4) and argv[0] in ('plan', 'review'))
    phase = argv[0]
    require(len(argv) == (3 if phase == 'plan' else 4))
    request = read_json(argv[-1])
    validate(request, phase)
    require(git('rev-parse', '--is-inside-work-tree') == b'true\n')
    require(git('rev-parse', '--show-prefix') == b'\n')
    base = commit(argv[1])
    head = commit(argv[2]) if phase == 'review' else None
    require(len(request['map_blob']) == len(base))
    return phase, request, base, head


def changed_paths(*, base, head):
    if not git('merge-base', '--is-ancestor', base, head, ancestry=True):
        raise Invalid('Refresh to the current base before review.')
    changed = git('diff', '--name-only', '--no-renames', '--no-ext-diff',
                  '--no-textconv', '--ignore-submodules=none', '-z', base, head, '--')
    paths = sorted(set(item.decode('utf-8') for item in changed.split(b'\x00') if item))
    require(bool(paths))
    for filename in paths:
        path(filename)
    return paths


def select_roles(request, paths):
    selected, unselected, covered = [], [], set()
    documents = {request['map']}
    for role in request['roles']:
        matched = [name for name in paths if any(matches(s, name) for s in role['paths'])]
        if not matched:
            unselected.append(role['role'])
            continue
        covered.update(matched)
        documents.update(role['guides'])
        selected.append({key: role[key] for key in ('role', 'reason', 'question', 'guides')})
        selected[-1]['matched'] = matched
    unassigned = sorted(set(paths) - covered)
    return selected, unselected, unassigned, documents


def check_guidance(request, documents, *, base, head):
    sources = {}
    attention = []
    for filename in sorted(documents):
        before, after = entry(base, filename), entry(head, filename)
        sources[filename] = {'base': blob(before), 'head': blob(after)}
        label = 'Governing map' if filename == request['map'] else 'Guide ' + filename
        if blob(before) is None:
            attention.append(label + ' is unavailable at base.')
        if head is not None:
            if blob(after) is None:
                attention.append(label + ' is unavailable at head.')
            if before != after:
                attention.append(label + ' changed in the proposed revision.')
    if sources[request['map']]['base'] != request['map_blob']:
        attention.append('Governing map pin is stale or unavailable at base.')
    return sources, attention


def check_unselected_guides(roles, unselected, paths):
    affected = {}
    for role in roles:
        if role['role'] in unselected:
            for filename in set(role['guides']).intersection(paths):
                affected.setdefault(filename, []).append(role['role'])
    return affected


def build_report(phase, request, base, head):
    paths = changed_paths(base=base, head=head) if head else sorted(request['planned'])
    return report_for_paths(phase, request, base, head, paths)


def report_for_paths(phase, request, base, head, paths):
    selected, unselected, unassigned, documents = select_roles(request, paths)
    affected = check_unselected_guides(request['roles'], unselected, paths)
    sources, attention = check_guidance(request, documents.union(affected), base=base, head=head)
    for filename in sorted(affected):
        owners = ', '.join(affected[filename])
        attention.append(f'Check whether to include {owners}. The change touches {filename}.')
    if unassigned:
        attention.append('Some paths have no assigned responsibility.')
    if not selected:
        attention.append('No specialist role was selected.')
    report = dict(phase=phase, project=request['project'], agreement=request['agreement'],
                  base=base, head=head, paths=paths, unassigned=unassigned,
                  selected=selected, unselected=unselected, sources=sources,
                  map=request['map'], map_blob=request['map_blob'],
                  attention=list(dict.fromkeys(attention)))
    evidence = {'request': request, 'report': report}
    report['ref'] = hashlib.sha256(canonical_json(evidence).encode('utf-8')).hexdigest()
    return report


def material_path(value):
    path(value)
    require('*' not in value and '?' not in value and '[' not in value)


def source_text(data):
    require(b'\x00' not in data)
    try:
        return data.decode('utf-8')
    except UnicodeError:
        raise Invalid('Unsupported source encoding.') from None


def approved_paths(request, authorization, *, base, head):
    validate(request, 'review')
    fields(authorization, 'ref audience paths diff_sha256')
    nonblank(authorization['audience'])
    require('\x00' not in authorization['audience'])
    string_list(authorization['paths'], material_path)
    for key in ('ref', 'diff_sha256'):
        require(isinstance(authorization[key], str)
                and re.fullmatch(r'[0-9a-f]{64}', authorization[key]))
    require(git('rev-parse', '--is-inside-work-tree') == b'true\n')
    require(git('rev-parse', '--show-prefix') == b'\n')
    base, head = commit(base), commit(head)
    require(len(request['map_blob']) == len(base))
    report = build_report('review', request, base=base, head=head)
    require(authorization['ref'] == report['ref'])
    require(report['selected'] and not report['unassigned'])
    require(report['sources'][request['map']]['base'] == request['map_blob'])
    require(all(source['base'] is not None for source in report['sources'].values()))
    allowed = set(authorization['paths'])
    changed = set(report['paths'])
    require(changed.union(report['sources']).issubset(allowed))
    return allowed, changed


def approved_diff(*, base, head, expected):
    diff_bytes = git('diff', '--no-color', '--no-ext-diff', '--no-textconv',
                     '--full-index', '--binary', base + '...' + head)
    diff_sha256 = hashlib.sha256(diff_bytes).hexdigest()
    require(diff_sha256 == expected)
    diff = source_text(diff_bytes)
    # Git attributes can classify even NUL-free UTF-8 files as binary.
    stats = git('diff', '--numstat', '-z', '--no-renames', '--no-ext-diff',
                '--no-textconv', '--ignore-submodules=none', base, head, '--')
    require(not any(record.startswith(b'-\t-\t')
                    for record in stats.split(b'\x00')))
    return diff


def collect_sources(allowed, changed, *, base, head):
    files, blobs = {}, {}
    for filename in sorted(allowed):
        sides = {}
        for side, revision in (('base', base), ('head', head)):
            item = entry(revision, filename)
            if item is None:
                require(filename in changed)
                sides[side] = None
                continue
            oid = blob(item)
            require(oid is not None)
            sides[side] = {'mode': item[0], 'oid': oid}
            if oid not in blobs:
                blobs[oid] = source_text(git('cat-file', 'blob', oid))
        require(any(value is not None for value in sides.values()))
        files[filename] = sides
    return files, blobs


def build_materials(request, authorization, *, base, head):
    """Prepare Git evidence for one authorized audience. The supervisor checks live authority."""
    allowed, changed = approved_paths(request, authorization, base=base, head=head)
    diff = approved_diff(base=base, head=head, expected=authorization['diff_sha256'])
    files, blobs = collect_sources(allowed, changed, base=base, head=head)
    sources = dict(ref=authorization['ref'], audience=authorization['audience'],
                   base=base, head=head, files=files, blobs=blobs)
    digest = hashlib.sha256(canonical_json(sources).encode('utf-8')).hexdigest()
    return dict(sources, sources_sha256=digest, diff=diff, diff_sha256=authorization['diff_sha256'])


def main(argv):
    if argv and argv[0] == 'materials':
        require(len(argv) == 5)
        _, base, head, request, authorization = argv
        materials = build_materials(read_json(request), read_json(authorization),
                                    base=base, head=head)
        print(canonical_json(materials))
        return 0
    report = build_report(*read_request(argv))
    print(canonical_json(report))
    return 1 if report['attention'] else 0


if __name__ == '__main__':
    try:
        status = main(sys.argv[1:])
    except (ValueError, OSError, UnicodeError, RecursionError):
        print('Could not prepare a brief. Check the request, repository root, local objects and current base.', file=sys.stderr)
        status = 2
    sys.exit(status)
