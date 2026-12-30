"""Exercise a supervised launch from a second project with disposable local processes."""

from contextlib import closing
from dataclasses import replace
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.assignment_admission import Admission, Grant, Hold
from scripts.brood_launch import Installation, Turn, Unconfirmed, launch

# This executable stands in for Elixir. It reports the request it received.
STAND_IN = """
import json, os, sys, time
from pathlib import Path
request = json.load(sys.stdin)
home = Path(os.environ['CODEX_HOME'])
with (home / 'calls').open('a') as stream:
    print(request['prompt'], file=stream)
assert 'OPENAI_API_KEY' not in os.environ
if request['prompt'] == 'slow':
    time.sleep(.2)
nonce = 'other' if request['prompt'] == 'wrong' else request['nonce']
print(json.dumps(dict(nonce=nonce, model=request['model'], effort=request['effort'],
    text='candidate', input=9, cached=0, output=3, duration_ms=10)))
"""


class LaunchFixture:
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.store = self.root / "supervisor"
        self.store.mkdir(mode=0o700)
        self.identity = dict(project="example/another", run="first", root=10)
        self.admission = Admission.create(self.store, **self.identity)
        self.program = self.root / "elixir"
        self.program.write_text(f"#!{sys.executable}\n" + STAND_IN)
        self.program.chmod(0o700)
        self.turn = self.request("original")
        self.grant = Grant(
            project="example/another",
            run="first",
            path=((10, "root"), (15, "scope")),
            attempt="one",
            worker="alice",
            packet=self.turn.digest(),
        )

    def request(self, name):
        space = self.root / name
        space.mkdir(mode=0o700)
        (space / "codex").mkdir(mode=0o700)
        return Turn(
            prompt="one question",
            instructions="read only",
            effort="medium",
            model="example",
            installation=Installation(
                elixir=str(self.program),
                codex="/fake/codex",
                ebins=("/fake/ebin",),
                path="/usr/bin:/bin",
            ),
            workspace=space,
        )

    def start(self, prompt):
        task = replace(self.turn, prompt=prompt)
        approved = replace(self.grant, packet=task.digest())
        return launch(
            admission=self.admission,
            grant=approved,
            current=lambda: approved,
            turn=task,
        )


