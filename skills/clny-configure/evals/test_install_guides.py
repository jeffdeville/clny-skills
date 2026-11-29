import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

INSTALLER = Path(__file__).resolve().parents[1] / "scripts" / "install_guides.py"


class GuideSnapshotTest(unittest.TestCase):
    def install(self, destination, *names):
        return subprocess.run(
            [sys.executable, str(INSTALLER), "--destination", str(destination), *names],
            capture_output=True, text=True,
        )

    def test_pin_is_self_contained_repeatable_and_preserves_executables(self):
        with tempfile.TemporaryDirectory() as work:
            dest = Path(work) / "pin"
            result = self.install(dest, "elixir")
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = json.loads((dest / "snapshot.json").read_bytes())
            self.assertEqual(manifest["selected"], ["elixir"])
            self.assertTrue((dest / "naming/guide.md").is_file())
            self.assertTrue((dest / "adoption.md").is_file())
            self.assertFalse((dest / "rust/guide.md").exists())
            script = dest / "elixir/assets/coverage-ratchet.sh"
            self.assertTrue(script.stat().st_mode & 0o111)
            self.assertEqual(self.install(dest, "elixir").returncode, 0)
            script.chmod(0o644)
            self.assertNotEqual(self.install(dest, "elixir").returncode, 0)
            self.assertFalse(script.stat().st_mode & 0o111)

    def test_unknown_component_preserves_destination_and_local_changes(self):
        with tempfile.TemporaryDirectory() as work:
            dest = Path(work) / "pin"
            self.assertNotEqual(self.install(dest, "python", "../oops").returncode, 0)
            self.assertFalse(dest.exists())
            self.assertEqual(self.install(dest, "python").returncode, 0)
            guide = dest / "python/guide.md"
            guide.write_text("Local revision")
            self.assertNotEqual(self.install(dest, "python").returncode, 0)
            self.assertEqual(guide.read_text(), "Local revision")
