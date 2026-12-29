"""Render one local, read-only issue map. No network calls in the resulting page."""

import json
from pathlib import Path
import sys

from .issue_summaries import read_github, summarize


def render(view):
    template = Path(__file__).with_name("tree.html").read_text()
    data = json.dumps(view, ensure_ascii=True).replace("<", "\\u003c")
    return template.replace("/*SNAPSHOT*/null", data)


def main():
    reviews = json.loads(Path(__file__).with_name("reviewed.json").read_text())
    try:
        page = render(summarize(read_github(details=True), reviews))
    except ValueError:
        sys.exit("Public evidence unavailable. No map generated.")
    sys.stdout.write(page)


if __name__ == "__main__":
    main()
