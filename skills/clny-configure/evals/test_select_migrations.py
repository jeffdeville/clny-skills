"""Exercise the installed selector from a consumer working directory."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1]


class MigrationSelectionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name).resolve()
        skill = self.project / "installed plugin" / "clny-configure"
        self.catalog = skill / "migrations"
        self.catalog.mkdir(parents=True)
        scripts = skill / "scripts"
        scripts.mkdir()
        self.selector = scripts / "select_migrations.py"
        shutil.copyfile(SKILL / "scripts" / self.selector.name, self.selector)
        for name in ["0.11.0-later", "0.9.0-old", "0.9.2-layout", "0.10.0-zeta", "0.10.0-adr"]:
            self.entry(name, setup=name.endswith("adr"))

    def entry(self, name, setup=False):
        header = "---\nfirst_setup: true\n---\n" if setup else ""
        (self.catalog / (name + ".md")).write_text(header + "# Check the project\n")

    def run_selector(self, *args, installed="0.10.0"):
        return subprocess.run([sys.executable, str(self.selector), "--installed-version",
                               installed, *args], cwd=self.project, text=True, capture_output=True)

    def assert_selected(self, result, *names):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [str(self.catalog / (n + ".md")) for n in names])

    def test_skipped_releases_numeric_order_and_ties(self):
        self.assert_selected(self.run_selector("--project-version", "0.9.0"),
                             "0.9.2-layout", "0.10.0-adr", "0.10.0-zeta")

    def test_initial_setup_only_dispatches_opted_in_entries(self):
        self.assert_selected(self.run_selector("--first-setup"), "0.10.0-adr")

    def test_equal_ahead_and_empty_release_have_no_dispatch(self):
        for start in ["0.10.0", "0.11.0"]:
            self.assert_selected(self.run_selector("--project-version", start))
        self.assert_selected(self.run_selector("--project-version", "0.9.0", installed="0.9.1"))

    def test_invalid_marker_is_never_first_setup(self):
        for args in [[], ["--project-version", ""], ["--project-version", "unknown"],
                     ["--project-version", "0.9.0", "--first-setup"]]:
            result = self.run_selector(*args)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")

    def test_invalid_inventory_emits_no_partial_selection(self):
        for name, body in [("typo.md", "entry"), ("0.10.0-bad.md", "---\nfirst_setup: yes\n---"),
                           ("0.10.0-bad.md", "---\nfirst_setup: true"),
                           ("0.10.0-bad.md", "---\nfirst_setup: true\nfirst_setup: false\n---")]:
            path = self.catalog / name
            path.write_text(body)
            result = self.run_selector("--project-version", "0.9.0")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            path.unlink()
