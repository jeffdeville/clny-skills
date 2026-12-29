"""Guard checkpoint publishing and track delivery of maps and reports to the configured storage."""

from contextlib import contextmanager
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
from time import monotonic, sleep
from uuid import uuid4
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
        if guarded():
            raise Problem("cannot update the publication cache") from None


@contextmanager
def upload_turn(root, progress, deadline):
    """Serialize the storage cache and network only. Local checkpoints can still advance."""
    if not guarded():
        yield
        return
    if progress is None:
        raise Problem("publication tracking unavailable")
    try:
        import fcntl
    except ImportError:
        raise Problem("guard requires directory locking") from None
    descriptor = os.open(root, os.O_RDONLY)
    try:
        while monotonic() < deadline:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                sleep(.05)
        else:
            raise Problem("previous upload still running")
        if not os.path.samestat(os.fstat(progress[0].fileno()), (root / PROGRESS).stat()):
            raise Problem("superseded by a newer upload attempt")
        yield
    finally:
        os.close(descriptor)


def send(config, root, page, title, now, deadline):
    """Every version gets a new name. Names count down so that a listing starts with the newest."""
    path = root / STATE
    destination = sha256(config["url"].encode()).hexdigest()[:16]
    if guarded() and (path.is_symlink() or (path.exists() and not path.is_file())):
        raise Problem("reserved publication cache in use")
    state = read_state(path)
    if guarded() and state is None and path.exists():
        raise Problem("unrecognized publication cache")
    if state is None:
        state = dict(folder=run_folder(root, title), pages={})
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
        if guarded() and name in state["pages"]:
            # A lost reply may mean storage accepted the new version. Never let
            # the old digest suppress a later restoration of the old content.
            del state["pages"][name]
            write_state(path, state)
        if guarded() and monotonic() >= deadline:
            raise Problem("upload time limit reached")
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
        return lambda progress=None: status

    def upload(progress=None):
        result = []
        deadline = monotonic() + LIMIT

        def work():
            try:
                with upload_turn(root, progress, deadline):
                    result.append(send(config, root, page, title, now, deadline))
            except Exception as error:
                result.append(f"failed: {explain(error)}")

        thread = Thread(target=work, daemon=True)
        thread.start()
        thread.join(LIMIT)
        return result[0] if result else f"failed: no answer within {LIMIT} seconds"

    return upload


PROGRESS = ".publication.jsonl"


def guarded():
    return os.environ.get("CLNY_PUBLISH_GUARD") == "1"


def check_permission():
    """Catch accidental sandboxed invocations. The host still owns approval."""
    if guarded() and os.environ.get("CODEX_SANDBOX"):
        raise ValueError("CLNY publishing guard: nothing saved. For this command request escalated "
                         "permissions: Uploads this run’s pages to the owner’s private storage.")


def destination():
    url = os.environ.get("CLNY_PUBLISH_URL", "").strip().rstrip("/")
    return sha256(url.encode()).hexdigest()[:16] if url else None


def read_progress(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a local publication record")
    with path.open("rb") as stream:
        start = json.loads(stream.readline(1024))
        if not isinstance(start, dict) or start.get("clny_publication") != 1:
            raise ValueError("unrecognized publication record")
        return start, stream.readline(1024)


def check_paths(root, protected):
    reserved = {STATE, PROGRESS}
    manifest = root.parent / "SHA256SUMS"
    paths = {root.name + "/" + name for name in reserved}
    if reserved.intersection(protected) or (manifest.exists() and any(
        line.split(maxsplit=1)[-1] in paths
        for line in manifest.read_text().splitlines() if line.strip()
    )):
        raise ValueError("reserved publication files in use")


def inspect_publication(root, head, protected=()):
    """Report only known outcomes for this destination and verified receipt."""
    if not guarded():
        return None
    status = "missing"
    try:
        check_paths(root, protected)
        start, result = read_progress(root / PROGRESS)
        if start.get("head") == head and start.get("destination") == destination():
            status = "pending"
            if result:
                outcome = json.loads(result)
                if (isinstance(outcome, dict) and outcome.get("attempt") == start["attempt"]
                        and outcome.get("status") in ("sent", "unchanged", "failed")):
                    status = outcome["status"]
    except (OSError, ValueError, KeyError):
        pass
    if status not in ("sent", "unchanged"):
        print(f"Publication {status}. Verify the receipt and use an escalated --refresh-map "
              "without repeating the operation.", file=sys.stderr)
    return status


def start_progress(root, head, protected):
    """Replace the pending record before rendering. Retain this attempt's own descriptor.

    Another checkpoint can start during the upload, even at the same head. Appending
    to this open file cannot complete the replacement installed by that checkpoint.
    """
    path = root / PROGRESS
    check_paths(root, protected)
    if path.is_symlink():
        raise ValueError("reserved publication record in use")
    if path.exists():
        read_progress(path)
    attempt = uuid4().hex
    start = dict(clny_publication=1, head=head, destination=destination(), attempt=attempt, status="pending")
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        staged = Path(tmp) / PROGRESS
        stream = staged.open("xb", buffering=0)
        try:
            stream.write((json.dumps(start) + "\n").encode())
            staged.replace(path)
        except BaseException:
            stream.close()
            raise
    return stream, attempt


def begin(root, head, protected=()):
    if guarded():
        try:
            return start_progress(root, head, protected)
        except (OSError, ValueError):
            print("Publication tracking unavailable. Ignore any earlier status for this receipt.",
                  file=sys.stderr)
    return None


def finish(uploads, progress=None):
    """Keep standard output for the receipt. A parser reads it."""
    if not uploads and not guarded():
        return
    if guarded() and not progress:
        result = "failed: publication tracking unavailable"
    elif uploads:
        result = uploads[0](progress)
    elif not destination():
        result = "failed: set CLNY_PUBLISH_URL"
    else:
        result = "failed: no upload prepared, check the work map"
    if progress:
        stream, attempt = progress
        status = "failed" if result.startswith("failed:") else ("unchanged" if result == "0 sent" else "sent")
        try:
            with stream:
                stream.write((json.dumps(dict(attempt=attempt, status=status)) + "\n").encode())
        except OSError:
            print("Publication tracking unavailable. Verify publication on recovery.", file=sys.stderr)
    print("Published pages:", result, file=sys.stderr)
