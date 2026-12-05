"""List applicable Markdown entries from the installed Configure skill."""
import argparse
from pathlib import Path
import re
import sys


VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
ENTRY = re.compile(rf"({VERSION})-([a-z0-9]+(?:-[a-z0-9]+)*)\.md")
SKILL = Path(__file__).resolve().parents[1]


def version(text):
    if not re.fullmatch(VERSION, text):
        raise ValueError(f"Invalid suite version: {text!r}")
    return tuple(map(int, text.split(".")))


def first_setup_entry(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if lines[:1] != ["---"]:
        return False
    try:
        end = lines.index("---", 1)
    except ValueError:
        raise ValueError(f"Unclosed migration header in {path.name}") from None
    fields = [line.strip() for line in lines[1:end] if line.strip()]
    if fields in ([], ["first_setup: false"]):
        return False
    if fields == ["first_setup: true"]:
        return True
    raise ValueError(f"Invalid migration header in {path.name}")


def select_migrations(directory, project, installed):
    """None denotes confirmed first setup, including a resumed initial setup."""
    ceiling = version(installed)
    floor = None if project is None else version(project)
    if floor is not None and floor >= ceiling:
        return []
    selected = []
    for path in directory.iterdir():
        if path.name == "README.md":
            continue
        match = ENTRY.fullmatch(path.name)
        if not match or path.is_symlink() or not path.is_file():
            raise ValueError(f"Invalid migration entry: {path.name}")
        release = version(match[1])
        on_setup = first_setup_entry(path)
        if release <= ceiling and (on_setup if floor is None else floor < release):
            selected.append((release, match[2], path))
    return [path for _, _, path in sorted(selected)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--project-version", help="last satisfied version in the charter")
    source.add_argument("--first-setup", action="store_true", help="confirmed absent version")
    parser.add_argument("--installed-version", required=True, help="version of this skill")
    args = parser.parse_args()
    try:
        paths = select_migrations(SKILL / "migrations", args.project_version, args.installed_version)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
