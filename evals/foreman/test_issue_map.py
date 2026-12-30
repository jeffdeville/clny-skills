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

    def test_review_task_survives_early_edit_and_renewal(self):
        issues = self.review["issues"]
        for n in ("1", "2", "4"):
            issues[n]["review_task"] = dict(
                title="Durable task " + n, reviewer="Standing reviewer " + n
            )
        current = self.view()
        self.assertEqual(current["records"]["4"]["title"], "Approved 4")
        self.assertNotIn("Durable task", render(current))
        self.assertNotIn("Standing reviewer", render(current))
        self.tree.edited = 4
        view = self.view()
        page = render(view)
        for n in ("1", "2", "4"):
            record = view["records"][n]
            self.assertIn("attention", record)
            self.assertEqual(record["title"], "Durable task " + n)
            self.assertEqual(record["reviewer"], "Standing reviewer " + n)
            self.assertNotIn("review", record)
            for stale in ("Approved ", "Finding ", "Decision "):
                self.assertNotIn(stale + n, page)
            self.assertNotIn("issuecomment-" + n + "000", page)
        self.assertEqual(view["records"]["3"]["title"], "Approved 3")
        self.assertIn("Finding 3", page)
        self.assertNotIn(SENTINEL, page)
        task = issues["4"]["review_task"]
        issues["4"] = self.tree.review()["issues"]["4"]
        issues["4"]["review_task"] = task
        renewed = self.view()
        self.assertEqual(renewed["records"]["4"]["title"], "Approved 4")
        self.assertNotIn("reviewer", renewed["records"]["4"])
        self.assertNotIn("review_task", renewed["records"]["4"])
        self.assertIn("attention", renewed["records"]["1"])

    def test_review_task_covers_every_attention_reason(self):
        original = json.dumps(self.review)
        cases = (
            ("null", "No review yet"),
            ("source", "This issue changed. Review its discussion again."),
            ("scope", "Related work changed. Check the conclusion again."),
            ("outside", "A cited issue is outside this map. Check its source."),
            ("dependencies", "A linked conclusion changed. Review the related branches."),
            ("citation", "A cited branch changed. Check the evidence again."),
        )
        for case, reason in cases:
            for task in (None, {"title": "Neutral task"},
                         {"reviewer": "Review lead"},
                         {"title": "Neutral task", "reviewer": "Review lead"}):
                with self.subTest(case=case, task=task):
                    self.review = json.loads(original)
                    entry = self.review["issues"]["4"]
                    if task is not None:
                        entry["review_task"] = task
                    summary = entry["summary"]
                    for key in ("title", "role", "finding", "limit", "next", "decision"):
                        summary[key] = "WITHHELD_" + key
                    summary["reading"][0]["label"] = "WITHHELD_link"
                    if case == "null":
                        entry["summary"] = None
                    elif case in ("source", "scope"):
                        entry[case] = "old"
                    elif case == "outside":
                        summary["reading"][0]["url"] = identity(99)["url"]
                    elif case == "dependencies":
                        entry["dependencies"] = {"3": "old"}
                    else:
                        summary["reading"][0]["scope"] = "old"
                    view = self.view()
                    record = view["records"]["4"]
                    self.assertEqual(record["attention"], reason)
                    self.assertNotIn("review", record)
                    self.assertNotIn("review_task", record)
                    if task is None or "title" not in task:
                        self.assertNotIn("title", record)
                    else:
                        self.assertEqual(record["title"], task["title"])
                    self.assertEqual(record.get("reviewer"), (task or {}).get("reviewer"))
                    page = render(view)
                    self.assertNotIn("WITHHELD_", page)
                    self.assertNotIn("issuecomment-4000", page)
                    self.assertNotIn(SENTINEL, page)
                    self.assertIn("Next reviewer unknown", page)

    def test_reviewer_only_survives_edit_and_renewal(self):
        issues = self.review["issues"]
        baseline = self.view()["records"]
        for n in ("1", "2", "4"):
            issues[n]["review_task"] = {"reviewer": "Standing reviewer " + n}
        self.assertEqual(self.view()["records"], baseline)
        self.assertNotIn("Standing reviewer", render(self.view()))
        self.tree.edited = 4
        view = self.view()
        page = render(view)
        for n in ("1", "2", "4"):
            record = view["records"][n]
            self.assertIn("attention", record)
            self.assertEqual(record["reviewer"], "Standing reviewer " + n)
            self.assertEqual(record["url"], identity(int(n))["url"])
            self.assertNotIn("title", record)
            self.assertNotIn("review", record)
            self.assertNotIn("review_task", record)
            for stale in ("Approved ", "Finding ", "Decision "):
                self.assertNotIn(stale + n, page)
            self.assertNotIn("issuecomment-" + n + "000", page)
        self.assertEqual(view["records"]["3"], baseline["3"])
        self.assertIn("Finding 3", page)
        self.assertNotIn(SENTINEL, page)
        self.assertIn('r.title || number(id),"title"', page)
        self.assertIn('element("h1",r.title || number(id))', page)
        self.assertIn('r.reviewer || "Next reviewer unknown"', page)
        task = issues["4"]["review_task"]
        issues["4"] = self.tree.review()["issues"]["4"]
        issues["4"]["review_task"] = task
        renewed = self.view()
        self.assertEqual(renewed["records"]["4"]["title"], "Approved 4")
        self.assertNotIn("reviewer", renewed["records"]["4"])
        self.assertNotIn("review_task", renewed["records"]["4"])
        self.assertIn("attention", renewed["records"]["1"])
        self.assertEqual(renewed["records"]["1"]["reviewer"], "Standing reviewer 1")

    def test_reviewer_only_null_summary_escapes_markup(self):
        entry = self.review["issues"]["4"]
        entry["summary"] = None
        reviewer = "<img src=x onerror=reviewer_only_markup()>"
        entry["review_task"] = {"reviewer": reviewer}
        view = self.view()
        record = view["records"]["4"]
        self.assertEqual(record["attention"], "No review yet")
        self.assertEqual(record["reviewer"], reviewer)
        self.assertNotIn("title", record)
        self.assertNotIn("review", record)
        page = render(view)
        self.assertNotIn(reviewer, page)
        self.assertIn("\\u003cimg src=x onerror=reviewer_only_markup()>", page)
        self.assertNotIn("Approved 4", page)
        self.assertNotIn("Finding 4", page)
        self.assertNotIn("issuecomment-4000", page)

    def test_review_task_is_validated_even_with_current_summary(self):
        original = json.dumps(self.review)
        invalid = (
            None, [], "task", {},
            {"reviewer": ""}, {"reviewer": " \n"},
            {"reviewer": None}, {"reviewer": 4},
            {"reviewer": False}, {"reviewer": []}, {"reviewer": {}},
            {"reviewer": "Lead", "private": SENTINEL},
            {"title": ""}, {"title": " \n"}, {"title": 4},
            {"title": "Task", "reviewer": ""},
            {"title": "Task", "reviewer": " \t"},
            {"title": "Task", "reviewer": None},
            {"title": "Task", "reviewer": []},
            {"title": "Task", "private": SENTINEL},
        )
        for state in ("current", "null", "stale"):
            for task in invalid:
                with self.subTest(state=state, task=task):
                    self.review = json.loads(original)
                    entry = self.review["issues"]["4"]
                    entry["review_task"] = task
                    if state == "null":
                        entry["summary"] = None
                    elif state == "stale":
                        entry["source"] = "old"
                    self.assertRaises(Hold, self.view)

    def test_current_output_is_unchanged_and_legacy_needs_no_task(self):
        baseline = self.view()["records"]
        self.review["issues"]["4"]["review_task"] = {
            "title": "Neutral task", "reviewer": "Review lead"
        }
        self.assertEqual(self.view()["records"], baseline)
        del self.review["issues"]["4"]["review_task"]
        self.review["issues"]["4"]["summary"] = None
        record = self.view()["records"]["4"]
        self.assertEqual(record["attention"], "No review yet")
        self.assertNotIn("title", record)
        self.assertNotIn("reviewer", record)

    def test_review_task_payload_escapes_markup_and_template_uses_text(self):
        entry = self.review["issues"]["4"]
        entry["summary"] = None
        label = "</script><script>task_markup()"
        reviewer = "<img src=x onerror=reviewer_markup()>"
        entry["review_task"] = dict(title=label, reviewer=reviewer)
        view = self.view()
        self.assertEqual(view["records"]["4"]["title"], label)
        self.assertEqual(view["records"]["4"]["reviewer"], reviewer)
        page = render(view)
        self.assertNotIn(label, page)
        self.assertNotIn(reviewer, page)
        self.assertIn("\\u003c/script>", page)
        self.assertIn("e.textContent = text", page)
        self.assertNotIn("innerHTML", page)
        self.assertIn('r.title || number(id),"title"', page)
        self.assertIn('if (r.title) title.append', page)
        self.assertIn('element("h1",r.title || number(id))', page)
        self.assertIn('r.reviewer || "Next reviewer unknown"', page)
        self.assertIn('section("Review needed",r.attention,"alert")', page)
        self.assertIn('badge(status(r))', page)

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
