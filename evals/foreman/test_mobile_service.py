"""Exercise the login service with private test homes, synthetic launchctl replies and a fake CLI."""

from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_recovery import SKILL

sys.path.insert(0, str(SKILL))
import mobile_service as service


class LoginItem(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.registry = self.home / "Test records"
        self.cli = self.home / "Test CLI"
        self.cli.write_text("""#!/bin/sh
set -eu
test "$TAILSCALE_BE_CLI" = 1
if [ "$1" = status ]; then
    echo '{"BackendState":"Running","Self":{"UserID":1,"Online":true,"DNSName":"books.example.ts.net."},"User":{"1":{"LoginName":"reader@example.org"}}}'
elif [ "$2" = status ]; then
    echo '{}'
else
    echo "$2" > "$HOME/served"
fi
""")
        self.cli.chmod(0o700)
        for correction in (
            patch.dict(
                os.environ, HOME=str(self.home), CLNY_MOBILE_HOME=str(self.registry)
            ),
            patch.object(service, "launch", side_effect=self.launch),
            patch.object(os, "getuid", return_value=501),
        ):
            correction.start()
            self.addCleanup(correction.stop)
        self.agent = service.Service()
        self.origin = None
        self.calls = []
        self.failure = None

    def launch(self, action, target, *args):
        self.calls.append(action)
        code = 0
        result = ""
        if action == "print":
            self.assertEqual(target, "gui/501/" + service.LABEL)
            if self.origin:
                result = f"path = {self.origin}\nstate = running"
            else:
                code = 113
        elif action == "bootstrap":
            self.assertEqual(target, "gui/501")
            self.assertEqual(args, (str(self.agent.plist),))
            self.origin = args[0]
        elif action == "bootout":
            self.assertEqual(target, "gui/501/" + service.LABEL)
            self.origin = None
        else:
            self.fail(action)
        return subprocess.CompletedProcess(
            [], 1 if action == self.failure else code, result, ""
        )

    def call(self, action, *extra):
        output = StringIO()
        with (
            patch.object(sys, "platform", "darwin"),
            patch.object(sys, "argv", ["mobile_service.py", action, *extra]),
            redirect_stdout(output),
        ):
            service.main()
        return output.getvalue()

    def install(self):
        return self.call("install", "--tailscale", str(self.cli), "--port", "14449")

    def test_install_and_repeat_then_remove_only_our_job(self):
        self.assertIn("absent", self.call("status"))
        self.assertIn("https://books.example.ts.net:14449/", self.install())
        self.assertIn("running", self.call("status"))
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(self.calls.count("bootstrap"), 1)
        self.assertFalse(self.registry.exists())
        self.registry.mkdir()
        proof = self.registry / "journal"
        proof.write_text("preserve")
        self.call("uninstall")
        self.call("uninstall")
        self.assertEqual(self.calls.count("bootout"), 1)
        self.assertEqual(proof.read_text(), "preserve")
        self.assertFalse(self.agent.folder.exists())
        self.assertFalse(self.agent.plist.exists())

    def test_copied_viewer_runs_without_checkout_and_refuses_new_owner(self):
        self.install()
        job = plistlib.loads(self.agent.plist.read_bytes())
        self.assertEqual(
            job["EnvironmentVariables"]["CLNY_MOBILE_HOME"], str(self.registry)
        )
        self.assertTrue(job["KeepAlive"])
        self.assertGreaterEqual(job["ThrottleInterval"], 30)
        self.assertTrue((self.agent.folder / "mobile.html").is_file())
        if sys.platform == "darwin":
            subprocess.run(
                ["/usr/bin/plutil", "-lint", self.agent.plist],
                check=True,
                capture_output=True,
            )

        def start():
            return subprocess.run(
                job["ProgramArguments"],
                cwd=self.home,
                capture_output=True,
                text=True,
                env=dict(job["EnvironmentVariables"], HOME=str(self.home)),
                timeout=15,
            )

        marker = self.home / "served"
        result = start()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(marker.read_text().strip(), "--https=14449")
        marker.unlink()
        self.cli.write_text(
            self.cli.read_text().replace("reader@example.org", "other@example.org")
        )
        self.assertIn("account or address changed", start().stderr)
        self.assertFalse(marker.exists())

    def test_unknown_origin_or_changed_item_never_booted_out(self):
        self.install()
        self.origin = "/some/other/job.plist"
        with self.assertRaises(ValueError):
            self.call("uninstall")
        self.origin = str(self.agent.plist)
        self.agent.plist.write_text("replacement")
        with self.assertRaises(ValueError):
            self.call("uninstall")
        self.assertEqual(self.agent.plist.read_text(), "replacement")
        self.assertNotIn("bootout", self.calls)

    def test_uncertain_bootstrap_leaves_no_login_item_and_can_be_reconciled(self):
        self.failure = "bootstrap"
        with self.assertRaises(ValueError):
            self.install()
        self.assertFalse(self.agent.plist.exists())
        self.assertIn("running", self.call("status"))
        self.call("uninstall")
        self.assertEqual(self.calls.count("bootout"), 1)
        self.assertIn("absent", self.call("status"))

    def test_conflicting_plist_or_unknown_launchctl_error_blocks_install(self):
        self.failure = "print"
        with self.assertRaises(ValueError):
            self.install()
        self.failure = None
        self.agent.plist.parent.mkdir(parents=True)
        self.agent.plist.write_text("other")
        with self.assertRaises(ValueError):
            self.install()
        self.assertNotIn("bootstrap", self.calls)
        self.assertEqual(self.agent.plist.read_text(), "other")
