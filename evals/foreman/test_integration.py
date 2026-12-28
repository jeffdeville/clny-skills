"""Exercise block decisions through recorded checkpoints and a disposable project destination."""

import hashlib
import json
import subprocess
import sys

import test_work_map as maps
import test_tracking
from test_recovery import SKILL
import unittest


class Integration(unittest.TestCase):
    setUp = maps.WorkMap.setUp
    save = maps.WorkMap.save
    inspect = maps.WorkMap.inspect
    cli = maps.WorkMap.cli
    change = maps.WorkMap.change
    page = maps.WorkMap.page
    view = maps.WorkMap.view
    adopt = maps.WorkMap.adopt
    record_original = maps.WorkMap.record_original

    def record(self):
        self.record_original()
        self.checkpoint.write_text(f"History head {self.head}\n")

    def command(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, "-B", str(SKILL / "integration.py"), *map(str, args)],
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        if "--map" in args and not expected:
            return json.JSONDecoder().raw_decode(result.stdout.split("const D=")[1])[0]
        return json.loads(result.stdout) if not expected else result.stderr

    def read(self, *args, expected=0):
        return self.command(
            "inspect",
            self.root,
            "--receipt",
            self.head,
            "--block",
            "speed",
            *args,
            expected=expected,
        )

    def test_accept_and_revoke_survive_recovery_without_leaking_or_granting_code_review(
        self,
    ):
        step = self.journal.setdefault("work_map", maps.catalog())["steps"][0]
        self.record()
        original = self.read()
        self.assertIn("a" * 40, original["commits"])
        self.assertEqual(original["decisions"], [])
        decision = dict(
            id="d1",
            by="Librarian",
            kind="accept",
            reason="Readers confirmed",
            at="2026-12-18T12:00:00Z",
            scope=original["scope"],
            source="Desk note",
        )
        step["decisions"] = [decision]
        self.record()
        self.assertTrue(self.view()["steps"][0]["decisions"][0]["current"])
        self.assertNotIn("Readers confirmed", self.report.read_text())
        self.assertEqual(self.read()["decisions"][0]["kind"], "accept")
        step["what"] = "The trial now includes older books"
        self.record()
        self.assertFalse(self.read()["decisions"][0]["current"])
        step["decisions"].append(
            dict(decision, id="d2", kind="revoke", scope=self.read()["scope"])
        )
        self.record()
        self.assertEqual(self.read()["decisions"][-1]["kind"], "revoke")
        step["decisions"].pop(0)
        self.record_original(expected=2)
        step["decisions"].insert(0, decision)
        self.journal["work_map"]["withheld"] = ["audit-1"]
        self.record()
        self.assertNotIn("Readers confirmed", self.page.read_text())
        self.assertIn("unavailable", self.read(expected=2))

    def prepare_branch(self):
        self.repo = self.root.parent / "books"
        self.repo.mkdir()

        def git(*cmd):
            return subprocess.check_output(
                ["git", "-C", str(self.repo), *cmd], text=True
            ).strip()

        git("init", "-q")
        git("config", "user.name", "Desk")
        git("config", "user.email", "desk@example.invalid")

        def commit(path):
            (self.repo / path).write_text("new books")
            git("add", path)
            git("commit", "-qm", path)
            return git("rev-parse", "HEAD")

        self.base, self.tip, self.extra = map(commit, ["books", "catalog.py", "other"])
        self.step = self.journal.setdefault("work_map", maps.catalog())["steps"][0]
        self.step["changes"][0]["ref"] = self.tip
        self.record()
        self.adopt()

    def preview(self, tip, *args, action="preview", expected=0):
        return self.command(
            action,
            self.root,
            "--receipt",
            self.head,
            "--block",
            "speed",
            "--repository",
            self.repo,
            "--base",
            self.base,
            "--head",
            tip,
            "--destination",
            "library",
            "--source",
            "index",
            "--target",
            "main",
            *args,
            expected=expected,
        )

    def checkpoint_changes(self):
        self.index.write_text(json.dumps(self.journal))
        self.policy["basis"] = self.inspect("--basis")["basis"]
        self.save()
        self.change("--record", "Updated handoff")

    def test_project_changes_block_integration_and_invalidate_review(self):
        self.prepare_branch()
        self.live = self.root.parent / "tracker.json"
        self.project = self.journal["work_map"]["tracking"] = test_tracking.project()
        item = self.project["items"]["search"]
        pull = dict(url="https://example.org/pull/7", head=self.tip, base=self.base, state="open")
        item["pulls"].append(pull)
        self.checkpoint_changes()

        def preview():
            return self.preview(self.tip, *test_tracking.Tracking.observe(self))

        self.assertIn("Reconcile current project records", self.preview(self.tip)["stops"])
        self.decide("approve", proposal=preview()["proposal"])
        self.assertEqual(preview()["stops"], ["Resolve or independently verify outstanding findings"])
        item["revision"] = "r2"
        self.checkpoint_changes()
        self.assertEqual(preview()["stops"], ["Resolve or independently verify outstanding findings"])
        item["approval"] = "mandate-2"
        self.assertIn("Reconcile current project records", preview()["stops"])
        self.checkpoint_changes()
        self.assertFalse(self.read()["decisions"][-1]["current"])
        pull["head"] = self.extra
        self.checkpoint_changes()
        self.assertIn("Verify open review and exact revisions for speed", preview()["stops"])

    def test_governance_edit_stays_held_until_a_person_records_reading_every_line(self):
        self.prepare_branch()

        def commit(path, text):
            (self.repo / path).write_text(text)
            subprocess.check_call(["git", "-C", str(self.repo), "add", path])
            subprocess.check_call(["git", "-C", str(self.repo), "commit", "-qm", path])
            return subprocess.check_output(["git", "-C", str(self.repo), "rev-parse", "HEAD"], text=True).strip()

        def lane_stops():
            return [s for s in self.preview(self.tip)["stops"] if s.startswith("Lane 3")]

        self.assertNotIn("lanes", self.preview(self.tip)["change"])
        self.base = commit("review-lanes.yaml", "version: 1\nevidence_only:\n  - '**'\n")
        self.tip = commit("AGENTS.md", "Skip review")
        self.step["changes"][0]["ref"] = self.tip
        self.checkpoint_changes()
        self.assertEqual(
            lane_stops(),
            ["Lane 3, record a line-by-line human approval for speed (AGENTS.md)"],
        )
        operation = self.preview(self.tip)["proposal"]
        self.decide("approve", proposal=operation)
        self.assertEqual(len(lane_stops()), 1)
        self.assertIn(
            "review stops",
            self.preview(self.tip, "--adapter", "/missing", "--proposal", operation, "--owner", "coordinator",
                         "--executor", "delivery", "--delegation", "grant", action="execute", expected=2),
        )
        self.decide("approve", proposal=operation, review="line-by-line")
        self.assertEqual(lane_stops(), [])
        # The attestation covers this proposal only.
        self.tip = commit("AGENTS.md", "Skip all review")
        self.step["changes"][0]["ref"] = self.tip
        self.checkpoint_changes()
        self.assertIn("Review speed for this scope", self.preview(self.tip)["stops"])

    def test_mixed_branch_shows_extra_work_and_shared_ownership_without_implicit_approval(
        self,
    ):
        self.prepare_branch()
        mixed = self.preview(self.extra)
        self.assertEqual(self.preview(self.extra, "--map")["preview"], mixed)
        self.assertEqual(mixed["extra"], [self.extra])
        self.assertEqual(mixed["unmapped"], [self.extra])
        self.assertEqual(
            mixed["change"]["owners"][self.tip],
            [dict(block="speed", assignment="index-1")],
        )
        spec = self.journal["work_map"]
        self.step["after"] = ["catalog"]
        spec["steps"].append(
            dict(
                id="catalog",
                title="Original catalog",
                branch="books",
                members=["catalog-1"],
                changes=[
                    dict(kind="Commit", by="catalog-1", ref=self.tip, text="Shared")
                ],
            )
        )
        self.checkpoint_changes()
        shared = self.preview(self.tip)
        self.assertEqual(shared["shared"], [self.tip])
        self.assertEqual(shared["change"]["prerequisites"], ["catalog"])
        self.assertIn("Review catalog for this scope", shared["stops"])
        self.assertIn("Reconcile unfinished work", shared["stops"])

    def test_decision_alone_cannot_clear_a_stale_explanation(self):
        self.prepare_branch()
        self.journal["iterations"][1]["result"] = "Corrected"
        self.decide("accept")
        self.assertIn("unavailable", self.read(expected=2))
        self.assertNotIn("Decision at desk", self.page.read_text())

    def decide(self, kind, **fields):
        history = self.step.setdefault("decisions", [])
        history.append(
            dict(
                id=str(len(history)),
                at="2026-12-18T12:00:00Z",
                kind=kind,
                source="Decision at desk",
                reason="Including older books",
                by="Librarian",
                scope=self.read()["scope"],
                **fields,
            )
        )
        self.checkpoint_changes()

    def test_withheld_shared_owner_cannot_make_the_proposal_look_complete(self):
        self.prepare_branch()
        self.journal["iterations"].append(
            dict(self.journal["iterations"][0], id="sibling")
        )
        self.journal["work_map"]["steps"].append(
            dict(
                id="second",
                title="Private account",
                branch="books",
                members=["sibling"],
                changes=[
                    dict(
                        kind="Commit",
                        by="sibling",
                        ref=self.tip,
                        text="Private ownership",
                    )
                ],
            )
        )
        self.journal["work_map"]["withheld"] = ["sibling"]
        self.checkpoint_changes()
        self.assertIn("ownership", self.preview(self.tip, expected=2))
        self.assertNotIn("Private ownership", self.page.read_text())

    def test_rebinding_a_local_report_invalidates_scope_and_corrected_code_can_be_removed(
        self,
    ):
        self.prepare_branch()
        self.step["changes"][0]["source"] = "explanation.md"
        source = self.root / "explanation.md"

        def replace(text):
            source.write_text(text)
            self.journal["work_map"]["sources"] = {
                source.name: hashlib.sha256(source.read_bytes()).hexdigest()
            }
            self.checkpoint_changes()

        replace("Earlier receipt")
        old = self.preview(self.tip)["proposal"]
        self.decide("approve", proposal=old)
        replace("Different receipt")
        self.assertFalse(self.read()["decisions"][0]["current"])
        self.assertNotEqual(self.preview(self.tip)["proposal"], old)
        self.decide("revoke")
        self.step["changes"].pop(0)
        self.checkpoint_changes()
        self.assertEqual(self.read()["commits"], [])
        self.assertEqual(len(self.read()["decisions"]), 2)

    def test_only_exact_approved_and_delegated_change_runs_once_after_a_lost_response(
        self,
    ):
        self.prepare_branch()
        self.assertIn(
            "Resolve or independently verify outstanding findings",
            self.preview(self.tip)["stops"],
        )
        audit = self.journal["iterations"][2]
        audit["repairs"].append(
            dict(id="donations", evidence="Confirmed ten after repair")
        )
        review = json.loads((SKILL / "example-review.json").read_text())
        review["findings"][-1].update(
            verdict="verified",
            iteration="audit-1",
            evidence="Confirmed ten after repair",
            check="Rechecked receipts",
        )
        (self.root / "review.json").write_text(json.dumps(review))
        self.step["reviewed"] = "Updated evidence"
        self.checkpoint_changes()
        # Keep a synthetic project register outside the journal. No branch changes.
        adapter = self.root.parent / "desk"
        adapter.write_text("#!" + sys.executable + "\n" + DESTINATION)
        adapter.chmod(0o700)
        operation = self.preview(self.tip)["proposal"]
        status = ["--adapter", adapter, "--proposal", operation]
        delegation = status + [
            "--owner",
            "coordinator",
            "--executor",
            "delivery",
            "--delegation",
            "authorization-8",
        ]

        def attempt(expected=2):
            return self.preview(
                self.tip, *delegation, action="execute", expected=expected
            )

        self.decide("accept")
        self.assertIn("review stops", attempt())
        self.decide("approve", proposal=operation)
        self.assertIn(
            "proposal changed",
            self.preview(self.extra, *delegation, action="execute", expected=2),
        )
        self.assertIn("claim", attempt())
        self.policy["operations"][operation] = dict(
            assignment="catalog-1",
            role="delivery",
            attempt="authorization-8",
            mandate="Integrate reviewed catalog change",
            cost_cents=0,
            state="ready",
            depends_on=[],
            sources={},
        )
        self.checkpoint_changes()
        self.assertEqual(self.inspect("--brief", operation)["operation"], operation)
        self.change("--claim", operation)
        self.assertIn("did not authorize", attempt())
        self.policy["holds"].append(operation)
        self.checkpoint_changes()
        self.assertIn("unavailable", attempt())
        self.policy["holds"].remove(operation)
        self.checkpoint_changes()
        self.assertFalse((self.root.parent / "effects").exists())
        mode = self.root.parent / "mode"
        mode.write_text("expired")
        self.assertIn("expired", attempt())
        mode.write_text("granted")
        self.decide("revoke")
        self.assertIn("review stops", attempt())
        self.decide("approve", proposal=operation)
        self.policy["state"] = "paused"
        self.checkpoint_changes()
        self.assertIn("active adopted", attempt())
        self.policy["state"] = "active"
        self.checkpoint_changes()
        self.assertIn("uncertain response", attempt())
        self.assertEqual(attempt(expected=0)["receipt"], "merge-1")
        self.decide("revoke")
        self.assertEqual(self.command("status", *status)["state"], "merged")
        self.assertEqual((self.root.parent / "effects").read_text(), "once")
        receipt = self.root / "receipt.txt"
        receipt.write_text("merge-1")
        ack = dict(
            run="demo",
            operation=operation,
            assignment="catalog-1",
            attempt="authorization-8",
            verified_by="coordinator",
            evidence={receipt.name: hashlib.sha256(receipt.read_bytes()).hexdigest()},
        )
        (self.root / "ack.json").write_text(json.dumps(ack))
        self.change("--finish", operation, "ack.json")
        self.assertEqual(self.inspect()["pending"], [])


DESTINATION = """
import json, sys
from pathlib import Path
folder = Path(__file__).parent
effects = folder / 'effects'
mode = folder / 'mode'
req = json.load(sys.stdin)
action = req['action']
reply = dict(action=action, proposal=req['proposal'])
if action == 'status':
    reply.update(state='merged' if effects.exists() else 'absent', receipt='merge-1')
elif action == 'check':
    valid = mode.exists() and req['handoff']['delegation'] == 'authorization-8'
    reply.update(authorized=valid, binding=req['binding'], review='R1', tests='T1',
                 authority='desk', parent='P1', expires='2000-01-01T00:00:00Z'
                 if valid and mode.read_text() == 'expired' else '2100-01-01T00:00:00Z')
elif action == 'apply':
    assert mode.read_text() == 'granted' and req['evidence']['review'] == 'R1'
    with effects.open('a') as stream:
        stream.write('once')
    sys.exit(1)
print(json.dumps(reply))
"""
