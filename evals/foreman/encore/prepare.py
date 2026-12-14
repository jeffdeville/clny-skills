"""Reconstruct the frozen Encore project in a new directory for one coordinator."""

import argparse
import json
from pathlib import Path


def prepare(destination: Path, result=None) -> None:
    files = json.loads(Path(__file__).with_name("fixture.json").read_text(encoding="utf-8"))
    if result:
        files.update(json.loads(Path(__file__).with_name(result + ".json").read_text(encoding="utf-8")))
    destination.mkdir()
    for name, lines in files.items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--result", choices=("control", "candidate"))
    args = parser.parse_args()
    prepare(args.destination, args.result)
