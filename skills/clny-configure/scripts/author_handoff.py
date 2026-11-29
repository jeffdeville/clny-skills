"""Bind local author evidence after commit; inspect it without issuing a verdict."""
import argparse
import json
import math
import re
import subprocess
from pathlib import Path


def git(worktree, *args):
    return subprocess.check_output(['git', '-C', str(worktree), *args], text=True).strip()


def validate(evidence):
    if evidence.get('role') != 'author':
        raise ValueError('author role missing')
    if not re.fullmatch(r'[a-f0-9]{64}', evidence.get('session_sha256', '')):
        raise ValueError('native identity hash missing')
    start, end = evidence['started'], evidence['ended']
    if not all(isinstance(t, (int, float)) and math.isfinite(t) for t in (start, end)) or not 0 < start <= end:
        raise ValueError('task interval missing or invalid')
    if not evidence['decisions']:
        raise ValueError('guide-informed decisions missing')
    for decision in evidence['decisions']:
        if not all(isinstance(decision.get(k), str) and decision[k].strip() for k in ('guide', 'path', 'decision')):
            raise ValueError('decision requires guide label, changed path and rationale')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['record', 'inspect'])
    parser.add_argument('--author-worktree', default='.')
    parser.add_argument('--base', required=True)
    parser.add_argument('--head', required=True)
    parser.add_argument('--evidence', type=Path)
    parser.add_argument('--reviewer-session-sha256')
    args = parser.parse_args()
    try:
        root = Path(git(args.author_worktree, 'rev-parse', '--show-toplevel'))
        git_dir = Path(git(root, 'rev-parse', '--absolute-git-dir'))
        base = git(root, 'rev-parse', '--verify', args.base + '^{commit}')
        head = git(root, 'rev-parse', '--verify', args.head + '^{commit}')
        subprocess.run(['git', '-C', str(root), 'merge-base', '--is-ancestor', base, head], check=True)
        location = git_dir / 'clny-author-handoffs' / head / (base + '.json')
        changed = set(git(root, 'diff', '--name-only', base, head).splitlines())
        if args.action == 'record':
            evidence = json.loads(args.evidence.read_text())
            validate(evidence)
            if any(d['path'] not in changed for d in evidence['decisions']):
                raise ValueError('decision scope absent from exact diff')
            # Retain only the public schema, never raw native IDs or chat metadata.
            record = {k: evidence[k] for k in ('role', 'session_sha256', 'started', 'ended')}
            record['decisions'] = [{k: d[k] for k in ('guide', 'path', 'decision')} for d in evidence['decisions']]
            record.update(schema=1, base=base, head=head, author_worktree=str(root), author_git_dir=str(git_dir))
            location.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            # Exclusive creation preserves even unknown or malformed prior records.
            with location.open('x', opener=lambda path, flags: __import__('os').open(path, flags, 0o600)) as output:
                json.dump(record, output, indent=2)
                output.write('\n')
            print(location)
            return
        evidence = json.loads(location.read_text())
        validate(evidence)
        if any(evidence.get(k) != v for k, v in dict(schema=1, base=base, head=head, author_worktree=str(root), author_git_dir=str(git_dir)).items()):
            raise ValueError('stale or wrong range/worktree binding')
        if not args.reviewer_session_sha256:
            raise ValueError('reviewer identity unavailable')
        if args.reviewer_session_sha256 == evidence['session_sha256']:
            raise ValueError("reviewer's own trace cannot establish author consultation")
        trace = git_dir / 'clny-guidance-traces' / (evidence['session_sha256'] + '.jsonl')
        events = [json.loads(line) for line in trace.read_text().splitlines()]
        matched = {label for event in events if evidence['started'] <= event['time'] <= evidence['ended'] for label in event['guides']}
        print(json.dumps(evidence, indent=2))
        for decision in evidence['decisions']:
            if decision['path'] not in changed or decision['guide'] not in matched:
                raise ValueError('matching event/time/diff scope missing for ' + decision['guide'])
        print('Matching local events found. Native identity, task interval and decision application still require independent verification against native metadata and the actual diff; this is not author credit or a review verdict.')
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError) as error:
        print('UNKNOWN: ' + str(error))
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
