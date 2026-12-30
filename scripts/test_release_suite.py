"""Exercise release comparisons and interrupted delivery against real Git refs."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import check_suite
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
        skills = ["configure", "find-requirements", "implement-change", "plan-implementation", "plan-requirements", "review-changes"]
        if tuple(map(int, version.split("."))) >= (0, 11, 0):
            skills.append("deliver-outcome")
        if tuple(map(int, version.split("."))) >= (0, 12, 0):
            skills.append("write-for-humans")
        if tuple(map(int, version.split("."))) >= (0, 19, 0):
            skills.append("evaluate-strategies")
        if tuple(map(int, version.split("."))) >= (0, 20, 1):
            skills.extend(["discuss-work", "update-viewer"])
        for skill in skills:
            path = Path(f"skills/clny-{skill}/SKILL.md")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f'---\nmetadata:\n  version: "{version}"\n---\n')
        helper = Path("skills/clny-deliver-outcome/mobile_service.py")
        if helper.parent.exists() and not helper.exists():
            helper.write_text('FILES = ("mobile.js", "recover.py")')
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

    def test_upgrade_from_six_skills_requires_both_new_skills_by_name(self):
        outcome = Path("skills/clny-deliver-outcome/SKILL.md")
        writing = Path("skills/clny-write-for-humans/SKILL.md")
        Path("skills/clny-evaluate-strategies/SKILL.md").unlink()
        outcome.unlink()
        writing.unlink()
        Path("skills/clny-discuss-work/SKILL.md").unlink()
        Path("skills/clny-update-viewer/SKILL.md").unlink()
        self.write_suite("0.10.9")
        previous = self.commit()
        self.write_suite("0.11.0")
        seven = self.commit()
        self.assertEqual(suite.candidate(previous, seven).version, "0.11.0")
        self.write_suite("0.12.0")
        head = self.commit()
        self.assertEqual(suite.candidate(seven, head).version, "0.12.0")
        tree = suite.package_tree(head)
        for entry in (outcome, writing):
            self.assertEqual(suite.file_at(tree, f"plugins/clny/{entry}"), entry.read_text().strip())
            with self.subTest(entry=entry):
                stray = Path("skills/clny-stray/SKILL.md")
                stray.parent.mkdir(exist_ok=True)
                entry.rename(stray)
                with self.assertRaisesRegex(SystemExit, str(entry)):
                    suite.candidate(seven, self.commit())
                stray.rename(entry)

    def test_strategy_skill_required_only_from_019(self):
        entry = Path("skills/clny-evaluate-strategies/SKILL.md")
        entry.unlink()
        Path("skills/clny-discuss-work/SKILL.md").unlink()
        Path("skills/clny-update-viewer/SKILL.md").unlink()
        self.write_suite("0.18.0")
        old = self.commit()
        self.write_suite("0.19.0")
        head = self.commit()
        self.assertEqual(suite.candidate(old, head).version, "0.19.0")
        self.assertEqual(suite.file_at(suite.package_tree(head), f"plugins/clny/{entry}"), entry.read_text().strip())
        entry.unlink()
        with self.assertRaisesRegex(SystemExit, "evaluate-strategies"):
            suite.candidate(old, self.commit())

    def test_discuss_skill_required_only_from_0201(self):
        entry = Path("skills/clny-discuss-work/SKILL.md")
        entry.unlink()
        Path("skills/clny-update-viewer/SKILL.md").unlink()
        self.write_suite("0.20.0")
        old = self.commit()
        self.write_suite("0.20.1")
        head = self.commit()
        self.assertEqual(suite.candidate(old, head).version, "0.20.1")
        entry.unlink()
        with self.assertRaisesRegex(SystemExit, "discuss-work"):
            suite.candidate(old, self.commit())

    def test_viewer_changes_require_update_instruction_in_published_entry(self):
        delivery = Path("skills/clny-deliver-outcome")
        (delivery / "mobile.js").write_text("old")
        self.write_suite("0.20.0")
        Path("skills/clny-update-viewer/SKILL.md").unlink()
        Path("skills/clny-discuss-work/SKILL.md").unlink()
        old = self.commit()
        note = "Viewer update: Run `clny-update-viewer` on each host to see briefs."
        changelog = Path(suite.CHANGELOG)
        changelog.write_text(changelog.read_text() + note + "\n")
        self.write_suite("0.20.1")
        (delivery / "mobile.js").rename(delivery / "desktop.js")
        with self.assertRaisesRegex(SystemExit, "Viewer update"):
            suite.candidate(old, self.commit())
        changelog.write_text(changelog.read_text().replace("Acceptance:", note + "\n\nAcceptance:", 1))
        head = self.commit()
        self.assertIn(note, suite.candidate(old, head).notes)
        entry = Path("skills/clny-update-viewer/SKILL.md")
        self.assertIn("0.20.1", suite.file_at(suite.package_tree(head), f"plugins/clny/{entry}"))
        entry.unlink()
        with self.assertRaisesRegex(SystemExit, "update-viewer"):
            suite.candidate(old, self.commit())

    def test_viewer_dependency_and_copy_list_changes_need_notice_but_docs_do_not(self):
        self.write_suite("1.1.0")
        delivery = Path("skills/clny-deliver-outcome")
        (delivery / "mobile.md").touch()
        self.assertEqual(suite.candidate(self.base, self.commit()).version, "1.1.0")
        (delivery / "recover.py").touch()
        with self.assertRaisesRegex(SystemExit, "Viewer update"):
            suite.candidate(self.base, self.commit())
        (delivery / "recover.py").unlink()
        (delivery / "mobile_service.py").write_text('FILES = ("new.js",)')
        with self.assertRaisesRegex(SystemExit, "Viewer update"):
            suite.candidate(self.base, self.commit())

    def test_housekeeping_then_unversioned_asset(self):
        Path("README.md").touch()
        self.assertIsNone(suite.candidate(self.base, self.commit()))
        asset = Path("skills/clny-find-requirements/asset")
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
        Path("skills/clny-find-requirements/second-change").touch()
        with self.assertRaisesRegex(SystemExit, "newer"):
            suite.candidate(previous, self.commit())

    def test_rebase_merge_validates_final_reviewed_version(self):
        Path("skills/clny-find-requirements/new-guide").touch()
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
        real_run = suite.run
        with patch.object(suite, "run") as invoke:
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


class LocalCoverageTests(unittest.TestCase):
    def test_local_discovery_keeps_platform_and_optional_checks(self):
        with patch.object(check_suite, "run_checks") as checks, \
                patch("sys.argv", ["check_suite"]), patch("builtins.print"):
            check_suite.main()
        names = [args[-1] for args in checks.call_args.args[0]]
        for name in ("test_boundary_surface.py", "test_brood_driver.py",
                     "test_mobile_registry.py", "test_mobile_service.py"):
            self.assertEqual(names.count(name), 1, name)
        self.assertNotIn("test_integration.py", names)


class CandidateTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        self.folder = root / "evals/foreman"
        self.folder.mkdir(parents=True)
        override = patch.object(check_suite, "ROOT", root)
        override.start()
        self.addCleanup(override.stop)

    def test_parallel_modules_run_once_and_propagate_failure(self):
        for name, outcome in [("test_one", "pass"), ("testTwo", "self.fail()")]:
            (self.folder / f"{name}.py").write_text(
                "import unittest, os\n"
                "class Example(unittest.TestCase):\n"
                "    def test_example(self):\n"
                "        self.assertNotIn('CLNY_PUBLISH_URL', os.environ)\n"
                f"        with open('{name}', 'a') as f: f.write('ran')\n"
                f"        {outcome}\n"
            )
        with patch.dict(os.environ, CLNY_PUBLISH_URL="fixture"), patch("sys.stderr") as report:
            with self.assertRaises(subprocess.CalledProcessError):
                check_suite.run_checks(check_suite.test_commands(self.folder, ci=False))
        self.assertIn("testTwo.py", str(report.write.call_args_list))
        for marker in ("test_one", "testTwo"):
            self.assertEqual((self.folder.parents[1] / marker).read_text(), "ran")

    def test_package_keeps_recursive_discovery(self):
        (self.folder / "test_flat.py").touch()
        package = self.folder / "nested"
        package.mkdir()
        (package / "__init__.py").touch()
        self.assertEqual(list(check_suite.test_commands(self.folder, ci=True)),
                         [("-m", "unittest", "discover", "-s", self.folder)])

    def test_new_modules_run_locally_and_ci_includes_slow_modules(self):
        slow = self.folder / "test_slow.py"
        slow.touch()
        (self.folder / "test_new.py").touch()
        with patch.object(check_suite, "CI_ONLY", {slow}), patch.object(check_suite, "run") as run:
            check_suite.run_checks(check_suite.test_commands(self.folder, ci=False))
            self.assertEqual([c.args[-1] for c in run.call_args_list], ["test_new.py"])
            run.reset_mock()
            check_suite.run_checks(check_suite.test_commands(self.folder, ci=True))
            self.assertCountEqual([c.args[-1] for c in run.call_args_list],
                                  ["test_new.py", "test_slow.py"])
