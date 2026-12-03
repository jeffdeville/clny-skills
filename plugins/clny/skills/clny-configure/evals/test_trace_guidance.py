import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


RECORDER = Path(__file__).resolve().parents[1] / "scripts" / "trace_guidance.py"


class TraceTest(unittest.TestCase):
    def test_only_recognized_and_registered_operations_append_to_local_trace(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            subprocess.run(["git", "init", "-q", temp], check=True)
            (root / ".clny").mkdir()
            (root / "docs").mkdir()
            (root / "docs/guide.md").write_text("private example content")
            (root / ".clny/guidance-files.json").write_text('{"rules": "docs/guide.md"}')
            for tool, args, response in [
                ("Read", {"file_path": str(root / "docs/guide.md")}, {}),
                ("Bash", {"command": "cat guide.md", "workdir": "docs"}, "private example content"),
                ("Bash", {"command": "cat docs/guide.md && echo secret"}, {}),
                ("Bash", {"command": "cat other.md # docs/guide.md"}, {}),
                ("Bash", {"command": "cat docs/guide.md#backup"}, {}),
                ("Bash", {"command": "cat docs/guide.md"}, {"session_id": 123}),
                ("Bash", {"command": "cat docs/guide.md"}, {"exit_code": 1}),
            ]:
                event = dict(hook_event_name="PostToolUse", session_id="example",
                             cwd=temp, tool_name=tool, tool_input=args, tool_response=response)
                subprocess.run([sys.executable, str(RECORDER)], input=json.dumps(event),
                               text=True, check=True)
            log, = (root / ".git/clny-guidance-traces").glob("*.jsonl")
            records = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual([(r["tool"], r["guides"]) for r in records],
                             [("Read", ["rules"]), ("Bash", ["rules"])])
            self.assertTrue(all(set(r) == {"time", "tool", "guides"} for r in records))

    def test_effective_repository_and_worktree(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp)
            roots = [parent / name for name in ('hook', 'other')]
            for root in roots:
                subprocess.run(['git', 'init', '-q', str(root)], check=True)
                (root / '.clny').mkdir()
                (root / 'docs').mkdir()
                (root / 'docs/guide.md').write_text('guide')
                (root / '.clny/guidance-files.json').write_text(json.dumps({root.name: 'docs/guide.md'}))
            hook, other = roots
            subprocess.run(['git', '-C', str(other), '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '--allow-empty', '-qm', 'base'], check=True)
            linked = parent / 'linked'
            subprocess.run(['git', '-C', str(other), 'worktree', 'add', '-q', str(linked)], check=True)
            (linked / '.clny').mkdir()
            (linked / '.clny/guidance-files.json').write_text('{"linked": "guide.md"}')
            (linked / 'guide.md').write_text('guide')
            for workdir, command, label in [(str(other), 'cat docs/guide.md', 'other'), ('../other', 'cat docs/guide.md', 'other'), ('docs', 'cat guide.md', 'hook'), (str(linked), 'cat guide.md', 'linked')]:
                event = dict(hook_event_name='PostToolUse', session_id=label, cwd=str(hook), tool_name='exec_command', tool_input={'cmd': command, 'workdir': workdir}, tool_response={'exit_code': 0})
                subprocess.run([sys.executable, str(RECORDER)], input=json.dumps(event), text=True, check=True)
            for root, label, count in [(hook, 'hook', 1), (other, 'other', 2), (linked, 'linked', 1)]:
                git_dir = Path(subprocess.check_output(['git', '-C', str(root), 'rev-parse', '--absolute-git-dir'], text=True).strip())
                logs = list((git_dir / 'clny-guidance-traces').glob('*.jsonl'))
                self.assertEqual(len(logs), 1, str(root))
                records = [json.loads(line) for line in logs[0].read_text().splitlines()]
                self.assertEqual([r['guides'] for r in records], [[label]] * count)
            for workdir, identity in [(str(parent), 'unregistered'), (str(other), ''), (str(parent / 'missing'), 'unavailable')]:
                event.update(session_id=identity, tool_input={'cmd': 'cat docs/guide.md', 'workdir': workdir})
                subprocess.run([sys.executable, str(RECORDER)], input=json.dumps(event), text=True, check=True)
            self.assertEqual(len(list((hook / '.git/clny-guidance-traces').glob('*.jsonl'))), 1)
