"""Check both immutable registrations against the actual recorder bytes."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
RECORDER = ROOT / 'skills/clny-configure/scripts/trace_guidance.py'


def pinned_blob(config):
    command = config['hooks']['PostToolUse'][0]['hooks'][0]['command']
    return re.search(r'git cat-file blob ([a-f0-9]{40})', command)[1]


class HookPinsTest(unittest.TestCase):
    def test_checked_in_pins(self):
        data = RECORDER.read_bytes()
        expected = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        for name in ('.codex/hooks.json', '.claude/settings.json'):
            with self.subTest(profile=name):
                self.assertEqual(pinned_blob(json.loads((ROOT / name).read_text())), expected)

    def test_offline_both_profile_commands_and_stale_pin(self):
        for name in ('.codex/hooks.json', '.claude/settings.json'):
            with self.subTest(profile=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                subprocess.run(['git', 'init', '-q', tmp], check=True, capture_output=True)
                blob = subprocess.check_output(['git', '-C', tmp, 'hash-object', '-w', str(RECORDER)], text=True).strip()
                command = json.loads((ROOT / name).read_text())['hooks']['PostToolUse'][0]['hooks'][0]['command']
                # Exercise the intended pin in isolation even if the host protects its settings.
                command = re.sub(r'git cat-file blob [a-f0-9]{40}', 'git cat-file blob ' + blob, command)
                command = command.replace('python3 -I', __import__('shlex').quote(sys.executable) + ' -I')
                (root / '.clny').mkdir()
                (root / '.clny/guidance-files.json').write_text('{"rules":"guide.md"}')
                (root / 'guide.md').write_text('guide')
                for file in ('guide.md', 'unrelated.md'):
                    event = dict(hook_event_name='PostToolUse', cwd=tmp, session_id='offline-fixture', tool_name='Bash', tool_input={'command': 'cat ' + file}, tool_response={'exit_code': 0})
                    result = subprocess.run(['sh', '-c', command], cwd=root, input=json.dumps(event), capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                log, = (root / '.git/clny-guidance-traces').glob('*.jsonl')
                self.assertEqual(len(log.read_text().splitlines()), 1)
                stale = command.replace(blob, '0' * 40)
                self.assertNotEqual(subprocess.run(['sh', '-c', stale], cwd=root, input=json.dumps(event), capture_output=True, text=True).returncode, 0)
                self.assertEqual(len(log.read_text().splitlines()), 1)
