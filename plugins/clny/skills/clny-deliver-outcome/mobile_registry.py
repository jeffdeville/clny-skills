"""Keep Configure's host-local project permissions and the identities of automatically registered journals."""

import argparse
from contextlib import contextmanager, closing
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
from uuid import uuid4


def home():
    path = Path(os.environ.get("CLNY_MOBILE_HOME", Path.home() / ".clny" / "mobile"))
    if not path.is_absolute() or path.is_symlink():
        raise ValueError("Choose an absolute private mobile directory without links")
    return path.resolve()


def directory(path):
    info = path.stat()
    if not path.is_dir() or path.resolve(strict=True) != path:
        raise ValueError("Directory moved or linked")
    return f"{info.st_dev}:{info.st_ino}"


def identity(root):
    first = root / "decisions" / "00000001.json"
    if first.resolve(strict=True) != first or not first.is_file():
        raise ValueError("Missing original checkpoint")
    return directory(root), sha256(first.read_bytes()).hexdigest()


@contextmanager
def database(*, write=False, create=False):
    folder = home()
    path = folder / "projects.sqlite3"
    if create:
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    if folder.exists() and os.name == "posix":
        info = folder.stat()
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("Mobile directory must be private to its owner")
    if path.is_symlink():
        raise ValueError("Unexpected link to mobile settings")
    if not create and not path.exists():
        yield None
        return
    mode = "rwc" if create else "rw" if write else "ro"
    with closing(
        sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True, timeout=2)
    ) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            if create:
                db.execute("""CREATE TABLE IF NOT EXISTS projects(
                    id TEXT PRIMARY KEY, project TEXT UNIQUE, name TEXT,
                    location TEXT, output TEXT)""")
                db.execute("""CREATE TABLE IF NOT EXISTS runs(
                    id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects(id) ON DELETE CASCADE,
                    session TEXT, location TEXT, first TEXT, receipt TEXT, UNIQUE(project_id, session))""")
            yield db


def output(key):
    if len(key) != 32 or not all(c in "0123456789abcdef" for c in key):
        raise ValueError("Invalid project key")
    return home() / "runs" / key


def current(row):
    try:
        return (
            directory(Path(row["project"])) == row["location"]
            and directory(output(row["id"])) == row["output"]
        )
    except (ValueError, OSError, RuntimeError):
        return False


def configure(action, project, name=None):
    project = project.expanduser()
    if not project.is_absolute() or ".." in project.parts:
        raise ValueError("Use the absolute canonical project path")
    # Revoke by the exact enrolled name even if it has moved or become a link.
    if action != "disable" and project.resolve() != project:
        raise ValueError("Use the absolute canonical project path")
    with database(write=action != "status", create=action == "enable") as db:
        if db is None:
            return dict(visible=False)
        row = db.execute(
            "SELECT * FROM projects WHERE project=?", (str(project),)
        ).fetchone()
        # Filesystems can accept two spellings that SQLite treats as distinct.
        # Never let a second name hide a live permission or create a duplicate.
        if not row:
            if project.resolve() != project:
                raise ValueError("Use the original canonical project path")
            if project.exists():
                other = db.execute(
                    "SELECT project FROM projects WHERE location=?",
                    (directory(project),),
                ).fetchone()
                if other:
                    raise ValueError(
                        "Use the original configured path: " + other["project"]
                    )
        if action == "disable":
            db.execute("DELETE FROM projects WHERE project=?", (str(project),))
            return dict(visible=False)
        if action == "enable":
            if not name or not name.strip():
                raise ValueError("Choose a phone-safe project name")
            location = directory(project)
            if row:
                if not current(row):
                    raise ValueError(
                        "Check the project location and disable the old permission first"
                    )
                db.execute("UPDATE projects SET name=? WHERE id=?", (name, row["id"]))
            else:
                key = uuid4().hex
                root = output(key)
                root.mkdir(parents=True, mode=0o700)
                db.execute(
                    "INSERT INTO projects VALUES (?,?,?,?,?)",
                    (key, str(project), name, location, directory(root)),
                )
            row = db.execute(
                "SELECT * FROM projects WHERE project=?", (str(project),)
            ).fetchone()
        if not row or not current(row):
            return dict(visible=False)
        return dict(visible=True, name=row["name"], runs=str(output(row["id"])))


def register(root, head):
    """Bind just this checkpoint's run under the current grant. Never enumerate local outputs."""
    root = root.absolute()
    if root.name != "records" or root.parent.parent.parent != home() / "runs":
        return None
    target = root.parent.parent
    project = Path(os.environ.get("CLNY_PROJECT_ROOT", Path.cwd())).resolve(strict=True)
    with database(write=True) as db:
        if db is None:
            return "private"
        row = db.execute(
            "SELECT * FROM projects WHERE id=? AND project=?",
            (target.name, str(project)),
        ).fetchone()
        if not row or not current(row):
            return "private"
        location, first = identity(root)
        # Never let a delayed refresh roll registration back past a newer decision.
        history = root / "decisions"
        if (history / "v2").exists():
            history /= "v2"
        latest = max(history.glob("*.json"))
        if (
            latest.resolve(strict=True) != latest
            or sha256(latest.read_bytes()).hexdigest() != head
        ):
            raise ValueError("Checkpoint superseded")
        db.execute(
            """INSERT INTO runs VALUES (?,?,?,?,?,?)
               ON CONFLICT(project_id,session) DO UPDATE SET receipt=excluded.receipt
               WHERE location=excluded.location AND first=excluded.first""",
            (uuid4().hex, row["id"], root.parent.name, location, first, head),
        )
        run = db.execute(
            "SELECT * FROM runs WHERE project_id=? AND session=?",
            (row["id"], root.parent.name),
        ).fetchone()
        if (run["location"], run["first"]) != (location, first):
            raise ValueError("Run directory replaced")
        return run["id"]


@dataclass(frozen=True)
class Run:
    id: str
    project: str
    name: str
    root: Path
    expected: tuple
    receipt: str


def catalog():
    """Read current permissions and registrations together, without opening any journal."""
    with database() as db:
        if db is None:
            return {}
        projects = {
            row["id"]: row
            for row in db.execute("SELECT * FROM projects")
            if current(row)
        }
        result = {}
        for row in db.execute("SELECT * FROM runs"):
            key = row["project_id"]
            session = row["session"]
            if (
                key not in projects
                or Path(session).name != session
                or session in ("", ".", "..")
            ):
                continue
            result[row["id"]] = Run(
                row["id"],
                key,
                projects[key]["name"],
                output(key) / session / "records",
                (row["location"], row["first"]),
                row["receipt"],
            )
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["enable", "disable", "status"])
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--name", help="display name for enable")
    args = parser.parse_args()
    try:
        print(json.dumps(configure(args.action, args.project, args.name)))
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as error:
        parser.error(str(error))
