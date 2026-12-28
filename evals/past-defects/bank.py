#!/usr/bin/env python3
"""Turn this repository's own past repairs into tasks for comparing workflows.

  bank.py fetch               get the pull request revisions the cases need
  bank.py check [CASE ...]    confirm each hidden test fails before the repair and passes after
  bank.py task CASE DIR       write a one-commit project containing the defect, without CLNY instructions
  bank.py grade CASE DIR      run the hidden tests against the project's code
  bank.py plugin DIR [full]   write the CLNY plugin for a trial, leaving out code that contains the answers
  bank.py review ROUND DIR    write base, previous and head commits and print the purpose for the reviewer
  bank.py answer ROUND        show the repair that followed, for the grader only
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = json.loads((HERE / "cases.json").read_text())
WORK = {**DATA["tasks"], **DATA["outcomes"]}
CODE = {".py", ".js", ".css", ".html"}
INSTRUCTIONS = (".agents", ".claude", ".claude-plugin", ".clny", ".codex", ".github", "docs", "marketplace", "site")
# The last release before these cases were collected. Later releases may ship more of the answers.
PLUGIN = "9daeb49"
ANSWERS = ("clny-deliver-outcome", "clny-discuss-work", "clny-update-viewer")
NOTE = "Instructions removed for this exercise. Only the data that the code reads remains.\n"


def git(*args, cwd=ROOT):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True).stdout


def export(revision, target):
    target.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(git("archive", revision))) as archive:
        archive.extractall(target, filter="data")


def strip(target):
    """Remove workflow instructions. Keep fenced data, which the programs and tests parse."""
    for name in INSTRUCTIONS:
        shutil.rmtree(target / name, ignore_errors=True)
    for path in target.rglob("*.md"):
        blocks = re.findall(r"^```(?:json|clny-replay)\n.*?^```\n", path.read_text(), re.M | re.S)
        path.write_text(NOTE + "\n" + "\n".join(blocks))
    for name in ("AGENTS.md", "CLAUDE.md", "CONTRIBUTING.md", "README.md", "scripts/check_suite.py"):
        (target / name).unlink(missing_ok=True)


def commit(target, message):
    who = ["-c", "user.name=Exercise", "-c", "user.email=exercise@example.org", "-c", "commit.gpgsign=false"]
    git("add", "-A", "-f", cwd=target)
    git(*who, "commit", "-q", "--allow-empty", "-m", message, cwd=target)


def before(item):
    """An outcome starts several repairs back. A task starts just before its repair."""
    return item.get("start", item["fix"] + "^")


def write_task(case, target):
    export(before(WORK[case]), target)
    strip(target)
    checks = "\n".join(f"python3 -m unittest discover -s {Path(name).parent} -p {Path(name).name}" for name in WORK[case]["tests"])
    (target / "TASK.md").write_text(f"{WORK[case]['report']}\n\nEdit code under `skills/`. Run the existing tests with:\n\n```sh\n{checks}\n```\n")
    git("init", "-q", "-b", "main", cwd=target)
    commit(target, "Start")


def write_plugin(target, full):
    """Part of the suite is the code under test. Leave it out unless a trial needs that workflow."""
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "tree"
        export(PLUGIN, source)
        shutil.copytree(source / "marketplace/plugins/clny", target)
        shutil.copytree(source / "skills", target / "skills", dirs_exist_ok=True)
    for name in () if full else ANSWERS:
        shutil.rmtree(target / "skills" / name)


def write_review(name, target):
    item = DATA["rounds"][name]
    target.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=target)
    for label in ("base", "previous", "head"):
        for path in target.iterdir():
            if path.name != ".git":
                shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "tree"
            export(item[label], source)
            shutil.copytree(source, target, symlinks=True, dirs_exist_ok=True)
        commit(target, label.title())
        git("tag", label, cwd=target)


def run_hidden(case, project=None):
    """Use the original tree with the repair's tests. Take only code from the project under test."""
    item = WORK[case]
    with tempfile.TemporaryDirectory() as folder:
        tree = Path(folder) / "tree"
        export(before(item), tree)
        if project:
            for path in Path(project).rglob("*"):
                part = path.relative_to(project)
                if path.is_file() and not path.is_symlink() and path.suffix in CODE and part.parts[0] == "skills":
                    (tree / part).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, tree / part)
        results = {}
        for name, tests in item["tests"].items():
            path = tree / name
            path.write_bytes(git("show", f"{item['fix']}:{name}"))
            pattern = [part for test in tests for part in ("-k", test)]
            try:
                done = subprocess.run(
                    [sys.executable, "-B", "-m", "unittest", "-v", *pattern, path.stem], cwd=path.parent,
                    capture_output=True, text=True, timeout=300, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                )
                output = done.stderr
            except subprocess.TimeoutExpired:
                output = ""
            # Count a test only when it ran. A failed import or a skip is not a pass.
            broken = set(re.findall(r"^(?:FAIL|ERROR): (\w+)", output, re.M))
            count = re.search(r"^Ran (\d+) test", output, re.M)
            ran = bool(count) and int(count[1]) == len(tests) and "skipped" not in output
            for test in tests:
                started = re.search(rf"^{test} \(", output, re.M)
                results[test] = ran and bool(started) and test not in broken
        return results


def check(case):
    with tempfile.TemporaryDirectory() as folder:
        broken, repaired = Path(folder) / "broken", Path(folder) / "repaired"
        write_task(case, broken)
        export(WORK[case]["fix"], repaired)
        return case, not any(run_hidden(case, broken).values()) and all(run_hidden(case, repaired).values())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("fetch", "check", "task", "grade", "plugin", "review", "answer"))
    parser.add_argument("case", nargs="*")
    args = parser.parse_args()
    if args.action == "plugin":
        write_plugin(Path(args.case[0]), args.case[1:] == ["full"])
        return 0
    if args.action == "fetch":
        pulls = {i["pull"] for group in DATA.values() for i in group.values() if "pull" in i}
        git("fetch", "origin", *(f"+refs/pull/{n}/head:refs/past-defects/{n}" for n in sorted(pulls)))
        return 0
    if args.action == "check":
        with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            results = dict(pool.map(check, args.case or WORK))
        for item in DATA["rounds"].values():
            if git("rev-parse", item["fix"] + "^") != git("rev-parse", item["head"]):
                results[item["head"]] = False
        print(json.dumps(results, indent=2))
        return 0 if all(results.values()) else 1
    if args.action == "answer":
        item = DATA["rounds"][args.case[0]]
        print(git("diff", item["head"], item["fix"]).decode())
        return 0
    case, target = args.case
    if args.action == "grade":
        if not (Path(target) / "skills").is_dir():
            parser.error(f"No project at {target}")
        results = run_hidden(case, target)
        print(json.dumps(results, indent=2))
        return 0 if all(results.values()) else 1
    if args.action == "task":
        write_task(case, Path(target))
    else:
        write_review(case, Path(target))
        print(DATA["rounds"][case]["purpose"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
