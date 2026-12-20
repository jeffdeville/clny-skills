"""Check the shipped entry points with a synthetic catalog and no dependency on an agent session."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

import test_recovery as recovery


def catalog():
    return {
        "version": 1,
        "roles": {
            "index-1": {
                "job": "Index implementer",
                "context": "Development catalog only",
            }
        },
        "branches": [{"id": "books", "title": "Donations"}],
        "steps": [
            {
                "id": "speed",
                "title": "Use a title index",
                "branch": "books",
                "members": ["index-1", "audit-1"],
                "why": "Readers wait for every shelf.",
                "what": "Recent books appeared sooner.",
                "how": "Use a title index instead of scanning each shelf.",
                "example": "A new donation took one second to find.",
                "open": "Seven older titles are missing.",
                "significance": "This changes where readers look for books.",
                "handoffs": [
                    {"from": "index-1", "to": "audit-1", "text": "Check older receipts"}
                ],
                "changes": [
                    {
                        "kind": "Commit",
                        "by": "index-1",
                        "text": "Add title index",
                        "ref": "a" * 40,
                        "files": ["catalog.py"],
                    },
                    {
                        "kind": "ADR",
                        "by": "index-1",
                        "text": "Store a second index",
                        "ref": "004",
                        "status": "Proposed",
                    },
                    {
                        "kind": "ADR",
                        "by": "audit-1",
                        "text": "Revisit old donations",
                        "ref": "004",
                        "status": "Amended",
                    },
                    {
                        "kind": "Tool",
                        "by": "index-1",
                        "text": "Title lookup now accepts aliases.",
                    },
                    {"kind": "Strategy", "by": "index-1", "text": "Index on receipt."},
                    {
                        "kind": "Trade-off",
                        "by": "index-1",
                        "text": "Extra shelf space for shorter waits.",
                    },
                    {
                        "kind": "Boundary",
                        "by": "index-1",
                        "text": "The desk supplies a title list.",
                    },
                ],
            }
        ],
    }


class WorkMap(unittest.TestCase):
    setUp = recovery.Recovery.setUp
    save = recovery.Recovery.save
    inspect = recovery.Recovery.inspect
    cli = recovery.Recovery.cli
    change = recovery.Recovery.change

    @property
    def page(self):
        return self.root / "work-map.html"

    def view(self):
        return json.JSONDecoder().raw_decode(
            self.page.read_text().split("const D=")[1]
        )[0]

    def record_original(self, reason="Describe search", expected=0):
        self.index.write_text(json.dumps(self.journal))
        result = subprocess.run(
            self.replay + ["--head", self.head, "--record", reason],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        if not expected:
            self.head = result.stdout.splitlines()[0].split()[-1]

    def adopt(self):
        self.checkpoint.write_text(f"History head {self.head}\n")
        self.policy["basis"] = self.inspect("--basis")["basis"]
        self.save()
        self.change("--adopt", "--fixed")

    def refresh(self):
        return self.inspect(
            "--head", self.head, "--owner", "coordinator", "--refresh-map"
        )["work_map"]

    def test_old_journal_has_automatic_coverage_and_no_schema_rewrite(self):
        self.assertNotIn(
            "work_map",
            json.loads((self.legacy / "00000001.json").read_bytes())["snapshot"],
        )
        self.assertEqual(self.view()["head"], self.first)
        self.assertEqual(self.view()["roots"], ["catalog-1"])
        self.assertEqual(len(self.view()["steps"]), 2)
        self.assertEqual(self.inspect()["mode"], "inspect-only")
        self.assertEqual(self.view()["branches"][0]["title"], "Needs grouping")

    def test_description_only_revision_survives_retry_and_stays_out_of_shareable_replay(
        self,
    ):
        spec = self.journal["work_map"] = catalog()
        spec["steps"][0]["how"] = "Local only </script> & limits"
        self.record_original()
        head = self.head
        self.head = self.first
        self.record_original()
        self.assertEqual(head, self.head)
        self.assertNotIn("Local only", self.report.read_text())
        self.assertIn("Work map revised", self.report.read_text())
        self.assertNotIn("only </script>", self.page.read_text())
        self.assertEqual(self.view()["steps"], spec["steps"])
        self.assertEqual(len(list(self.legacy.glob("*.json"))), 2)
        self.journal.pop("work_map")
        self.record_original(expected=2)

    def test_reject_bad_links_bad_membership_and_indicators_before_append(self):
        for patch in [
            {"after": ["speed"]},
            {"members": ["nobody"]},
            {"changes": [{"kind": "Tool", "by": "index-1", "text": ""}]},
            {
                "changes": [
                    {
                        "kind": "Tool",
                        "by": "index-1",
                        "text": "x",
                        "source": "../outside.md",
                    }
                ]
            },
            {"changes": [{"kind": "ADR", "by": "index-1", "text": "x", "ref": "004"}]},
            {
                "changes": [
                    {"kind": "Commit", "by": "index-1", "text": "x", "ref": "abc"}
                ]
            },
        ]:
            self.journal["work_map"] = catalog()
            self.journal["work_map"]["steps"][0].update(patch)
            self.record_original(expected=2)
        self.journal["work_map"] = dict(catalog(), sources={"work-map.html": "a" * 64})
        self.record_original(expected=2)
        self.assertEqual(len(list(self.legacy.glob("*.json"))), 1)
        self.assertEqual(self.view()["head"], self.first)

    def test_rebuild_after_receipt_does_not_reclaim_or_rewrite_history(self):
        self.adopt()
        self.assertEqual(self.inspect()["work_map"]["status"], "current")
        self.page.write_text("Someone else's report")
        self.change("--claim", "read")
        self.assertEqual(self.page.read_text(), "Someone else's report")
        self.assertEqual(self.inspect()["work_map"]["status"], "unavailable")
        self.assertEqual(self.inspect()["pending"], ["read"])
        self.page.rename(self.root / "prior.html")
        self.assertEqual(self.inspect()["work_map"]["status"], "stale")
        self.assertFalse(self.page.exists())
        before = self.anchor.read_bytes()
        self.assertEqual(self.refresh()["status"], "current")
        self.assertEqual(self.anchor.read_bytes(), before)
        self.assertEqual(
            self.cli(
                "--claim", "read", "--owner", "coordinator", "--head", self.head
            ).returncode,
            2,
        )
        self.assertEqual(self.view()["head"], self.head)

    def test_hold_and_cross_branch_dependency_suppress_explanations(self):
        spec = self.journal["work_map"] = catalog()
        spec["steps"][0].update(members=["index-1"], handoffs=[], changes=[])
        spec["branches"].append(
            dict(id="dependent", title="Dependent", after=["books"])
        )
        spec["steps"].append(
            dict(id="verify", branch="dependent", title="Check", members=["audit-1"])
        )
        self.record_original()
        self.policy["holds"] = ["index-1"]
        self.adopt()
        self.assertEqual([s["status"] for s in self.view()["steps"]], ["Held", "Held"])
        self.assertNotIn("Development catalog only", self.page.read_text())
        self.assertNotIn("Seven accepted donations", self.page.read_text())

    def test_withheld_repair_keeps_the_obligation_without_disclosing_the_return(self):
        self.journal["work_map"] = {
            "version": 1,
            "branches": [
                dict(id="public", title="Visible branch"),
                dict(id="audit", title="Private heading", what="Private summary"),
            ],
            "steps": [
                dict(id="speed", title="Lookup", branch="public", members=["index-1"]),
                dict(id="check", title="Review", branch="audit", members=["audit-1"]),
            ],
            "overview": {"what": "Private overview"},
        }
        original, repair = self.journal["iterations"][1:]
        repair["repairs"][0]["evidence"] = "Private receipt"
        self.record_original()
        self.assertIn("Private receipt", self.page.read_text())
        self.journal["work_map"]["withheld"] = ["audit-1"]
        self.record_original("Withhold the return")
        self.assertNotIn("Private", self.page.read_text())
        self.assertIn("Private receipt", self.report.read_text())
        finding = self.view()["rows"][1]["findings"][0]
        self.assertEqual(finding["text"], original["findings"][0]["text"])
        self.assertEqual(finding["state"], "Implemented")
        self.assertTrue(finding["gap"])
        self.assertEqual(finding["action"], "audit-1")
        self.assertEqual(self.view()["branches"][0]["title"], "Visible branch")

        review = json.loads((recovery.SKILL / "example-review.json").read_text())
        review["findings"][0].update(
            source="Private source", evidence="Private receipt", check="Private verification"
        )
        path = self.root / "review.json"
        path.write_text(json.dumps(review))
        self.replay.extend(["--review", str(path)])
        # The finding's new verdict changes its originating row. Reaffirm its public summary.
        self.journal["work_map"]["steps"][0]["reviewed"] = "Lookup still applies"
        self.record_original("Verify the hidden return")
        self.assertEqual(self.view()["rows"][1]["findings"][0]["state"], "Verified")
        self.assertNotIn("Private", self.page.read_text())
        self.assertIn("Private verification", self.report.read_text())

    def test_held_repair_in_shared_branch_keeps_independent_work_visible(self):
        self.journal["work_map"] = {
            "version": 1,
            "branches": [dict(id="books", title="Combined results", why="Shared description")],
            "steps": [
                dict(id="search", title="Visible search", branch="books", members=["index-1"]),
                dict(id="review", title="Audit", branch="books", members=["audit-1"]),
            ],
        }
        self.record_original()
        self.policy["holds"] = ["audit-1"]
        self.adopt()
        self.assertIn("Visible search", self.page.read_text())
        self.assertNotIn("Combined results", self.page.read_text())
        self.assertNotIn("Shared description", self.page.read_text())
        self.assertNotIn("Older receipt, ten lookups", self.page.read_text())

    def test_stale_repair_does_not_export_old_evidence_through_original_finding(self):
        self.journal["work_map"] = {
            "version": 1,
            "branches": [dict(id="books", title="Results")],
            "steps": [dict(id="review", branch="books", title="Audit", members=["audit-1"])],
        }
        self.record_original()
        self.journal["iterations"][2]["result"] = "Rechecking"
        self.record_original("Reopen audit")
        self.assertEqual(self.view()["steps"][0]["status"], "Review required")
        self.assertNotIn("Older receipt, ten lookups", self.page.read_text())

    def test_empty_dependent_branch_hides_summary_when_its_prerequisite_is_held(self):
        spec = self.journal["work_map"] = catalog()
        spec["branches"].extend([
            dict(id="pending", title="Pending release", after=["books"]),
            dict(id="ship", title="Sensitive title", what="Sensitive plan", after=["pending"]),
            dict(id="separate", title="Unrelated", what="Keep this visible"),
        ])
        spec["withheld"] = ["audit-1"]
        self.record_original()
        self.assertNotIn("Sensitive", self.page.read_text())
        self.assertNotIn("Pending release", self.page.read_text())
        self.assertIn("Keep this visible", self.page.read_text())

    def test_withheld_ungrouped_root_hides_run_title_and_overview(self):
        self.journal["title"] = "Private title"
        self.journal["work_map"] = {
            "version": 1, "withheld": ["catalog-1"], "overview": {"how": "Private detail"}
        }
        self.record_original()
        self.assertTrue(all(row.get("hidden") for row in self.view()["rows"]))
        self.assertNotIn("Private", self.page.read_text())

    def test_changed_evidence_invalidates_only_affected_material(self):
        spec = self.journal["work_map"] = catalog()
        spec["sources"] = {"result.md": recovery.sha(self.outcome)}
        spec["steps"][0]["changes"][0]["source"] = "result.md"
        self.record_original()
        self.adopt()
        self.outcome.write_text("Review changed")
        # The original pin is stronger than the work map. A broken pin stops recovery.
        self.assertEqual(self.cli("--check").returncode, 2)
        self.outcome.write_text("Independent result")
        self.assertEqual(self.refresh()["status"], "current")
        self.assertIn("Extra shelf space", self.page.read_text())

    def test_stale_original_summary_stays_stale_across_adoption(self):
        self.journal["work_map"] = catalog()
        self.record_original()
        self.journal["iterations"][1]["result"] = "Changed comparison"
        self.record_original("Change result")
        self.assertEqual(self.view()["steps"][0]["status"], "Review required")
        self.adopt()
        self.assertEqual(self.view()["steps"][0]["status"], "Review required")
        self.assertNotIn("Extra shelf space", self.page.read_text())

    def test_unpinned_report_drift_and_regeneration_on_wake(self):
        path = self.root / "evidence.md"
        path.write_text("Before")
        spec = self.journal["work_map"] = catalog()
        spec["sources"] = {"evidence.md": recovery.sha(path)}
        spec["steps"][0]["changes"][0]["source"] = "evidence.md"
        self.record_original()
        self.adopt()
        path.write_text("Changed")
        self.assertEqual(self.inspect()["work_map"]["status"], "stale")
        self.assertEqual(self.refresh()["warnings"], 1)
        self.assertEqual(self.view()["steps"][0]["status"], "Review required")
        self.assertNotIn("Extra shelf space", self.page.read_text())

    @unittest.skipUnless(
        shutil.which("node"), "optional Node for the map presentation functions"
    )
    def test_all_indicators_lead_to_matching_explanations(self):
        self.journal["work_map"] = catalog()
        self.record_original()
        script = self.page.read_text().split("<script>")[1].split("</script>")[0]
        subprocess.run(["node", "--check"], input=script, text=True, check=True)
        checks = Path(__file__).with_name("work_map_checks.js").read_text()
        assertions = """
