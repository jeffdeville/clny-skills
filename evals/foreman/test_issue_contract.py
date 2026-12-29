"""Check the shared paths, independent authority observations and public reporting boundary."""

from dataclasses import replace
import json
import unittest

from evals.brood.issue_contract import Binding, Mandate, discrepancies, resolve


def link(key):
    return dict(id=key, url=f"https://example.org/issues/{key}")


def issue(key, parent=None, children=()):
    return dict(
        **link(key),
        state="OPEN",
        updatedAt="2026-12-29T00:00:00Z",
        parent=link(parent) if parent else None,
        subIssues=dict(
            totalCount=len(children),
            pageInfo=dict(hasNextPage=False),
            nodes=[link(child) for child in children],
        ),
    )


class IssueContract(unittest.TestCase):
    def setUp(self):
        self.rows = dict(
            root=issue("root", children=["lead", "sibling"]),
            lead=issue("lead", "root", ["leaf"]),
            sibling=issue("sibling", "root"),
            leaf=issue("leaf", "lead"),
        )
        self.reply = dict(data=dict(repository=self.rows))
        self.inventory = {key: row["url"] for key, row in self.rows.items()}
        self.execution = dict(root=None, lead="root", sibling="root", leaf="lead")
        self.mandate = Mandate(
            "private decision", "library", "draft A", "read", "1", False
        )
        self.current = dict.fromkeys(self.rows, self.mandate)
        self.prior = {
            key: Binding(self.inventory[key], parent, self.mandate)
            for key, parent in self.execution.items()
        }

    def read(self, unsupported=()):
        return resolve(
            self.reply, inventory=self.inventory, root="root", unsupported=unsupported
        )

    def compare(self, tree, key="leaf"):
        return discrepancies(
            tree,
            key,
            prior=self.prior,
            current=self.current,
            execution_parents=self.execution,
        )

    def test_deep_child_references_are_found_from_inventory_by_both_consumers(self):
        path = ["root", "lead", "leaf"]
        fallback = [f"level{depth}" for depth in range(12)]
        for key in fallback:
            parent = path[-1]
            self.rows[key] = dict(issue(key), parentReference=link(parent))
            self.inventory[key] = link(key)["url"]
            self.execution[key] = parent
            self.current[key] = self.mandate
            self.prior[key] = Binding(self.inventory[key], parent, self.mandate)
            path.append(key)
        self.assertEqual(self.read()["records"][path[-1]]["path"], [])
        tree = self.read(fallback)
        self.assertEqual(tree["records"][path[-1]]["path"], path)
        self.assertEqual(self.compare(tree, path[-1]), [])
        self.current[fallback[2]] = replace(self.mandate, held=True)
        self.assertIn("held or unknown", self.compare(tree, path[-1]))
        self.assertEqual(self.compare(tree, "sibling"), [])

    def test_denied_or_partial_parent_read_cannot_be_repaired_with_fallback(self):
        self.rows["leaf"]["parentReference"] = link("lead")
        del self.rows["leaf"]["parent"]
        self.assertIn(
            "incomplete parent", self.read({"leaf"})["records"]["leaf"]["problems"]
        )
        self.reply["errors"] = [
            dict(
                type="FORBIDDEN",
                path=["repository", "leaf", "parent"],
                message="restricted detail",
            )
        ]
        tree = self.read({"leaf"})
        self.assertEqual(tree["gaps"]["leaf"], "denied")
        self.assertEqual(self.compare(tree), ["unresolved path"])
        self.assertNotIn("restricted detail", json.dumps(tree))
        self.assertEqual(self.compare(tree, "sibling"), [])

    def test_partial_listing_and_unavailable_ancestor_are_explicit(self):
        self.rows["lead"]["subIssues"]["pageInfo"]["hasNextPage"] = True
        self.assertIn("incomplete children", self.read()["records"]["leaf"]["problems"])
        self.rows["lead"] = None
        tree = self.read()
        self.assertIn("missing ancestor", tree["records"]["leaf"]["problems"])
        self.assertEqual(tree["gaps"]["lead"], "unavailable")
        self.assertEqual(self.compare(tree, "sibling"), [])

    def test_nonreciprocal_link_conflicting_reference_and_cycle_cannot_form_paths(self):
        self.rows["lead"] = issue("lead", "root")
        self.assertIn(
            "nonreciprocal parent", self.read()["records"]["leaf"]["problems"]
        )
        self.rows["leaf"]["parentReference"] = link("sibling")
        self.assertIn(
            "conflicting parent reference",
            self.read({"leaf"})["records"]["leaf"]["problems"],
        )
        self.rows["lead"] = issue("lead", "leaf", ["leaf"])
        self.rows["leaf"] = issue("leaf", "lead", ["lead"])
        self.assertIn("cycle", self.read()["records"]["leaf"]["problems"])

    def test_duplicate_identity_and_mismatched_child_locator_are_flagged(self):
        self.rows["lead"]["subIssues"]["nodes"][0]["url"] = link("sibling")["url"]
        self.assertIn(
            "conflicting child reference", self.read()["records"]["leaf"]["problems"]
        )
        self.rows["leaf"]["id"] = "lead"
        self.assertEqual(self.read()["gaps"]["leaf"], "duplicate identity")

    def test_reparent_invalidates_prior_binding_even_when_execution_has_already_moved(
        self,
    ):
        self.rows["lead"] = issue("lead", "root")
        self.rows["sibling"] = issue("sibling", "root", ["leaf"])
        self.rows["leaf"] = issue("leaf", "sibling")
        tree = self.read()
        self.assertEqual(tree["records"]["leaf"]["path"], ["root", "sibling", "leaf"])
        self.assertIn("execution parent unresolved", self.compare(tree))
        self.execution["leaf"] = "sibling"
        self.assertEqual(self.compare(tree), ["binding changed"])

    def test_moved_locator_invalidates_old_binding_even_when_links_agree(self):
        new = "https://example.org/new/issues/1"
        self.rows["leaf"]["url"] = self.rows["lead"]["subIssues"]["nodes"][0]["url"] = (
            new
        )
        self.assertEqual(self.read()["gaps"]["leaf"], "locator changed")
        self.inventory["leaf"] = new
        self.assertEqual(self.compare(self.read()), ["binding changed"])

    def test_recheck_all_ancestors_without_exposing_private_decisions(self):
        self.rows["leaf"]["body"] = "private decision"
        tree = self.read()
        self.assertEqual(self.compare(tree), [])
        self.assertNotIn("private decision", json.dumps(tree))
        self.assertEqual(set(tree), {"root", "observed", "records", "gaps"})
        for field in ("authority", "scope", "criteria", "powers", "version"):
            with self.subTest(field=field):
                self.current["lead"] = replace(self.mandate, **{field: "changed"})
                self.assertEqual(self.compare(tree), ["binding changed"])
                self.assertEqual(self.compare(tree, "sibling"), [])
        del self.current["lead"]
        self.assertIn("unknown mandate", self.compare(tree))
        self.current["root"] = replace(self.mandate, held=True)
        self.assertIn("held or unknown", self.compare(tree, "sibling"))
