"""Inventory an explicit local Git range so the Foreman can reconcile change markers with actual commits."""

import argparse
import fnmatch
import json
from pathlib import Path
import re
import subprocess


def inventory(repository, base, head, actor, patterns):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repository), *args], text=True)

    if not all(re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", ref) for ref in (base, head)):
        raise ValueError("supply the reviewed full base and head commit IDs")
    commits = git("rev-list", "--first-parent", head, "--not", base + "^@").splitlines()
    if base not in commits:
        raise ValueError("base is outside the first-parent history")
    changes, inspect = [], []
    for ref in reversed(commits[: commits.index(base)]):
        paths = git("diff", "--no-renames", "--name-only", "-z", ref + "^", ref).split(
            "\0"
        )[:-1]
        title = git("show", "-s", "--format=%s", ref).strip()
        changes.append(dict(kind="Commit", by=actor, ref=ref, text=title, files=paths))
        for kind, globs in patterns.items():
            for name in paths:
                if any(fnmatch.fnmatchcase(name, pattern) for pattern in globs):
                    inspect.append(dict(candidate=kind, path=name, commit=ref))
    return dict(changes=changes, inspect=inspect)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    for option in ("base", "head", "by"):
        parser.add_argument("--" + option, required=True)
    parser.add_argument(
        "--adr", action="append", help="ADR path glob, default docs/adr/*.md"
    )
    parser.add_argument(
        "--boundary", action="append", default=[], help="interface inventory path glob"
    )
    parser.add_argument(
        "--tool", action="append", default=[], help="tool declaration path glob"
    )
    args = parser.parse_args()
    patterns = {
        "ADR": args.adr or ["docs/adr/*.md"],
        "Boundary": args.boundary,
        "Tool": args.tool,
    }
    try:
        print(
            json.dumps(
                inventory(args.repository, args.base, args.head, args.by, patterns),
                indent=2,
            )
        )
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
