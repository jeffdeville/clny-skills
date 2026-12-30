"""Exercise the local map against paginated, public-shaped GitHub replies."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evals.foreman.test_github_threads import Pages, REPO, SENTINEL, identity
from scripts.github_threads import Hold
from scripts.issue_map import inspect, main, refresh, render, snapshot


class Tree:
    def __init__(self):
        self.parent = {1: None, 2: 1, 3: 1, 4: 2}
        self.edited = None
        self.total = 52
        self.state = "CLOSED"

    def fetch(self):
        def amend(call, result):
            repo = result["data"]["repository"]
            for n, parent in self.parent.items():
                row = repo.get(f"i{n}")
                if not row:
                    continue
                row["title"] = SENTINEL
                row["parent"] = identity(parent) if parent is not None else None
                children = [identity(k) for k, p in self.parent.items() if p == n]
                row["subIssues"].update(totalCount=len(children), nodes=children)
                if n == 4:
                    row["state"] = self.state
                first = row["comments"]["nodes"][0]
                if first["databaseId"] == n * 1000:
                    first["body"] = (
                        "## " + SENTINEL + (" edited" if self.edited == n else "")
                    )

        return Pages(self.total, amend)

    def review(self):
        data = inspect(
            repository=REPO, root=1, numbers=tuple(self.parent), fetch=self.fetch()
        )
        for k, item in data["issues"].items():
            item["summary"] = dict(
                title="Approved " + k,
                stage="In progress",
                role="Lead",
                finding="Finding " + k,
                limit="Manual check",
                next="Verify",
                decision="Decision " + k,
                reading=[
                    dict(
                        label="Decision source",
                        url=identity(int(k))["url"] + "#issuecomment-" + k + "000",
                        scope=item["scope"],
                    )
                ],
            )
        return data


class LocalMap(unittest.TestCase):
    def setUp(self):
        self.tree = Tree()
        self.review = self.tree.review()

    def view(self):
        return snapshot(self.review, fetch=self.tree.fetch())

    def test_no_unapproved_prose_even_in_hidden_content(self):
        self.review["issues"]["1"]["summary"]["limit"] = "</script><script>unsafe()"
        page = render(self.view())
        self.assertIn("Finding 4", page)
        self.assertNotIn(SENTINEL, page)
        self.assertNotIn("</script><script>", page)
        self.assertIn("issuecomment-4000", page)
        self.assertNotIn(self.review["issues"]["1"]["source"], page)
        self.assertNotIn("jeffdeville", page)

    def test_edit_on_first_page_invalidates_rollups_until_separately_reviewed(self):
        self.tree.edited = 4
        page = render(self.view())
        for number in ("1", "2", "4"):
            self.assertNotIn("Decision " + number, page)
        self.assertIn("Decision 3", page)
        self.review["issues"]["4"] = self.tree.review()["issues"]["4"]
        page = render(self.view())
        self.assertIn("Decision 4", page)
        self.assertNotIn("Decision 1", page)
        self.assertNotIn("Decision 2", page)

    def test_cross_citation_change_withholds_dependent_sibling(self):
        issues = self.review["issues"]
        issues["3"]["summary"]["reading"] = issues["4"]["summary"]["reading"]
        issues["3"]["dependencies"] = {"4": issues["4"]["scope"]}
        self.assertIn("Finding 3", render(self.view()))
        self.tree.edited = 4
        self.assertNotIn("Finding 3", render(self.view()))

    def test_renewing_child_cannot_reinstate_indirect_conclusion(self):
        issues = self.review["issues"]
        issues["2"]["summary"]["reading"] = issues["4"]["summary"]["reading"]
        issues["4"]["summary"]["reading"] = issues["3"]["summary"]["reading"]
        for n in ("2", "4"):
            issues[n]["dependencies"] = {"3": issues["3"]["scope"]}
        self.assertIn("Finding 2", render(self.view()))
        self.tree.edited = 3
        self.assertNotIn("Finding 2", render(self.view()))
        fresh = self.tree.review()["issues"]
        issues["3"] = fresh["3"]
        issues["4"]["summary"]["reading"] = fresh["3"]["summary"]["reading"]
        issues["4"]["dependencies"] = {"3": fresh["3"]["scope"]}
        self.assertNotIn("Finding 2", render(self.view()))
        issues["4"] = fresh["4"]  # The citation itself was removed.
        self.assertNotIn("Finding 2", render(self.view()))
        issues["2"] = fresh["2"]
        self.assertIn("Finding 2", render(self.view()))

    def test_mutual_citations_are_finite(self):
        issues = self.review["issues"]
        for n, m in (("2", "3"), ("3", "2")):
            issues[n]["summary"]["reading"] = [
                dict(
                    label="Comparison",
                    url=identity(int(m))["url"],
                    scope=issues[m]["scope"],
                )
            ]
            issues[n]["dependencies"] = {m: issues[m]["scope"]}
        page = render(self.view())
        self.assertIn("Finding 2", page)
        self.assertIn("Finding 3", page)

    def test_changed_root_or_appended_amendment_withholds_dependent_claims(self):
        self.tree.edited = 1
        self.assertNotIn("Decision 4", render(self.view()))
        self.tree.edited = None
        self.tree.total = 53
        self.assertNotIn("Decision 1", render(self.view()))

    def test_reopened_and_reparented_issue_uses_live_tree(self):
        self.tree.state = "OPEN"
        self.assertNotIn("Finding 4", render(self.view()))
        self.tree.parent[4] = 3
        view = self.view()
        self.assertEqual(view["records"]["4"]["path"], ["1", "3", "4"])
        self.assertNotIn("Finding 3", render(view))
        self.assertEqual(view["records"]["2"]["children"], [])

    def test_incomplete_and_disconnected_trees_fail_closed(self):
        for parent in (None, 9, 4):
            self.tree.parent[2] = parent
            self.assertRaises(Hold, self.view)
        self.tree.parent[2] = 1
        del self.review["issues"]["4"]
        self.assertRaises(Hold, self.view)

    def test_failure_cannot_silently_become_an_unverified_status(self):
        from scripts.issue_map import STAGES

        summary = self.review["issues"]["2"]["summary"]
        summary["stage"] = "Check failed"
        self.assertRaises(Hold, self.view)
        summary["stage"] = "Failed check"
        page = render(self.view())
        labels, _ = json.JSONDecoder().raw_decode(page.split("const stages = ")[1])
        self.assertEqual(set(labels), STAGES | {"Review", "Unverified"})
        self.assertEqual(labels[summary["stage"]][:2], ["Check failed", "blocked"])
        self.assertEqual(self.view()["records"]["2"]["review"]["stage"], "Failed check")

    def test_dependencies_refuses_a_changed_inspection(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "draft.json"
            file.write_text(json.dumps(self.review))
            with redirect_stdout(StringIO()) as stdout, redirect_stderr(StringIO()):
                with patch("scripts.github_threads.gh_fetch", self.tree.fetch()):
                    self.assertEqual(main(["dependencies", str(file)]), 0)
                self.assertEqual(json.loads(stdout.getvalue())["1"], {})
                self.tree.edited = 4
                with patch("scripts.github_threads.gh_fetch", self.tree.fetch()):
                    self.assertEqual(main(["dependencies", str(file)]), 1)

    def test_forbid_unselected_fields_and_unsafe_destinations(self):
        first = self.review["issues"]["1"]["summary"]
        first["private"] = SENTINEL
        self.assertRaises(Hold, self.view)
        del first["private"]
        for url in (
            "javascript:alert(1)",
            "https://github.com/owner/project.evil/pull/1",
            "https://github.com/owner/project/blob/" + "a" * 40 + "/../../x",
        ):
            first["reading"] = [dict(label="Bad", url=url)]
            self.assertRaises(Hold, self.view)
        first["reading"] = [
            dict(
                label="Missing",
                url=identity(1)["url"] + "#issuecomment-999",
                scope=self.review["issues"]["1"]["scope"],
            )
        ]
        self.assertRaises(Hold, self.view)

    def test_command_preserves_old_page_and_time_on_failed_refresh(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "approval.json"
            output = Path(folder) / "map.html"
            file.write_text(json.dumps(self.review))
            command = ["refresh", str(file), str(output)]
            stdout, stderr = StringIO(), StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                with patch("scripts.github_threads.gh_fetch", self.tree.fetch()):
                    self.assertEqual(main(["inspect", REPO, "1", "2", "3", "4"]), 0)
                    self.assertEqual(
                        json.loads(stdout.getvalue())["issues"]["1"]["summary"], None
                    )
                    self.assertEqual(main(command), 0)
                original = output.read_bytes()
                self.assertIn(b"Refresh due", original)
                self.assertEqual(output.stat().st_mode & 0o777, 0o600)
                with patch(
                    "scripts.github_threads.gh_fetch", side_effect=OSError(SENTINEL)
                ):
                    self.assertEqual(main(command), 1)
                with patch(
                    "scripts.issue_map.os.replace", side_effect=OSError(SENTINEL)
                ):
                    self.assertRaises(
                        OSError, refresh, file, output, fetch=self.tree.fetch()
                    )
                self.assertEqual(sorted(Path(folder).iterdir()), [file, output])
                self.assertEqual(output.read_bytes(), original)
                self.tree.edited = 4
                with patch("scripts.github_threads.gh_fetch", self.tree.fetch()):
                    self.assertEqual(main(command), 0)
                self.assertNotIn(b"Finding 4", output.read_bytes())
                self.assertIn("needing review: 3", stdout.getvalue())
                self.assertNotIn(SENTINEL, stdout.getvalue() + stderr.getvalue())
