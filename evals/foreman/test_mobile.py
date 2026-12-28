"""Check the phone reader through its loopback HTTP interface with synthetic journal records."""

from contextlib import closing
from http.client import HTTPConnection
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import sys
from threading import Event, Thread
import unittest
from unittest.mock import patch

import test_work_map as maps

sys.path.insert(0, str(maps.recovery.SKILL))
import mobile

HOST = "library.example.ts.net:14447"
LOGIN = "reader@example.org"
PATH = "/api/runs/library"


class Phone(unittest.TestCase):
    save = maps.WorkMap.save
    cli = maps.WorkMap.cli
    inspect = maps.WorkMap.inspect
    record_original = maps.WorkMap.record_original
    change = maps.WorkMap.change
    adopt = maps.WorkMap.adopt

    def setUp(self):
        base = tempfile.TemporaryDirectory()
        self.addCleanup(base.cleanup)
        self.project = Path(base.name).resolve()
        env = patch.dict(
            os.environ,
            CLNY_MOBILE_HOME=str(self.project / "private"),
            CLNY_PROJECT_ROOT=str(self.project),
        )
        env.start()
        self.addCleanup(env.stop)
        self.runs = Path(self.configure("enable")["runs"])
        with patch.object(tempfile, "tempdir", str(self.runs)):
            maps.WorkMap.setUp(self)
        self.spec = self.journal["work_map"] = maps.catalog()
        self.record()
        self.server = mobile.LocalServer(
            {"library": ("Catalog", self.root)}, HOST, LOGIN
        )
        self.addCleanup(self.server.server_close)
        thread = Thread(target=self.server.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        self.addCleanup(self.server.shutdown)

    def configure(self, action, project=None):
        return json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    "-B",
                    str(maps.recovery.SKILL / "mobile_registry.py"),
                    action,
                    "--project",
                    str(project or self.project),
                    "--name",
                    "Library",
                ],
                stderr=subprocess.PIPE,
            )
        )

    def record(self):
        self.record_original()
        self.checkpoint.write_text(f"History head {self.head}\n")

    def request(
        self, path=PATH, *, status=200, method="GET", login=LOGIN, host=HOST, extra=()
    ):
        with closing(HTTPConnection(*self.server.server_address, timeout=4)) as client:
            client.putrequest(method, path, skip_host=True)
            client.putheader("Host", host)
            if login:
                client.putheader("Tailscale-User-Login", login)
            for name, value in extra:
                client.putheader(name, value)
            client.endheaders()
            response = client.getresponse()
            self.assertEqual(response.status, status)
            self.assertIn("no-store", response.headers["Cache-Control"])
            report = status == 200 and path.startswith("/reports/")
            policy = response.headers["Content-Security-Policy"]
            if report:
                self.assertIn("frame-ancestors 'self'", policy)
                self.assertIn("sandbox allow-scripts;", policy)
                self.assertIn("connect-src 'none'", policy)
                self.assertIn("img-src data:", policy)
            else:
                self.assertIn("frame-ancestors 'none'", policy)
            if status == 200:
                self.assertIn(
                    "text/html" if path == "/" or report else "application/json",
                    response.headers["Content-Type"],
                )
            return response.read()

    def report_fixture(self):
        page = self.root / "catalog.html"
        page.write_text(
            "<!doctype html><title>Title counts</title><details>Results</details>"
        )
        self.spec["sources"] = {page.name: maps.recovery.sha(page)}
        self.spec["steps"][0]["changes"][0]["source"] = page.name
        self.record()
        run = self.server.visible()["library"][0]
        return page, [
            sys.executable,
            "-B",
            str(maps.recovery.SKILL / "mobile_reports.py"),
            "approve",
            "--run",
            run.id,
            "--title",
            "Counts",
            "--head",
            self.head,
            "--source",
            page.name,
            "--sha256",
            maps.recovery.sha(page),
        ]

    frame = (("Sec-Fetch-Dest", "iframe"), ("Sec-Fetch-Site", "same-origin"))

    def test_only_explicit_approval_opens_a_report_and_removal_revokes_it(self):
        page, command = self.report_fixture()
        self.assertEqual(json.loads(self.request())["reports"], [])
        for field, value in (
            ("--source", "other.html"),
            ("--sha256", "a" * 64),
            ("--head", "b" * 64),
        ):
            bad = command.copy()
            bad[bad.index(field) + 1] = value
            self.assertEqual(subprocess.run(bad, capture_output=True).returncode, 2)
        link = subprocess.check_output(command, text=True)
        self.assertEqual(subprocess.check_output(command, text=True), link)
        data = self.request()
        self.assertNotIn(page.name.encode(), data)
        (report,) = json.loads(data)["reports"]
        self.assertEqual(report["title"], "Counts")
        self.assertTrue(link.strip().endswith("&report=" + report["id"]))
        path = "/reports/library/" + report["id"]
        self.request(path, status=404)
        self.request(path, extra=self.frame, login=None, status=403)
        self.request(path.replace("library", "other"), extra=self.frame, status=404)
        self.assertIn(b"Title counts", self.request(path, extra=self.frame))
        subprocess.check_call(command[:3] + ["remove", report["id"]])
        self.request(path, extra=self.frame, status=404)
        self.assertEqual(json.loads(self.request())["reports"], [])

    def test_source_drift_and_later_checkpoints_retire_approved_reports(self):
        page, command = self.report_fixture()
        subprocess.check_output(command)
        path = "/reports/library/" + json.loads(self.request())["reports"][0]["id"]
        original = page.read_bytes()
        page.write_text("Changed")
        self.assertEqual(json.loads(self.request())["reports"], [])
        self.request(path, extra=self.frame, status=404)
        page.write_bytes(original)
        self.spec["steps"][0]["what"] = "New count"
        self.record()
        self.assertEqual(json.loads(self.request())["reports"], [])
        self.request(path, extra=self.frame, status=404)
        self.spec["withheld"] = ["audit-1"]
        self.record()
        command[command.index("--head") + 1] = self.head
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)

    def test_hide_during_report_read_withdraws_the_response(self):
        _, command = self.report_fixture()
        subprocess.check_output(command)
        path = "/reports/library/" + json.loads(self.request())["reports"][0]["id"]
        load = mobile.mobile_reports.load

        def withdraw(*args):
            content = load(*args)
            self.configure("disable")
            return content

        with patch.object(mobile.mobile_reports, "load", side_effect=withdraw):
            self.request(path, extra=self.frame, status=404)
        with mobile.registry.database() as db:
            self.assertEqual(
                db.execute("SELECT count(*) FROM reports").fetchone()[0], 0
            )

    def test_required_owner_and_known_routes_only(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        for options in (
            dict(login=None),
            dict(login="other"),
            dict(host="another.example.org"),
            dict(extra=[("Tailscale-User-Login", LOGIN)]),
            dict(extra=[("Host", HOST)]),
            dict(extra=[("Origin", "https://other.example.org")]),
        ):
            self.assertEqual(self.request(status=403, **options), b"Unavailable")
        for path in (
            "/records/index.json",
            PATH + "/../review.json",
            "/api/runs/other",
            "/mobile.py",
            "/?file=x",
        ):
            self.assertEqual(self.request(path, status=404), b"Unavailable")
        self.request(status=501, method="POST")
        listing = json.loads(self.request("/api/runs"))["runs"]
        self.assertEqual(
            [(item["id"], item["label"]) for item in listing], [("library", "Catalog")]
        )
        self.assertEqual(listing[0]["state"], "Open")

    def test_current_reads_ignore_local_html_and_reject_lost_receipts(self):
        page = self.root / "work-map.html"
        original = page.read_bytes()
        page.write_text("<script>never serve this</script>")
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.assertIn(b"/mobile.js", self.request("/"))
        self.assertEqual(json.loads(self.request())["head"], self.head)
        self.assertEqual(
            {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before
        )
        self.spec["steps"][0]["what"] = "Updated account"
        self.record()
        self.request(status=503)
        page.write_bytes(original)
        subprocess.run(
            self.replay + ["--head", self.head, "--refresh-map"],
            capture_output=True,
            check=True,
        )
        current = json.loads(self.request())
        self.assertEqual(current["steps"][0]["what"], "Updated account")
        self.assertEqual(current["head"], self.head)
        self.checkpoint.write_text("History head " + "a" * 64 + "\n")
        self.assertEqual(self.request(status=503), b"Unavailable")

    def test_hidden_members_local_paths_and_private_controls_are_absent(self):
        self.spec["steps"][0]["changes"][0]["files"] = ["private.py"]
        self.spec["roles"]["index-1"]["context"] = "local context"
        self.record()
        page = self.request()
        self.assertNotIn(b"private.py", page)
        self.assertNotIn(b"local context", page)
        self.assertIn(b"a" * 40, page)
        self.spec["withheld"] = ["audit-1"]
        self.record()
        self.adopt()
        page = self.request()
        for secret in (
            b"index-1",
            b"audit-1",
            b'"speed"',
            b"a" * 40,
            b"No publication",
        ):
            self.assertNotIn(secret, page)
        self.assertTrue(json.loads(page)["restricted"])
        (item,) = json.loads(self.request("/api/runs"))["runs"]
        self.assertEqual((item["label"], item["state"]), ("Work map", "Restricted"))
        self.assertNotIn("gaps", item)

    def test_closed_work_needs_verified_review_before_completion(self):
        rows = self.journal["iterations"]
        rows[0].update(end=rows[-1]["end"], result="Decision recorded")
        self.record()
        self.assertEqual(
            json.loads(self.request("/api/runs"))["runs"][0]["state"], "Review needed"
        )
        review = json.loads((maps.recovery.SKILL / "example-review.json").read_text())
        rows[-1]["repairs"].append(
            dict(id="donations", evidence="Restored seven titles")
        )
        review["findings"][1].update(
            verdict="verified",
            iteration=rows[-1]["id"],
            evidence="Restored seven titles",
            check="Found all ten titles",
        )
        path = self.root / "review.json"
        path.write_text(json.dumps(review))
        self.spec["steps"][0].update(what="Found all ten donations.", open="None.")
        self.replay += ["--review", str(path)]
        self.record()
        self.assertEqual(
            json.loads(self.request("/api/runs"))["runs"][0]["state"], "Completed"
        )

    def test_changed_snapshot_during_read_is_unavailable(self):
        old = mobile.recover.review_view(self.root, None)
        with patch.object(
            mobile.recover,
            "review_view",
            side_effect=[old, (dict(old[0], rows=[]), *old[1:])],
        ):
            self.assertEqual(self.request(status=503), b"Unavailable")

    def test_replacing_a_directory_does_not_publish_a_different_run(self):
        import shutil

        original = self.root.rename(self.root.with_name("old"))
        shutil.copytree(original, self.root)
        self.assertEqual(self.request(status=503), b"Unavailable")

    def renumber_disk(self):
        """Record the device numbers of an earlier boot. The directories and their inodes are unchanged."""
        with closing(mobile.registry.sqlite3.connect(mobile.registry.home() / "projects.sqlite3")) as db:
            tables = {"projects": ("location", "output"), "runs": ("location",)}
            if mobile.registry.has_pointers(db):
                tables["pointers"] = ("location",)
            for table, columns in tables.items():
                for column in columns:
                    db.execute(
                        f"UPDATE {table} SET {column}='999' || substr({column}, instr({column}, ':'))"
                    )
            db.commit()

    def test_restart_with_a_new_disk_number_keeps_projects_and_registrations(self):
        (before,) = mobile.registry.catalog()
        self.renumber_disk()
        self.assertEqual(self.configure("status")["runs"], str(self.runs))
        self.assertEqual(json.loads(self.request())["head"], self.head)
        self.adopt()
        self.change("--record", "Continue after the restart")
        self.assertEqual(list(mobile.registry.catalog()), [before])
        self.assertEqual(json.loads(self.request())["head"], self.head)

    def test_restart_keeps_an_external_pointer_and_still_rejects_a_moved_journal(self):
        base = self.project / "research"
        base.mkdir()
        with (
            patch.object(tempfile, "tempdir", str(base)),
            patch.dict(os.environ, CLNY_MOBILE_GRANT=self.runs.name),
        ):
            maps.WorkMap.setUp(self)
            before = set(mobile.registry.catalog())
            self.assertEqual(len(before), 2)
            self.renumber_disk()
            self.adopt()
            self.assertEqual(set(mobile.registry.catalog()), before)
            moved = self.root.rename(self.root.with_name("moved"))
            with self.assertRaises(ValueError):
                mobile.registry.publish_pointer(
                    moved, self.project, self.runs.name, self.head
                )

    def slow_reader(self):
        """Hold verification until released, with waits short enough to treat it as a large run."""
        release = Event()
        self.addCleanup(release.set)
        read = mobile.verified_map
        calls = []

        def verify(run):
            calls.append(run.receipt)
            release.wait(10)
            return read(run)

        for name, value in dict(LIST_WAIT=0.05, DETAIL_WAIT=0.05).items():
            change = patch.object(mobile, name, value)
            change.start()
            self.addCleanup(change.stop)
        change = patch.object(mobile, "verified_map", side_effect=verify)
        change.start()
        self.addCleanup(change.stop)
        return release, calls

    def current_read(self):
        (read,) = self.server.reads.current.values()
        return read

    def finish(self, release):
        read = self.current_read()
        release.set()
        self.assertTrue(read.done.wait(4))
        return read

    def test_kept_result_serves_reports_without_verifying_again(self):
        page, command = self.report_fixture()
        subprocess.check_output(command)
        release, calls = self.slow_reader()
        self.assertEqual(json.loads(self.request()), {"checking": True})
        self.finish(release)
        for _ in range(2):
            (report,) = json.loads(self.request())["reports"]
        path = "/reports/library/" + report["id"]
        self.assertIn(b"Title counts", self.request(path, extra=self.frame))
        self.assertEqual(len(calls), 1)
        page.write_text("Changed")
        self.request(path, extra=self.frame, status=503)
        subprocess.check_call(command[:3] + ["remove", report["id"]])
        self.assertEqual(json.loads(self.request())["reports"], [])
        self.request(path, extra=self.frame, status=404)

    def test_large_run_does_not_hold_up_the_list_and_is_collected_later(self):
        release, calls = self.slow_reader()
        (item,) = json.loads(self.request("/api/runs"))["runs"]
        self.assertEqual(item["state"], "Checking")
        self.assertEqual(json.loads(self.request()), {"checking": True})
        self.finish(release)
        self.assertEqual(json.loads(self.request())["head"], self.head)
        (item,) = json.loads(self.request("/api/runs"))["runs"]
        self.assertEqual(item["state"], "Open")
        self.assertEqual(len(calls), 1)

    def test_kept_result_stops_at_a_new_checkpoint_or_withdrawn_access(self):
        release, _ = self.slow_reader()
        self.request()
        kept = self.finish(release)
        release.clear()
        self.journal["summary"] = "A newer checkpoint"
        self.record()
        self.assertEqual(json.loads(self.request()), {"checking": True})
        self.assertIsNot(self.current_read(), kept)
        self.finish(release)
        self.assertEqual(json.loads(self.request())["head"], self.head)
        self.configure("disable")
        self.request(status=404)
        self.assertEqual(json.loads(self.request("/api/runs")), {"runs": []})
        self.assertFalse(self.server.reads.current)

    def test_kept_result_stops_when_local_controls_or_the_directory_change(self):
        release, _ = self.slow_reader()
        self.request()
        self.finish(release)
        self.request()
        index = self.root / "index.json"
        original = index.read_bytes()
        index.write_bytes(original + b" ")
        release.clear()
        self.assertEqual(json.loads(self.request()), {"checking": True})
        self.finish(release)
        self.request()
        self.root.rename(self.root.with_name("moved"))
        (run,) = mobile.registry.catalog().values()
        read = self.server.reads.get(run)
        self.assertTrue(read.done.wait(4))
        with self.assertRaises(ValueError):
            read.result()

    def test_superseded_verifications_wait_their_turn_and_are_skipped(self):
        release, calls = self.slow_reader()
        self.request()
        for number in range(3):
            self.journal["summary"] = f"Checkpoint {number}"
            self.record()
            self.request()
        self.assertEqual(len(calls), 1)
        self.finish(release)
        self.assertEqual(json.loads(self.request())["head"], self.head)
        self.assertEqual(set(calls[1:]), {self.head})

    def test_superseded_read_still_checks_and_keeps_its_large_mark(self):
        (run,) = mobile.registry.catalog().values()
        reads = self.server.reads
        reads.slow.add(run.id)
        read = mobile.Read(run, None)
        reads.verify(read)
        self.assertTrue(read.skipped)
        self.assertIn(run.id, reads.slow)
        self.assertEqual(mobile.summary("a", run, None, read)["state"], "Checking")
        with patch.object(reads, "get", return_value=read):
            self.assertEqual(json.loads(self.request()), {"checking": True})

    def test_pending_writer_stops_a_kept_result(self):
        (run,) = mobile.registry.catalog().values()
        before = mobile.controls(run)
        (self.root / ".recovery-writer").mkdir()
        self.assertNotEqual(mobile.controls(run), before)

    def test_failed_or_expired_reads_release_the_journal(self):
        release, _ = self.slow_reader()
        with (
            patch.object(mobile, "KEEP_FAILURE", 0.1),
            patch.object(mobile, "verified_map", side_effect=ValueError("changed")),
            patch.object(mobile, "LIST_WAIT", 0),
        ):
            (run,) = mobile.registry.catalog().values()
            read = self.server.reads.get(run)
            self.assertTrue(read.done.wait(4))
            self.assertFalse(
                [v for v in vars(read).values() if isinstance(v, BaseException)]
            )
            with self.assertRaises(ValueError):
                read.result()
            for _ in range(100):
                if not self.server.reads.current:
                    break
                time.sleep(0.02)
            self.assertFalse(self.server.reads.current)

    def test_viewer_start_records_new_device_numbers_for_pinned_writers(self):
        def stored():
            with closing(
                mobile.registry.sqlite3.connect(mobile.registry.home() / "projects.sqlite3")
            ) as db:
                return (
                    db.execute("SELECT location, output FROM projects").fetchall()
                    + db.execute("SELECT location, receipt FROM runs").fetchall()
                )

        before = stored()
        self.renumber_disk()
        self.assertNotEqual(stored(), before)
        mobile.registry.renumber()
        self.assertEqual(stored(), before)

    def test_replacing_an_old_path_does_not_free_a_moved_project(self):
        old = self.project / "old"
        old.mkdir()
        self.configure("enable", old)
        moved = old.rename(self.project / "moved")
        old.mkdir()
        with self.assertRaises(subprocess.CalledProcessError):
            self.configure("enable", moved)

    def test_shared_evidence_is_hashed_once_per_verification(self):
        report = self.root / "shared.md"
        report.write_text("Approved evidence")
        sources = {"shared.md": mobile.recover.fingerprint(self.root, "shared.md")}
        operation = dict(sources=sources, state="ready", cost_cents=0)
        tasks = {
            f"op-{n}": dict(
                operation,
                assignment=f"index-{n}",
                depends_on=[f"op-{k}" for k in range(n)],
            )
            for n in range(6)
        }
        rows = [dict(id=f"index-{n}", parent=None, end=None) for n in range(6)]
        effects = {
            key: dict(task, **{"return": sources}) for key, task in tasks.items()
        }
        policy = dict(operations=tasks, holds=[], remaining_cents=0, state="active")
        with patch.object(
            mobile.recover, "fingerprint", wraps=mobile.recover.fingerprint
        ) as hashed:
            statuses = mobile.recover.classify(
                self.root, {"iterations": rows}, policy, effects, {}
            )
            self.assertEqual(set(statuses.values()), {"returned"})
            self.assertEqual(hashed.call_count, 1)
        report.write_text("Changed evidence")
        statuses = mobile.recover.classify(
            self.root, {"iterations": rows}, policy, effects, {}
        )
        self.assertNotIn("returned", statuses.values())

    def test_visibility_change_expires_alias_and_preserves_local_journal(self):
        self.assertEqual(self.configure("enable")["runs"], str(self.runs))
        self.assertEqual(self.configure("disable"), {"visible": False})
        self.assertEqual(self.request(PATH, status=404), b"Unavailable")
        self.assertEqual(json.loads(self.request("/api/runs")), {"runs": []})
        self.assertEqual(self.inspect()["head"], self.head)
        self.assertNotEqual(self.configure("enable")["runs"], str(self.runs))
        self.record()
        self.assertFalse(mobile.registry.catalog())
        self.request(PATH, status=404)
        with self.assertRaises(ValueError):
            mobile.LocalServer({"alias": ("Private", self.root)}, HOST, LOGIN)

    def test_registration_is_private_and_recovers_on_approved_refresh(self):
        self.configure("disable")
        self.runs = Path(self.configure("enable")["runs"])
        other = self.project / "other"
        other.mkdir()
        with (
            patch.dict(os.environ, CLNY_PROJECT_ROOT=str(other)),
            patch.object(tempfile, "tempdir", str(self.runs)),
        ):
            maps.WorkMap.setUp(self)
        self.assertFalse(mobile.registry.catalog())
        self.inspect()
        self.assertFalse(mobile.registry.catalog())
        self.adopt()
        self.assertEqual(len(mobile.registry.catalog()), 1)
        original = next(iter(mobile.registry.catalog()))
        self.change("--record", "Keep the same identity")
        self.assertEqual(list(mobile.registry.catalog()), [original])

    def test_concurrent_registration_and_live_project_changes(self):
        self.server.aliases = {}
        other = self.project / "annex"
        other.mkdir()
        runs = Path(self.configure("enable", other)["runs"])

        def start(index):
            root = runs / str(index) / "records"
            root.mkdir(parents=True)
            journal = json.loads(self.index.read_text())
            journal["work_map"]["awaiting_input"] = True
            journal["title"] = "Count donations"
            path = root / "index.json"
            path.write_text(json.dumps(journal))
            args = [
                sys.executable,
                "-B",
                str(maps.recovery.SKILL / "replay.py"),
                str(path),
                str(root.parent / "replay.html"),
                "--history",
                str(root / "decisions"),
                "--head",
                "start",
                "--record",
                "Count",
            ]
            result = subprocess.check_output(
                args,
                text=True,
                cwd=other,
                env=dict(os.environ, CLNY_PROJECT_ROOT=str(other)),
            )
            (root / "checkpoint.md").write_text(result.splitlines()[0] + "\n")
            return root

        with ThreadPoolExecutor(max_workers=2) as pool:
            paths = list(pool.map(start, range(2)))

        def listing():
            return json.loads(self.request("/api/runs"))["runs"]

        items = listing()
        self.assertEqual(len(items), 3)
        self.assertEqual(len({i["id"] for i in items}), 3)
        self.assertEqual(len({i["project"] for i in items}), 2)
        self.assertEqual({i["projectName"] for i in items}, {"Library"})
        waiting = [i for i in items if i["state"] == "Awaiting input"]
        self.assertEqual(len(waiting), 2)
        bookmark = "/api/runs/" + waiting[0]["id"]
        self.assertTrue(json.loads(self.request(bookmark))["awaiting_input"])
        self.assertNotIn(str(self.project), json.dumps(items))
        (paths[0] / "checkpoint.md").write_text("in progress")
        self.assertEqual(
            sorted(i["state"] for i in listing()),
            ["Awaiting input", "Open", "Unavailable"],
        )
        self.configure("disable", other)
        self.assertEqual([i["state"] for i in listing()], ["Open"])
        self.request(bookmark, status=404)

    def test_disable_by_original_name_after_link_replacement(self):
        first = self.project / "first"
        second = self.project / "second"
        first.mkdir()
        second.mkdir()
        self.configure("enable", first)
        self.configure("enable", second)
        moved = first.rename(self.project / "moved")
        first.symlink_to(second, target_is_directory=True)
        self.configure("disable", first)
        first.unlink()
        moved.rename(first)
        self.assertTrue(self.configure("status", second)["visible"])
        self.assertFalse(self.configure("status", first)["visible"])

    def test_alternate_directory_name_cannot_duplicate_or_misreport_a_grant(self):
        original = self.project / "Books"
        alternate = self.project / "books"
        original.mkdir()
        self.configure("enable", original)
        # Exercise case folding where available and a rename on case-sensitive volumes.
        if not alternate.exists():
            original.rename(alternate)
        for action in ("disable", "status", "enable"):
            with self.subTest(action=action):
                with self.assertRaises(subprocess.CalledProcessError) as caught:
                    self.configure(action, alternate)
                self.assertIn(str(original).encode(), caught.exception.stderr)
        if not original.exists():
            alternate.rename(original)
        self.assertTrue(self.configure("status", original)["visible"])
        self.configure("disable", original)
        self.assertFalse(self.configure("status", alternate)["visible"])

    def test_delayed_registration_cannot_supersede_newer_receipt(self):
        with self.assertRaises(ValueError):
            mobile.registry.register(self.root, self.first)
        self.assertEqual(json.loads(self.request())["head"], self.head)

    def external(self, name="Case notes"):
        parent = self.project / name
        parent.mkdir()
        with patch.object(tempfile, "tempdir", str(parent)):
            maps.WorkMap.setUp(self)
        self.server.aliases = {}
        self.assertNotIn(
            self.root, [run.root for run in mobile.registry.catalog().values()]
        )

    def register_command(self, grant=None):
        return [
            sys.executable,
            "-B",
            str(maps.recovery.SKILL / "mobile_registry.py"),
            "register",
            "--project",
            str(self.project),
            "--records",
            str(self.root),
            "--head",
            self.head,
            "--grant",
            grant or self.runs.name,
        ]

    def test_web_service_receives_original_and_adopted_checkpoints(self):
        self.external()
        self.inspect()
        with (
            mobile.mobile_registration.listener(),
            patch.object(
                mobile.registry, "bind_pointer", wraps=mobile.registry.bind_pointer
            ) as receive,
        ):
            with patch.dict(
                os.environ, CLNY_MOBILE_GRANT=self.configure("status")["grant"]
            ):
                self.record()
            self.assertEqual(receive.call_count, 1)
            self.assertEqual(receive.call_args.kwargs["records"], str(self.root))
            self.assertNotIn("title", receive.call_args.kwargs)
            (pointer,) = [
                r for r in mobile.registry.catalog().values() if r.root == self.root
            ]
            self.adopt()
            self.assertEqual(receive.call_count, 2)
            self.assertEqual(receive.call_args.kwargs["head"], self.head)
            self.assertEqual(
                json.loads(self.request("/api/runs/" + pointer.id))["head"], self.head
            )
            self.inspect()
            self.assertEqual(receive.call_count, 2)
            self.request("/v1/runs", method="POST", status=501)

    def test_explicit_existing_pointer_never_copies_or_changes_the_journal(self):
        import shutil

        self.external()
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        with mobile.mobile_registration.listener():
            command = self.register_command()
            run = json.loads(subprocess.check_output(command))["mobile"]
            self.assertEqual(
                json.loads(subprocess.check_output(command))["mobile"], run
            )
            self.assertEqual(
                before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
            )
            self.assertEqual(len(list(self.runs.iterdir())), 1)
            self.assertNotIn(str(self.root).encode(), self.request("/api/runs"))
            self.assertEqual(
                json.loads(self.request("/api/runs/" + run))["head"], self.head
            )
        with mobile.mobile_registration.listener():
            self.record()
            self.assertEqual(mobile.registry.catalog()[run].receipt, self.head)
            self.assertNotEqual(
                subprocess.run(command, capture_output=True).returncode, 0
            )
            original = self.root.rename(self.root.with_name("moved"))
            self.root.symlink_to(original, target_is_directory=True)
            self.request("/api/runs/" + run, status=503)
            self.root.unlink()
            shutil.copytree(original, self.root)
            self.request("/api/runs/" + run, status=503)
            self.assertNotEqual(
                subprocess.run(self.register_command(), capture_output=True).returncode,
                0,
            )

    def test_registration_rejects_the_wrong_grant_and_concurrent_project_rebinding(
        self,
    ):
        self.external()
        other = self.project / "other"
        other.mkdir()
        wrong = self.configure("enable", other)["grant"]
        with mobile.mobile_registration.listener():
            self.assertNotEqual(
                subprocess.run(
                    self.register_command(wrong), capture_output=True
                ).returncode,
                0,
            )
            with ThreadPoolExecutor(max_workers=2) as pool:
                replies = list(
                    pool.map(
                        lambda _: json.loads(
                            subprocess.check_output(self.register_command())
                        )["mobile"],
                        range(2),
                    )
                )
            self.assertEqual(replies[0], replies[1])
            with self.assertRaises(ValueError):
                mobile.registry.publish_pointer(self.root, other, wrong, self.head)
            self.assertEqual(len(mobile.registry.catalog()), 2)
            self.assertEqual(
                mobile.registry.catalog()[replies[0]].project, self.runs.name
            )

    def test_lost_acknowledgement_reuses_commit_but_rejection_stays_private(self):
        self.external()

        def lose(request):
            mobile.registry.bind_pointer(**request)
            raise TimeoutError()

        with patch.object(mobile.mobile_registration, "post", side_effect=lose):
            run = mobile.registry.publish_pointer(
                self.root, self.project, self.runs.name, self.head
            )
        self.assertEqual(mobile.registry.catalog()[run].receipt, self.head)
        self.assertEqual(len(mobile.registry.catalog()), 2)
        with patch.object(
            mobile.mobile_registration, "post", side_effect=ValueError("rejected")
        ):
            with self.assertRaises(ValueError):
                mobile.registry.publish_pointer(
                    self.root, self.project, self.runs.name, self.head
                )
        self.assertEqual(len(mobile.registry.catalog()), 2)

    def test_private_http_rejects_invalid_requests_and_retired_locations(self):
        old = self.root
        grant = self.runs.name
        self.configure("disable")
        fresh = self.configure("enable")["grant"]
        with mobile.mobile_registration.listener():
            client = mobile.mobile_registration.Connection("localhost", timeout=2)
            for body, headers in [
                (b"{}", {}),
                (b"", {"Content-Length": "33000"}),
                # Reject the Origin header before reading any body. Sending a body
                # separately can race the server closing an already rejected request.
                (None, {"Origin": "https://example.org", "Content-Length": "2"}),
            ]:
                client.request(
                    "POST",
                    "/v1/runs",
                    body,
                    {"Content-Type": "application/json", **headers},
                )
                self.assertEqual(client.getresponse().status, 400)
                client.close()
            for key in (grant, fresh):
                with self.assertRaises(ValueError):
                    mobile.registry.publish_pointer(old, self.project, key, self.head)
            self.assertFalse(mobile.registry.catalog())

    def test_external_checkpoint_joins_a_running_viewer(self):
        self.server.aliases = {}
        base = self.project / "research notes"
        base.mkdir()
        with (
            patch.object(tempfile, "tempdir", str(base)),
            patch.dict(os.environ, CLNY_MOBILE_GRANT=self.runs.name),
        ):
            maps.WorkMap.setUp(self)
            runs = json.loads(self.request("/api/runs"))["runs"]
            self.assertEqual(len(runs), 2)
            self.assertNotIn(str(base), json.dumps(runs))
            (pointer,) = [
                r for r in mobile.registry.catalog().values() if r.root == self.root
            ]
            url = "/api/runs/" + pointer.id
            self.assertEqual(json.loads(self.request(url))["head"], self.head)
            self.adopt()
            self.change("--record", "Another checkpoint")
            self.assertEqual(json.loads(self.request(url))["head"], self.head)
            self.assertEqual(len(mobile.registry.catalog()), 2)
            self.configure("disable")
            self.request(url, status=404)
            self.configure("enable")
            self.change("--record", "The grant was retired")
            self.assertFalse(mobile.registry.catalog())

    def test_inflight_hide_drops_metadata_and_rejects_detail(self):
        read = mobile.verified_map

        def withdraw(*args):
            data = read(*args)
            self.configure("disable")
            return data

        with patch.object(mobile, "verified_map", side_effect=withdraw):
            self.assertEqual(json.loads(self.request("/api/runs")), {"runs": []})
        self.request(PATH, status=404)

    def test_foreground_proxy_releases_listener_after_exit(self):
        with (
            patch.object(mobile, "account", return_value=(HOST, LOGIN)),
            patch.object(mobile.subprocess, "Popen") as start,
        ):
            proxy = start.return_value.__enter__.return_value
            proxy.wait.return_value = 0
            self.assertEqual(
                mobile.serve("ts", 14447, {"library": ("Catalog", self.root)}), 0
            )
            argv = start.call_args.args[0]
            self.assertEqual(argv[:3], ["ts", "serve", "--https=14447"])
            self.assertEqual(len(argv), 4)
            self.assertTrue(argv[-1].startswith("http://127.0.0.1:"))
            with closing(
                HTTPConnection("127.0.0.1", int(argv[-1].split(":")[-1]), timeout=1)
            ) as connection:
                with self.assertRaises(ConnectionRefusedError):
                    connection.connect()

    def test_existing_routes_and_disconnected_nodes_prevent_start(self):
        node = dict(UserID=1, DNSName="library.example.ts.net.", Online=True)
        account = dict(
            Self=node, BackendState="Running", User={"1": {"LoginName": LOGIN}}
        )
        for config in (
            {"TCP": {"14447": {}}},
            {"Foreground": {"existing": {"TCP": {"14447": {}}}}},
        ):
            with (
                patch.object(mobile, "command", side_effect=[account, config]),
                self.assertRaises(ValueError),
            ):
                mobile.account("ts", 14447)
        node["Online"] = False
        with (
            patch.object(mobile, "command", return_value=account),
            self.assertRaises(ValueError),
        ):
            mobile.account("ts", 14447)
