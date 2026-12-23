"""Exercise local measurement through the distributed script with disposable checks."""

from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[1] / "skills/clny-deliver-outcome/measure.py"
PYTHON = [sys.executable, "-B"]

# Both versions exit zero when displaying a sign. Check what the visitor sees.
HALLWAY = r"""
import subprocess
import sys

def run(*args):
    return subprocess.check_output([sys.executable, "-B", *args], timeout=5)

run("publish.py", "requests.json", "board.json")
sign = run("hallway.py", "board.json", "9")
sys.exit(0 if sign == b"B C\n" else 7)
"""


class Measurement(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.script = shutil.copyfile(SCRIPT, self.root / "measure.py")
        self.check = self.root / "check.py"
        self.check.write_text("raise SystemExit(0)")
        self.output = self.root / "receipt.json"

    def run_check(self, *, cwd=None, attempt=1, inputs=(), expected=0, timeout=10,
                  command=(*PYTHON, "check.py")):
        args = [*PYTHON, self.script, "--assignment", "private-assignment",
                "--case", "private-case", "--attempt", str(attempt),
                "--output", self.output, "--timeout", str(timeout),
                "--expect-exit", str(expected), "--input", "check.py"]
        for path in inputs:
            args.extend(["--input", path])
        return subprocess.run([*args, "--", *command], cwd=cwd or self.root,
                              capture_output=True, timeout=20)

    def receipt(self, result, status, code):
        self.assertEqual(result.returncode, code)
        raw = self.output.read_bytes()
        self.assertEqual(json.loads(result.stdout),
                         {"status": status, "sha256": sha256(raw).hexdigest()})
        record = json.loads(raw)
        self.assertEqual(record["status"], status)
        return record

    def test_hallway_lists_only_free_rooms_after_repair(self):
        attempts = []
        for attempt, version in enumerate(("original", "candidate"), start=1):
            project = self.root / version
            prepare = [*PYTHON, HERE / "encore/prepare.py", project]
            if version == "candidate":
                prepare.extend(["--result", version])
            subprocess.run(prepare, check=True, capture_output=True, timeout=5)
            (project / "check.py").write_text(HALLWAY)
            self.output = self.root / f"hallway-{attempt}.json"
            inputs = ["publish.py", "requests.json", "hallway.py"]
            if version == "candidate":
                inputs.append("board.py")
            result = self.run_check(cwd=project, attempt=attempt, inputs=inputs)
            status, code = ("mismatched", 1) if attempt == 1 else ("matched", 0)
            record = self.receipt(result, status, code)
            self.assertEqual((record["expected_exit"], record["observed_exit"]),
                             (0, 7 if attempt == 1 else 0))
            self.assertEqual(record["attempt"], attempt)
            self.assertEqual(record["before_sha256"], record["after_sha256"])
            attempts.append(record)

        original, repaired = attempts
        for field in ("case_sha256", "assignment_sha256", "argv_sha256"):
            self.assertEqual(original[field], repaired[field])
        self.assertNotEqual(original["before_sha256"], repaired["before_sha256"])

    def test_only_fingerprints_and_bounded_facts_survive_a_noisy_negative_check(self):
        self.check.write_text("import sys\nprint('private-out' * 100000)\n"
                              "print('private-error', file=sys.stderr)\nsys.exit(9)")
        command = [*PYTHON, "check.py", "private-arg"]
        result = self.run_check(command=command, expected=9)
        record = self.receipt(result, "matched", 0)
        self.assertEqual(record["observed_exit"], 9)
        self.assertEqual(record["assignment_sha256"], sha256(b"private-assignment").hexdigest())
        self.assertEqual(record["case_sha256"], sha256(b"private-case").hexdigest())
        argv = json.dumps(command, separators=(",", ":")).encode()
        self.assertEqual(record["argv_sha256"], sha256(argv).hexdigest())
        pair = sha256(b"check.py").digest() + sha256(self.check.read_bytes()).digest()
        self.assertEqual(record["before_sha256"], sha256(pair).hexdigest())
        emitted = self.output.read_bytes() + result.stdout + result.stderr
        self.assertLess(len(emitted), 1500)
        for private in (b"private-", b"check.py", str(self.root).encode()):
            self.assertNotIn(private, emitted)
        self.assertEqual(self.output.stat().st_mode & 0o077, 0)

    def test_drift_invalidates_even_a_zero_exit(self):
        self.check.write_text("from pathlib import Path\nPath('check.py').write_text('changed')")
        record = self.receipt(self.run_check(), "changed", 2)
        self.assertNotEqual(record["before_sha256"], record["after_sha256"])
        self.assertEqual(record["observed_exit"], 0)

    def test_timeout_and_unavailable_command_have_no_completed_exit(self):
        self.check.write_text("import time\ntime.sleep(60)")
        timeout = self.receipt(self.run_check(timeout=1), "interrupted", 2)
        self.assertEqual(timeout["reason"], "timeout")
        self.assertIsNone(timeout["observed_exit"])
        self.output = self.root / "absent.json"
        result = self.run_check(command=("./private-unavailable",))
        missing = self.receipt(result, "interrupted", 2)
        self.assertEqual(missing["reason"], "launch")
        self.assertIsNone(missing["observed_exit"])
        self.assertNotIn(b"private-", self.output.read_bytes() + result.stderr)

    def test_signalled_check_cannot_match_an_expected_failure(self):
        self.check.write_text("import os, signal\nos.kill(os.getpid(), signal.SIGTERM)")
        record = self.receipt(self.run_check(expected=15), "interrupted", 2)
        self.assertEqual(record["reason"], "signal")
        self.assertIsNone(record["observed_exit"])

    def test_removed_input_prevents_confirmation(self):
        self.check.write_text("from pathlib import Path\nPath('check.py').unlink()")
        record = self.receipt(self.run_check(), "changed", 2)
        self.assertIsNone(record["after_sha256"])

    def test_existing_receipt_prevents_a_repeat_even_after_losing_the_reply(self):
        self.check.write_text("with open('calls', 'a') as f: f.write('x')")
        self.run_check()
        saved = self.output.read_bytes()
        self.assertEqual(self.run_check().returncode, 2)
        self.assertEqual(self.output.read_bytes(), saved)
        self.assertEqual((self.root / "calls").read_text(), "x")

    def test_invalid_request_leaks_no_arguments_and_never_runs(self):
        self.check.write_text("from pathlib import Path\nPath('ran').touch()")
        for result in (self.run_check(timeout="private-bad"), self.run_check(attempt=0),
                       self.run_check(inputs=("private-missing",))):
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(b"private-", result.stdout + result.stderr)
        self.assertFalse((self.root / "ran").exists())
        self.assertFalse(self.output.exists())
