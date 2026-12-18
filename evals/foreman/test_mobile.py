"""Check the phone reader through its loopback HTTP interface with synthetic journal records."""

from contextlib import closing
from http.client import HTTPConnection
import json
import sys
from threading import Thread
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
            self.assertIn(
                "frame-ancestors 'none'", response.headers["Content-Security-Policy"]
            )
            if status == 200:
                self.assertIn(
                    "text/html" if path == "/" else "application/json",
                    response.headers["Content-Type"],
                )
            return response.read()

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
        self.assertEqual(
            json.loads(self.request("/api/runs")),
            {"runs": [{"id": "library", "label": "Catalog"}]},
        )

    def test_current_reads_ignore_local_html_and_reject_lost_receipts(self):
        page = self.root / "work-map.html"
        page.write_text("<script>never serve this</script>")
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.assertIn(b"/mobile.js", self.request("/"))
        self.assertEqual(json.loads(self.request())["head"], self.head)
        self.assertEqual(
            {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before
        )
        self.spec["steps"][0]["what"] = "Updated account"
        self.record()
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
