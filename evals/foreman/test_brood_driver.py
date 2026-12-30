"""Verify the actual Brood adapter against a disposable subscription CLI stand-in."""

import os
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.assignment_admission import Admission, Grant, Hold
from scripts.brood_launch import Installation, Turn, launch

CLI = r"""#!/bin/sh
set -eu
if [ "$1" = login ]; then
  [ "$2" = status ]
  echo 'Logged in using ChatGPT'
  exit 0
fi
[ "$1" = exec ] || exit 60
case " $* " in *" --ephemeral "*) ;; *) exit 61;; esac
printf 'start\n' >> "$CODEX_HOME/effects"
cat > "$CODEX_HOME/received"
printf '%s\n' '{"type":"thread.started","thread_id":"sample"}'
printf '%s\n' '{"type":"item.completed","item":{"id":"item_0","type":"agent_message","text":"café 星"}}'
printf '%s\n' '{"type":"turn.completed","usage":{"input_tokens":1200,"cached_input_tokens":800,"output_tokens":45}}'
"""


@unittest.skipUnless(
    os.environ.get("CLNY_BROOD_BUILD"),
    "set CLNY_BROOD_BUILD to the trusted Brood build",
)
class BroodDriver(unittest.TestCase):
    def test_prompt_subscription_and_usage(self):
        for case in ("success", "partial", "api", "no_usage", "oversize"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp).resolve()
                work = base / "work"
                work.mkdir(mode=0o700)
                home = work / "codex"
                home.mkdir(mode=0o700)
                db = base / "db"
                db.mkdir(mode=0o700)
                mock = base / "codex"
                cli = CLI
                if case == "partial":
                    cli = cli.replace('"cached_input_tokens":800,', "")
                if case == "api":
                    cli = cli.replace("Logged in using ChatGPT", "API key")
                if case == "no_usage":
                    cli = "\n".join(cli.splitlines()[:-1])
                mock.write_text(cli + "\n")
                mock.chmod(0o700)
                build = Path(os.environ["CLNY_BROOD_BUILD"]).resolve(strict=True)
                path = os.pathsep.join(
                    p for p in os.environ["PATH"].split(os.pathsep) if os.path.isabs(p)
                )
                runtime = Installation(
                    elixir=shutil.which("elixir", path=path),
                    codex=str(mock),
                    ebins=tuple(
                        str(build / name / "ebin")
                        for name in ("brood_server", "jason", "telemetry")
                    ),
                    path=path,
                )
                prompt = (
                    "Measure café and sky → 星" if case != "oversize" else "x" * 800_000
                )
                task = Turn(
                    prompt=prompt,
                    instructions="One reply only.",
                    model="example-model",
                    effort="medium",
                    installation=runtime,
                    workspace=work,
                )
                store = Admission.create(
                    db, project="example/tools", root=100, run="launch"
                )
                grant = Grant(
                    project="example/tools",
                    run="launch",
                    path=((100, "r1"), (101, "r2")),
                    attempt="one",
                    worker="example",
                    packet=task.digest(),
                )
                job = launch(
                    admission=store, grant=grant, current=lambda: grant, turn=task
                )
                try:
                    if case in ("success", "partial"):
                        answer = job.candidate(timeout=20)
                        self.assertEqual(answer["text"], "café 星")
                        self.assertIsNone(answer["verified_usage"])
                        self.assertEqual(
                            [
                                answer["brood_usage"][f]
                                for f in ("input", "cached", "output")
                            ],
                            [400, 800, 45] if case == "success" else [1200, 0, 45],
                        )
                        self.assertTrue(
                            (home / "received")
                            .read_text()
                            .endswith("[user]\n" + prompt)
                        )
                    else:
                        with self.assertRaises(Hold):
                            job.candidate(timeout=20)
                    self.assertIsNotNone(job.process.poll())
                    if case in ("api", "oversize"):
                        self.assertFalse((home / "effects").exists())
                    else:
                        self.assertEqual((home / "effects").read_text(), "start\n")
                    self.assertIsNone(store.inspect()["attempts"][0]["outcome"])
                finally:
                    if job.process.poll() is None:
                        job.process.kill()
                        job.process.wait()
