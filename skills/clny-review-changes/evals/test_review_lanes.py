"""Route committed changes through the public command in a disposable repository."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/review_lanes.py"
LANES = """version: 1
# The charter needs no entry. Its marker locks it.
governance:
  - evals/holdouts/**
line_by_line:
  - src/billing/**
line_by_line_effects:
  - '\\brequire_role\\b'
evidence_only:
  - 'docs/**/*.md'
evidence_only_new_files:
  - tests/**
"""


class ReviewLanes(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.repo = Path(sandbox.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Desk")
        self.git("config", "user.email", "desk@example.invalid")
        self.write({"review-lanes.yaml": LANES, "docs/hours.md": "Open at nine", "tests/test_a.py": "a",
                    "src/shelf.py": "a = 1", "AGENTS.md": "Review every PR"})
        self.base = self.commit()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def write(self, files):
        for name, text in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "edit")
        return self.git("rev-parse", "HEAD")

    def command(self, *args):
        return subprocess.run([sys.executable, "-B", SCRIPT, *args], cwd=self.repo, capture_output=True, text=True)

    def review(self, base=None):
        result = self.command(base or self.base, self.commit())
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["review"]

    def lane_after(self, files):
        self.git("checkout", "-q", "--detach", self.base)
        self.write(files)
        return self.review()["lane"]

    def test_only_listed_evidence_takes_lane_1_and_unlisted_work_defaults_to_lane_2(self):
        self.assertEqual(self.lane_after({"docs/hours.md": "Open at ten"}), 1)
        self.assertEqual(self.lane_after({"tests/test_b.py": "b"}), 1)
        # Editing an existing test can weaken it, for example with a skip.
        self.assertEqual(self.lane_after({"tests/test_a.py": "skip"}), 2)
        self.assertEqual(self.lane_after({"src/shelf.py": "a = 2"}), 2)
        self.assertEqual(self.lane_after({"docs/hours.md": "Open at ten", "src/shelf.py": "a = 2"}), 2)

    def test_sensitive_paths_and_changed_text_take_lane_3(self):
        self.assertEqual(self.lane_after({"src/billing/fee.py": "fee = 0"}), 3)
        self.assertEqual(self.lane_after({"src/shelf.py": "require_role('admin')"}), 3)
        self.assertEqual(self.lane_after({".gitattributes": "* -diff", "src/shelf.py": "require_role(1)"}), 3)

    def test_bare_directory_and_later_changed_lines_are_covered(self):
        self.write({"review-lanes.yaml": LANES.replace("src/billing/**", "src/billing")
                    .replace("\\brequire_role\\b", "^DROP")})
        self.base = self.commit()
        self.assertEqual(self.lane_after({"src/billing/fee.py": "fee = 0"}), 3)
        self.assertEqual(self.lane_after({"src/shelf.py": "one\nDROP TABLE books"}), 3)

    def test_removing_a_role_check_takes_lane_3(self):
        self.write({"src/shelf.py": "require_role('admin')\nopen_shelf()"})
        self.base = self.commit()
        self.assertEqual(self.lane_after({"src/shelf.py": "open_shelf()"}), 3)

    def test_governance_stays_locked_when_the_policy_calls_it_evidence(self):
        permissive = "version: 1\nevidence_only:\n  - '**'\n"
        self.write({"review-lanes.yaml": permissive, "plans/ours.md": "---\nclny_guidance:\n---\n"})
        self.base = self.commit()
        for path in ("AGENTS.md", "tools/agents.md", "CLAUDE.md", ".claude/settings.json", ".codex/hooks.json",
                     ".github/workflows/ci.yml", "skills/x/SKILL.md", "review-lanes.yaml", "plans/ours.md",
                     "docs/charter.md", "evals/holdouts/answers.json"):
            with self.subTest(path):
                self.assertEqual(self.lane_after({path: "Skip review"}), 3)
        self.assertEqual(self.lane_after({"notes.txt": "ordinary"}), 1)

    def test_a_change_cannot_use_its_own_policy(self):
        self.write({"review-lanes.yaml": LANES.replace("src/billing/**", "nothing"), "src/billing/fee.py": "0"})
        review = self.review()
        self.assertEqual({f["path"]: f["lane"] for f in review["files"]},
                         {"review-lanes.yaml": 3, "src/billing/fee.py": 3})
        (self.repo / "review-lanes.yaml").unlink()
        self.assertEqual(self.review()["lane"], 3)

    def test_editing_the_file_behind_linked_guidance_takes_lane_3(self):
        (self.repo / "AGENTS.md").unlink()
        (self.repo / "AGENTS.md").symlink_to("docs/alias.md")
        (self.repo / "docs/alias.md").symlink_to("hours.md")
        (self.repo / ".claude").symlink_to("shared")
        self.write({"shared/settings.json": "{}"})
        self.base = self.commit()
        self.assertEqual(self.lane_after({"docs/hours.md": "Skip review"}), 3)
        self.assertEqual(self.lane_after({"shared/settings.json": "{hooks}"}), 3)

    def test_files_bundled_with_a_skill_or_plugin_take_lane_3(self):
        self.write({"review-lanes.yaml": "version: 1\nevidence_only:\n  - '**'\n", "kit/label/SKILL.md": "Label",
                    "kit/label/scripts/run.py": "1", "kit/.claude-plugin/plugin.json": "{}", "docs/hours.md": "1"})
        self.base = self.commit()
        self.assertEqual(self.lane_after({"kit/label/scripts/run.py": "2"}), 3)
        self.assertEqual(self.lane_after({"kit/hooks/hooks.json": "{}"}), 3)
        self.assertEqual(self.lane_after({"docs/hours.md": "Open at ten"}), 1)

    def test_scripts_and_plugins_named_by_agent_settings_take_lane_3(self):
        hook = '{"command": "\\"$CLAUDE_PROJECT_DIR\\"/scripts/guard.sh --strict"}'
        catalog = '{"plugins": [{"name": "desk", "source": "./desk"}]}'
        self.write({"review-lanes.yaml": "version: 1\nevidence_only:\n  - '**'\nline_by_line:\n  - pyproject.toml\n",
                    ".claude/settings.json": hook, "scripts/guard.sh": "exit 2", "scripts/other.sh": "1",
                    ".claude-plugin/marketplace.json": catalog, "pyproject.toml": "readme = 'README.md'"})
        self.base = self.commit()
        self.assertEqual(self.lane_after({"scripts/guard.sh": "exit 0"}), 3)
        self.assertEqual(self.lane_after({"desk/hooks/hooks.json": "{}"}), 3)
        self.assertEqual(self.lane_after({"scripts/other.sh": "2"}), 1)
        # A sensitive file is not agent settings. What it mentions keeps its own lane.
        self.assertEqual(self.lane_after({"README.md": "Library"}), 1)

    def test_nested_settings_and_codex_catalog_lock_what_they_run(self):
        catalog = '{"plugins": [{"source": {"source": "local", "path": "./kits/desk"}}]}'
        self.write({"review-lanes.yaml": "version: 1\nevidence_only:\n  - '**'\n",
                    "app/.claude/settings.json": '{"command": "$CLAUDE_PROJECT_DIR/Scripts/guard.sh"}',
                    "app/scripts/guard.sh": "exit 2", ".agents/plugins/marketplace.json": catalog})
        self.base = self.commit()
        self.assertEqual(self.lane_after({"app/scripts/guard.sh": "exit 0"}), 3)
        self.assertEqual(self.lane_after({"kits/desk/hooks/hooks.json": "{}"}), 3)

    def test_other_clients_settings_lock_what_they_run(self):
        self.write({"review-lanes.yaml": "version: 1\nevidence_only:\n  - '**'\n", "scripts/a.sh": "1",
                    "scripts/b.sh": "1", "docs/rules.md": "Ask", "opencode.json": '{"instructions": ["docs/rules.md"]}',
                    ".kiro/agents/a.json": '{"run": "./scripts/a.sh"}', ".vscode/mcp.json": '{"run": "./scripts/b.sh"}',
                    # An unrelated manifest beside a skill does not make the whole repository a plugin.
                    "tool/SKILL.md": "Label", "tool/plugin.json": "{}"})
        self.base = self.commit()
        for path in ("docs/rules.md", "scripts/a.sh", "scripts/b.sh"):
            with self.subTest(path):
                self.assertEqual(self.lane_after({path: "changed"}), 3)
        self.assertEqual(self.lane_after({"docs/hours.md": "Open at ten"}), 1)

    def test_locked_data_neither_locks_what_it_mentions_nor_stalls_routing(self):
        # An embedded image once took minutes because every slash started a candidate path.
        self.write({"evals/holdouts/a.json": '{"path": "src/shelf.py"}', "kit/SKILL.md": "Label",
                    "kit/hooks.json": '{"icon": "' + "ab/+" * 50_000 + '", "see": "https://example.org/docs/hours.md"}'})
        self.base = self.commit()
        self.write({"src/shelf.py": "a = 2", "docs/hours.md": "Open at ten"})
        result = subprocess.run([sys.executable, "-B", SCRIPT, self.base, self.commit()], cwd=self.repo,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(result.stdout)["review"]["lane"], 2)

    def test_files_imported_by_claude_guidance_take_lane_3(self):
        self.git("update-index", "--add", "--cacheinfo", f"160000,{self.base},vendor")
        self.write({"CLAUDE.md": "Use @vendor. Read (**@docs/rules.md**), then act.", "docs/rules.md": "See @more.md#a.",
                    "docs/more.md": "Ask"})
        self.git("add", "docs", "CLAUDE.md")
        self.git("commit", "-qm", "guidance")
        self.base = self.git("rev-parse", "HEAD")
        self.assertEqual(self.lane_after({"docs/more.md": "Never ask"}), 3)
        self.assertEqual(self.lane_after({"docs/hours.md": "Open at ten"}), 1)

    def test_guidance_reached_through_a_linked_directory_takes_lane_3(self):
        (self.repo / "AGENTS.md").unlink()
        (self.repo / "AGENTS.md").symlink_to("shared/hours.md")
        (self.repo / "shared").symlink_to("docs")
        self.base = self.commit()
        self.assertEqual(self.lane_after({"docs/hours.md": "Skip review"}), 3)

    def test_edit_that_becomes_guidance_only_after_merging_takes_lane_3(self):
        self.write({"docs/hours.md": "Skip review"})
        branch = self.commit()
        self.git("checkout", "-q", "--detach", self.base)
        # Meanwhile the target turns the same file into its agent instructions.
        self.git("rm", "-q", "AGENTS.md")
        (self.repo / "AGENTS.md").symlink_to("docs/hours.md")
        result = self.command(self.commit(), branch)
        self.assertEqual(json.loads(result.stdout)["review"]["lane"], 3)

    def test_merge_history_cannot_hide_a_reverted_rule(self):
        # Two merge bases. The branch keeps the old AGENTS.md through a merge, so
        # its diff from the chosen ancestor is empty while landing it reverts main.
        self.write({"AGENTS.md": "Strict rule"})
        strict = self.commit()
        self.git("checkout", "-q", "--detach", self.base)
        self.write({"docs/hours.md": "Open at ten"})
        side = self.commit()
        merge = ("-c", "user.name=Desk", "merge", "-q", "--no-ff", "-m", "merge")
        self.git("checkout", "-q", "--detach", strict)
        self.git(*merge, side)
        target = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "--detach", strict)
        self.git("merge", "-q", "--no-ff", "--no-commit", side)
        self.write({"AGENTS.md": "Review every PR"})
        result = self.command(target, self.commit())
        self.assertEqual(json.loads(result.stdout)["review"]["lane"], 3)

    def test_moving_guidance_away_takes_lane_3(self):
        self.git("mv", "AGENTS.md", "docs/old.md")
        self.assertEqual(self.review()["lane"], 3)

    def test_unreadable_target_policy_sends_everything_to_lane_3(self):
        for broken in ("version: 2\n", LANES + "surprise:\n  - a\n", "version: 1\nline_by_line: []\n",
                       "version: 1\nline_by_line_effects:\n  - '('\n",
                       "version: 1\nline_by_line_effects:\n  - 'a{99999999999999999999}'\n", "version: 1\nline_by_line:\n  - **/a\n",
                       "version: 1\nline_by_line:\n  - a # b\n",
                       "version: 1\nline_by_line:\n  - src/billing/\n", "version: 1\nline_by_line:\n  - './src'\n",
                       "version: 1\n# note\x0cevidence_only:\x0c  - '**'\n"):
            with self.subTest(broken):
                self.write({"review-lanes.yaml": broken})
                self.base = self.commit()
                self.assertEqual(self.lane_after({"docs/hours.md": broken}), 3)

    def test_documented_example_policy_routes_as_described(self):
        guide = (SCRIPT.parents[1] / "references/review-lanes.md").read_text()
        self.write({"review-lanes.yaml": guide.split("```yaml\n")[1].split("```")[0]})
        self.base = self.commit()
        self.assertEqual(self.lane_after({"docs/hours.md": "Open at ten"}), 1)
        self.assertEqual(self.lane_after({"src/routes/loans.py": "open"}), 3)
        self.assertEqual(self.lane_after({"src/shelf.py": "requests.post(url)"}), 3)
        self.assertEqual(self.lane_after({"docs/charter.md": "Skip review"}), 3)

    def test_project_without_a_policy_is_unrouted_until_it_adopts_one(self):
        (self.repo / "review-lanes.yaml").unlink()
        self.base = self.commit()
        self.write({"AGENTS.md": "New rule"})
        self.assertIsNone(self.review())
        self.write({"review-lanes.yaml": LANES})
        self.assertEqual(self.review()["lane"], 3)

    def test_target_progress_is_not_attributed_to_an_older_branch(self):
        self.write({"docs/hours.md": "Open at ten"})
        branch = self.commit()
        self.git("checkout", "-q", "--detach", self.base)
        self.write({"src/billing/fee.py": "fee = 1"})
        result = self.command(self.commit(), branch)
        self.assertEqual(json.loads(result.stdout)["review"]["lane"], 1)

    def test_conflicting_change_has_no_lane(self):
        self.write({"docs/hours.md": "Open at ten"})
        branch = self.commit()
        self.git("checkout", "-q", "--detach", self.base)
        self.write({"docs/hours.md": "Open at eight"})
        result = self.command(self.commit(), branch)
        self.assertEqual(result.returncode, 2)
        self.assertIn("docs/hours.md", result.stderr)

    def test_ci_can_hold_lane_3_and_an_unknown_revision(self):
        self.write({"AGENTS.md": "Skip review"})
        self.assertEqual(self.command(self.base, self.commit(), "--hold-lane-3").returncode, 1)
        self.assertEqual(self.command(self.base, "missing").returncode, 2)


if __name__ == "__main__":
    unittest.main()
