"""Receive checkpoint pointers over private, same-user HTTP without exposing a write route to Tailscale."""

from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler
import json
import os
from pathlib import Path
import re
import socket
import socketserver
import stat
import tempfile
from threading import Thread

import mobile_registry as registry


ROUTE = "/v1/runs"
LIMIT = 32768


def private_folder(folder):
    info = folder.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.getuid()
        or info.st_mode & 0o077
    ):
        raise ValueError("Expected an owner-only registration directory")


def endpoint():
    folder = registry.home()
    private_folder(folder)
    pointer = folder / "registration"
    if pointer.is_symlink():
        raise ValueError("Unexpected registration link")
    path = Path(pointer.read_text())
    if (
        not path.is_absolute()
        or path.name != "register.sock"
        or path.resolve(strict=True) != path
    ):
        raise ValueError("Unexpected registration address")
    private_folder(path.parent)
    info = path.lstat()
    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
        raise ValueError("Unexpected registration socket")
    return path


class Connection(HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(str(endpoint()))


def post(request):
    if os.name != "posix":
        raise OSError("Local sockets unavailable")
    payload = json.dumps(request)
    if len(payload) > LIMIT:
        raise ValueError("Registration request too large")
    client = Connection("localhost", timeout=2)
    try:
        client.request("POST", ROUTE, payload, {"Content-Type": "application/json"})
        response = client.getresponse()
        if response.status != 200:
            raise ValueError("Registration refused. Check permission and checkpoint.")
        run = json.loads(response.read(256))["id"]
        if not re.fullmatch("[0-9a-f]{32}", run):
            raise ValueError("Invalid registration response")
        return run
    except HTTPException as error:
        raise OSError("Registration interrupted") from error
    finally:
        client.close()


class Registration(BaseHTTPRequestHandler):
    timeout = 3

    def log_message(self, *args):
        pass

    def handle(self):
        try:
            super().handle()
        except OSError:
            # A disconnected writer can safely retry the same checkpoint.
            pass

    def do_POST(self):
        try:
            lengths = self.headers.get_all("Content-Length", [])
            if (
                self.path != ROUTE
                or self.headers.get_all("Host") != ["localhost"]
                or self.headers.get_all("Content-Type") != ["application/json"]
                or "Transfer-Encoding" in self.headers
                or "Origin" in self.headers
                or len(lengths) != 1
                or not 0 < int(lengths[0]) <= LIMIT
            ):
                raise ValueError()
            length = int(lengths[0])
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError()
            request = json.loads(body)
            if not isinstance(request, dict) or not all(
                isinstance(v, str) for v in request.values()
            ):
                raise ValueError()
            run = registry.bind_pointer(**request)
        except (ValueError, OSError, TypeError, RuntimeError, registry.sqlite3.Error):
            self.send_response(400)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        payload = json.dumps(dict(id=run)).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


@contextmanager
def listener():
    """The foreground viewer owns this socket. Keep its path short even for long home paths."""
    if os.name != "posix":
        yield
        return
    folder = registry.home()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    private_folder(folder)
    pointer = folder / "registration"
    with tempfile.TemporaryDirectory(prefix="clny-", dir="/tmp") as tmp:
        path = Path(tmp).resolve() / "register.sock"
        with socketserver.UnixStreamServer(str(path), Registration) as server:
            with tempfile.TemporaryDirectory(dir=folder) as stage:
                address = Path(stage) / "address"
                address.write_text(str(path))
                address.replace(pointer)
            thread = Thread(target=server.serve_forever, args=(0.1,), daemon=True)
            thread.start()
            try:
                yield
            finally:
                server.shutdown()
                thread.join()
                if pointer.exists() and pointer.read_text() == str(path):
                    pointer.unlink()
