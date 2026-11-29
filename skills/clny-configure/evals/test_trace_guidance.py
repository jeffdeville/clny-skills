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
