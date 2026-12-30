"""Exercise the evidence comparison from the same command a supervisor runs."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

COMMAND = Path(__file__).resolve().parents[2] / "scripts/compare_review.py"
PR = dict(repository="private/repo", number=12, target="main", base="a" * 40, head="b" * 40,
          diff_sha256="c" * 64, criteria_sha256="d" * 64)
AUTHOR = dict(provider="OpenAI", client="Codex", model="gpt-example", authenticated=True)
REVIEWER = dict(provider="Anthropic", client="Claude Code", model="claude-example", authenticated=True)
LIVE = dict(before=PR, after=PR, authors=[AUTHOR], authors_complete=True)
REVIEW = dict(reviewed=PR, reviewer=REVIEWER, independent=True, complete=True,
              verdict="pass", unresolved=0, brood=True)


class ReviewComparison(unittest.TestCase):
    def invoke(self, live, review):
        with tempfile.TemporaryDirectory() as directory:
            inputs = []
            for name, data in [("current", live), ("review", review)]:
                path = Path(directory) / name
                path.write_text(data if isinstance(data, str) else json.dumps(data))
                inputs.append(path)
            result = subprocess.run([sys.executable, COMMAND, *inputs], capture_output=True)
            self.assertNotIn(b"private/repo", result.stdout + result.stderr)
            return result

    def blocked(self, reason, live=LIVE, review=REVIEW):
        result = self.invoke(live, review)
        self.assertEqual(result.returncode, 1, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["state"], "blocked")
        self.assertIn(reason, output["reasons"])

    def test_consistency_still_requires_independent_confirmation(self):
        result = self.invoke(LIVE, REVIEW)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout),
                         {"state": "independent_confirmation_required", "reasons": []})

    def test_new_base_invalidates_review_even_when_head_did_not_move(self):
        updated = dict(PR, base="e" * 40)
        self.blocked("base_changed", dict(LIVE, before=updated, after=updated))
        self.blocked("live_changed", dict(LIVE, before=updated))

    def test_every_part_of_the_reviewed_comparison_matters(self):
        for field, value in [("repository", "other/repo"), ("number", 13), ("target", "release"),
                             ("head", "f" * 40), ("diff_sha256", "a" * 64),
                             ("criteria_sha256", "b" * 64)]:
            with self.subTest(field=field):
                changed = dict(PR, **{field: value})
                self.blocked(field.removesuffix("_sha256") + "_changed",
                             review=dict(REVIEW, reviewed=changed))

    def test_a_repair_by_the_reviewer_provider_blocks_the_pair(self):
        self.blocked("same_provider", dict(LIVE, authors=[AUTHOR, REVIEWER]))
        self.blocked("same_provider", review=dict(REVIEW, reviewer=dict(AUTHOR, model="gpt-other")))
        self.blocked("authors_incomplete", dict(LIVE, authors_complete=False))
        self.blocked("authors_incomplete", dict(LIVE, authors=[]))
        self.blocked("author_unknown", dict(LIVE, authors=[dict(AUTHOR, model=None)]))
        self.blocked("reviewer_unknown", review=dict(REVIEW, reviewer=dict(REVIEWER, client="Codex")))
        self.blocked("reviewer_unknown", review=dict(REVIEW, reviewer=dict(REVIEWER, model="claude- ")))
        self.blocked("unauthenticated", dict(LIVE, authors=[dict(AUTHOR, authenticated=False)]))
        self.blocked("unauthenticated", review=dict(REVIEW, reviewer=dict(REVIEWER, authenticated=False)))

    def test_a_third_provider_can_review_a_mixed_change_but_cannot_authorize_it(self):
        third = dict(provider="Google", client="Antigravity", model="gemini-example", authenticated=True)
        result = self.invoke(dict(LIVE, authors=[AUTHOR, REVIEWER]), dict(REVIEW, reviewer=third))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["state"], "independent_confirmation_required")

    def test_review_underway_or_contested_is_never_enough(self):
        for field, value, reason in [
            ("independent", False, "not_independent"), ("brood", False, "not_brood"),
            ("complete", False, "review_incomplete"), ("verdict", "incomplete", "review_incomplete"),
            ("verdict", "changes_requested", "changes_requested"), ("unresolved", 1, "unresolved_findings"),
        ]:
            with self.subTest(field=field):
                self.blocked(reason, review=dict(REVIEW, **{field: value}))

    def test_matching_omissions_and_invalid_types_never_count_as_consistency(self):
        for value in [{}, dict(PR, number=True), dict(PR, head=PR["base"]),
                      dict(PR, base="0"*40), dict(PR, target=" ")]:
            result = self.invoke(dict(LIVE, before=value, after=value), dict(REVIEW, reviewed=value))
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertEqual(json.loads(result.stderr), {"error": "invalid observation"})
        for bad in [dict(REVIEW, unresolved=False), dict(REVIEW, extra="private"),
                    json.dumps(REVIEW).replace('"brood": true', '"brood": true, "brood": true'), dict(REVIEW, unresolved=float("nan"))]:
            result = self.invoke(LIVE, bad)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertEqual(json.loads(result.stderr), {"error": "invalid observation"})
