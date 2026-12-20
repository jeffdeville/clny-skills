"""Manage one opt-in macOS login service for this user's private work map viewer."""

import argparse
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile

import mobile

LABEL = "dev.clny.work-maps"
CLIENT = "/Applications/Tailscale.app/Contents/MacOS/Tailscale"
FILES = (
    "mobile.py",
    "mobile_registry.py",
    "mobile_registration.py",
    "mobile.html",
    "mobile.js",
    "mobile.css",
    "recover.py",
    "investigations.py",
    "strategy_review.py",
    "trial_evidence.py",
    "decision_history.py",
    "tracking.py",
    "replay.py",
    "work_map.py",
)


def launch(*args):
    return subprocess.run(
        ["/bin/launchctl", *args], text=True, capture_output=True, timeout=20
    )


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Service:
    def __init__(self):
        library = Path.home() / "Library"
        self.folder = library / "Application Support" / "CLNY" / "mobile"
        self.plist = library / "LaunchAgents" / (LABEL + ".plist")
        self.receipt = self.folder / "installed.plist"
        self.domain = f"gui/{os.getuid()}"
        self.target = self.domain + "/" + LABEL

    def live(self):
        result = launch("print", self.target)
        if result.returncode == 113:  # launchctl: service not found
            return None
        require(result.returncode == 0, "Cannot inspect this user's login service")
        # print is diagnostic text. An unknown format must never authorize bootout.
        lines = [line.strip() for line in result.stdout.splitlines()]
        origins = [line for line in lines if line.startswith("path = ")]
        require(
            origins == ["path = " + str(self.plist)],
            "Conflicting or unknown service origin",
        )
        return "running" if "state = running" in lines else "loaded"

    def inspect(self):
        state = self.live()
        for path in (self.plist, self.folder, self.receipt):
            require(not path.is_symlink(), "Unexpected service link")
        if not self.receipt.exists():
            require(
                not self.plist.exists() and not self.folder.exists() and not state,
                "Unrecognized service files or loaded job. Inspect before proceeding.",
            )
            return "absent"
        saved = self.receipt.read_bytes()
        job = plistlib.loads(saved)
        require(
            job.get("Label") == LABEL
            and str(self.folder / "mobile.py") in job.get("ProgramArguments", []),
            "Unexpected installation receipt",
        )
        if self.plist.exists():
            require(
                self.plist.read_bytes() == saved,
                "Login item differs from installation receipt",
            )
            return state or "installed but not loaded"
        return state or "incomplete"

    def uninstall(self):
        state = self.inspect()
        if state == "absent":
            return
        # Remove persistence before stopping the process. Keep the receipt until
        # unload is confirmed so interrupted removal can be resumed safely.
        self.plist.unlink(missing_ok=True)
        if state in ("running", "loaded"):
            result = launch("bootout", self.target)
            require(
                result.returncode == 0 and self.live() is None,
                "Unable to confirm shutdown. Check status and retry uninstall.",
            )
        for name in FILES:
            (self.folder / name).unlink(missing_ok=True)
        self.receipt.unlink()
        self.folder.rmdir()

    def install(self, cli, port):
        require(
            self.inspect() == "absent",
            "Already installed. Check status or uninstall first.",
        )
        require(1 <= port <= 65535, "Invalid port")
        executable = shutil.which(cli or "tailscale") or (
            None if cli else shutil.which(CLIENT)
        )
        require(executable, "Specify the Tailscale executable with --tailscale")
        executable = str(Path(executable).absolute())
        os.environ["TAILSCALE_BE_CLI"] = "1"
        host, login = mobile.account(executable, port)
        job = dict(
            Label=LABEL,
            KeepAlive=True,
            RunAtLoad=True,
            ThrottleInterval=60,
            ProgramArguments=[
                str(Path(sys.executable).resolve(strict=True)),
                "-E",
                "-s",
                "-B",
                str(self.folder / "mobile.py"),
                "--port",
                str(port),
                "--tailscale",
                executable,
                "--expected-identity",
                mobile.identity(host, login),
            ],
            EnvironmentVariables=dict(
                CLNY_MOBILE_HOME=str(mobile.registry.home()), TAILSCALE_BE_CLI="1"
            ),
        )
        self.folder.parent.mkdir(parents=True, exist_ok=True)
        self.plist.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.folder.parent) as tmp:
            stage = Path(tmp) / "mobile"
            stage.mkdir(mode=0o700)
            for name in FILES:
                shutil.copyfile(Path(__file__).with_name(name), stage / name)
            saved = stage / self.receipt.name
            saved.write_bytes(plistlib.dumps(job))
            saved.chmod(0o600)
            stage.rename(self.folder)
        # Publish exclusively, never overwrite a login item or edit one in place.
        with tempfile.TemporaryDirectory(dir=self.plist.parent) as tmp:
            pending = Path(tmp) / "pending"
            shutil.copy(self.receipt, pending)
            os.link(pending, self.plist)
        try:
            result = launch("bootstrap", self.domain, str(self.plist))
            require(result.returncode == 0 and self.live(), "Cannot confirm bootstrap")
        except (OSError, ValueError, subprocess.SubprocessError):
            if self.plist.read_bytes() == self.receipt.read_bytes():
                self.plist.unlink()
            raise
        return "https://" + host + "/"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    install = actions.add_parser("install")
    install.add_argument("--port", type=int, default=14447)
    install.add_argument("--tailscale")
    actions.add_parser("status")
    actions.add_parser("uninstall")
    args = parser.parse_args()
    if sys.platform != "darwin" or os.getuid() == 0:
        parser.error("Use a signed-in macOS user without sudo")
    service = Service()
    if args.action == "install":
        print(
            "Login item loaded. Verify the project and checkpoint at",
            service.install(args.tailscale, args.port),
        )
    elif args.action == "uninstall":
        service.uninstall()
        print("Login item removed. Verify the private Serve route has closed.")
    else:
        print("Login item", service.inspect(), "· check Serve and the phone separately")


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ValueError,
        KeyError,
        plistlib.InvalidFileException,
        subprocess.SubprocessError,
    ) as error:
        sys.exit(
            f"Service operation incomplete. {error} Check status, LaunchAgents and Serve before retrying."
        )
