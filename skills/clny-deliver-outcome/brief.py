"""Print the digest of a proposed reviewed account. Does not approve or save it."""
import argparse
from pathlib import Path

import recover
import work_map


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    root = parser.parse_args().records.resolve(strict=True)
    snapshot = recover.assessed(root)
    spec = snapshot.get("work_map", {})
    if "review" not in spec.get("brief", {}):
        parser.error("include the independent review before binding a brief")
    if work_map.changed_reports(root, spec.get("sources", {})):
        parser.error("reconcile local sources before binding a brief")
    print(work_map.brief_binding(snapshot))


if __name__ == "__main__":
    main()
