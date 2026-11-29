"""Synthetic fixtures verify binding mechanics, never native author consultation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/author_handoff.py'


class HandoffTest(unittest.TestCase):
    def test_post_commit_binding_and_unknowns(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.check_output(['git', '-C', tmp, *args], text=True, stderr=subprocess.DEVNULL).strip()
            git('init', '-q')
            git('config', 'user.name', 'Fixture')
            git('config', 'user.email', 'fixture@example.invalid')
            git('commit', '--allow-empty', '-qm', 'base')
            base = git('rev-parse', 'HEAD')
            (root / 'code').write_text('changed')
            git('add', 'code')
            git('commit', '-qm', 'change')
            head = git('rev-parse', 'HEAD')
            session = hashlib.sha256(b'synthetic-author').hexdigest()
            evidence = dict(role='author', session_sha256=session, started=10, ended=20, decisions=[dict(guide='python', path='code', decision='Validate at boundary')])
            source = root / '.git/evidence.json'
            source.write_text(json.dumps(evidence))
            def run(action, expected, revision=head, reviewer='a' * 64):
                result = subprocess.run([sys.executable, str(SCRIPT), action, '--author-worktree', tmp, '--base', base, '--head', revision, '--evidence', str(source), '--reviewer-session-sha256', reviewer], capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                return result.stdout
            self.assertIn('UNKNOWN', run('inspect', 1))
            run('record', 0)
            path = root / '.git/clny-author-handoffs' / head / (base + '.json')
            original = path.read_bytes()
            run('record', 1)
            self.assertEqual(path.read_bytes(), original)
            run('inspect', 1)  # missing trace
            trace = root / '.git/clny-guidance-traces' / (session + '.jsonl')
            trace.parent.mkdir()
            for timestamp, guide, expected in [(9, 'python', 1), (15, 'other', 1), (15, 'python', 0)]:
                trace.write_text(json.dumps(dict(time=timestamp, tool='Read', guides=[guide])) + '\n')
                run('inspect', expected)
            self.assertNotIn(session, run('inspect', 0))
            self.assertIn(base + ' ' + head, run('list', 0))
            run('inspect', 1, reviewer='unrelated')
            run('inspect', 1, reviewer=session)
            run('inspect', 1, reviewer='')
            mixed = json.loads(original)
            mixed['decisions'].append(dict(guide='architecture', path='code', decision='Separate ownership'))
            path.write_text(json.dumps(mixed))
            result = run('inspect', 1)
            self.assertIn('Matched python', result)
            self.assertIn('UNKNOWN architecture', result)
            path.write_bytes(original)
            git('commit', '--allow-empty', '-qm', 'later')
            later = git('rev-parse', 'HEAD')
            copied = path.parent.parent / later / path.name
            copied.parent.mkdir()
            copied.write_bytes(original)
            self.assertIn('wrong range', run('inspect', 1, revision=later))
            for key, value in [('role', 'reviewer'), ('started', None), ('session_sha256', '')]:
                broken = {**evidence, key: value}
                source.write_text(json.dumps(broken))
                run('record', 1)