assert.equal(signals(overview).find(t=>t.kind==='ADR').total,1);
assert.equal(details(overview).split('data-kind="ADR"').length,3);
assert(inspector(steps.get('speed')).includes('Title lookup now accepts aliases.'));
assert.equal(facts(rows.get('audit-1')).length,1);
"""
        subprocess.run(
            ["node", "-"],
            input=script.split("function draw(")[0] + checks + assertions,
            text=True,
            check=True,
        )

    def test_adopted_map_only_correction_and_ungrouped_return(self):
        self.adopt()
        self.journal["work_map"] = catalog()
        self.index.write_text(json.dumps(self.journal))
        self.policy["basis"] = self.inspect("--basis")["basis"]
        self.save()
        self.change("--record", "Group title work")
        self.assertEqual(self.view()["head"], self.head)
        before = self.head
        branch = self.journal["work_map"]["branches"][0]
        branch["title"] = "Corrected question"
        self.index.write_text(json.dumps(self.journal))
        self.policy["basis"] = self.inspect("--basis")["basis"]
        self.save()
        self.change("--record", "Correct the question")
        self.assertIn("Corrected question", self.page.read_text())
        self.assertNotEqual(self.head, before)
        self.assertNotIn("Extra shelf space", self.cli("--html").stdout)
        self.assertEqual(
            self.cli(
                "--head",
                before,
                "--record",
                "Correct the question",
                "--owner",
                "coordinator",
            ).returncode,
            2,
        )
        self.assertEqual(self.view()["head"], self.head)

    def test_inventory_matches_first_parent_commits_and_flags_paths_for_review(self):
        repo = self.root.parent / "sample"
        repo.mkdir()

        def git(*args):
            return subprocess.check_output(
                [
                    "git",
                    "-C",
                    str(repo),
                    "-c",
                    "user.name=Catalog",
                    "-c",
                    "user.email=example@example.invalid",
                    "-c",
                    "commit.gpgSign=false",
                    *args,
                ],
                text=True,
            ).strip()

        git("init", "-q")
        git("commit", "-q", "--allow-empty", "-m", "Baseline")
        base = git("rev-parse", "HEAD")
        (repo / "docs/adr").mkdir(parents=True)
        (repo / "docs/adr/001.md").write_text("Proposed")
        (repo / "lookup.py").write_text("def by_title(): pass")
        git("add", "docs", "lookup.py")
        git("commit", "-q", "-m", "Search by title")
        head = git("rev-parse", "HEAD")
        data = json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    "-B",
                    str(recovery.SKILL / "map_changes.py"),
                    str(repo),
                    "--base",
                    base,
                    "--head",
                    head,
                    "--by",
                    "index-1",
                    "--tool",
                    "lookup.py",
                ]
            )
        )
        self.assertEqual([c["ref"] for c in data["changes"]], [head])
        self.assertEqual([c["candidate"] for c in data["inspect"]], ["ADR", "Tool"])

    def test_held_ancestor_hides_dependent_operations(self):
        self.journal["work_map"] = catalog()
        self.record_original()
        self.policy["holds"] = ["catalog-1"]
        self.adopt()
        self.assertTrue(all(r.get("hidden") for r in self.view()["rows"]))
        self.assertEqual(self.view()["steps"][0]["status"], "Held")

    def test_original_refresh_cannot_replace_pinned_map(self):
        old = self.page.read_bytes()
        self.pin.write_text(f"{recovery.sha(self.page)}  records/work-map.html\n")
        self.journal["work_map"] = catalog()
        self.record_original()
        self.assertEqual(old, self.page.read_bytes())
