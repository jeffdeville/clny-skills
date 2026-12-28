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


def same_place(recorded, observed):
    """Compare inodes only. macOS can renumber a disk at restart, so its device number is not an identity."""
    return recorded.rpartition(":")[2] == observed.rpartition(":")[2]


def refuse_second_path(recorded, location, path):
    """An inode recorded under another path is a move or alias, unless that path still holds its own directory."""
    other = Path(recorded)
    try:
        separate = same_place(location, directory(other)) and not other.samefile(path)
    except (ValueError, OSError, RuntimeError):
        separate = False
    if other != path and not separate:
        raise ValueError("Use the original configured path: " + recorded)


def matches(root, expected):
    location, first = identity(root)
    return same_place(expected[0], location) and first == expected[1]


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


def renumber():
    """Record this boot's device numbers for unchanged directories. Pinned older writers still compare them."""
    with database(write=True) as db:
        if db is None:
            return
        for row in db.execute("SELECT * FROM projects").fetchall():
            if current(row):
                db.execute(
                    "UPDATE projects SET location=?, output=? WHERE id=?",
                    (directory(Path(row["project"])), directory(output(row["id"])), row["id"]),
                )
        places = {
            "runs": lambda row: output(row["project_id"]) / row["session"] / "records"
        }
        if has_pointers(db):
            places["pointers"] = lambda row: Path(row["records"])
        for table, place in places.items():
            for row in db.execute(f"SELECT * FROM {table}").fetchall():
                try:
                    root = place(row)
                    if matches(root, (row["location"], row["first"])):
                        db.execute(
                            f"UPDATE OR IGNORE {table} SET location=? WHERE id=?",
                            (directory(root), row["id"]),
                        )
                except (ValueError, OSError, RuntimeError):
                    continue


def output(key):
    if len(key) != 32 or not all(c in "0123456789abcdef" for c in key):
        raise ValueError("Invalid project key")
    return home() / "runs" / key


def current(row):
    try:
        return (
            same_place(row["location"], directory(Path(row["project"])))
            and same_place(row["output"], directory(output(row["id"])))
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
                location = directory(project)
                for other in db.execute("SELECT project, location FROM projects"):
                    if same_place(other["location"], location):
                        refuse_second_path(other["project"], other["location"], project)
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
        return dict(
            visible=True, name=row["name"], grant=row["id"], runs=str(output(row["id"]))
        )


def check_tip(root, head):
    # Never let a delayed refresh roll registration back past a newer decision.
    history = root / "decisions"
    if (history / "v2").exists():
        history /= "v2"
    latest = max(history.glob("*.json"))
    if (
        not latest.is_file()
        or latest.resolve(strict=True) != latest
        or sha256(latest.read_bytes()).hexdigest() != head
    ):
        raise ValueError("Checkpoint superseded")


def register_managed(root, head):
    """Bind just this checkpoint's run under the current grant. Never enumerate local outputs."""
    root = root.absolute()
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
        check_tip(root, head)
        run = db.execute(
            "SELECT * FROM runs WHERE project_id=? AND session=?",
            (row["id"], root.parent.name),
        ).fetchone()
        if run:
            if not matches(root, (run["location"], run["first"])):
                raise ValueError("Run directory replaced")
            db.execute("UPDATE runs SET receipt=? WHERE id=?", (head, run["id"]))
            return run["id"]
        key = uuid4().hex
        db.execute(
            "INSERT INTO runs VALUES (?,?,?,?,?,?)",
            (key, row["id"], root.parent.name, location, first, head),
        )
        return key


@dataclass(frozen=True)
class Run:
    id: str
    project: str
    name: str
    root: Path
    expected: tuple
    receipt: str


def has_pointers(db):
    return (
        db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='pointers'"
        ).fetchone()
        is not None
    )


