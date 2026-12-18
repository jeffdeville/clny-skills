"""Serve the verified, reader-safe portion of named work maps to this machine's Tailscale user."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import signal
import subprocess
import sys
from threading import Thread
from urllib.parse import urlsplit

import recover


ASSETS = {
    "/": ("mobile.html", "text/html"),
    "/mobile.css": ("mobile.css", "text/css"),
    "/mobile.js": ("mobile.js", "text/javascript"),
}


def select(record, names):
    return {k: record[k] for k in names.split() if k in record}


def public_link(record, key):
    url = record.get(key, "")
    if not url.startswith("https://") or any(
        c.isspace() or c == "\\" or ord(c) < 32 for c in url
    ):
        return False
    parts = urlsplit(url)
    return bool(parts.hostname and parts.username is None)


def phone_view(view, revision):
    """Keep only visible relationships. The journal and local source bindings stay on the host."""
    result = select(view, "title summary head at")
    rows = []
    for row in view["rows"]:
        if row.get("hidden"):
            continue
        item = select(row, "id parent title role job trigger result next end")
        item["evidence"] = [
            select(e, "title url") for e in row["evidence"] if public_link(e, "url")
        ]
        item["findings"] = [
            select(f, "text criterion state gap") for f in row["findings"]
        ]
        rows.append(item)
    visible = {row["id"] for row in rows}
    for row in rows:
        if row["parent"] not in visible:
            row["parent"] = None
    steps = []
    for step in view["steps"]:
        if step.get("status") or not visible.issuperset(step["members"]):
            continue
        item = select(
            step, "id title branch members why what how example open significance"
        )
        changes = []
        for change in step.get("changes", []):
            entry = select(change, "kind text by ref status")
            if public_link(change, "source"):
                entry["source"] = change["source"]
            changes.append(entry)
        item["changes"] = changes
        item["decisions"] = [
            select(d, "kind at by reason current proposal")
            for d in step.get("decisions", [])
        ]
        steps.append(item)
    shown = {s["id"] for s in steps}
    branches = {s["branch"] for s in steps}
    restricted = len(rows) != len(view["rows"]) or len(steps) != len(view["steps"])
    if not restricted and "tracking" in view:
        result["tracking"] = view["tracking"]
    if not restricted:
        for step, original in zip(steps, view["steps"]):
            for edge in ("after", "informed_by"):
                step[edge] = [k for k in original.get(edge, []) if k in shown]
    return dict(
        result,
        rows=rows,
        steps=steps,
        restricted=restricted,
        revision=revision,
        branches=[
            select(b, "id title") for b in view["branches"] if b["id"] in branches
        ],
        revisions=[r for r in view["revisions"] if r["id"] in visible],
        gaps=sum(f["gap"] for row in rows for f in row["findings"]),
        issues=None if restricted else view["issues"],
    )


def identity(root):
    if root.resolve(strict=True) != root:
        raise ValueError("run moved")
    info = root.stat()
    first = recover.local(root, "decisions/00000001.json")
    return info.st_dev, info.st_ino, recover.digest(first.read_bytes())


def read_map(root, expected):
    # Re-read with the first receipt pinned. Refuse mixed generations, including
    # a changed control file or local report with an unchanged history head.
    if identity(root) != expected:
        raise ValueError("run replaced")
    first, revision, _, _ = recover.review_view(root, None)
    second, current, _, _ = recover.review_view(root, first["head"])
    if first != second or revision != current or identity(root) != expected:
        raise ValueError("work changed during read")
    return phone_view(second, current)


class Viewer(BaseHTTPRequestHandler):
    server_version = "Colony"
    sys_version = ""

    def log_message(self, *args):
        pass

    def send_error(self, code, *args):
        self.reply(code, "text/plain", b"Unavailable")

    def reply(self, code, content_type, content):
        self.send_response(code)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(content)

    def do_GET(self):
        host = self.server.host
        if (
            self.headers.get_all("Host") != [host]
            or self.headers.get_all("Tailscale-User-Login") != [self.server.login]
            or self.headers.get_all("Origin") not in (None, ["https://" + host])
        ):
            return self.send_error(403)
        if self.path in ASSETS:
            name, kind = ASSETS[self.path]
            try:
                content = Path(__file__).with_name(name).read_bytes()
            except OSError:
                return self.send_error(503)
            return self.reply(200, kind, content)
        runs = self.server.runs
        if self.path == "/api/runs":
            data = dict(runs=[dict(id=k, label=v[0]) for k, v in runs.items()])
        elif (
            self.path.startswith("/api/runs/")
            and (key := self.path.removeprefix("/api/runs/")) in runs
        ):
            try:
                data = read_map(*runs[key][1:])
            except (
                OSError,
                ValueError,
                TypeError,
                KeyError,
                RuntimeError,
                AttributeError,
                IndexError,
                OverflowError,
            ):
                return self.send_error(503)
        else:
            return self.send_error(404)
        self.reply(200, "application/json", json.dumps(data, allow_nan=False).encode())

    do_HEAD = do_GET


class LocalServer(ThreadingHTTPServer):
    def __init__(self, runs, host, login):
        self.runs = {
            key: (label, root.resolve(), identity(root.resolve()))
            for key, (label, root) in runs.items()
        }
        self.host, self.login = host, login
        super().__init__(("127.0.0.1", 0), Viewer)

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(10)
        return connection, address

    def handle_error(self, request, client_address):
        print("Work map request interrupted.", file=sys.stderr)


def command(cli, *args):
    return json.loads(subprocess.check_output([cli, *args, "--json"], timeout=15))


def account(cli, port):
    status = command(cli, "status")
    node = status["Self"]
    login = status["User"][str(node["UserID"])]["LoginName"]
    name = node["DNSName"].rstrip(".")
    if (
        status["BackendState"] != "Running"
        or not node["Online"]
        or not login
        or not name
        or not login.isascii()
        or not login.strip()
        or node.get("Tags")
    ):
        raise ValueError("expected a connected, user-owned device")
    config = command(cli, "serve", "status") or {}
    if any(
        str(port) in c.get("TCP", {})
        for c in [config, *config.get("Foreground", {}).values()]
    ):
        raise ValueError("choose an unused Serve port")
    return name + ("" if port == 443 else f":{port}"), login


def serve(cli, port, runs):
    host, login = account(cli, port)
    with LocalServer(runs, host, login) as server:
        backend = f"http://127.0.0.1:{server.server_port}"
        # The proxy owns a foreground Serve session. Stop it before releasing
        # the local port, including when the parent receives SIGTERM.
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with subprocess.Popen(
                [cli, "serve", f"--https={port}", backend], stdin=subprocess.DEVNULL
            ) as proxy:
                try:
                    return proxy.wait()
                finally:
                    if proxy.poll() is None:
                        proxy.terminate()
                        try:
                            proxy.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            proxy.kill()
        finally:
            server.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tailscale", default="tailscale", help="Tailscale CLI executable"
    )
    parser.add_argument(
        "--port", type=int, default=14447, help="unused tailnet HTTPS port"
    )
    parser.add_argument(
        "--run",
        nargs=3,
        metavar=("ID", "LABEL", "RECORDS"),
        action="append",
        required=True,
    )
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("invalid HTTPS port")
    runs = {}
    for key, label, directory in args.run:
        if (
            key in runs
            or not re.fullmatch("[a-z0-9][a-z0-9-]{0,63}", key)
            or not label.strip()
        ):
            parser.error("choose unique lowercase run IDs and nonempty labels")
        root = Path(directory).resolve(strict=True)
        if not root.is_dir():
            parser.error("expected a records directory")
        runs[key] = (label, root)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    return serve(args.tailscale, args.port, runs)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(f"Cannot start the private viewer. {error}")
