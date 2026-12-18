"""Exercise local integration calculations on synthetic Git history."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "skills/clny-deliver-outcome")
)
from merge_preview import preview


class MergePreview(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.repo = Path(sandbox.name)
        self.git("init", "--template=", "--object-format=sha1")
        self.root = self.commit([], {"book": "a\nb\nc\nd\ne\n"})

    def git(self, *args, data=""):
        return subprocess.run(
            ["git", *args],
            cwd=self.repo,
            text=True,
            capture_output=True,
            check=True,
            input=data,
            env={
                "PATH": os.environ["PATH"],
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_AUTHOR_NAME": "Reader",
                "GIT_AUTHOR_EMAIL": "reader@example.org",
                "GIT_COMMITTER_NAME": "Reader",
                "GIT_COMMITTER_EMAIL": "reader@example.org",
            },
        ).stdout.strip()

    def commit(self, parents, changes):
        self.git("read-tree", parents[0] if parents else "--empty")
        for path, content in changes.items():
            blob = self.git("hash-object", "-w", "--stdin", data=content)
            self.git("update-index", "--add", "--cacheinfo", "100644", blob, path)
        args = [arg for parent in parents for arg in ("-p", parent)]
        return self.git("commit-tree", self.git("write-tree"), *args, "-m", "edit")

    def snapshot(self):
        return {p: p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}

    def test_same_file_edits_merge_and_peer_sees_both_parents(self):
        base = self.commit([self.root], {"book": "A\nb\nc\nd\ne\n", "base": "b"})
        head = self.commit([self.root], {"book": "a\nb\nc\nd\nE\n"})
        # Clean against head alone, conflicts with the edit inherited from base.
        peer = self.commit([self.root], {"book": "X\nb\nc\nd\ne\n"})
        clean = self.commit([head], {"index": "new"})
        (self.repo / "book").write_text("unsaved")
        before = self.snapshot()
        result = preview(
            self.repo, base=base, head=head, mapped=[head], peers=[peer, clean, head]
        )
        self.assertEqual(before, self.snapshot())
        self.assertEqual(result["files"], ["book"])
        self.assertEqual(result["conflicts"], [])
        self.assertEqual(
            result["peers"],
            [
                {"head": peer, "status": "conflict", "conflicts": ["book"]},
                {"head": clean, "status": "clean", "conflicts": []},
                {"head": head, "status": "already-included", "conflicts": []},
            ],
        )
        expected = self.commit([base], {"book": "A\nb\nc\nd\nE\n"})
        self.assertEqual(result["tree"], self.git("rev-parse", expected + "^{tree}"))

    def test_all_parents_and_landed_ids_ignore_replace_refs_and_inherited_git_env(self):
        base = self.commit([self.root], {"base": "changed"})
        side = self.commit([self.root], {"book": "side"})
        first = self.commit([self.root], {"story": "first"})
        head = self.commit([first, side], {"book": "side"})
        self.git("replace", head, first)
        with patch.dict(
            os.environ, GIT_DIR="/missing", GIT_OBJECT_DIRECTORY="/missing"
        ):
            result = preview(
                self.repo,
                base=base,
                head=head,
                mapped=[base, first, self.root],
                peers=[],
            )
        self.assertCountEqual(result["commits"], [first, side, head])
        self.assertCountEqual(result["landed"], [base, self.root])
        self.assertEqual(result["files"], ["book", "story"])

    def test_conflicts_preserve_exact_path_and_never_execute_custom_driver(self):
        filename = "chapter\nβ"
        start = self.commit(
            [self.root],
            {filename: "old", "zzz": "old", ".gitattributes": "* merge=custom"},
        )
        base = self.commit([start], {filename: "left", "zzz": "left"})
        head = self.commit([start], {filename: "right", "zzz": "right"})
        self.git("config", "merge.custom.driver", f"touch '{self.repo}/called'")
        before = self.snapshot()
        result = preview(self.repo, base=base, head=head, mapped=[], peers=[start])
        self.assertEqual(before, self.snapshot())
        self.assertIsNone(result["tree"])
        self.assertEqual(result["files"], [])
        self.assertEqual(result["conflicts"], [filename, "zzz"])
        self.assertEqual(result["peers"][0]["status"], "unavailable")

    def test_missing_short_tag_or_malformed_revision_fails_closed(self):
        self.git("tag", "-a", "v1", self.root, "-m", "first")
        for invalid in (
            "f" * 40,
            self.root[:12],
            "--all",
            self.git("rev-parse", "v1"),
            None,
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                preview(
                    self.repo,
                    base=self.root,
                    head=self.root,
                    mapped=[invalid],
                    peers=[],
                )
        with self.assertRaises(ValueError):
            preview(
                self.repo, base=self.root, head=self.root, mapped=[], peers=["f" * 40]
            )

    def test_shallow_boundary_and_missing_historical_blob_each_stop_the_preview(self):
        head = self.commit([self.root], {"book": "changed"})
        shallow = self.repo / ".git/shallow"
        shallow.write_text(self.root + "\n")
        with self.assertRaises(ValueError):
            preview(self.repo, base=self.root, head=head, mapped=[], peers=[])
        shallow.unlink()
        blob = self.git("rev-parse", self.root + ":book")
        (self.repo / ".git/objects" / blob[:2] / blob[2:]).unlink()
        with self.assertRaises(ValueError):
            preview(self.repo, base=head, head=head, mapped=[], peers=[])

    def test_tracked_binary_rule_on_target_prevents_text_merge(self):
        base = self.commit(
            [self.root], {"book": "A\nb\nc\nd\ne\n", ".gitattributes": "book -merge\n"}
        )
        head = self.commit([self.root], {"book": "a\nb\nc\nd\nE\n"})
        result = preview(self.repo, base=base, head=head, mapped=[], peers=[])
        self.assertEqual(result["conflicts"], ["book"])
        self.assertIsNone(result["tree"])

    def test_sha256_linked_worktree_and_already_landed_head(self):
        self.repo = self.repo / "sha256"
        self.repo.mkdir()
        self.git("init", "--template=", "--object-format=sha256")
        base = self.commit([], {"book": "book"})
        target = self.commit([base], {"added": "a"})
        linked = self.repo.parent / "linked"
        self.git("worktree", "add", "--detach", "--no-checkout", str(linked), target)
        result = preview(linked, base=target, head=base, mapped=[base], peers=[target])
        self.assertEqual(result["landed"], [base])
        self.assertEqual(result["commits"], [])
        self.assertEqual(result["files"], [])
        self.assertEqual(result["tree"], self.git("rev-parse", target + "^{tree}"))
        self.assertEqual(result["peers"][0]["status"], "already-included")

    def test_unsupported_git_stops_before_reporting_a_clean_merge(self):
        # Simulate a client without --attr-source. All other commands use real Git.
        shim = self.repo / "git"
        shim.write_text(
            "#!/bin/sh\n"
            'case "$1" in --attr-source=*) exit 129 ;; esac\n'
            f'exec "{shutil.which("git")}" "$@"\n'
        )
        shim.chmod(0o700)
        with patch.dict(
            os.environ, PATH=str(self.repo) + os.pathsep + os.environ["PATH"]
        ):
            with self.assertRaisesRegex(ValueError, "attr-source"):
                preview(self.repo, base=self.root, head=self.root, mapped=[], peers=[])
