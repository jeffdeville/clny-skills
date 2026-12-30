"""Publish pages to a local stand-in for storage, including failures and a missing setup."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
from threading import Event, Thread
import time
import unittest
from unittest.mock import patch
from urllib.parse import unquote

import test_work_map as maps

sys.path.insert(0, str(maps.recovery.SKILL))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import deploy_site
import publish


class Storage(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_PUT(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.received.set()
        self.server.hold.wait()
        code = next((c for part, c in self.server.refuse.items() if part in self.path), 200)
        if code == 200:
            self.server.objects.append((self.path, self.headers, body))
        if self.server.drop:
            return
        self.send_response(code)
        self.send_header("Content-Length", "0")
        self.end_headers()


class Publishing(unittest.TestCase):
    save = maps.WorkMap.save
    inspect = maps.WorkMap.inspect
    cli = maps.WorkMap.cli
    change = maps.WorkMap.change
    page = maps.WorkMap.page
    view = maps.WorkMap.view
    record_original = maps.WorkMap.record_original
    adopt = maps.WorkMap.adopt
    refresh = maps.WorkMap.refresh

    def setUp(self):
        clean = {k: v for k, v in os.environ.items()
                 if not k.startswith(("CLNY_", "CLAUDE", "CODEX")) and not k.lower().endswith("_proxy")}
        environment = patch.dict(os.environ, clean, clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        maps.WorkMap.setUp(self)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Storage)
        self.server.objects, self.server.refuse, self.server.hold = [], {}, Event()
        self.server.hold.set()
        self.server.received, self.server.drop = Event(), False
        Thread(target=self.server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        os.environ.update(HOME=home.name, CLNY_PUBLISH_ID="writer", CLNY_PUBLISH_SECRET="synthetic-secret",
                          CLNY_PUBLISH_URL=f"http://127.0.0.1:{self.server.server_port}/pages/")

    @property
    def paths(self):
        return [path for path, _, _ in self.server.objects]

    def html(self, index=-1):
        return gzip.decompress(self.server.objects[index][2]).decode()

    def data(self):
        return json.JSONDecoder().raw_decode(self.html().split("const D=")[1])[0]

    def send(self, page=b"map", title="Find books"):
        upload = publish.prepare(self.root, lambda: page, title)
        return upload and upload()

    def original(self, *args):
        return subprocess.run(self.replay + ["--head", self.head, *args], capture_output=True, text=True)

    def test_guard_stops_first_write_and_refresh_before_changing_files(self):
        os.environ.update(CLNY_PUBLISH_GUARD="1", CODEX_SANDBOX="seatbelt")
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        first = subprocess.run(self.replay + ["--history", str(self.root / "first"), "--head", "start",
                                              "--record", "Begin"], capture_output=True, text=True)
        for result in (first, self.original("--record", "Later"), self.original("--refresh-map"),
                       self.cli("--adopt", "--fixed", "--head", self.head, "--owner", "coordinator")):
            self.assertEqual(result.returncode, 2)
            self.assertIn("request escalated", result.stderr)
            self.assertFalse(result.stdout)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        self.assertFalse((self.root / "first").exists())
        self.assertEqual(self.inspect()["publication"], "missing")
        self.assertEqual(self.original().returncode, 0)
        self.assertEqual(self.paths, [])

    def test_failed_report_recovers_without_another_decision(self):
        os.environ.update(CLNY_PUBLISH_GUARD="1", CODEX_SANDBOX_NETWORK_DISABLED="1")
        (self.root / "report.html").write_text("<title>Count</title>")
        self.server.refuse = {"/reports/": 403}
        result = self.original("--record", "Count", "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Published pages: failed:", result.stderr)
        self.head = result.stdout.splitlines()[0].split()[-1]
        self.checkpoint.write_text(f"History head {self.head}\n")
        self.assertEqual(self.inspect()["publication"], "failed")
        self.assertIn("--refresh-map", self.original().stderr)
        self.assertEqual(len(self.paths), 1)
        self.server.refuse = {}
        self.assertEqual(self.original("--refresh-map", "--record", "Duplicate").returncode, 2)
        self.assertIn("Published pages: 1 sent", self.original("--refresh-map").stderr)
        self.assertEqual(self.inspect()["publication"], "sent")
        self.assertIn("Published pages: 0 sent", self.original("--refresh-map").stderr)
        self.assertEqual(self.inspect()["publication"], "unchanged")
        self.assertEqual(len(self.paths), 2)
        self.assertEqual(self.inspect()["decisions"], 2)

    def test_guard_on_adopted_run_keeps_inspection_and_confirmation_local(self):
        os.environ["CLNY_PUBLISH_GUARD"] = "1"
        self.adopt()
        self.assertEqual(self.inspect()["publication"], "sent")
        original = self.head
        with patch.dict(os.environ, CODEX_SANDBOX="seatbelt"):
            for args in (["--record", "Record"], ["--claim", "read"], ["--finish", "read", "receipt"],
                         ["--refresh-map"]):
                result = self.cli("--head", self.head, "--owner", "coordinator", *args)
                self.assertEqual(result.returncode, 2)
                self.assertIn("request escalated", result.stderr)
            self.anchor.write_text(self.first)
            self.inspect("--head", self.first, "--owner", "coordinator", "--confirm", original)
            self.assertEqual(self.inspect()["head"], original)
        self.assertEqual(len(self.paths), 1)
        with patch.dict(os.environ, CLNY_PUBLISH_SECRET=""):
            self.change("--record", "Update")
        self.assertEqual(self.inspect()["publication"], "failed")
        self.change("--record", "Continue")
        self.assertEqual(self.inspect()["publication"], "sent")
        self.assertEqual(self.data()["head"], self.head)
        self.assertEqual(len(self.paths), 2)

    def test_late_upload_cannot_clear_newer_failure_for_the_same_head(self):
        os.environ["CLNY_PUBLISH_GUARD"] = "1"
        older = publish.begin(self.root, self.head)
        latest = publish.begin(self.root, self.head)
        publish.finish([lambda progress: "failed: connection refused"], latest)
        publish.finish([lambda progress: "1 sent"], older)
        self.assertEqual(self.inspect()["publication"], "failed")

    def test_missing_configuration_or_map_is_visible_on_recovery(self):
        os.environ["CLNY_PUBLISH_GUARD"] = "1"
        with patch.dict(os.environ, CLNY_PUBLISH_URL=""):
            result = self.original("--refresh-map")
            self.assertIn("Published pages: failed: set CLNY_PUBLISH_URL", result.stderr)
            self.assertEqual(self.inspect()["publication"], "failed")
        self.assertEqual(self.inspect()["publication"], "missing")
        self.page.write_text("Keep the owner's page")
        result = self.original("--refresh-map")
        self.assertIn("Published pages: failed: no upload prepared", result.stderr)
        self.assertEqual(self.inspect()["publication"], "failed")
        self.assertEqual(self.paths, [])
        self.assertEqual(self.page.read_text(), "Keep the owner's page")

    def test_reverting_an_inflight_report_restores_the_original_in_storage(self):
        os.environ["CLNY_PUBLISH_GUARD"] = "1"
        report = self.root / "book.html"
        report.write_text("A")
        self.assertIn("2 sent", self.original("--refresh-map").stderr)
        self.server.hold.clear()
        self.addCleanup(self.server.hold.set)
        report.write_text("B")
        self.server.received.clear()
        with ThreadPoolExecutor(2) as pool:
            try:
                first = pool.submit(self.original, "--refresh-map")
                self.assertTrue(self.server.received.wait(5))
                previous = (self.root / publish.PROGRESS).read_bytes()
                report.write_text("A")
                second = pool.submit(self.original, "--refresh-map")
                deadline = time.monotonic() + 5
                while (self.root / publish.PROGRESS).read_bytes() == previous and time.monotonic() < deadline:
                    time.sleep(.01)
                self.assertNotEqual((self.root / publish.PROGRESS).read_bytes(), previous)
            finally:
                self.server.hold.set()
        self.assertIn("1 sent", first.result().stderr)
        self.assertIn("1 sent", second.result().stderr)
        self.assertEqual([self.html(i) for i, p in enumerate(self.paths) if "/reports/" in p], ["A", "B", "A"])
        self.assertEqual(self.inspect()["publication"], "sent")

    def test_superseded_or_timed_out_waiter_cannot_publish_later(self):
        import fcntl

        os.environ["CLNY_PUBLISH_GUARD"] = "1"
        older = publish.begin(self.root, self.head)
        newer = publish.begin(self.root, self.head)
        self.addCleanup(older[0].close)
        self.addCleanup(newer[0].close)
        upload = publish.prepare(self.root, lambda: b"sample", "Books")
        self.assertIn("superseded", upload(older))
        lock = os.open(self.root, os.O_RDONLY)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with patch.object(publish, "LIMIT", .1):
                self.assertIn("failed:", upload(newer))
        finally:
            os.close(lock)
        self.assertFalse(self.server.received.wait(.2))
        self.assertEqual(upload(newer), "1 sent")

    def test_failed_cache_invalidation_prevents_sending_a_changed_page(self):
        os.environ["CLNY_PUBLISH_GUARD"] = "1"
        progress = publish.begin(self.root, self.head)
        self.addCleanup(progress[0].close)
        self.assertEqual(publish.prepare(self.root, lambda: b"before", "Books")(progress), "1 sent")
        with patch.object(Path, "replace", side_effect=OSError):
            result = publish.prepare(self.root, lambda: b"after", "Books")(progress)
        self.assertIn("failed: cannot update", result)
        self.assertEqual(len(self.paths), 1)
        self.assertEqual(self.html(), "before")

    def test_lost_reply_does_not_suppress_reverting_the_report(self):
        os.environ["CLNY_PUBLISH_GUARD"] = "1"
        report = self.root / "book.html"
        report.write_text("A")
        self.original("--refresh-map")
        report.write_text("B")
        self.server.drop = True
        self.assertIn("failed", self.original("--refresh-map").stderr)
        self.assertEqual(self.html(), "B")
        report.write_text("A")
        self.server.drop = False
        self.assertIn("1 sent", self.original("--refresh-map").stderr)
        self.assertEqual(self.html(), "A")

    def test_pinned_tracking_file_cannot_claim_a_new_refresh_succeeded(self):
        os.environ["CLNY_PUBLISH_GUARD"] = "1"
        self.original("--refresh-map")
        path = self.root / publish.PROGRESS
        digest = maps.recovery.sha(path)
        self.pin.write_text(f"{digest}  records/{path.name}\n")
        with patch.dict(os.environ, CLNY_PUBLISH_SECRET=""):
            self.assertIn("failed", self.original("--refresh-map").stderr)
        self.assertEqual(self.inspect()["publication"], "missing")
        self.assertEqual(digest, maps.recovery.sha(path))

    def test_progress_conflict_preserves_evidence_and_marks_upload_unconfirmed(self):
        os.environ["CLNY_PUBLISH_GUARD"] = "1"
        path = self.root / publish.PROGRESS
        path.symlink_to(self.outcome)
        result = self.original("--refresh-map")
        self.assertIn("tracking unavailable", result.stderr)
        self.assertIn("Published pages: failed", result.stderr)
        self.assertEqual(self.paths, [])
        self.assertTrue(path.is_symlink())
        self.assertEqual(self.outcome.read_text(), "Independent result")
        self.assertEqual(self.inspect()["publication"], "missing")
        path.unlink()
        path.write_text("Private local notes")
        result = self.original("--refresh-map")
        self.assertIn("tracking unavailable", result.stderr)
        self.assertNotIn("Private local notes", result.stderr)
        self.assertEqual(path.read_text(), "Private local notes")

    def test_guard_off_keeps_existing_sandbox_behavior(self):
        with patch.dict(os.environ, CODEX_SANDBOX="seatbelt"):
            self.record_original()
        self.assertEqual(len(self.paths), 1)
        self.assertFalse((self.root / ".publication.jsonl").exists())
        self.checkpoint.write_text(f"History head {self.head}\n")
        self.assertNotIn("publication", self.inspect())

    def test_each_checkpoint_adds_a_page_to_the_same_run(self):
        self.record_original()
        self.journal["title"] = "Another title"
        self.record_original("Rename the run")
        self.assertEqual(len(set(self.paths)), 2)
        self.assertEqual(self.paths, sorted(self.paths, reverse=True), "newest name must sort first")
        folders = {p.rsplit("/maps/", 1)[0] for p in self.paths}
        self.assertEqual(len(folders), 1)
        self.assertRegex(folders.pop(), r"^/pages/[a-z0-9-]+/\d{4}-\d\d-\d\d-[a-z0-9-]+-[0-9a-f]{8}$")
        self.assertEqual(self.data()["head"], self.head)
        headers = self.server.objects[-1][1]
        self.assertEqual(headers["content-type"], "text/html; charset=utf-8")
        self.assertEqual(headers["content-encoding"], "gzip")

    def test_published_map_includes_work_withheld_from_the_local_map(self):
        self.journal["work_map"] = dict(maps.catalog(), withheld=["audit-1"])
        self.record_original()
        self.assertIn("hidden", json.dumps(self.view()))
        self.assertNotIn("Use a title index", self.page.read_text())
        self.assertIn("Use a title index", self.html())
        self.assertFalse(any(row.get("hidden") for row in self.data()["rows"]))

    def test_held_operation_and_review_command(self):
        self.adopt()
        count = len(self.paths)
        self.inspect("--role", "Catalog reviewer")
        self.inspect()
        self.assertEqual(len(self.paths), count, "a read-only review must not publish")
        self.assertEqual(self.refresh()["status"], "current")
        self.assertEqual(len(self.paths), count, "an unchanged map is sent once")

    def test_stopping_an_upload_leaves_the_run_unlocked_with_its_receipt(self):
        os.environ["CLNY_PUBLISH_GUARD"] = "1"
        self.adopt()
        self.page.write_text(self.page.read_text() + "\n")
        (self.root / publish.STATE).unlink()
        self.server.hold.clear()
        run = subprocess.Popen([sys.executable, "-B", str(maps.recovery.SKILL / "recover.py"), str(self.root),
                                "--head", self.head, "--owner", "coordinator", "--refresh-map"],
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        output = ""
        while not output.endswith("\n}\n"):
            line = run.stdout.readline()
            self.assertTrue(line, output)
            output += line
        run.terminate()
        run.wait()
        run.stdout.close()
        self.server.hold.set()
        self.assertEqual(json.loads(output)["work_map"]["head"], self.head)
        self.assertEqual(self.inspect()["publication"], "pending")
        self.assertEqual(self.refresh()["status"], "current")
        self.assertEqual(self.inspect()["publication"], "sent")
        self.assertGreaterEqual(len(self.paths), 2)

    def test_failure_is_reported_and_retried_without_undoing_the_checkpoint(self):
        self.server.refuse = {"/maps/": 403}
        self.record_original()
        self.assertEqual(self.paths, [])
        self.assertEqual(self.view()["head"], self.head)
        self.assertEqual(self.send(), "failed: work-map.html: storage answered 403")
        self.server.refuse = {}
        self.assertEqual(self.send(), "1 sent")

    def test_unreachable_and_silent_storage(self):
        with patch.dict(os.environ, CLNY_PUBLISH_URL="http://127.0.0.1:9/pages"):
            self.assertRegex(self.send(), "^failed: connection refused$")
        self.server.hold.clear()
        with patch.object(publish, "LIMIT", 0.2):
            self.assertEqual(self.send(), "failed: no answer within 0.2 seconds")
        self.server.hold.set()

    def test_proxy_reaches_storage_that_has_no_direct_route(self):
        proxy = os.environ["CLNY_PUBLISH_URL"].rsplit("/pages", 1)[0]
        with patch.dict(os.environ, CLNY_PUBLISH_URL="http://localhost:9/pages", CLNY_PUBLISH_PROXY=proxy,
                        no_proxy="*"):
            self.assertEqual(self.send(), "1 sent")
        self.assertTrue(self.paths[0].startswith("http://localhost:9/pages/"))

    def test_fixed_address_still_checks_the_storage_name(self):
        pair = self.home / "pair.pem"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=books",
                        "-addext", "subjectAltName=DNS:storage.example", "-keyout", str(pair), "-out",
                        str(self.home / "books.pem")], check=True, capture_output=True)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(self.home / "books.pem", pair)
        self.server.socket = context.wrap_socket(self.server.socket, server_side=True)
        port = self.server.server_port
        with patch.dict(os.environ, SSL_CERT_FILE=str(self.home / "books.pem"), CLNY_PUBLISH_ADDRESS="127.0.0.1",
                        CLNY_PUBLISH_URL=f"https://storage.example:{port}/pages"):
            self.assertEqual(self.send(), "1 sent")
            self.assertEqual(self.server.objects[0][1]["host"], f"storage.example:{port}")
            self.server.refuse = {"/maps/": 403}
            self.assertEqual(self.send(b"new"), "failed: work-map.html: storage answered 403")
            with patch.dict(os.environ, CLNY_PUBLISH_URL=f"https://other.example:{port}/pages"):
                self.assertEqual(self.send(), "failed: secure connection failed")

    def test_setup_problems(self):
        with patch.dict(os.environ, CLNY_PUBLISH_SECRET=""):
            self.assertEqual(self.send(), "failed: set CLNY_PUBLISH_SECRET")
        with patch.dict(os.environ, CLNY_PUBLISH_URL="http://storage.example/pages"):
            self.assertEqual(self.send(), "failed: storage address must use https")
        with patch.dict(os.environ, CLNY_PUBLISH_ID="writer\nodd"):
            self.assertEqual(self.send(), "failed: ValueError", "a library message can quote the key")
        with patch.dict(os.environ, CLNY_PUBLISH_URL=""):
            self.assertIsNone(self.send())
        self.assertEqual(self.paths, [])
        self.assertFalse((self.root / publish.STATE).exists())

    def test_reports_are_sent_once_until_they_change_or_age(self):
        report = self.root / "Shelf report.html"
        report.write_text("<!doctype html><title>Shelves &amp;\n donations</title>")
        (self.root / "history.html").write_text("<!doctype html><title>Colony replay</title>")
        (self.root / "linked.html").symlink_to(report)
        self.assertEqual(self.send(), "2 sent")
        self.assertRegex(self.paths[-1], r"/reports/\d{13}-\d{8}T\d{6}Z-shelf-report\.html$")
        self.assertEqual(unquote(self.server.objects[-1][1]["x-amz-meta-title"]), "Shelves & donations")
        self.assertEqual(self.send(b"new map"), "1 sent")
        report.write_text("<!doctype html><title>Second count</title>")
        self.assertEqual(self.send(b"new map"), "1 sent")
        state = self.root / publish.STATE
        record = json.loads(state.read_text())
        old = datetime.now(timezone.utc) - timedelta(days=8)
        record["pages"] = {k: [d, old.isoformat()] for k, (d, _) in record["pages"].items()}
        state.write_text(json.dumps(record))
        self.assertEqual(self.send(b"new map"), "1 sent")
        self.assertIn("/reports/", self.paths[-1])

    def test_a_new_destination_receives_everything_again(self):
        self.assertEqual(self.send(), "1 sent")
        self.assertEqual(self.send(), "0 sent")
        with patch.dict(os.environ, CLNY_PUBLISH_URL=os.environ["CLNY_PUBLISH_URL"] + "new"):
            self.assertEqual(self.send(), "1 sent")
        self.assertEqual(self.paths[0].split("/")[2:4], self.paths[1].split("/")[3:5])

    def test_one_refused_report_does_not_hold_up_the_next(self):
        for name in "ab":
            (self.root / f"{name}.html").write_text(f"<!doctype html>{name}")
        self.server.refuse = {"Z-a.html": 413}
        self.assertEqual(self.send(), "failed: a.html: storage answered 413")
        self.assertEqual(len(self.paths), 2)

    def test_chat_title(self):
        self.assertIsNone(publish.chat_title())
        log = self.home / ".claude/projects/books/one.jsonl"
        log.parent.mkdir(parents=True)
        log.write_text("".join(json.dumps(r) + "\n" for r in (
            {"type": "ai-title", "aiTitle": "First guess"}, {"type": "ai-title", "aiTitle": "Donated books"},
            {"type": "user"}, ["odd"])) + "partial {")
        index = self.home / ".codex/session_index.jsonl"
        index.parent.mkdir()
        index.write_text('{"id":"two","thread_name":"Old"}\n{"id":"two","thread_name":"Shelves"}\n'
                         '{"id":"three","thread_name":"Other"}\n')
        with patch.dict(os.environ, CLAUDE_CODE_SESSION_ID="one"):
            self.assertEqual(publish.chat_title(), "Donated books")
            with log.open("a") as stream:
                stream.write('\n{"type":"custom-title","customTitle":"Bücher"}\n')
            self.send()
            self.assertEqual(unquote(self.server.objects[-1][1]["x-amz-meta-title"]), "Bücher")
            with log.open("a") as stream:
                stream.write(r'{"type":"custom-title","customTitle":"Books \ud83d"}' + "\n")
            self.assertEqual(self.send(b"cut emoji"), "1 sent")
            self.assertEqual(unquote(self.server.objects[-1][1]["x-amz-meta-title"]), "Books ?")
        self.assertLess(len(publish.header_text("\N{BOOKS}" * 300)), 1501)
        with patch.dict(os.environ, CODEX_THREAD_ID="two"):
            self.assertEqual(publish.chat_title(), "Shelves")

    def test_repository_name_ignores_the_checkout_folder(self):
        subprocess.run(["git", "init", "-q", str(self.home)], check=True)
        with patch.dict(os.environ, CLNY_PROJECT_ROOT=str(self.home)):
            for remote in ("git@github.com:reader/Town_Library.git", "https://example.org/reader/Town_Library/"):
                subprocess.run(["git", "-C", str(self.home), "config", "remote.origin.url", remote], check=True)
                self.assertEqual(publish.repository(), "town-library")

    def test_signature_matches_the_example_in_the_s3_documentation(self):
        sent = []
        with patch.object(publish, "datetime") as clock, patch.object(publish, "build_opener") as opener:
            clock.now.return_value = datetime(2013, 5, 24, tzinfo=timezone.utc)
            opener.return_value.open.side_effect = lambda request, timeout: sent.append(request) or open(os.devnull)
            publish.put("https://examplebucket.s3.amazonaws.com/test%24file.text", b"Welcome to Amazon S3.",
                        key_id="AKIAIOSFODNN7EXAMPLE", secret="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                        headers={"Date": "Fri, 24 May 2013 00:00:00 GMT",
                                 "x-amz-storage-class": "REDUCED_REDUNDANCY"})
        self.assertTrue(sent[0].get_header("Authorization").endswith(
            "98ad721746da40c64f1a55b78f14c238d841ea1380cd77a1b5971af0ece108bd"))

    def test_front_page_deploy(self):
        base = os.environ["CLNY_PUBLISH_URL"].rsplit("/pages", 1)[0]
        with patch.dict(os.environ), self.assertRaisesRegex(SystemExit, "CLNY_SITE_URL"):
            deploy_site.main()
        with patch.dict(os.environ, CLNY_SITE_URL=base + "/site", CLNY_SITE_ID="deploy", CLNY_SITE_SECRET="d",
                        CLNY_PAGES_URL=base + "/pages", CLNY_LIST_ID="reader", CLNY_LIST_SECRET="r"):
            deploy_site.main()
            path, _, body = self.server.objects[-1]
            self.assertEqual(path, "/site/index.html")
            self.assertIn(f'"pages": "{base}/pages"', body.decode())
            self.assertIn(f"connect-src {base};", body.decode())
            self.server.refuse = {"/site/": 403}
            with self.assertRaisesRegex(SystemExit, "^Front page not deployed: storage answered 403$"):
                deploy_site.main()


if __name__ == "__main__":
    unittest.main()
