"""Send finished pages to the storage named by the environment. Without CLNY_PUBLISH_URL this does nothing."""

from datetime import datetime, timedelta, timezone
import gzip
from hashlib import sha256
import hmac
from html import unescape
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import socket
import ssl
import subprocess
import sys
import tempfile
from threading import Thread
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import ProxyHandler, Request, build_opener, getproxies

STATE = ".published.json"
# A stalled network can delay a checkpoint by this much, never stop it.
LIMIT = 45
# Storage may expire old pages. Send an unchanged report again while its run is active.
RESEND = timedelta(days=7)
TAIL = 256 * 1024
# The replay repeats the whole history at every checkpoint. The map already carries the run.
REPLAY = b"<title>Colony replay</title>"


class Problem(ValueError):
    """A reason that is safe to print: it names no address or key."""


def explain(error):
    """Library messages can quote the address, the key or the path. Logs may be public."""
    if isinstance(error, HTTPError):
        return f"storage answered {error.code}"
    reason = error.reason if isinstance(error, URLError) else error
    if isinstance(reason, Problem):
        return str(reason)
    if str(reason).startswith("Tunnel connection failed"):
        return "the proxy refused the storage address"
    for kind, words in ((socket.gaierror, "storage address not found"), (TimeoutError, "storage did not answer"),
                        (ConnectionRefusedError, "connection refused"), (ssl.SSLError, "secure connection failed")):
        if isinstance(reason, kind):
            return words
    return type(reason).__name__


def mac(key, message):
    return hmac.new(key, message.encode(), sha256).digest()


def send_to(address, parts, content, headers, proxy):
    """Connect to a fixed address and still check the certificate against the storage's name."""
    port = parts.port or 443
    route = urlsplit(proxy or getproxies().get("https") or "")
    connection = HTTPConnection(route.hostname or address, route.port or port, timeout=10)
    try:
        if route.hostname:
            connection.set_tunnel(address, port)
        connection.connect()
        connection.sock = ssl.create_default_context().wrap_socket(connection.sock, server_hostname=parts.hostname)
        connection.request("PUT", parts.path, content, headers)
        response = connection.getresponse()
        if response.status >= 300:
            raise HTTPError(parts.geturl(), response.status, response.reason, response.headers, None)
    finally:
        connection.close()


def put(url, content, *, key_id, secret, region="us-east-1", headers=None, proxy=None, address=None):
    """Upload one object with AWS Signature Version 4, which S3 compatible stores accept."""
    parts = urlsplit(url)
    if parts.scheme != "https" and parts.hostname not in ("127.0.0.1", "localhost"):
        raise Problem("storage address must use https")
    when = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    digest = sha256(content).hexdigest()
    sent = {k.lower(): v for k, v in (headers or {}).items()}
    sent.update({"host": parts.netloc, "x-amz-content-sha256": digest, "x-amz-date": when})
    names = ";".join(sorted(sent))
    lines = "".join(f"{k}:{sent[k]}\n" for k in sorted(sent))
    request = "\n".join(("PUT", parts.path, "", lines, names, digest))
    scope = f"{when[:8]}/{region}/s3/aws4_request"
    key = ("AWS4" + secret).encode()
    for part in scope.split("/"):
        key = mac(key, part)
    signature = mac(key, "\n".join(("AWS4-HMAC-SHA256", when, scope, sha256(request.encode()).hexdigest()))).hex()
    sent["authorization"] = (
        f"AWS4-HMAC-SHA256 Credential={key_id}/{scope}, SignedHeaders={names}, Signature={signature}"
    )
    if address:
        return send_to(address, parts, content, sent, proxy)
    upload = Request(url, data=content, headers=sent, method="PUT")
    if proxy:
        # The storage's own route wins over the machine's proxy and its exceptions.
        upload.set_proxy(urlsplit(proxy).netloc, "http")
    with build_opener(*([ProxyHandler({})] if proxy else [])).open(upload, timeout=10):
        pass


def settings():
    """An incomplete setup is an error, not silence."""
    def read(name):
        return os.environ.get(name, "").strip()

    found = dict(url=read("CLNY_PUBLISH_URL").rstrip("/"), region=read("CLNY_PUBLISH_REGION") or "us-east-1",
                 proxy=read("CLNY_PUBLISH_PROXY"), address=read("CLNY_PUBLISH_ADDRESS"))
    for field, name in (("key_id", "CLNY_PUBLISH_ID"), ("secret", "CLNY_PUBLISH_SECRET")):
        found[field] = read(name)
        if not found[field]:
            raise Problem("set " + name)
    return found


def tail(path):
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - TAIL))
        return stream.read().decode("utf-8", "replace").splitlines()


def last_value(path, wanted, field):
    """Find the newest matching record near the end of a client's log. Logs can be huge."""
    for line in reversed(tail(path)):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and wanted.items() <= row.items() and isinstance(row.get(field), str):
            return row[field].strip()
    return None


def chat_title():
    """Best effort. Neither client documents these files, so any surprise falls back to the run title."""
    try:
        home = Path.home()
        session = os.environ.get("CLAUDE_CODE_SESSION_ID")
        if session and re.fullmatch(r"[\w-]+", session):
            projects = Path(os.environ.get("CLAUDE_CONFIG_DIR", home / ".claude")) / "projects"
            for log in projects.glob(f"*/{session}.jsonl"):
                return (last_value(log, {"type": "custom-title"}, "customTitle")
                        or last_value(log, {"type": "ai-title"}, "aiTitle"))
        thread = os.environ.get("CODEX_THREAD_ID")
        if thread:
            index = Path(os.environ.get("CODEX_HOME", home / ".codex")) / "session_index.jsonl"
            return last_value(index, {"id": thread}, "thread_name")
    except Exception:
        pass
    return None


