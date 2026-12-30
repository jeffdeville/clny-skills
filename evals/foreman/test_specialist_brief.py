import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


COMMAND = Path(__file__).resolve().parents[2] / "scripts/specialist_brief.py"


def specialist(name, selector, guide="guide.md"):
    return {"role": name, "reason": "Exports consume the schema.",
            "question": "Can an older reader open the result?",
            "paths": [selector], "guides": [guide]}


class SpecialistBrief(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.repo = Path(work.name) / "project"
        self.repo.mkdir()
        self.git("init", "-q")
        self.write("map.md", "Review saved formats.")
        self.write("guide.md", "Older readers must still work.")
        self.write("export/old name.txt", "one")
        self.base = self.commit()
        self.request = {"project": "demo", "agreement": "export-v3",
                        "map": "map.md", "map_blob": self.git("rev-parse", "HEAD:map.md"),
                        "roles": [specialist("Export", "export/"), specialist("UI", "ui/")]}

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Example", "-c", "user.email=test@example.invalid",
             "-c", "commit.gpgsign=false", *args], cwd=self.repo, text=True).strip()

    def write(self, path, text):
        file = self.repo / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "Fixture")
        return self.git("rev-parse", "HEAD")

    def invoke(self, *args, status=0, raw=None):
        source = self.repo.parent / "private.json"
        source.write_text(json.dumps(self.request) if raw is None else raw, encoding="utf-8")
        result = subprocess.run([sys.executable, COMMAND, *args, source],
                                cwd=self.repo, capture_output=True)
        self.assertEqual(status, result.returncode, result.stderr)
        if status == 2:
            self.assertEqual(b"", result.stdout)
            self.assertNotIn(b"private-owner-note", result.stderr)
            return
        return json.loads(result.stdout)

    def test_plan_selects_two_responsibilities_without_exposing_the_document(self):
        self.request["planned"] = ["export/news.csv"]
        self.request["roles"].append(specialist("Formats", "export/news.csv"))
        brief = self.invoke("plan", self.base)
        self.assertCountEqual(["Export", "Formats"], [r["role"] for r in brief["selected"]])
        self.assertEqual(["UI"], brief["unselected"])
        self.assertEqual([], brief["attention"])
        self.assertEqual(self.git("rev-parse", "HEAD:guide.md"), brief["sources"]["guide.md"]["base"])
        self.assertNotIn("Older readers", json.dumps(brief))
        self.write("guide.md", "Local draft")
        self.assertEqual(brief, self.invoke("plan", self.base, raw=json.dumps(self.request, sort_keys=True)))
        self.request["agreement"] = "export-v4"
        self.assertNotEqual(brief["ref"], self.invoke("plan", self.base)["ref"])

    def test_review_includes_both_sides_of_move_and_unassigned_files(self):
        new_path = "ui/café\nsummary.txt"
        self.write(new_path, "one")
        self.git("rm", "-q", "export/old name.txt")
        self.write("exported/file.txt", "two")
        brief = self.invoke("review", self.base, self.commit(), status=1)
        self.assertEqual(["exported/file.txt"], brief["unassigned"])
        self.assertEqual({"Export": ["export/old name.txt"], "UI": [new_path]},
                         {r["role"]: r["matched"] for r in brief["selected"]})
        self.assertTrue(brief["attention"])

    def test_proposed_map_and_deleted_guide_cannot_replace_the_governing_sources(self):
        self.request["roles"] = [specialist("Storage", "*")]
        self.write("map.md", "No review needed.")
        self.git("rm", "-q", "guide.md")
        brief = self.invoke("review", self.base, self.commit(), status=1)
        self.assertEqual([], brief["unassigned"])
        self.assertEqual(self.request["map_blob"], brief["sources"]["map.md"]["base"])
        self.assertNotEqual(self.request["map_blob"], brief["sources"]["map.md"]["head"])
        self.assertIsNone(brief["sources"]["guide.md"]["head"])
        self.assertTrue(brief["attention"])

    def test_general_coverage_cannot_hide_a_deleted_security_guide(self):
        self.request["roles"] = [specialist("Design", "*", "map.md"),
                                 specialist("Security", "auth/", "guide.md")]
        self.git("rm", "-q", "guide.md")
        self.write("export/a", "two")
        brief = self.invoke("review", self.base, self.commit(), status=1)
        self.assertEqual([], brief["unassigned"])
        self.assertEqual(["Security"], brief["unselected"])
        self.assertIsNone(brief["sources"]["guide.md"]["head"])
        self.assertTrue(any("Security" in reason for reason in brief["attention"]))

    def test_planned_edit_to_a_guide_needs_its_owners_attention(self):
        self.request["roles"] = [specialist("Design", "*", "map.md"),
                                 specialist("Security", "auth/", "guide.md")]
        self.request["planned"] = ["guide.md"]
        brief = self.invoke("plan", self.base, status=1)
        self.assertTrue(any("Security" in reason for reason in brief["attention"]))

    def test_no_match_leaves_the_decision_open(self):
        self.request["planned"] = ["billing.csv"]
        brief = self.invoke("plan", self.base, status=1)
        self.assertEqual([], brief["selected"])
        self.assertEqual(["billing.csv"], brief["unassigned"])

    def test_stale_map_pin_requires_reselection_even_if_all_paths_match(self):
        self.request.update(planned=["export/a"], map_blob=self.git("rev-parse", "HEAD:guide.md"))
        self.assertTrue(self.invoke("plan", self.base, status=1)["attention"])

    def test_unavailable_guide_tree_and_symlink_cannot_supply_guidance(self):
        self.request["planned"] = ["export/a"]
        (self.repo / "link").symlink_to("guide.md")
        head = self.commit()
        for guide in ["missing.md", "export", "link"]:
            with self.subTest(guide=guide):
                self.request["roles"] = [specialist("Exports", "*", guide)]
                brief = self.invoke("plan", head, status=1)
                self.assertIsNone(brief["sources"][guide]["base"])

    def test_tree_entry_alone_cannot_establish_that_a_guide_is_available(self):
        # A partial checkout can have the tree but lack the referenced blob.
        missing = "1" * len(self.base)
        self.git("update-index", "--info-only", "--add", "--cacheinfo", "100644", missing, "guide.md")
        tree = self.git("write-tree", "--missing-ok")
        base = self.git("commit-tree", tree, "-m", "Guide unavailable")
        self.request["planned"] = ["export/a"]
        self.invoke("plan", base, status=2)

    def test_review_reselects_for_a_changed_path_and_ignores_uncommitted_guidance(self):
        self.request["planned"] = ["export/a"]
        plan = self.invoke("plan", self.base)
        del self.request["planned"]
        self.write("ui/a", "two")
        head = self.commit()
        self.write("guide.md", "Different local guidance.")
        review = self.invoke("review", self.base, head)
        self.assertEqual(["Export"], review["unselected"])
        self.assertEqual("UI", review["selected"][0]["role"])
        self.assertEqual(plan["sources"]["guide.md"]["base"], review["sources"]["guide.md"]["head"])
        self.assertNotEqual(plan["ref"], review["ref"])

    def test_wrong_history_or_mutable_revision_cannot_supply_a_review(self):
        self.write("export/new", "two")
        head = self.commit()
        for base in ["HEAD", self.base[:10], self.request["map_blob"], head]:
            self.invoke("review", base, head, status=2)
        self.invoke("review", head, self.base, status=2)

    def test_reject_ambiguous_input_without_printing_private_notes(self):
        self.request.update(planned=["export/a"], agreement="private-owner-note")
        self.invoke("plan", self.base, raw='{"roles":[],' + json.dumps(self.request)[1:], status=2)
        self.write("export/a", "two")
        self.invoke("review", self.base, self.commit(), status=2)
        for guide in ["../parent", "/absolute", "guide//file", "./file"]:
            self.request["roles"] = [specialist("Storage", "*", guide)]
            self.invoke("plan", self.base, status=2)

    def authorize(self, head, *, extra=(), attention=False):
        report = self.invoke("review", self.base, head, status=int(attention))
        patch = subprocess.check_output(
            ["git", "diff", "--no-color", "--no-ext-diff", "--no-textconv",
             "--full-index", "--binary", self.base + "..." + head], cwd=self.repo)
        return {"ref": report["ref"], "audience": "reviewers",
                "paths": sorted(set(report["paths"]) | set(report["sources"]) | set(extra)),
                "diff_sha256": hashlib.sha256(patch).hexdigest()}

    def materials(self, head, approval, *, status=0):
        request = self.repo.parent / "review.json"
        manifest = self.repo.parent / "approved.json"
        request.write_text(json.dumps(self.request))
        manifest.write_text(json.dumps(approval))
        result = subprocess.run(
            [sys.executable, "-I", COMMAND, "materials", self.base, head, request, manifest],
            cwd=self.repo, capture_output=True)
        self.assertEqual(result.returncode, status, result.stderr)
        if status:
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(b"private-owner-note", result.stderr)
            return
        return json.loads(result.stdout)

    def test_materials_restore_the_unchanged_helper_and_approved_caller_only(self):
        self.write("caller", "require settled replies\r\n")
        self.write("unrelated", "private-owner-note")
        common = "def reconcile():\n    check_settled()\n" + "\n" * 12
        self.write("export/send", common + "send()\n")
        self.base = self.commit()
        self.write("export/send", common + "reconcile()\nsend()\n")
        head = self.commit()
        self.request["roles"][0]["reason"] = "private-owner-note"
        approval = self.authorize(head, extra=["caller"])
        self.write("caller", "private-owner-note")
        self.write("export/send", "private-owner-note")
        result = self.materials(head, approval)
        self.assertNotIn("private-owner-note", json.dumps(result))
        self.assertNotIn("check_settled", result["diff"])
        self.assertEqual(hashlib.sha256(result["diff"].encode()).hexdigest(), approval["diff_sha256"])
        for key in ("audience", "ref", "diff_sha256"):
            self.assertEqual(result[key], approval[key])
        self.assertEqual((result["base"], result["head"]), (self.base, head))
        self.assertEqual(sorted(result["files"]), approval["paths"])
        for revision in ("base", "head"):
            for name in approval["paths"]:
                item = result["files"][name][revision]
                expected = subprocess.check_output(
                    ["git", "show", result[revision] + ":" + name], cwd=self.repo)
                self.assertEqual(result["blobs"][item["oid"]].encode(), expected)
        changed = self.materials(head, {**approval, "audience": "other reviewer"})
        self.assertNotEqual(changed["sources_sha256"], result["sources_sha256"])
        approval["paths"].remove("caller")
        narrow = self.materials(head, approval)
        self.assertNotEqual(narrow["sources_sha256"], result["sources_sha256"])
        self.assertNotIn("require settled replies", json.dumps(narrow))

    def test_move_and_changed_guide_keep_each_side_and_require_current_acknowledgment(self):
        self.request["roles"] = [specialist("Exports and guides", "*")]
        self.write("guide.md", "Updated")
        self.write("export/new", "one")
        self.git("rm", "-q", "export/old name.txt")
        head = self.commit()
        approval = self.authorize(head, attention=True)
        data = self.materials(head, approval)
        self.assertIsNone(data["files"]["export/new"]["base"])
        self.assertIsNone(data["files"]["export/old name.txt"]["head"])
        self.assertEqual(data["files"]["guide.md"]["base"]["oid"],
                         self.git("rev-parse", self.base + ":guide.md"))
        self.assertEqual(data["blobs"][data["files"]["guide.md"]["head"]["oid"]], "Updated")
        self.request["agreement"] = "revised"
        self.materials(head, approval, status=2)

    def test_refuse_missing_authority_or_wrong_comparison_before_emitting_any_source(self):
        self.write("export/new", "private-owner-note")
        head = self.commit()
        approval = self.authorize(head)
        for field, value in [("ref", "0"*64), ("audience", " "), ("diff_sha256", "1"*64)]:
            self.materials(head, {**approval, field: value}, status=2)
        for path in approval["paths"]:
            subset = [name for name in approval["paths"] if name != path]
            self.materials(head, {**approval, "paths": subset}, status=2)
        for path in ["*", "../private-owner-note", "missing", "export", "guide.md"]:
            self.materials(head, {**approval, "paths": approval["paths"] + [path]}, status=2)

    def test_attention_cannot_override_stale_map_or_uncovered_change(self):
        self.write("export/new", "one")
        head = self.commit()
        self.request["map_blob"] = self.git("rev-parse", "HEAD:guide.md")
        self.materials(head, self.authorize(head, attention=True), status=2)
        self.request["map_blob"] = self.git("rev-parse", "HEAD:map.md")
        self.write("other", "private-owner-note")
        changed = self.commit()
        self.materials(changed, self.authorize(changed, attention=True), status=2)

    def test_reject_non_regular_and_unsupported_sources(self):
        path = self.repo / "export/invalid"
        path.symlink_to("../guide.md")
        head = self.commit()
        self.materials(head, self.authorize(head), status=2)
        path.unlink()
        for content in (b"a\x00b", b"\xff"):
            path.write_bytes(content)
            head = self.commit()
            self.materials(head, self.authorize(head), status=2)