class SupervisedLaunch(LaunchFixture, unittest.TestCase):
    def assert_held_on_restart(self):
        reopened = Admission(self.store, **self.identity)
        (row,) = reopened.inspect()["attempts"]
        self.assertIsNone(row["outcome"])
        for name, changes in [
            ("same_issue", dict(worker="bob")),
            ("same_worker", dict(path=((10, "root"), (16, "other")))),
        ]:
            task = self.request(name)
            next_grant = replace(
                self.grant, attempt=name, packet=task.digest(), **changes
            )
            with self.assertRaises(Hold):
                launch(
                    admission=reopened,
                    grant=next_grant,
                    current=lambda: next_grant,
                    turn=task,
                )
        calls = list(self.root.glob("*/codex/calls"))
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(calls[0].read_text().splitlines()), 1)

    def test_before_spawn_sees_durable_reservation_before_process(self):
        seen = []

        def claim():
            # Inspect committed state without taking the launcher's writer lock.
            uri = self.admission.database.as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True, timeout=0)) as db:
                db.row_factory = sqlite3.Row
                (row,) = db.execute("SELECT * FROM attempts")
            self.assertEqual(Grant.from_record(json.loads(row['grant_json'])), self.grant)
            self.assertIsNone(row['native'])
            self.assertIsNone(row['outcome'])
            self.assertTrue(row['reserved'])
            self.assertFalse((Path(row['state_dir']) / 'launch.json').exists())
            self.assertEqual(set(self.turn.workspace.iterdir()),
                             {self.turn.workspace / 'codex'})
            self.assertFalse(list(self.root.glob('*/codex/calls')))
            seen.append('claim')

        running = launch(admission=self.admission, grant=self.grant,
                         current=lambda: self.grant, turn=self.turn,
                         before_spawn=claim)
        self.assertEqual(running.candidate(timeout=5)['text'], 'candidate')
        self.assertEqual(seen, ['claim'])
        self.assertEqual((self.turn.workspace / 'codex' / 'calls').read_text().splitlines(),
                         ['one question'])

    def test_before_spawn_failure_keeps_reservation_without_launch(self):
        seen = []

        def fail():
            seen.append('claim')
            raise Hold('Claim failed')

        with patch('scripts.brood_launch.subprocess.Popen') as start:
            with self.assertRaisesRegex(Hold, 'Claim failed'):
                launch(admission=self.admission, grant=self.grant,
                       current=lambda: self.grant, turn=self.turn, before_spawn=fail)
            start.assert_not_called()
        self.assertEqual(seen, ['claim'])
        self.assertEqual(set(self.turn.workspace.iterdir()), {self.turn.workspace / 'codex'})
        reopened = Admission(self.store, **self.identity)
        (row,) = reopened.inspect()['attempts']
        self.assertIsNone(row['native'])
        self.assertIsNone(row['outcome'])
        self.assertFalse((Path(row['state_dir']) / 'launch.json').exists())
        other = replace(self.grant, attempt='blocked', worker='bob')
        with self.assertRaises(Hold):
            launch(admission=reopened, grant=other, current=lambda: other,
                   turn=self.turn, before_spawn=fail)
        self.assertEqual(seen, ['claim'])
        self.assertFalse(list(self.root.glob('*/codex/calls')))

    def test_reopening_candidate_does_not_authorize_a_retry(self):
        with patch.dict(os.environ, OPENAI_API_KEY="should-not-be-inherited"):
            running = self.start("approved")
        result = running.candidate(timeout=5)
        self.assertEqual(result["text"], "candidate")
        self.assertEqual(
            result["nonce"], self.admission.inspect()["attempts"][0]["native"]
        )
        self.assertEqual(result, running.candidate(timeout=5))
        self.assert_held_on_restart()

    def test_changed_request_or_revocation_never_starts_a_process(self):
        for change in [
            dict(prompt="different"),
            dict(instructions="use tools"),
            dict(model="another"),
            dict(effort="high"),
            dict(installation=replace(self.turn.installation, codex="/other")),
        ]:
            with self.assertRaises(Hold):
                launch(
                    admission=self.admission,
                    grant=self.grant,
                    current=lambda: self.grant,
                    turn=replace(self.turn, **change),
                )
        revoked = iter([self.grant, self.grant, None])
        with self.assertRaises(Hold):
            launch(
                admission=self.admission,
                grant=self.grant,
                current=lambda: next(revoked),
                turn=self.turn,
            )
        self.assertFalse((self.turn.workspace / "home").exists())
        self.assertIsNone(self.admission.inspect()["attempts"][0]["native"])

    def test_withdrawal_during_record_write_holds_without_starting(self):
        from scripts import brood_launch

        original = brood_launch._write
        permission = self.grant

        def withdraw(record, name, data):
            nonlocal permission
            original(record, name, data)
            if name == "launch.json":
                permission = None

        with (
            patch.object(brood_launch, "_write", side_effect=withdraw),
            patch.object(brood_launch.subprocess, "Popen") as start,
        ):
            with self.assertRaises(Hold):
                launch(
                    admission=self.admission,
                    grant=self.grant,
                    current=lambda: permission,
                    turn=self.turn,
                )
            start.assert_not_called()
        (row,) = self.admission.inspect()["attempts"]
        self.assertIsNone(row["native"])
        self.assertIsNone(row["outcome"])

    def test_created_process_survives_lost_dispatch_confirmation(self):
        def lose_reply(*args, **kwargs):
            if kwargs["kind"] == "launched":
                raise OSError("lost")
            return original(*args, **kwargs)

        original = self.admission._event
        with patch.object(self.admission, "_event", side_effect=lose_reply):
            with self.assertRaises(Unconfirmed) as failure:
                self.start("lost reply")
        running = failure.exception.running
        running.process.wait(timeout=5)
        self.assertEqual(running.process.returncode, 0)
        self.assertIsNone(self.admission.inspect()["attempts"][0]["native"])
        self.assertEqual(
            json.loads((running.record / "launch.json").read_text())["native"],
            running.native,
        )
        self.assert_held_on_restart()
        from scripts.brood_launch import inspect_reply

        grant = Grant.from_record(self.admission.inspect()["attempts"][0]["grant"])
        self.admission.settle(
            grant,
            native=running.native,
            outcome="finished",
            cost="unknown",
            stopped=True,
            reconciled=True,
            evidence="observed outside admission",
        )
        with self.assertRaises(Hold):
            inspect_reply(admission=self.admission, grant=grant, native=running.native)

    def test_missing_executable_leaves_reservation_for_investigation(self):
        self.program.unlink()
        with self.assertRaises(Hold):
            self.start("never started")
        (row,) = Admission(self.store, **self.identity).inspect()["attempts"]
        self.assertIsNone(row["native"])
        self.assertIsNone(row["outcome"])
        self.assertFalse(list(self.root.glob("*/codex/calls")))

    def test_timeout_leaves_observable_process_and_late_answer_unsettled(self):
        running = self.start("slow")
        with self.assertRaises(Hold):
            running.candidate(timeout=0)
        running.process.wait(timeout=5)
        self.assert_held_on_restart()

    def test_wrong_correlation_is_held_even_when_process_exits_cleanly(self):
        running = self.start("wrong")
        with self.assertRaises(Hold):
            running.candidate(timeout=5)
        self.assertEqual(running.process.returncode, 0)
        self.assert_held_on_restart()
