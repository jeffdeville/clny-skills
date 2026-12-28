"""Publish pages to a local stand-in for storage, including failures and a missing setup."""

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
        self.server.hold.wait()
        code = next((c for part, c in self.server.refuse.items() if part in self.path), 200)
        if code == 200:
            self.server.objects.append((self.path, self.headers, body))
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
        maps.WorkMap.setUp(self)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Storage)
        self.server.objects, self.server.refuse, self.server.hold = [], {}, Event()
        self.server.hold.set()
        Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        clean = {k: v for k, v in os.environ.items()
                 if not k.startswith(("CLNY_", "CLAUDE", "CODEX")) and not k.lower().endswith("_proxy")}
        environment = patch.dict(os.environ, dict(
            clean, HOME=home.name, CLNY_PUBLISH_ID="writer", CLNY_PUBLISH_SECRET="synthetic-secret",
            CLNY_PUBLISH_URL=f"http://127.0.0.1:{self.server.server_port}/pages/"), clear=True)
        environment.start()
        self.addCleanup(environment.stop)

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
        self.assertEqual(self.refresh()["status"], "current")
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
