"""Make an offline snapshot of selected CLNY reference guides. Never replace a pin."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile


CATALOG = Path(__file__).resolve().parents[1] / "references" / "guides"


def collect(names):
    pending = []
    for name in names:
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name):
            raise ValueError(f"invalid component: {name}")
        guide = CATALOG / name / "guide.md"
        if not guide.is_file():
            raise ValueError(f"unknown component: {name}")
        pending.append(guide)

    files = {}
    while pending:
        source = pending.pop().resolve()
        relative = source.relative_to(CATALOG)
        if relative in files:
            continue
        data = source.read_bytes()
        files[relative] = (data, bool(source.stat().st_mode & 0o111))
        if source.suffix != ".md":
            continue
        for link in re.findall(r"\]\(([^ )]+)\)", data.decode()):
            target = link.split("#", 1)[0]
            if target and not target.startswith(("https://", "http://")):
                pending.append(source.parent / target)
    return files


def matches(destination, files):
    if not destination.is_dir() or destination.is_symlink():
        return False
    entries = list(destination.rglob("*"))
    if any(entry.is_symlink() for entry in entries):
        return False
    actual = {p.relative_to(destination) for p in entries if not p.is_dir()}
    if actual != files.keys():
        return False
    for path, (data, executable) in files.items():
        target = destination / path
        if not target.is_file() or bool(target.stat().st_mode & 0o111) != executable:
            return False
        if target.read_bytes() != data:
            return False
    return True


def install(names, destination):
    files = collect(names)
    hashes = {
        p.as_posix(): hashlib.sha256(data).hexdigest()
        for p, (data, _) in sorted(files.items())
    }
    executables = sorted(p.as_posix() for p, (_, executable) in files.items() if executable)
    manifest = {"selected": sorted(set(names)), "sha256": hashes, "executables": executables}
    files[Path("snapshot.json")] = ((json.dumps(manifest, indent=2) + "\n").encode(), False)
    if destination.exists() or destination.is_symlink():
        if matches(destination, files):
            return
        raise ValueError(f"{destination} already exists with different contents; choose a new pin")
    destination.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=destination.parent))
    try:
        for path, (data, executable) in files.items():
            target = stage / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            if executable:
                target.chmod(target.stat().st_mode | 0o111)
        try:
            stage.rename(destination)
        except OSError:
            if not matches(destination, files):
                raise
    finally:
        if stage.exists():
            shutil.rmtree(stage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("components", nargs="+")
    args = parser.parse_args()
    try:
        install(args.components, args.destination)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
