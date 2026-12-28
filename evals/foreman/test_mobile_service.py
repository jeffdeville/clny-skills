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

    def test_update_preserves_custom_job_and_records_and_retries_without_restart(self):
        self.install()
        old = self.agent.plist.read_bytes()
        self.registry.mkdir()
        journal = self.registry / "journal"
        journal.write_text("unchanged")
        (self.agent.folder / "mobile.js").write_text("older")
        (self.agent.folder / "mobile_reports.py").unlink()
        # A viewer from before pointer registration lacks this module.
        (self.agent.folder / "mobile_registration.py").unlink()
        with patch.dict(os.environ, CLNY_MOBILE_HOME=str(self.home / "wrong")):
            self.assertIn("https://books.example.ts.net:14449/", self.call("update"))
        self.assertEqual(old, self.agent.plist.read_bytes())
        self.assertEqual(old, self.agent.receipt.read_bytes())
        self.assertEqual(journal.read_text(), "unchanged")
        for name in service.FILES:
            self.assertEqual((self.agent.folder / name).read_bytes(), (SKILL / name).read_bytes())
        self.assertIn("already current", self.call("update"))
        self.assertEqual(self.calls.count("bootout"), 1)
        self.assertEqual(self.calls.count("bootstrap"), 2)

    def test_update_requires_existing_live_matching_job_and_identity(self):
        with self.assertRaises(ValueError):
            self.call("update")
        self.install()
        (self.agent.folder / "mobile.js").write_text("old")
        self.origin = None
        with self.assertRaises(ValueError):
            self.call("update")
        self.origin = str(self.agent.plist)
        self.cli.write_text(self.cli.read_text().replace("reader@", "different@"))
        with self.assertRaisesRegex(ValueError, "account or address"):
            self.call("update")
        self.agent.plist.write_text("unexpected")
        with self.assertRaisesRegex(ValueError, "differs"):
            self.call("update")
        self.assertNotIn("bootout", self.calls)

    def test_update_refuses_foreign_files_and_broken_staged_runtime(self):
        self.install()
        foreign = self.agent.folder / "custom.txt"
        foreign.write_text("keep")
        with self.assertRaises(ValueError):
            self.call("update")
        self.assertEqual(foreign.read_text(), "keep")
        foreign.unlink()
        (self.agent.folder / "mobile.js").write_text("old")
        with patch.object(service, "FILES", tuple(n for n in service.FILES if n != "recover.py")):
            # Simulate a bad release missing a required import.
            (self.agent.folder / "recover.py").unlink()
            with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                self.call("update")
        self.assertNotIn("bootout", self.calls)

    def test_briefly_loaded_job_reaches_running_without_a_second_bootstrap(self):
        self.install()
        (self.agent.folder / "mobile.js").write_text("old")
        starting = False

        def slow_start(action, *args):
            nonlocal starting
            result = self.launch(action, *args)
            if action == "bootstrap":
                starting = True
            elif starting and action == "print":
                starting = False
                result.stdout = result.stdout.replace("running", "starting")
            return result

        with patch.object(service, "launch", side_effect=slow_start):
            self.assertIn("updated", self.call("update"))
        self.assertFalse(self.agent.pending.exists())
        self.assertEqual(self.calls.count("bootstrap"), 2)

    def test_uncertain_update_bootstrap_keeps_both_copies_and_refuses_blind_retry(self):
        self.install()
        (self.agent.folder / "mobile.js").write_text("old")
        self.failure = "bootstrap"  # fake launchd loads it but reports failure
        with self.assertRaises(ValueError):
            self.call("update")
        with self.assertRaisesRegex(ValueError, "interrupted"):
            self.call("status")
        with self.assertRaisesRegex(ValueError, "interrupted"):
            self.call("update")
        self.assertEqual(self.calls.count("bootout"), 1)
        self.assertEqual(self.calls.count("bootstrap"), 2)
        self.assertEqual((self.agent.pending / "previous/mobile.js").read_text(), "old")

    def test_unconfirmed_shutdown_never_replaces_files_or_starts_another_job(self):
        self.install()
        script = self.agent.folder / "mobile.js"
        script.write_text("old")
        self.failure = "bootout"
        with self.assertRaisesRegex(ValueError, "shutdown"):
            self.call("update")
        self.assertEqual(script.read_text(), "old")
        self.assertEqual(self.calls.count("bootstrap"), 1)
        with self.assertRaisesRegex(ValueError, "interrupted"):
            self.call("uninstall")

    def test_rejected_bootstrap_restores_previous_copy_and_reports_failure(self):
        self.install()
        script = self.agent.folder / "mobile.js"
        script.write_text("old")
        def reject_once(action, *args):
            if action == "bootstrap" and script.read_text() != "old":
                return subprocess.CompletedProcess([], 1)
            return self.launch(action, *args)
        with patch.object(service, "launch", side_effect=reject_once):
            with self.assertRaisesRegex(ValueError, "restored"):
                self.call("update")
        self.assertEqual(script.read_text(), "old")
        self.assertIn("running", self.call("status"))
        self.assertFalse(self.agent.pending.exists())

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
