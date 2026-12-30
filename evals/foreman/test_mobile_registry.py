"""Check viewer grants on the host filesystem without starting the HTTP server."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_recovery import SKILL


class RegistryFixture(unittest.TestCase):
    def setUp(self):
        base = tempfile.TemporaryDirectory()
        self.addCleanup(base.cleanup)
        self.project = Path(base.name).resolve()
        env = patch.dict(
            os.environ,
            CLNY_MOBILE_HOME=str(self.project / "private"),
            CLNY_PROJECT_ROOT=str(self.project),
        )
        env.start()
        self.addCleanup(env.stop)
        self.runs = Path(self.configure("enable")["runs"])

    def configure(self, action, project=None):
        return json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    "-B",
                    str(SKILL / "mobile_registry.py"),
                    action,
                    "--project",
                    str(project or self.project),
                    "--name",
                    "Library",
                ],
                stderr=subprocess.PIPE,
            )
        )


class GrantSpelling(RegistryFixture):
    def test_alternate_directory_name_cannot_duplicate_or_misreport_a_grant(self):
        original = self.project / "Books"
        alternate = self.project / "books"
        original.mkdir()
        self.configure("enable", original)
        # Exercise case folding where available and a rename on case-sensitive volumes.
        if not alternate.exists():
            original.rename(alternate)
        for action in ("disable", "status", "enable"):
            with self.subTest(action=action):
                with self.assertRaises(subprocess.CalledProcessError) as caught:
                    self.configure(action, alternate)
                self.assertIn(str(original).encode(), caught.exception.stderr)
        if not original.exists():
            alternate.rename(original)
        self.assertTrue(self.configure("status", original)["visible"])
        self.configure("disable", original)
        self.assertFalse(self.configure("status", alternate)["visible"])
