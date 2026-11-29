"""Bind local author evidence after commit; inspect it without issuing a verdict."""
import argparse
import hashlib
import os
import tempfile
import json
import math
import re
import subprocess
from pathlib import Path


def git(worktree, *args):
    output = subprocess.check_output(['git', '-C', str(worktree), *args])
    return os.fsdecode(output.removesuffix(b'\n'))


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
        path = decision.get('path')
        if not isinstance(path, str) or not path:
            raise ValueError('decision requires a changed path')
        if not all(isinstance(decision.get(k), str) and decision[k].strip() for k in ('guide', 'decision')):
            raise ValueError('decision requires guide label, changed path and rationale')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['record', 'inspect', 'list'])
    parser.add_argument('--author-worktree', default='.')
    parser.add_argument('--base', required=True)
    parser.add_argument('--head', required=True)
    parser.add_argument('--evidence', type=Path, help='private input from a local host adapter')
    parser.add_argument('--started', type=float, help='Unix time at start of this implementation phase')
    parser.add_argument('--ended', type=float, help='Unix time at end of this implementation phase')
    parser.add_argument('--decision', nargs=3, action='append', metavar=('GUIDE', 'PATH', 'RATIONALE'))
    parser.add_argument('--author-session-sha256', help='digest computed locally from the actual host session ID')
    parser.add_argument('--reviewer-session-sha256')
    args = parser.parse_args()
    try:
        root = Path(git(args.author_worktree, 'rev-parse', '--show-toplevel'))
        git_dir = Path(git(root, 'rev-parse', '--absolute-git-dir'))
        base = git(root, 'rev-parse', '--verify', args.base + '^{commit}')
        head = git(root, 'rev-parse', '--verify', args.head + '^{commit}')
        subprocess.run(['git', '-C', str(root), 'merge-base', '--is-ancestor', base, head], check=True)
        if args.action == 'list':
            # Report only revision pairs. Never dump trace or host session metadata.
            revisions = set(git(root, 'rev-list', base + '..' + head).splitlines())
            found = False
            for entry in sorted((git_dir / 'clny-author-handoffs').glob('*/*.json')):
                tip, start = entry.parent.name, entry.stem
                if tip in revisions and (start in revisions or start == base):
                    print(start, tip)
                    found = True
            if not found:
                raise ValueError('no local author ranges in this comparison')
            return
        location = git_dir / 'clny-author-handoffs' / head / (base + '.json')
        paths = subprocess.check_output(['git', '-C', str(root), 'diff', '--name-only', '-z', base, head])
        changed = {os.fsdecode(path) for path in paths.split(b'\0') if path}
        if args.action == 'record':
            if args.evidence:
                evidence = json.loads(args.evidence.read_text())
                if evidence.get('base', base) != base or evidence.get('head', head) != head:
                    raise ValueError('input identifies another revision')
            else:
                digest = args.author_session_sha256
                if digest is None and os.environ.get('CODEX_THREAD_ID'):
                    digest = hashlib.sha256(os.environ['CODEX_THREAD_ID'].encode()).hexdigest()
                evidence = dict(role='author', session_sha256=digest or '', started=args.started,
                                ended=args.ended, decisions=[
                                    dict(guide=g, path=p, decision=d) for g, p, d in (args.decision or [])
                                ])
            validate(evidence)
            if any(d['path'] not in changed for d in evidence['decisions']):
                raise ValueError('decision scope absent from exact diff')
            # Retain only the public schema, never raw native IDs or chat metadata.
            record = {k: evidence[k] for k in ('role', 'session_sha256', 'started', 'ended')}
            record['decisions'] = [{k: d[k] for k in ('guide', 'path', 'decision')} for d in evidence['decisions']]
            record['decision_source'] = 'local adapter input' if args.evidence else 'implementation handoff'
            record.update(schema=1, base=base, head=head, author_worktree=str(root), author_git_dir=str(git_dir))
            location.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            # Publish complete bytes without replacing another author's record.
            with tempfile.NamedTemporaryFile(dir=location.parent, mode='w', delete=False) as stage:
                try:
                    json.dump(record, stage)
                    stage.flush()
                    os.link(stage.name, location)
                finally:
                    Path(stage.name).unlink(missing_ok=True)
            print('Recorded author handoff for', base, head)
            return
        evidence = json.loads(location.read_text())
        validate(evidence)
        if any(evidence.get(k) != v for k, v in dict(schema=1, base=base, head=head, author_worktree=str(root), author_git_dir=str(git_dir)).items()):
            raise ValueError('stale or wrong range/worktree binding')
        reviewer = args.reviewer_session_sha256
        if reviewer is None and os.environ.get('CODEX_THREAD_ID'):
            reviewer = hashlib.sha256(os.environ['CODEX_THREAD_ID'].encode()).hexdigest()
        if not isinstance(reviewer, str) or not re.fullmatch(r'[0-9a-f]{64}', reviewer):
            raise ValueError('valid reviewer session identity unavailable')
        if reviewer == evidence['session_sha256']:
            raise ValueError("reviewer's own trace cannot establish author consultation")
        trace = git_dir / 'clny-guidance-traces' / (evidence['session_sha256'] + '.jsonl')
        events = [json.loads(line) for line in trace.read_text().splitlines()]
        matched = {label for event in events if evidence['started'] <= event['time'] <= evidence['ended'] for label in event['guides']}
        print("Range", base, head, "| decision source:", evidence.get('decision_source', 'unspecified local binding'))
        incomplete = False
        for decision in evidence['decisions']:
            guide, path = decision['guide'], decision['path']
            display_path = path if path.isprintable() else ascii(path)
            if path not in changed or guide not in matched:
                print(f"UNKNOWN {guide} | {display_path} | matching event or diff scope missing")
                incomplete = True
            else:
                print(f"Matched {guide} | {display_path} | {decision['decision']}")
        print("Check each decision against its increment and the current diff. Local matches support consultation only.")
        return int(incomplete)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError) as error:
        print('UNKNOWN: ' + (str(error) if isinstance(error, ValueError) and not isinstance(error, json.JSONDecodeError) else 'local evidence unavailable or invalid'))
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
