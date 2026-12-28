"""Regression tests for isolated guardrail fault-mutation calibration."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "calibrate_guardrails.py"
SPEC = importlib.util.spec_from_file_location("calibrate_guardrails", SCRIPT)
CALIBRATE = importlib.util.module_from_spec(SPEC)
sys.modules["calibrate_guardrails"] = CALIBRATE
SPEC.loader.exec_module(CALIBRATE)


def git_env() -> dict[str, str]:
    return CALIBRATE.isolated_git_env(
        {
            "GIT_AUTHOR_NAME": "Fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_NAME": "Fixture",
            "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        }
    )


def init_sample_repo(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "subdir").mkdir()
    (root / "subdir" / "extra.txt").write_text("keep\n", encoding="utf-8")
    (root / "app.py").write_text(
        "def require_admin(role):\n"
        "    if role != 'admin':\n"
        "        raise PermissionError('admin required')\n"
        "    return True\n\n"
        "def helper_one():\n"
        "    return 'dup'\n\n"
        "def helper_two():\n"
        "    return 'dup'\n",
        encoding="utf-8",
    )
    (root / "config.json").write_text('{"matcher": "Read", "enabled": true}\n', encoding="utf-8")
    (root / "check_app.py").write_text(
        "import sys\n"
        "import app\n"
        "try:\n"
        "    app.require_admin('member')\n"
        "    print('GUARDRAIL FAILED: member allowed', file=sys.stderr)\n"
        "    for i in range(20):\n"
        "        print(f'trailing summary line {i}')\n"
        "    raise SystemExit(1)\n"
        "except PermissionError:\n"
        "    print('OK: admin check enforced')\n",
        encoding="utf-8",
    )
    (root / "check_always_green.py").write_text("print('always green')\n", encoding="utf-8")
    (root / "check_noisy.py").write_text("import sys\nprint('baseline broken', file=sys.stderr)\nraise SystemExit(1)\n", encoding="utf-8")
    (root / "check_slow.py").write_text("import time\ntime.sleep(2)\nprint('finished slowly')\n", encoding="utf-8")
    (root / "check_notes_side_effect.py").write_text(
        "import subprocess\n"
        "subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'notes', '--ref', 'refs/notes/clny-review', 'add', '-f', '-m', 'PASS', 'HEAD'], check=True)\n"
        "print('note written')\n",
        encoding="utf-8",
    )
    (root / "check_commit_msg.py").write_text(
        "import subprocess\n"
        "msg = subprocess.check_output(['git', 'log', '-1', '--pretty=%s'], text=True).strip()\n"
        "if 'BAD' in msg:\n"
        "    print('COMMIT GUARDRAIL: forbidden marker', file=sys.stderr)\n"
        "    raise SystemExit(1)\n"
        "print('commit message clean')\n",
        encoding="utf-8",
    )
    env = git_env()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, env=env, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, env=env, check=True)
    subprocess.run(["git", "commit", "-qm", "initial fixture"], cwd=root, env=env, check=True)
    return root


class TestCalibrateGuardrails(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = init_sample_repo(self.root / "repo")

    def write_spec(self, guardrails: list[dict], filename: str = "spec.json") -> Path:
        path = self.root / filename
        path.write_text(json.dumps({"repository": "sample", "guardrails": guardrails}, indent=2), encoding="utf-8")
        return path

    def test_all_seven_verdicts_and_full_output_diagnostic_matching(self):
        # check_app.py emits 20 trailing lines after the real error to verify full-output diagnostic matching.
        spec = self.write_spec(
            [
                {
                    "id": "calibrated-with-trailing-noise",
                    "category": "auth",
                    "rule": "require_admin rejects member",
                    "kind": "automated",
                    "check": ["{python}", "check_app.py"],
                    "expected_diagnostic": "GUARDRAIL FAILED: member allowed",
                    "mutation": {
                        "type": "replace_once",
                        "path": "app.py",
                        "old": "if role != 'admin':\n        raise PermissionError('admin required')",
                        "new": "if False:\n        raise PermissionError('admin required')",
                    },
                },
                {
                    "id": "silent-miss-check",
                    "category": "hook",
                    "rule": "config matcher must remain Read",
                    "kind": "automated",
                    "check": ["{python}", "check_always_green.py"],
                    "expected_diagnostic": "matcher",
                    "mutation": {
                        "type": "json_set",
                        "path": "config.json",
                        "pointer": "matcher",
                        "value": "NeverMatches",
                    },
                },
                {
                    "id": "noisy-baseline",
                    "category": "ci",
                    "rule": "broken baseline check",
                    "kind": "automated",
                    "check": ["{python}", "check_noisy.py"],
                    "mutation": {"type": "append_line", "path": "app.py", "line": "# noop"},
                },
                {
                    "id": "prose-only-rule",
                    "category": "prose",
                    "rule": "Never log secrets",
                    "kind": "prose_only",
                    "rationale": "No automated check exists.",
                },
                {
                    "id": "stale-missing-anchor",
                    "category": "auth",
                    "rule": "missing anchor after refactor",
                    "kind": "automated",
                    "check": ["{python}", "check_app.py"],
                    "mutation": {
                        "type": "replace_once",
                        "path": "app.py",
                        "old": "nonexistent_symbol()",
                        "new": "other()",
                    },
                },
                {
                    "id": "unactionable-syntax-crash",
                    "category": "auth",
                    "rule": "syntax crash must not count as calibrated",
                    "kind": "automated",
                    "check": ["{python}", "check_app.py"],
                    "expected_diagnostic": "GUARDRAIL FAILED: member allowed",
                    "mutation": {"type": "append_line", "path": "app.py", "line": "def broken(:"},
                },
                {
                    "id": "blocked-missing-binary",
                    "category": "ci",
                    "rule": "missing tool binary",
                    "kind": "automated",
                    "check": ["nonexistent-clny-binary-xyz"],
                    "mutation": {"type": "append_line", "path": "app.py", "line": "# x"},
                },
                {
                    "id": "blocked-timeout",
                    "category": "ci",
                    "rule": "slow check times out cleanly",
                    "kind": "automated",
                    "check": ["{python}", "check_slow.py"],
                    "timeout_seconds": 1,
                    "mutation": {"type": "append_line", "path": "app.py", "line": "# x"},
                },
            ]
        )
        receipt = CALIBRATE.run_drill(self.repo, spec)
        verdicts = {r["id"]: r["verdict"] for r in receipt["results"]}
        self.assertEqual(receipt["source_invariance"], "CLEAN")
        self.assertEqual(verdicts["calibrated-with-trailing-noise"], CALIBRATE.VERDICT_CALIBRATED)
        calibrated_row = next(r for r in receipt["results"] if r["id"] == "calibrated-with-trailing-noise")
        self.assertIn("GUARDRAIL FAILED: member allowed", calibrated_row["diagnostic"])
        self.assertLessEqual(len(calibrated_row["diagnostic"]), CALIBRATE.DIAGNOSTIC_LIMIT)
        self.assertEqual(verdicts["silent-miss-check"], CALIBRATE.VERDICT_SILENT_MISS)
        self.assertEqual(verdicts["noisy-baseline"], CALIBRATE.VERDICT_NOISY)
        self.assertEqual(verdicts["prose-only-rule"], CALIBRATE.VERDICT_PROSE_ONLY)
        self.assertEqual(verdicts["stale-missing-anchor"], CALIBRATE.VERDICT_STALE)
        self.assertEqual(verdicts["unactionable-syntax-crash"], CALIBRATE.VERDICT_UNACTIONABLE)
        self.assertEqual(verdicts["blocked-missing-binary"], CALIBRATE.VERDICT_BLOCKED)
        self.assertEqual(verdicts["blocked-timeout"], CALIBRATE.VERDICT_BLOCKED)

    def test_ambiguous_replace_once_is_rejected_as_stale_unless_opted_in(self):
        spec = self.write_spec(
            [
                {
                    "id": "ambiguous-default",
                    "rule": "reject duplicate anchor",
                    "kind": "automated",
                    "check": ["{python}", "check_always_green.py"],
                    "mutation": {
                        "type": "replace_once",
                        "path": "app.py",
                        "old": "return 'dup'",
                        "new": "return 'changed'",
                    },
                },
                {
                    "id": "ambiguous-explicit-opt-in",
                    "rule": "allow_multiple permits first match",
                    "kind": "automated",
                    "check": ["{python}", "check_always_green.py"],
                    "mutation": {
                        "type": "replace_once",
                        "path": "app.py",
                        "old": "return 'dup'",
                        "new": "return 'changed'",
                        "allow_multiple": True,
                    },
                },
            ]
        )
        receipt = CALIBRATE.run_drill(self.repo, spec)
        verdicts = {r["id"]: r["verdict"] for r in receipt["results"]}
        self.assertEqual(verdicts["ambiguous-default"], CALIBRATE.VERDICT_STALE)
        self.assertEqual(verdicts["ambiguous-explicit-opt-in"], CALIBRATE.VERDICT_SILENT_MISS)

    def test_all_semantic_mutators_and_error_classification(self):
        spec = self.write_spec(
            [
                {
                    "id": "regex-and-multi",
                    "rule": "regex replace, delete_lines_matching, json_delete, remove_file in multi",
                    "kind": "automated",
                    "check": ["{python}", "check_always_green.py"],
                    "mutation": {
                        "type": "multi",
                        "steps": [
                            {
                                "type": "replace_once",
                                "path": "app.py",
                                "regex": True,
                                "old": r"role != 'admin'",
                                "new": "False",
                            },
                            {
                                "type": "delete_lines_matching",
                                "path": "app.py",
                                "pattern": r"def helper_two",
                            },
                            {
                                "type": "json_delete",
                                "path": "config.json",
                                "pointer": "enabled",
                            },
                            {
                                "type": "remove_file",
                                "path": "subdir/extra.txt",
                            },
                        ],
                    },
                },
                {
                    "id": "remove-directory-is-stale",
                    "rule": "remove_file on a directory reports MUTATION STALE cleanly",
                    "kind": "automated",
                    "check": ["{python}", "check_always_green.py"],
                    "mutation": {"type": "remove_file", "path": "subdir"},
                },
                {
                    "id": "bad-regex-is-stale",
                    "rule": "invalid regex in mutation reports MUTATION STALE cleanly",
                    "kind": "automated",
                    "check": ["{python}", "check_always_green.py"],
                    "mutation": {
                        "type": "delete_lines_matching",
                        "path": "app.py",
                        "pattern": "[unclosed",
                    },
                },
            ]
        )
        receipt = CALIBRATE.run_drill(self.repo, spec)
        verdicts = {r["id"]: r["verdict"] for r in receipt["results"]}
        self.assertEqual(verdicts["regex-and-multi"], CALIBRATE.VERDICT_SILENT_MISS)
        self.assertEqual(verdicts["remove-directory-is-stale"], CALIBRATE.VERDICT_STALE)
        self.assertEqual(verdicts["bad-regex-is-stale"], CALIBRATE.VERDICT_STALE)
        md = CALIBRATE.format_markdown_receipt(receipt)
        self.assertNotIn("0 -> None", md)
        self.assertIn("`0 -> n/a`", md)

    def test_timeout_seconds_is_part_of_clean_control_cache_key(self):
        spec = self.write_spec(
            [
                {
                    "id": "short-timeout",
                    "rule": "1s timeout blocks slow check",
                    "kind": "automated",
                    "check": ["{python}", "check_slow.py"],
                    "timeout_seconds": 1,
                    "mutation": {"type": "append_line", "path": "app.py", "line": "# a"},
                },
                {
                    "id": "long-timeout",
                    "rule": "10s timeout lets same slow check pass control",
                    "kind": "automated",
                    "check": ["{python}", "check_slow.py"],
                    "timeout_seconds": 10,
                    "mutation": {"type": "append_line", "path": "app.py", "line": "# b"},
                },
            ]
        )
        receipt = CALIBRATE.run_drill(self.repo, spec)
        verdicts = {r["id"]: r["verdict"] for r in receipt["results"]}
        self.assertEqual(verdicts["short-timeout"], CALIBRATE.VERDICT_BLOCKED)
        self.assertEqual(verdicts["long-timeout"], CALIBRATE.VERDICT_SILENT_MISS)

    def test_path_traversal_and_subdirectory_repo_are_rejected(self):
        outside = self.root / "outside.txt"
        outside.write_text("untouched\n", encoding="utf-8")
        spec = self.write_spec(
            [
                {
                    "id": "escape-attempt",
                    "rule": "mutation cannot escape clone",
                    "kind": "automated",
                    "check": ["{python}", "check_always_green.py"],
                    "mutation": {"type": "write_file", "path": "../outside.txt", "content": "pwned\n"},
                }
            ]
        )
        receipt = CALIBRATE.run_drill(self.repo, spec)
        self.assertEqual(receipt["results"][0]["verdict"], CALIBRATE.VERDICT_STALE)
        self.assertEqual(outside.read_text(encoding="utf-8"), "untouched\n")
        with self.assertRaisesRegex(ValueError, "repository root"):
            CALIBRATE.run_drill(self.repo / "subdir", spec)

    def test_control_check_control_mutation_and_git_notes_isolation(self):
        spec = self.write_spec(
            [
                {
                    "id": "commit-range-with-control-mutation",
                    "rule": "commit message check passes clean commit and fails BAD commit",
                    "kind": "automated",
                    "check": ["{python}", "check_commit_msg.py"],
                    "expected_diagnostic": "COMMIT GUARDRAIL: forbidden marker",
                    "control_mutation": {
                        "type": "append_line",
                        "path": "app.py",
                        "line": "# clean control commit",
                        "commit_message": "GOOD baseline commit",
                    },
                    "mutation": {
                        "type": "append_line",
                        "path": "app.py",
                        "line": "# bad commit",
                        "commit_message": "BAD fault commit",
                    },
                },
                {
                    "id": "explicit-control-check",
                    "rule": "control_check runs separately from fault check",
                    "kind": "automated",
                    "control_check": ["{python}", "check_always_green.py"],
                    "check": ["{python}", "check_noisy.py"],
                    "expected_diagnostic": "baseline broken",
                    "mutation": {"type": "append_line", "path": "app.py", "line": "# fault"},
                },
                {
                    "id": "notes-isolation",
                    "rule": "git notes written during check stay isolated from source repo",
                    "kind": "automated",
                    "check": ["{python}", "check_notes_side_effect.py"],
                    "mutation": {"type": "append_line", "path": "app.py", "line": "# note test"},
                },
            ]
        )
        receipt = CALIBRATE.run_drill(self.repo, spec)
        self.assertEqual(receipt["source_invariance"], "CLEAN")
        verdicts = {r["id"]: r["verdict"] for r in receipt["results"]}
        self.assertEqual(verdicts["commit-range-with-control-mutation"], CALIBRATE.VERDICT_CALIBRATED)
        self.assertEqual(verdicts["explicit-control-check"], CALIBRATE.VERDICT_CALIBRATED)
        self.assertEqual(verdicts["notes-isolation"], CALIBRATE.VERDICT_SILENT_MISS)
        notes = CALIBRATE.git_output(self.repo, "for-each-ref", "refs/notes")
        self.assertEqual(notes, "")

    def test_forced_shallow_fallback_strips_hooks_and_refuses_linked_worktree(self):
        shallow = self.root / "shallow-repo"
        subprocess.run(
            ["git", "clone", "--depth", "1", "--quiet", self.repo.as_uri(), str(shallow)],
            env=git_env(),
            check=True,
        )
        # Plant a failing pre-commit hook in the shallow source to verify fallback strips hooks.
        hook = shallow / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        rev = CALIBRATE.git_output(shallow, "rev-parse", "HEAD")

        real_run = subprocess.run

        def fail_git_clone(cmd, *args, **kwargs):
            if isinstance(cmd, list) and cmd[:2] == ["git", "clone"]:
                return subprocess.CompletedProcess(cmd, 128, "", "fatal: simulated shallow clone rejection")
            return real_run(cmd, *args, **kwargs)

        dest = self.root / "fallback-dest"
        with patch.object(CALIBRATE.subprocess, "run", side_effect=fail_git_clone):
            CALIBRATE.clone_isolated(shallow, rev, dest)
        self.assertFalse((dest / ".git" / "hooks").exists())
        self.assertEqual(CALIBRATE.git_output(dest, "rev-parse", "--abbrev-ref", "HEAD"), "HEAD")

        # Create a linked worktree (.git is a pointer file) and verify fallback refuses to copy it.
        linked = self.root / "linked-wt"
        subprocess.run(["git", "-C", str(self.repo), "worktree", "add", "--detach", "--quiet", str(linked)], env=git_env(), check=True)
        self.addCleanup(
            lambda: subprocess.run(
                ["git", "-C", str(self.repo), "worktree", "remove", "--force", str(linked)],
                env=git_env(),
                check=False,
            )
        )
        with patch.object(CALIBRATE.subprocess, "run", side_effect=fail_git_clone):
            with self.assertRaisesRegex(ValueError, "failed to create isolated clone"):
                CALIBRATE.clone_isolated(linked, CALIBRATE.git_output(linked, "rev-parse", "HEAD"), self.root / "linked-dest")

    def test_dirty_repo_refused_unless_override_enabled(self):
        (self.repo / "untracked.txt").write_text("dirty\n", encoding="utf-8")
        spec = self.write_spec([{"id": "prose-only", "rule": "dirty check", "kind": "prose_only"}])
        with self.assertRaisesRegex(ValueError, "uncommitted changes"):
            CALIBRATE.run_drill(self.repo, spec)
        receipt = CALIBRATE.run_drill(self.repo, spec, allow_dirty_head=True)
        self.assertTrue(receipt["source_dirty"])
        self.assertEqual(receipt["source_invariance"], "CLEAN")

    def test_cli_exit_codes_and_receipt_output_files(self):
        clean_spec = self.write_spec(
            [
                {
                    "id": "ok-calibrated",
                    "rule": "calibrated check",
                    "kind": "automated",
                    "check": ["{python}", "check_app.py"],
                    "expected_diagnostic": "GUARDRAIL FAILED",
                    "mutation": {
                        "type": "replace_once",
                        "path": "app.py",
                        "old": "if role != 'admin':",
                        "new": "if False:",
                    },
                }
            ],
            filename="clean.json",
        )
        blocked_spec = self.write_spec(
            [
                {
                    "id": "blocked-bin",
                    "rule": "missing binary fails under --fail-on-miss",
                    "kind": "automated",
                    "check": ["nonexistent-clny-binary-xyz"],
                    "mutation": {"type": "append_line", "path": "app.py", "line": "# x"},
                }
            ],
            filename="blocked.json",
        )
        bad_kind_spec = self.write_spec(
            [{"id": "bad", "rule": "bad kind", "kind": "prose-only"}],
            filename="bad_kind.json",
        )
        json_out = self.root / "out" / "receipt.json"
        md_out = self.root / "out" / "receipt.md"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(
                CALIBRATE.main(
                    [
                        "--repo",
                        str(self.repo),
                        "--spec",
                        str(clean_spec),
                        "--json-out",
                        str(json_out),
                        "--markdown-out",
                        str(md_out),
                        "--fail-on-miss",
                    ]
                ),
                0,
            )
            self.assertEqual(CALIBRATE.main(["--repo", str(self.repo), "--spec", str(blocked_spec), "--fail-on-miss"]), 1)
            self.assertEqual(CALIBRATE.main(["--repo", str(self.repo), "--spec", str(bad_kind_spec)]), 2)
        saved = json.loads(json_out.read_text(encoding="utf-8"))
        self.assertEqual(saved["summary"][CALIBRATE.VERDICT_CALIBRATED], 1)
        self.assertIn("# Guardrail Calibration Receipt", md_out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
