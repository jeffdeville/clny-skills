"""Run one authorized local check and retain its exit comparison and input fingerprints."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import time


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse diagnostics can repeat private values.
        self.exit(2, "Invalid measurement. See --help.\n")


def arguments():
    parser = Parser(description=__doc__, allow_abbrev=False,
                    epilog="Append -- followed by the check executable and its arguments.")
    parser.add_argument("--assignment", required=True)
    parser.add_argument("--case", required=True)
    parser.add_argument("--attempt", required=True, type=int)
    parser.add_argument("--input", required=True, action="append", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--expect-exit", type=int, default=0)
    parser.add_argument("--timeout", type=int, default=30, help="seconds")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if (not args.assignment.strip() or not args.case.strip()
            or not 1 <= args.attempt <= 999999 or not 0 <= args.expect_exit <= 255
            or not 1 <= args.timeout <= 86400):
        parser.error("invalid request")
    if len(args.command) < 2 or args.command[0] != "--" or not args.command[1]:
        parser.error("missing command")
    args.command = args.command[1:]
    return args


def fingerprint(paths):
    """Bind each supplied path and its bytes in argument order, with fixed-size boundaries."""
    total = sha256()
    for path in paths:
        digest = sha256()
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("expected regular input")
            for chunk in iter(lambda: stream.read(65536), b""):
                digest.update(chunk)
        total.update(sha256(os.fsencode(path)).digest())
        total.update(digest.digest())
    return total.hexdigest()


def run_check(command, timeout):
    try:
        process = subprocess.Popen(command, start_new_session=True, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return None, "launch"
    try:
        code = process.wait(timeout)
        return (code, None) if code >= 0 else (None, "signal")
    except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
        return None, "timeout" if isinstance(error, subprocess.TimeoutExpired) else "interrupt"


def measure(args, before):
    start = time.monotonic_ns()
    observed, reason = run_check(args.command, args.timeout)
    duration = (time.monotonic_ns() - start) // 1_000_000
    try:
        after = fingerprint(args.input)
    except (OSError, ValueError):
        after = None
    if reason:
        status = "interrupted"
    elif before != after:
        status = "changed"
    else:
        status = "matched" if observed == args.expect_exit else "mismatched"

    argv = json.dumps(args.command, separators=(",", ":")).encode()
    return dict(version=1, assignment_sha256=sha256(args.assignment.encode()).hexdigest(),
                case_sha256=sha256(args.case.encode()).hexdigest(), attempt=args.attempt,
                argv_sha256=sha256(argv).hexdigest(),
                before_sha256=before, after_sha256=after, input_count=len(args.input),
                expected_exit=args.expect_exit, observed_exit=observed,
                timeout_seconds=args.timeout, duration_ms=duration, status=status, reason=reason)


def main():
    args = arguments()
    try:
        before = fingerprint(args.input)
        # Reserve before launch. A partial file after a crash also prevents an implicit retry.
        fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "wb") as output:
            receipt = measure(args, before)
            data = (json.dumps(receipt, sort_keys=True) + "\n").encode()
            output.write(data)
    except (OSError, ValueError, KeyboardInterrupt):
        print("Measurement unavailable. Check inputs and destination before retrying.", file=sys.stderr)
        return 2
    status = receipt["status"]
    print(json.dumps(dict(status=status, sha256=sha256(data).hexdigest())))
    return {"matched": 0, "mismatched": 1}.get(status, 2)


if __name__ == "__main__":
    sys.exit(main())
