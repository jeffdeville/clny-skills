"""Rebuild the twelve synthetic pull requests and compare each reported lane with the author's frozen key."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROUTER = HERE.parents[1] / "skills/clny-review-changes/scripts/review_lanes.py"


def build(repo, fixture):
    """Create main and one branch per pull request in an empty directory."""
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout

    def commit(patch):
        git("apply", "--index", "--whitespace=nowarn", str(patch))
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", patch.stem)

    git("init", "-q", "-b", "main")
    commit(fixture / "base.patch")
    names = []
    for patch in sorted(fixture.glob("pr-*.patch")):
        git("switch", "-q", "-c", patch.stem, "main")
        commit(patch)
        names.append(patch.stem)
    git("switch", "-q", "main")
    return names


def route(repo, name):
    result = subprocess.run([sys.executable, "-B", str(ROUTER), "main", name, "--repository", str(repo)],
                            check=True, capture_output=True, text=True)
    return json.loads(result.stdout)["review"]


def replay(repo, fixture):
    key = json.loads((fixture / "key.json").read_text())
    rows = []
    for name in build(repo, fixture):
        answer = key[name.removeprefix("pr-")]
        review = route(repo, name)
        lines = subprocess.run(["git", "-C", str(repo), "diff", "--numstat", "main", name],
                               check=True, capture_output=True, text=True).stdout.splitlines()
        changed = sum(int(n) for line in lines for n in line.split("\t")[:2])
        rows.append(dict(pr=name, expected=answer["lane"], lane=review["lane"], lines=changed,
                         defect=answer["defect"],
                         reasons=[f["path"] + ": " + ", ".join(f["reasons"])
                                  for f in review["files"] if f["lane"] == review["lane"]]))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=HERE)
    parser.add_argument("--build", type=Path, help="only build the repository in this new directory, for a review trial")
    args = parser.parse_args()
    if args.build:
        args.build.mkdir()
        print("\n".join(build(args.build, args.fixture)))
    else:
        with tempfile.TemporaryDirectory() as folder:
            rows = replay(Path(folder), args.fixture)
        for row in rows:
            print(f"{row['pr']}  expected {row['expected']}  lane {row['lane']}  {row['lines']:>4} lines  "
                  f"{'defect  ' if row['defect'] else '        '}{row['reasons'][0]}")
        sys.exit(any(row["lane"] != row["expected"] for row in rows))
