"""Exercise release comparisons and interrupted delivery against real Git refs."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import release_suite as suite


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(work.name)
        suite.git("init", "-q", "-b", "main")
        suite.git("config", "user.name", "Fixture")
        suite.git("config", "user.email", "fixture@example.invalid")
        suite.git("init", "-q", "--bare", "remote.git")
        suite.git("remote", "add", "origin", str(Path("remote.git").resolve()))
        for host, source in [(".claude-plugin", "./plugins/clny"), (".agents/plugins", {"source": "local", "path": "./plugins/clny"})]:
            path = Path(f"marketplace/{host}/marketplace.json")
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"name": "clny-skills", "plugins": [{"name": "clny", "source": source}]}))
        self.write_suite("1.0.0")
        self.base = self.commit()

    def write_suite(self, version):
        for skill in ["configure", "find", "implement", "plan", "requirements", "review"]:
            path = Path(f"skills/clny-{skill}/SKILL.md")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f'---\nmetadata:\n  version: "{version}"\n---\n')
        changelog = Path(suite.CHANGELOG)
        changelog.parent.mkdir(exist_ok=True)
        old = changelog.read_text() if changelog.exists() else ""
        changelog.write_text(f"## {version} — 2026-12-03\n\nBlocking: no.\n\nAcceptance: No project action.\n\n" + old)
        for host in [".claude-plugin", ".codex-plugin"]:
            path = Path(f"marketplace/plugins/clny/{host}/plugin.json")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"name": "clny", "version": version}))

    def commit(self):
        suite.git("add", "--all", "--", ".", ":(exclude)remote.git")
        suite.git("commit", "-qm", "fixture")
        return suite.git("rev-parse", "HEAD")

    def test_housekeeping_then_unversioned_asset(self):
        Path("README.md").touch()
        self.assertIsNone(suite.candidate(self.base, self.commit()))
        asset = Path("skills/clny-find/asset")
        asset.touch()
        with self.assertRaisesRegex(SystemExit, "newer"):
            suite.candidate(self.base, self.commit())
        self.write_suite("1.1.0")
        previous = self.commit()
        asset.unlink()
        with self.assertRaisesRegex(SystemExit, "newer"):
            suite.candidate(previous, self.commit())

    def test_catalog_must_reach_installed_plugin(self):
        self.write_suite("1.1.0")
        path = Path("marketplace/.claude-plugin/marketplace.json")
        path.write_text(path.read_text().replace("./plugins/clny", "./plugins/missing"))
        with self.assertRaisesRegex(SystemExit, "reviewed package"):
            suite.candidate(self.base, self.commit())

    def test_missing_notes_and_release_race(self):
        self.write_suite("1.1.0")
        Path(suite.CHANGELOG).write_text("## 1.1.0 — 2026-12-03\nBlocking: no.\n")
        with self.assertRaisesRegex(SystemExit, "migration advice"):
            suite.candidate(self.base, self.commit())
        previous = suite.git("rev-parse", "HEAD")
        Path("skills/clny-find/second-change").touch()
        with self.assertRaisesRegex(SystemExit, "newer"):
            suite.candidate(previous, self.commit())

    def test_rebase_merge_validates_final_reviewed_version(self):
        Path("skills/clny-find/new-guide").touch()
        first = self.commit()
        self.write_suite("1.1.0")
        last = self.commit()
        with patch.object(suite, "BASELINE", self.base), patch.object(suite, "merged_pr_heads", return_value={last}) as lookup, patch.object(suite, "deliver") as deliver:
            suite.publish(last, "fixture/repo")
            deliver.assert_called_once_with(last, suite.candidate(self.base, last), None, "fixture/repo")
            self.assertEqual([call.args[1] for call in lookup.call_args_list], [first, last])

    def test_interrupted_release_and_conflicting_tag(self):
        self.write_suite("1.1.0")
        head = self.commit()
        release = suite.candidate(self.base, head)
        # A tag can survive a failed call to the release service.
        with patch.object(suite, "run", wraps=suite.run) as invoke:
            real_run = invoke._mock_wraps
            def unavailable(*args, **kwargs):
                if args[0] == "gh":
                    return subprocess.CompletedProcess(args, 1, "", "unavailable")
                return real_run(*args, **kwargs)
            invoke.side_effect = unavailable
            with self.assertRaisesRegex(SystemExit, "unavailable"):
                suite.deliver(head, release, None, "fixture/repo")
        self.assertEqual(suite.remote_ref("refs/tags/v1.1.0"), head)
        self.assertIsNone(suite.remote_ref(suite.CHANNEL))
        with self.assertRaisesRegex(SystemExit, "another revision"):
            suite.deliver(self.base, release, None, "fixture/repo")
        tree = suite.package_tree(head)
        self.assertEqual(suite.git("rev-parse", f"{tree}:plugins/clny/skills"), suite.git("rev-parse", f"{head}:skills"))