def bind_pointer(*, project, grant, records, head, location, first):
    """Commit only a current grant and journal identity, even after delivery retries."""
    root = Path(records)
    if (
        not root.is_absolute()
        or root.is_relative_to(home())
        or not Path(project).is_absolute()
    ):
        raise ValueError("Expected an external local journal and canonical checkout")
    with database(write=True) as db:
        if db is None:
            raise ValueError("Project is private")
        row = db.execute(
            "SELECT * FROM projects WHERE id=? AND project=?", (grant, project)
        ).fetchone()
        if not row or not current(row):
            raise ValueError("Check the original project permission")
        if any(parent.samefile(home()) for parent in root.parents):
            raise ValueError("A managed session cannot become an external pointer")
        if identity(root) != (location, first) or not (root / "index.json").is_file():
            raise ValueError("Journal changed")
        check_tip(root, head)
        # Additive migration. A 0.16 viewer still sees its original runs only.
        db.execute("""CREATE TABLE IF NOT EXISTS pointers(
            id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects(id) ON DELETE CASCADE,
            records TEXT UNIQUE, location TEXT UNIQUE, first TEXT, receipt TEXT)""")
        run = db.execute(
            "SELECT * FROM pointers WHERE records=?", (str(root),)
        ).fetchone()
        if run:
            if run["project_id"] != grant or not matches(
                root, (run["location"], run["first"])
            ):
                raise ValueError(
                    "Journal already bound to a different project or identity"
                )
            db.execute("UPDATE pointers SET receipt=? WHERE id=?", (head, run["id"]))
            return run["id"]
        for other in db.execute("SELECT records, location FROM pointers"):
            if same_place(other["location"], location):
                refuse_second_path(other["records"], other["location"], root)
        key = uuid4().hex
        db.execute(
            "INSERT INTO pointers VALUES (?,?,?,?,?,?)",
            (key, grant, str(root), location, first, head),
        )
        return key


def existing_grant(root, project):
    with database() as db:
        if db is not None and has_pointers(db):
            row = db.execute(
                """SELECT project_id FROM pointers JOIN projects ON projects.id=project_id
                   WHERE records=? AND project=?""",
                (str(root), str(project)),
            ).fetchone()
            if row:
                return row["project_id"]


def register(root, head):
    """Publish an eligible checkpoint without inferring permission from a working directory."""
    root = root.absolute()
    if root.is_relative_to(home()):
        if root.name == "records" and root.parent.parent.parent == home() / "runs":
            return register_managed(root, head)
        return None
    project = Path(os.environ.get("CLNY_PROJECT_ROOT", Path.cwd())).resolve(strict=True)
    grant = os.environ.get("CLNY_MOBILE_GRANT") or existing_grant(root, project)
    if not grant:
        return None
    return publish_pointer(root, project, grant, head)


def publish_pointer(root, project, grant, head):
    from mobile_registration import post

    location, first = identity(root)
    request = dict(
        project=str(project),
        grant=grant,
        records=str(root),
        head=head,
        location=location,
        first=first,
    )
    try:
        return post(request)
    except OSError:
        # Same transaction when offline or after a lost acknowledgement.
        return bind_pointer(**request)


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
        if has_pointers(db):
            for row in db.execute("SELECT * FROM pointers"):
                key = row["project_id"]
                if key in projects:
                    result[row["id"]] = Run(
                        row["id"],
                        key,
                        projects[key]["name"],
                        Path(row["records"]),
                        (row["location"], row["first"]),
                        row["receipt"],
                    )
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["enable", "disable", "status", "register"])
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--name", help="display name for enable")
    parser.add_argument(
        "--records", type=Path, help="absolute path to an existing journal"
    )
    parser.add_argument("--grant", help="current project permission from status")
    parser.add_argument("--head", help="independently saved history receipt")
    args = parser.parse_args()
    try:
        if args.action == "register":
            import recover

            if not (
                args.grant and args.head and args.records and args.records.is_absolute()
            ):
                parser.error("register needs --grant, --head and absolute --records")
            allowed = configure("status", args.project)
            if args.grant != allowed.get("grant"):
                raise ValueError("Check the original project permission")
            expected = identity(args.records)
            recover.review_view(args.records, args.head)
            if identity(args.records) != expected:
                raise ValueError("Journal changed during verification")
            print(
                json.dumps(
                    dict(
                        mobile=publish_pointer(
                            args.records, args.project, args.grant, args.head
                        )
                    )
                )
            )
        else:
            print(json.dumps(configure(args.action, args.project, args.name)))
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
        RuntimeError,
        sqlite3.Error,
    ) as error:
        parser.error(str(error))
