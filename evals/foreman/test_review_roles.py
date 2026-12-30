"""Exercise the public report with real Git revisions and simulated GitHub replies."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import review_roles as reader


class ProjectSelection(unittest.TestCase):
    def test_each_draft_handoff_path_selects_integrity_and_its_guide(self):
        root = Path(__file__).resolve().parents[2]
        policy = reader.decode((root / reader.POLICY).read_bytes())
        guide = "docs/engineering/draft-handoff.md"
        for path in ["scripts/draft_handoff.py", guide]:
            with self.subTest(path=path):
                selected, _, unassigned, documents = reader.brief.select_roles(policy, [path])
                self.assertIn("Review integrity", [role["role"] for role in selected])
                integrity, = [role for role in selected if role["role"] == "Review integrity"]
                self.assertEqual(integrity["matched"], [path])
                self.assertIn(guide, integrity["guides"])
                self.assertIn(guide, documents)
                self.assertEqual(unassigned, [])

    def test_review_history_selects_integrity_and_assignment_guidance(self):
        root = Path(__file__).resolve().parents[2]
        policy = reader.decode((root / reader.POLICY).read_bytes())
        guide = "docs/engineering/assignment-report.md"
        for path in ("scripts/review_history.py", guide):
            with self.subTest(path=path):
                selected, _, _, _ = reader.brief.select_roles(policy, [path])
                integrity, = [role for role in selected if role["role"] == "Review integrity"]
                self.assertIn(guide, integrity["guides"])

    def test_project_policy_pins_the_actual_repository_map(self):
        root = Path(__file__).resolve().parents[2]
        policy = reader.decode((root / reader.POLICY).read_bytes())
        map_blob = subprocess.check_output(
            ["git", "hash-object", "--", policy["map"]], cwd=root, text=True).strip()
        self.assertEqual(policy["map_blob"], map_blob)

    def test_catalog_or_packaged_release_always_selects_installation_review(self):
        root = Path(__file__).resolve().parents[2]
        policy = reader.decode((root / reader.POLICY).read_bytes())
        release = ["skills/clny-configure/SKILL.md", "skills/clny-configure/references/changelog.md",
                   "marketplace/plugins/clny/.claude-plugin/plugin.json",
                   "marketplace/plugins/clny/.codex-plugin/plugin.json"]
        for paths in [[".claude-plugin/marketplace.json"],
                      ["marketplace/.agents/plugins/marketplace.json"], release]:
            with self.subTest(paths=paths):
                selected, _, unassigned, _ = reader.brief.select_roles(policy, paths)
                self.assertEqual(unassigned, [])
                owner, = [r for r in selected if r["role"] == "Installation and release"]
                self.assertTrue(all(p in owner["matched"] for p in paths if not p.endswith("SKILL.md")))

    def test_dispatch_rules_select_their_reviewer_and_travel_with_the_brief(self):
        root = Path(__file__).resolve().parents[2]
        policy = reader.decode((root / reader.POLICY).read_bytes())
        guide = "docs/engineering/review-roles.md"
        selected, _, _, documents = reader.brief.select_roles(policy, [guide])
        integrity = [r for r in selected if r["role"] == "Review integrity"]
        self.assertEqual(len(integrity), 1)
        self.assertIn(guide, integrity[0]["guides"])
        self.assertIn(guide, documents)


class ReviewRoles(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.root = Path(work.name).resolve()
        repo = self.root / "repo"
        repo.mkdir()
        os.chdir(repo)
        self.git("init", "-q")
        self.file = self.root / "current.json"
        self.policy = Path(".clny/review-roles.json")
        self.policy.parent.mkdir()
        Path("map.md").write_text("Export guidance")
        self.policy.write_text(json.dumps({
            "repository": "demo/project", "app_id": 17, "map": "map.md",
            "map_blob": self.git("hash-object", "map.md"),
            "roles": [dict(role=role, reason="Export risk", question="Is the data complete?",
                           paths=[folder], guides=["guide.md"])
                      for role, folder in [("Data", "export/"), ("Design", "ui/")]]
        }))
        Path("guide.md").write_text("Include every row")
        base = self.commit()
        Path("export").mkdir()
        Path("export/report").write_text("report")
        self.scope = dict(repository="demo/project", number=12, target="main", base=base,
                          head=self.commit(), round=1, additional=[], criteria="a" * 64)
        self.checks = []

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Example", "-c", "user.email=test@example.invalid",
             "-c", "commit.gpgsign=false", *args], text=True).strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "Fixture")
        return self.git("rev-parse", "HEAD")

    def get(self, path):
        if path == "repos/demo/project":
            return dict(id=2, visibility="public", private=False, full_name="demo/project")
        if path == "repos/demo/project/pulls/" + str(self.scope["number"]):
            return dict(number=self.scope["number"], state="open",
                        base=dict(ref="main", sha=self.scope["base"],
                                  repo=dict(full_name="demo/project", id=2)),
                        head=dict(sha=self.scope["head"]))
        if path == "repos/demo/project/git/ref/heads/main":
            return dict(ref="refs/heads/main", object=dict(type="commit", sha=self.scope["base"]))
        self.assertIn("/check-runs?filter=all&app_id=17&per_page=100&page=", path)
        start = (int(path.split("=")[-1]) - 1) * 100
        return dict(total_count=len(self.checks), check_runs=self.checks[start:start+100])

    def invoke(self, expected, get=None):
        self.file.write_text(json.dumps(self.scope))
        output = StringIO()
        with patch.object(reader, "__file__", str(Path.cwd() / "scripts/review_roles.py")), \
                patch.object(reader, "github_get", get or self.get), redirect_stdout(output):
            self.assertEqual(reader.main([self.file, "--json"]), expected)
        return json.loads(output.getvalue())

    def invoke_command(self, expected, get=None, as_json=True):
        self.file.write_text(json.dumps(self.scope))
        output, errors = StringIO(), StringIO()
        argv = [self.file, '--json'] if as_json else [self.file]
        with patch.object(reader, '__file__', str(Path.cwd() / 'scripts/review_roles.py')), \
                patch.object(reader, 'github_get', get or self.get), \
                redirect_stdout(output), redirect_stderr(errors):
            self.assertEqual(reader.cli(argv), expected)
        if expected == 2:
            self.assertEqual(output.getvalue(), '')
            self.assertEqual(errors.getvalue(), reader.SAFE_ERROR + '\n')
            return None
        self.assertEqual(errors.getvalue(), '')
        return json.loads(output.getvalue()) if as_json else output.getvalue()

    def assert_conflict(self, reason, ids, total):
        report = self.invoke_command(1)
        row, sibling = report['roles']
        self.assertEqual(row, dict(role='Data', id=None, state='conflict',
                                  dispatch='unknown', conclusion=None, queued=None,
                                  reason=reason, check_ids=ids, check_count=total))
        self.assertEqual((sibling['state'], sibling['id'], sibling['conclusion']),
                         ('favorable', 2, 'success'))
        shown = self.invoke_command(1, as_json=False)
        self.assertIn('Data · Conflict. ' + reason, shown)
        self.assertIn('Check IDs ' + ', '.join(map(str, ids)) + f' ({total} total)', shown)
        self.assertIn('Hold and reconcile the assignment.', shown)
        self.assertIn('Independent provider · Favorable review reported.', shown)
        self.assertIn('https://github.com/demo/project/runs/2', shown)
        for output in (json.dumps(report), shown):
            self.assertNotIn('remote-private-note', output)
            self.assertNotIn('unexpected_field', output)

    def approve(self):
        report = self.invoke(1)
        self.assertEqual([r["role"] for r in report["roles"]], ["Data", "Independent provider"])
        self.assertEqual(report["brief"]["unselected"], ["Design"])
        self.checks = [dict(row["queued"], id=i, app={"id": 17},
                            status="completed", conclusion="success")
                       for i, row in enumerate(report["roles"], 1)]

    def test_expected_roles_exist_before_dispatch_and_survive_an_omission(self):
        self.approve()
        self.assertEqual([r["state"] for r in self.invoke(0)["roles"]], ["favorable"] * 2)
        self.checks.pop()
        report = self.invoke(1)
        self.assertEqual(report["roles"][1]["state"], "missing")
        self.assertEqual(report["roles"][1]["dispatch"], "unknown")
        shown = reader.summary(report)
        self.assertIn("Independent provider · No matching check", shown)
        self.assertIn("https://github.com/demo/project/runs/1", shown)
        self.assertNotIn(self.scope["criteria"], shown)

    def test_queue_request_adverse_return_and_failed_execution_differ(self):
        self.approve()
        for status, conclusion, state, dispatched in [
            ("queued", None, "queued", "unknown"),
            ("in_progress", None, "in_progress", "reported"),
            ("completed", "action_required", "changes_requested", "reported"),
            ("completed", "failure", "failure", "unknown"),
            ("completed", "timed_out", "timed_out", "unknown"),
        ]:
            with self.subTest(status=status, conclusion=conclusion):
                self.checks[0].update(status=status, conclusion=conclusion)
                role = self.invoke(1)["roles"][0]
                self.assertEqual((role["state"], role["dispatch"]), (state, dispatched))

    def test_an_older_success_cannot_fill_a_lost_retry_or_another_pr(self):
        self.approve()
        original = self.scope.copy()
        for change in [dict(round=2), dict(number=13), dict(criteria="d"*64)]:
            self.scope = dict(original, **change)
            self.assertTrue(all(row["id"] is None for row in self.invoke(1)["roles"]))

    def test_same_head_with_new_base_needs_new_evidence(self):
        self.approve()
        self.git("checkout", "-q", self.scope["base"])
        Path("export").mkdir(exist_ok=True)
        Path("export/metadata").write_text("columns")
        next_base = self.commit()
        self.git("checkout", "-q", self.scope["head"])
        self.git("merge", "-q", "--no-edit", next_base)
        self.scope["head"] = self.git("rev-parse", "HEAD")
        self.checks = []
        self.approve()
        self.invoke(0)
        self.scope["base"] = next_base
        self.assertTrue(all(row["id"] is None for row in self.invoke(1)["roles"]))

    def test_extra_reviewer_can_request_changes_and_cannot_override_policy(self):
        self.approve()
        extra = dict(role="Security", paths=["*"], reason="Access", question="Who can read?",
                     guides=["guide.md"])
        self.scope["additional"] = [extra]
        rows = self.invoke(1)["roles"]
        self.assertEqual([r["role"] for r in rows], ["Data", "Security", "Independent provider"])
        self.assertTrue(all(r["state"] == "missing" for r in rows))
        for i, row in enumerate(rows, 3):
            self.checks.append(dict(row["queued"], id=i, app={"id": 17}, status="completed",
                                    conclusion="action_required" if i == 4 else "success"))
        self.assertEqual(self.invoke(1)["roles"][1]["state"], "changes_requested")
        extra["role"] = "Data"
        with self.assertRaises(reader.brief.Invalid):
            self.invoke(0)

    def test_added_review_does_not_hide_a_policy_gap(self):
        Path("new").touch()
        self.scope["head"] = self.commit()
        self.scope["additional"] = [dict(role="Security", paths=["*"], reason="Access",
                                         question="Who can read?", guides=["guide.md"])]
        result = self.invoke(1)
        self.assertEqual(result["policy_unassigned"], ["new"])
        self.assertTrue(result["attention"])

    def test_base_map_change_since_policy_selection_raises_warning(self):
        Path("map.md").write_text("Check privacy too")
        self.scope["base"] = self.commit()
        Path("export/report").write_text("correction")
        self.scope["head"] = self.commit()
        self.approve()
        self.assertIn("Governing map pin is stale or unavailable at base.", self.invoke(1)["attention"])

    def test_review_skill_change_selects_its_instructions_and_integrity_owner(self):
        root = Path(reader.__file__).resolve().parents[1]
        self.policy.write_bytes((root / reader.POLICY).read_bytes())
        policy = reader.decode(self.policy.read_bytes())
        guide = Path(policy["map"])
        guide.parent.mkdir(parents=True)
        guide.write_bytes((root / guide).read_bytes())
        self.scope.update(repository=policy["repository"], base=self.commit())
        skill = Path("skills/clny-review-changes")
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("Review authority")
        self.scope["head"] = self.commit()
        result = reader.roster(self.scope)
        owners = {r["role"]: r["guides"] for r in result["brief"]["selected"]}
        self.assertIn("Review integrity", owners)
        self.assertIn("skills/clny-review-changes/SKILL.md", owners["Workflow handoffs"])
        self.assertIn("CONTRIBUTING.md", owners["Workflow handoffs"])

    def test_wrong_publisher_is_missing_and_duplicate_assignment_is_conflict(self):
        self.approve()
        self.checks[0]['app']['id'] = 91
        self.assertEqual(self.invoke_command(1)['roles'][0]['state'], 'missing')
        self.checks[0]['app']['id'] = 17
        self.checks.append(dict(self.checks[0], id=9))
        self.assert_conflict('Duplicate assignment checks.', [1, 9], 2)

    def test_single_wrong_name_or_head_reports_a_distinct_conflict(self):
        self.approve()
        original = self.checks[0].copy()
        cases = [
            (dict(name='remote-private-note'), 'Assignment check has the wrong name.'),
            (dict(head_sha='f' * 40), 'Assignment check has the wrong head.'),
        ]
        for change, reason in cases:
            with self.subTest(change=change):
                self.checks[0] = dict(original, unexpected_field='remote-private-note', **change)
                self.assert_conflict(reason, [1], 1)

    def test_conflicting_assignment_ids_across_pages_preserve_favorable_sibling(self):
        self.approve()
        original = self.checks[0].copy()
        # Keep the matching check on page one and its conflict on page two.
        fillers = [dict(original, id=i, external_id='other', name='remote-private-note',
                        unexpected_field='remote-private-note') for i in range(3, 101)]
        self.checks.extend(fillers)
        for change in [dict(name='remote-private-note'), dict(head_sha='f' * 40)]:
            with self.subTest(change=change):
                self.checks[100:] = [dict(original, id=101, **change)]
                pages = []
                def observed(path):
                    if 'check-runs' in path:
                        pages.append(int(path.split('=')[-1]))
                    return self.get(path)
                self.invoke_command(1, observed)
                self.assertEqual(pages, [1, 2, 1, 2])
                self.assert_conflict('Duplicate assignment checks.', [1, 101], 2)
        self.checks[100:] = [dict(original, id=i, name='remote-private-note')
                             for i in range(101, 108)]
        self.assert_conflict('Duplicate assignment checks.', [1, 101, 102, 103, 104], 8)

    def test_unrelated_id_is_missing_and_exact_generated_id_is_favorable(self):
        self.approve()
        generated = self.checks[0]["external_id"]
        self.assertTrue(generated.startswith("clny-v1-"))
        self.checks[0]["external_id"] = "unrelated-assignment"
        row = self.invoke(1)["roles"][0]
        self.assertEqual(row["state"], "missing")
        self.assertIsNone(row["id"])
        self.checks[0]["external_id"] = generated
        row = self.invoke(0)["roles"][0]
        self.assertEqual(row["state"], "favorable")
        self.assertEqual(row["id"], self.checks[0]["id"])

    def test_legacy_supervised_id_remains_historical(self):
        self.approve()
        generated = self.checks[0]["external_id"]
        legacy = "clny-supervised-" + generated.removeprefix("clny-v1-")
        self.checks[0]["external_id"] = legacy
        row = self.invoke(1)["roles"][0]
        self.assertEqual(row["state"], "missing")
        self.assertIsNone(row["id"])
        self.assertEqual(row["queued"]["external_id"], generated)
        self.assertEqual(self.checks[0]["external_id"], legacy)
        self.checks.append(dict(self.checks[0], id=9, external_id=generated))
        row = self.invoke(0)["roles"][0]
        self.assertEqual(row["state"], "favorable")
        self.assertEqual(row["id"], 9)

    def test_policy_in_the_pr_cannot_remove_a_reviewer(self):
        self.policy.write_text("{}")
        self.scope["head"] = self.commit()
        self.approve()
        self.assertIn("Review role policy changed in the proposed revision.", self.invoke(1)["attention"])

    def test_changed_target_or_inconsistent_pages_stop_the_report(self):
        self.approve()
        for fault in ("tip", "truncated", "repeated", "malformed", "changed", "round"):
            counts = {}
            def unstable(path):
                reply = self.get(path)
                counts[path] = counts.get(path, 0) + 1
                if fault == "tip" and "git/ref" in path and counts[path] > 1:
                    reply["object"]["sha"] = "f" * 40
                if "check-runs" in path:
                    if fault == "truncated":
                        reply["total_count"] += 1
                    if fault == "repeated":
                        reply["check_runs"][1] = reply["check_runs"][0]
                    if fault == "malformed":
                        reply["check_runs"][0] = dict(self.checks[0], id=True)
                    if fault == "changed" and counts[path] == 2:
                        reply["check_runs"][0] = dict(self.checks[0], conclusion="failure")
                    if fault == "round":
                        self.file.write_text(json.dumps(dict(self.scope, round=2)))
                return reply

            with self.subTest(fault=fault):
                self.invoke_command(2, unstable)
                counts.clear()
                self.invoke_command(2, unstable, as_json=False)

    def test_changed_conflict_observation_produces_no_report(self):
        self.approve()
        self.checks.append(dict(self.checks[0], id=9, name='remote-private-note'))
        for as_json in (True, False):
            reads = 0
            def changed(path):
                nonlocal reads
                reply = self.get(path)
                if 'check-runs' in path:
                    reads += 1
                    if reads == 2:
                        reply['check_runs'][-1] = dict(self.checks[-1], id=10)
                return reply
            self.invoke_command(2, changed, as_json=as_json)

    def test_invalid_scope_produces_no_report_in_either_format(self):
        self.scope['round'] = True
        for as_json in (True, False):
            with patch.object(reader, 'report') as report:
                self.invoke_command(2, as_json=as_json)
                report.assert_not_called()

    def test_second_page_counts_and_output_never_copies_check_text(self):
        self.approve()
        extra = [dict(self.checks[0], id=i, external_id="other", name="private-comment")
                 for i in range(3, 102)]
        self.checks[1:1] = extra
        report = self.invoke(0)
        self.assertEqual(report["roles"][1]["id"], 2)
        self.assertNotIn("private-comment", json.dumps(report))

    def test_private_repository_stops_before_fetching_any_pr(self):
        calls = []
        def private(path):
            calls.append(path)
            return dict(visibility="private", private=True)

        with self.assertRaises(reader.brief.Invalid):
            self.invoke(0, private)
        self.assertEqual(calls, ["repos/demo/project"])

    def test_command_rejects_duplicate_scope_fields_without_echoing_input(self):
        self.file.write_text('{"number":1,"number":"private-note"}')
        result = subprocess.run([sys.executable, "-m", "scripts.review_roles", str(self.file)],
                                cwd=Path(reader.__file__).resolve().parents[1], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        self.assertNotIn(b"private-note", result.stderr)
