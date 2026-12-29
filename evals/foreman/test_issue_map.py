"""The offline page receives only the public projection, encoded as inert data."""

import json
import unittest

from evals.brood.issue_map import render
from evals.brood.issue_summaries import ROOT, summarize
from evals.foreman import test_issue_summaries


class IssueMap(unittest.TestCase):
    def test_unsafe_title_stays_in_the_data(self):
        title = '</script><script>alert("unexpected")</script>'
        page = render({"title": title})
        self.assertNotIn(title, page)
        self.assertEqual(page.count("</script>"), 1)
        encoded = page.split("const view = ", 1)[1].split(";\n", 1)[0]
        self.assertEqual(json.loads(encoded), {"title": title})

    def test_hold_label_requires_verified_authority(self):
        fixture = test_issue_summaries.ReadingView()
        fixture.setUp()
        fixture.reviews["decisions"][0]["held"] = ["i66"]
        view = summarize(fixture.reply, fixture.reviews)
        self.assertEqual(view["records"]["i66"]["hold"], view["decisions"][0]["source"])
        self.assertNotIn("hold", view["records"]["i72"])
        fixture.root["comments"]["nodes"][-1]["isMinimized"] = True
        changed = summarize(fixture.reply, fixture.reviews)
        self.assertNotIn("hold", changed["records"]["i66"])
        self.assertNotIn("never copy pending text", render(changed))
        self.assertTrue(changed["records"][ROOT]["check_scope"])

    def test_edited_issue_cannot_keep_a_previous_contract_link(self):
        fixture = test_issue_summaries.ReadingView()
        fixture.setUp()
        summary = fixture.reviews["issues"]["i70"]["summary"]
        summary["reading"] = [{"label": "Original agreement", "anchor": "what-the-contract-says"}]
        self.assertIn("Original agreement", render(fixture.read()))
        fixture.leaf["body"] = "Changed scope"
        changed = fixture.read()
        self.assertIn("attention", changed["records"]["i70"])
        self.assertNotIn("Original agreement", render(changed))
