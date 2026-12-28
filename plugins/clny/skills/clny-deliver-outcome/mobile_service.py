"""Manage one opt-in macOS login service for this user's private work map viewer."""

import argparse
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile
import time

import mobile

LABEL = "dev.clny.work-maps"
CLIENT = "/Applications/Tailscale.app/Contents/MacOS/Tailscale"
FILES = (
    "mobile.py",
    "mobile_registry.py",
    "mobile_reports.py",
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
        self.pending = self.folder.parent / "mobile-update"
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
        self.check_pending()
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
        self.check_pending()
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

    def check_pending(self):
        require(not os.path.lexists(self.pending),
                f"Update in progress or interrupted. Inspect {self.pending} before retrying.")

    def check_installation(self):
        require(self.inspect() == "running" and self.plist.is_file(),
                "Update needs an existing running login item with a matching receipt")
        # Earlier releases copied fewer modules. Never discard unrelated files.
        for item in self.folder.iterdir():
            require(item.name in (*FILES, self.receipt.name)
                    and not item.is_symlink() and item.is_file(),
                    "Unexpected file in installed viewer. Inspect before updating.")
        job = plistlib.loads(self.receipt.read_bytes())
        args = job["ProgramArguments"]
        require(len(args) == 11 and args[1:6] == ["-E", "-s", "-B",
                str(self.folder / "mobile.py"), "--port"]
                and args[7::2] == ["--tailscale", "--expected-identity"]
                and all(Path(path).is_absolute() and os.access(path, os.X_OK)
                        for path in (args[0], args[8])),
                "Check the pinned Python, Tailscale and login arguments")
        env = job["EnvironmentVariables"]
        require(Path(env["CLNY_MOBILE_HOME"]).is_absolute() and env["TAILSCALE_BE_CLI"] == "1",
                "Unexpected viewer environment")
        os.environ["TAILSCALE_BE_CLI"] = "1"
        host, login = mobile.connected_account(args[8], int(args[6]))
        require(mobile.identity(host, login) == args[10],
                "Service account or address changed. Inspect before updating.")
        return args, "https://" + host + "/"

    def wait_for_job(self, expected):
        # launchd may acknowledge a transition before the matching job settles.
        # Observe the original request without sending a second one.
        deadline = time.monotonic() + 5
        while self.live() != expected:
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.2)
        return True

    def replace_viewer(self, stage, saved):
        previous = self.pending / "previous"
        require(self.inspect() == "running" and self.plist.read_bytes() == saved,
                "Login item changed during update")
        result = launch("bootout", self.target)
        require(result.returncode == 0 and self.wait_for_job(None),
                "Cannot confirm shutdown. Inspect the pending update.")
        self.folder.rename(previous)
        try:
            stage.rename(self.folder)
            require(self.plist.read_bytes() == saved, "Login item changed during update")
            result = launch("bootstrap", self.domain, str(self.plist))
        except OSError:
            # A timeout (SubprocessError) can mean launchd accepted the request.
            # Only roll back a local failure with a confirmed unloaded job.
            if self.live() is None and self.plist.read_bytes() == saved:
                self.restore_viewer(previous, stage)
            raise
        if result.returncode and self.live() is None and self.plist.read_bytes() == saved:
            self.restore_viewer(previous, stage)
        require(result.returncode == 0 and self.wait_for_job("running"),
                "Cannot confirm restart. Keep both copies and inspect the pending update.")
        shutil.rmtree(previous)
        self.pending.rmdir()

    def restore_viewer(self, previous, stage):
        if self.folder.exists():
            self.folder.rename(stage)
        previous.rename(self.folder)
        result = launch("bootstrap", self.domain, str(self.plist))
        require(result.returncode == 0 and self.wait_for_job("running"),
                "Previous files restored. Cannot confirm restart.")
        shutil.rmtree(self.pending)
        raise ValueError("Update failed. Previous viewer restored. Verify the original URL.")

    def update(self):
        self.check_pending()
        args, url = self.check_installation()
        source = Path(__file__).parent
        if all((self.folder / name).is_file()
               and (self.folder / name).read_bytes() == (source / name).read_bytes()
               for name in FILES):
            return "Viewer files already current. Verify the checkpoint at " + url
        self.pending.mkdir(mode=0o700)
        stage = self.pending / "candidate"
        try:
            stage.mkdir(mode=0o700)
            for name in FILES:
                shutil.copyfile(source / name, stage / name)
            saved = self.receipt.read_bytes()
            receipt = stage / self.receipt.name
            receipt.write_bytes(saved)
            receipt.chmod(0o600)
            subprocess.run([*args[:4], str(stage / "mobile.py"), "--help"],
                           check=True, capture_output=True, timeout=20)
        except Exception:
            shutil.rmtree(self.pending)
            raise
        self.replace_viewer(stage, saved)
        return "Viewer files updated. Verify the checkpoint at " + url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    install = actions.add_parser("install")
    install.add_argument("--port", type=int, default=14447)
    install.add_argument("--tailscale")
    actions.add_parser("status")
    actions.add_parser("update", help="Refresh the existing login viewer in place")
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
    elif args.action == "update":
        print(service.update())
    elif args.action == "uninstall":
        service.uninstall()
        print("Login item removed. Verify the private Serve route has closed.")
    else:
        print("Login item", service.inspect(), "· check Serve and the phone separately")
        service.check_pending()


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
