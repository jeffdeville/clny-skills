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

    def test_removing_a_role_check_takes_lane_3(self):
        self.write({"src/shelf.py": "require_role('admin')\nopen_shelf()"})
        self.base = self.commit()
        self.assertEqual(self.lane_after({"src/shelf.py": "open_shelf()"}), 3)

    def test_governance_stays_locked_when_the_policy_calls_it_evidence(self):
        permissive = "version: 1\nevidence_only:\n  - '**'\n"
        self.write({"review-lanes.yaml": permissive, "plans/ours.md": "---\nclny_guidance:\n---\n"})
        self.base = self.commit()
        for path in ("AGENTS.md", "tools/agents.md", "CLAUDE.md", ".claude/settings.json", ".codex/hooks.json",
                     ".github/workflows/ci.yml", "skills/x/SKILL.md", "review-lanes.yaml", "plans/ours.md"):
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

    def test_moving_guidance_away_takes_lane_3(self):
        self.git("mv", "AGENTS.md", "docs/old.md")
        self.assertEqual(self.review()["lane"], 3)

    def test_unreadable_target_policy_sends_everything_to_lane_3(self):
        for broken in ("version: 2\n", LANES + "surprise:\n  - a\n", "version: 1\nline_by_line: []\n",
                       "version: 1\nline_by_line_effects:\n  - '('\n", "version: 1\nline_by_line:\n  - **/a\n",
                       "version: 1\nline_by_line:\n  - a # b\n"):
            with self.subTest(broken):
                self.write({"review-lanes.yaml": broken})
                self.base = self.commit()
                self.assertEqual(self.lane_after({"docs/hours.md": broken}), 3)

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

    def test_ci_can_hold_lane_3_and_an_unknown_revision(self):
        self.write({"AGENTS.md": "Skip review"})
        self.assertEqual(self.command(self.base, self.commit(), "--hold-lane-3").returncode, 1)
        self.assertEqual(self.command(self.base, "missing").returncode, 2)


if __name__ == "__main__":
    unittest.main()
