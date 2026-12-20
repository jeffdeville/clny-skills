"""Exercise recovery across process boundaries without a live host or historical chat."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[2] / "skills/clny-deliver-outcome"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def task(assignment="catalog-1", **changes):
    op = dict(
        assignment=assignment,
        role="Reader",
        attempt="read-1",
        mandate="Read one public catalog",
        cost_cents=0,
        state="ready",
        depends_on=[],
        sources={},
    )
    return dict(op, **changes)


class Recovery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        self.root = folder / "records"
        self.root.mkdir()
        self.legacy = self.root / "decisions"
        self.anchor = self.root / "recovery.head"
        self.control = self.root / "control.json"
        self.index = self.root / "index.json"
        self.journal = json.loads(
            (SKILL / "example.md").read_text().split("```clny-replay\n")[1].split("```")[0]
        )
        self.index.write_text(json.dumps(self.journal))
        self.report = folder / "replay.html"
        self.outcome = self.root / "result.md"
        self.outcome.write_text("Independent result")
        self.pin = folder / "SHA256SUMS"
        self.pin.write_text(f"{sha(self.outcome)}  records/result.md\n")
        self.replay = [
            sys.executable,
            "-B",
            str(SKILL / "replay.py"),
            str(self.index),
            str(self.report),
            "--history",
            str(self.legacy),
        ]
        out = subprocess.run(
            self.replay + ["--record", "Start", "--head", "start"], capture_output=True, text=True, check=True
        )
        self.head = self.first = out.stdout.splitlines()[0].split()[-1]
        self.checkpoint = self.root / "checkpoint.md"
        self.checkpoint.write_text(f"History head {self.head}\n")
        self.policy = dict(
            version=2,
            run="demo",
            owner="coordinator",
            state="active",
            basis=self.inspect("--basis")["basis"],
            holds=["archive"],
            restrictions=["No publication"],
            remaining_cents=1000,
            operations={"read": task(sources={"result.md": sha(self.outcome)})},
        )
        self.save()

    def save(self):
        self.control.write_text(json.dumps(self.policy))

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(SKILL / "recover.py"), str(self.root), *args],
            capture_output=True,
            text=True,
        )

    def inspect(self, *args):
        run = self.cli(*args)
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def change(self, *args):
        data = self.inspect("--owner", "coordinator", "--head", self.head, *args)
        self.assertFalse(data["dispatch"])
        self.head = data["head"]
        self.assertEqual(self.head, self.anchor.read_text().strip())

    def reject(self, *args):
        run = self.cli("--head", self.head, "--owner", "coordinator", *args)
        self.assertEqual(run.returncode, 2, run.stdout)
        self.assertFalse(run.stdout)
        self.assertNotIn("Traceback", run.stderr)

    def test_open_research_cannot_adopt_without_supervision(self):
        self.reject("--adopt")
        self.change("--adopt", "--fixed")
        self.policy["investigations"] = {}
        self.save()
        self.reject("--record", "Convert an existing run")

    def test_staged_mobile_reader_can_display_an_adopted_run_without_a_writer(self):
        self.change("--adopt", "--fixed")
        stage = self.root / "viewer"
        stage.mkdir()
        program = (
            "import sys, shutil, pathlib; sys.path.insert(0, sys.argv[1]); import mobile_service; "
            "[shutil.copyfile(pathlib.Path(sys.argv[1]) / item, item) for item in mobile_service.FILES]"
        )
        subprocess.run([sys.executable, "-B", "-c", program, str(SKILL)], cwd=stage, check=True)
        read = ("import recover, sys, pathlib; "
                "view = recover.review_view(pathlib.Path(sys.argv[1]), sys.argv[2])[0]; "
                "assert view['head'] == sys.argv[2]")
        subprocess.run([sys.executable, "-B", "-c", read, str(self.root), self.head], cwd=stage, check=True)

    def test_another_writer_cannot_take_over_even_fixed_work(self):
        self.change("--adopt", "--fixed")
        folder = self.root / "copy"
        copy = shutil.copytree(SKILL, folder / SKILL.name, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SKILL.parent / "clny-evaluate-strategies", folder / "clny-evaluate-strategies")
        (copy / "evaluation.md").write_text("Different comparison rules")
        for args in (["--brief", "read"], ["--claim", "read", "--head", self.head, "--owner", "coordinator"]):
            result = subprocess.run([sys.executable, "-B", str(copy / "recover.py"), str(self.root), *args],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("pinned writer", result.stderr)
        self.change("--claim", "read")

    def proof(self):
        (self.root / "ack.json").write_text(
            json.dumps(
                dict(
                    run="demo",
                    operation="read",
                    assignment="catalog-1",
                    attempt="read-1",
                    verified_by="coordinator",
                    evidence={"effect.txt": sha(self.root / "effect.txt")},
                )
            )
        )

    def test_ambiguous_inputs(self):
        self.change("--adopt", "--fixed")
        self.reject("--through", "1", "--check")
        data = self.control.read_text()
        for field in ('"state": "active"', '"holds": ["archive"]', '"cost_cents": 0'):
            self.assertIn(field, data)
            self.control.write_text(data.replace(field, field.split(":")[0] + ": null, " + field))
            self.reject("--claim", "read")
        self.save()
        self.change("--claim", "read")
        (self.root / "effect.txt").write_text("OK")
        self.proof()
        ack = self.root / "ack.json"
        ack.write_text('{"operation": "other",' + ack.read_text()[1:])
        self.reject("--finish", "read", "ack.json")

    def test_stable_findings(self):
        self.change("--adopt", "--fixed")
        self.journal["iterations"][1]["findings"].append(
            dict(text="Missing identifier", criterion="Coverage")
        )
        self.index.write_text(json.dumps(self.journal))
        self.policy["basis"] = self.inspect("--basis")["basis"]
        self.save()
        self.reject("--record", "Finding without ID")

    def test_alias_attempt(self):
        self.policy["operations"]["alias"] = task()
        self.save()
        self.reject("--adopt", "--fixed")

    def test_wrong_receipt(self):
        self.change("--adopt", "--fixed")
        self.change("--claim", "read")
        self.reject("--finish", "read", "result.md")
        (self.root / "effect.txt").write_text("OK")
        self.proof()
        ack = self.root / "ack.json"
        ack.write_text(ack.read_text().replace("read-1", "read-2"))
        self.reject("--finish", "read", "ack.json")

    def test_legacy_no_chat_no_writes(self):
        self.control.unlink()
        files = sorted(self.root.rglob("*"))
        result = self.inspect("--role", "Catalog reviewer")
        self.assertEqual(result["mode"], "inspect-only")
        self.assertEqual(result["roles"]["Catalog reviewer"]["closed"], ["audit-1"])
        self.assertEqual(result["history_for_foreman"][0]["id"], "audit-1")
        self.assertEqual(result["operations"], {})
        self.assertEqual(files, sorted(self.root.rglob("*")))
        self.reject("--claim", "read")

    def test_frozen_prefix_and_versioned_replay(self):
        source = self.legacy / "00000001.json"
        self.change("--adopt", "--fixed")
        self.assertEqual(sha(source), self.first)
        self.assertEqual(self.inspect("--through", "1")["mode"], "historical")
        self.reject("--adopt", "--fixed")
        old = subprocess.run(
            self.replay + ["--record", "Replay", "--head", self.first], capture_output=True, text=True
        )
        self.assertEqual(old.returncode, 2)
        self.assertFalse((self.legacy / "00000002.json").exists())
        self.assertIn("adopt", self.cli("--html").stdout)
        source.write_text(source.read_text() + " ")
        self.reject()

    def test_holds_dependencies_missing_and_closed(self):
        self.policy["operations"].update(
            {
                "held": task("archive"),
                "related": task(depends_on=["held"]),
                "missing": task(depends_on=["unknown"]),
                "cycle": task(depends_on=["cycle"]),
                "closed": task("audit-1"),
                "unowned": task("other"),
                "paid": task(cost_cents=2),
                "unknown": task(cost_cents=None),
                "stopped": task(state="cancelled"),
                "no-source": task(sources={"missing.md": "0" * 64}),
            }
        )
        for key, item in self.policy["operations"].items():
            item["attempt"] = key
        self.save()
        self.change("--adopt", "--fixed")
        states = self.inspect()["operations"]
        self.assertEqual({k for k, v in states.items() if v == "eligible"}, {"read"})
        self.assertEqual(states["related"], "dependency")
        self.assertEqual(states["closed"], "closed")
        self.reject("--claim", "held")
        self.reject("--brief", "related")
        packet = self.inspect("--brief", "read")
        self.assertEqual(packet["sources"]["result.md"], sha(self.outcome))
        self.assertNotIn("iterations", packet)
        self.assertNotIn("history_for_foreman", packet)

    def test_simultaneous_wakes_lost_reply_and_return(self):
        self.policy["operations"]["another"] = task(attempt="read-2")
        self.save()
        self.change("--adopt", "--fixed")
        args = ["--owner", "coordinator", "--head", self.head, "--claim", "read"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda x: self.cli(*args), range(2)))
        self.assertEqual(sorted(r.returncode for r in results), [0, 2])
        # Destination completes, then caller dies without recording the response.
        effects = self.root / "effect.txt"
        effects.write_text("delivered once\n")
        self.head = self.anchor.read_text().strip()
        self.assertEqual(self.inspect()["pending"], ["read"])
        self.reject("--claim", "read")
        self.reject("--claim", "another")
        self.proof()
        self.change("--finish", "read", "ack.json")
        self.assertEqual(self.inspect()["operations"]["read"], "returned")
        self.reject("--claim", "read")
        self.reject("--finish", "read", "effect.txt")
        self.assertEqual(effects.read_text(), "delivered once\n")
        effects.write_text("different")
        self.assertEqual(self.inspect()["operations"]["read"], "reconcile")
        self.reject("--claim", "another")

    def test_lost_external_receipt_is_not_an_invitation_to_retry(self):
        self.change("--adopt", "--fixed")
        old = self.head
        self.change("--claim", "read")
        self.anchor.write_text(old)
        self.reject()
        self.reject("--confirm", self.head)
        self.inspect("--confirm", self.head, "--head", old, "--owner", "coordinator")
        self.assertEqual(self.inspect()["pending"], ["read"])

    def test_policy_change_and_journal_advance(self):
        self.change("--adopt", "--fixed")
        self.policy["state"] = "paused"
        self.save()
        self.reject("--claim", "read")
        self.change("--record", "Owner paused")
        self.reject("--claim", "read")
        self.journal["iterations"][0]["next"] = "Review later"
        self.index.write_text(json.dumps(self.journal))
        self.reject()
        self.policy["basis"] = self.inspect("--basis")["basis"]
        self.save()
        self.change("--record", "New checkpoint")
        self.assertEqual(self.inspect()["open"][0]["next"], "Review later")

    def test_missing_receipts_and_unknown_budget(self):
        self.policy["remaining_cents"] = None
        self.save()
        self.change("--adopt", "--fixed")
        self.reject("--claim", "read")
        self.anchor.unlink()
        self.reject()
        self.checkpoint.write_text("no receipt")
        self.reject()

    def test_unknown_control_and_stale_writer(self):
        self.assertEqual(self.cli("--adopt", "--fixed", "--head", self.head, "--owner", "other").returncode, 2)
        self.change("--adopt", "--fixed")
        self.assertEqual(
            self.cli("--claim", "read", "--head", self.first, "--owner", "coordinator").returncode, 2
        )
        self.control.unlink()
        self.reject()
        self.save()
        self.checkpoint.write_text("Pause\n" + self.checkpoint.read_text())
        self.reject("--claim", "read")

    def test_pin_and_local_evidence_checks(self):
        outside = self.root.parent / "outside"
        outside.write_text("unrelated")
        (self.root / "link").symlink_to(outside)
        for path in ["../outside", str(outside), "link"]:
            self.policy["operations"]["read"]["sources"] = {path: sha(outside)}
            self.save()
            self.reject("--adopt", "--fixed")
        self.outcome.write_text("drift")
        self.reject()

    def test_tamper_successor(self):
        self.change("--adopt", "--fixed")
        entry = self.legacy / "v2/00000001.json"
        entry.write_text(entry.read_text().replace("coordinator", "someone"))
        self.reject()

    def test_transfer_requires_explicit_prior_owner(self):
        self.change("--adopt", "--fixed")
        self.change("--claim", "read")
        self.policy["owner"] = "replacement"
        self.save()
        args = ["--owner", "replacement", "--head", self.head, "--record", "Reviewed takeover"]
        self.assertEqual(self.cli(*args).returncode, 2)
        self.assertEqual(self.cli(*args, "--handoff-from", "unknown").returncode, 2)
        self.head = self.inspect(*args, "--handoff-from", "coordinator")["head"]
        self.assertEqual(self.inspect()["claims"]["read"]["owner"], "coordinator")
        self.assertEqual(self.inspect()["pending"], ["read"])
        self.reject("--record", "Stale writer")

    def test_record_cannot_forget_manifest(self):
        self.change("--adopt", "--fixed")
        self.pin.unlink()
        self.policy["basis"] = self.inspect("--basis")["basis"]
        self.save()
        self.reject("--record", "Refresh")

    def test_stale_owner_lock(self):
        self.change("--adopt", "--fixed")
        (self.root / ".recovery-writer").mkdir()
        self.reject("--claim", "read")
        self.reject("--brief", "read")