def slug(value, size=60):
    return re.sub(r"[^a-z0-9]+", "-", value.lower())[:size].strip("-") or "run"


def repository():
    project = Path(os.environ.get("CLNY_PROJECT_ROOT") or Path.cwd())
    try:
        remote = subprocess.run(["git", "-C", str(project), "config", "--get", "remote.origin.url"],
                                capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        remote = ""
    return slug(re.split(r"[/:]", remote.rstrip("/"))[-1].removesuffix(".git") or project.resolve().name)


def run_folder(root, title):
    """Name a run after its first checkpoint, so a later title change keeps the same folder."""
    first = next(iter(sorted(root.glob("*/00000001.json"))), None)
    day = datetime.now(timezone.utc).date().isoformat()
    identity = str(root).encode()
    if first:
        identity = first.read_bytes()
        entry = json.loads(identity)
        day = entry["at"][:10]
        title = entry["snapshot"]["title"]
    return f"{repository()}/{day}-{slug(title)}-{sha256(identity).hexdigest()[:8]}"


def header_text(title):
    """Storage allows 2 KB of metadata, and a client can cut a title in the middle of an emoji."""
    encoded = ""
    for letter in title[:200]:
        part = quote(letter.encode("utf-8", "replace"), safe="")
        if len(encoded) + len(part) > 1500:
            break
        encoded += part
    return encoded


def report_title(content, name):
    match = re.search(rb"<title[^>]*>(.*?)</title>", content[:65536], re.I | re.S)
    title = unescape(match[1].decode("utf-8", "replace")) if match else ""
    return " ".join(title.split()) or name


def read_state(path):
    try:
        state = json.loads(path.read_text())
        if isinstance(state["folder"], str) and isinstance(state["pages"], dict):
            return state
    except (OSError, ValueError, KeyError, TypeError):
        pass  # The worst result of a lost record is sending the current pages twice.
    return None


def write_state(path, state):
    try:
        with tempfile.TemporaryDirectory(dir=path.parent) as folder:
            staged = Path(folder) / path.name
            staged.write_text(json.dumps(state, sort_keys=True))
            staged.replace(path)
    except OSError:
        pass


def send(config, root, page, title, now):
    """Every version gets a new name. Names count down so that a listing starts with the newest."""
    path = root / STATE
    destination = sha256(config["url"].encode()).hexdigest()[:16]
    state = read_state(path) or dict(folder=run_folder(root, title), pages={})
    if state.get("destination") != destination:
        state.update(destination=destination, pages={})
    pages = [("work-map.html", page)] + [
        (p.name, p) for p in sorted(root.glob("*.html"))
        if p.name != "work-map.html" and p.is_file() and not p.is_symlink()
    ]
    stamp = f"{9999999999999 - int(now.timestamp() * 1000):013d}-{now:%Y%m%dT%H%M%SZ}"
    sent = 0
    failed = []
    for name, content in pages:
        report = isinstance(content, Path)
        if report:
            content = content.read_bytes()
        if report and REPLAY in content[:1024]:
            continue
        digest = sha256(content).hexdigest()
        old, at = state["pages"].get(name, (None, None))
        if old == digest and (not report or now - datetime.fromisoformat(at) < RESEND):
            continue
        key = f"reports/{stamp}-{slug(name.removesuffix('.html'))}" if report else f"maps/{stamp}"
        label = report_title(content, name) if report else chat_title() or title
        try:
            put(f"{config['url']}/{state['folder']}/{key}.html", gzip.compress(content, mtime=0),
                key_id=config["key_id"], secret=config["secret"], region=config["region"], proxy=config["proxy"],
                address=config["address"],
                headers={"content-type": "text/html; charset=utf-8", "content-encoding": "gzip",
                         "x-amz-meta-title": header_text(label)})
        except HTTPError as error:
            failed.append(f"{name}: {explain(error)}")
            continue
        state["pages"][name] = [digest, now.isoformat()]
        write_state(path, state)
        sent += 1
    if failed:
        raise Problem("; ".join(failed))
    return f"{sent} sent"


def prepare(root, render, title):
    """Render now, while the caller holds the run. Return the upload for later, or None when publishing is off.

    The upload waits on a network. Call it after releasing the run and printing its receipt, so that
    stopping it loses nothing. It returns a short status and never raises.
    """
    if not os.environ.get("CLNY_PUBLISH_URL"):
        return None
    now = datetime.now(timezone.utc)
    try:
        config, page = settings(), render()
    except Exception as error:
        status = f"failed: {explain(error)}"
        return lambda: status

    def upload():
        result = []

        def work():
            try:
                result.append(send(config, root, page, title, now))
            except Exception as error:
                result.append(f"failed: {explain(error)}")

        thread = Thread(target=work, daemon=True)
        thread.start()
        thread.join(LIMIT)
        return result[0] if result else f"failed: no answer within {LIMIT} seconds"

    return upload


def finish(uploads):
    """Keep standard output for the receipt. A parser reads it."""
    for upload in uploads:
        print("Published pages:", upload(), file=sys.stderr)
