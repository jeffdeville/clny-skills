"""Verify a reviewed release and deliver missing main revisions in first-parent order."""
import argparse
import ast
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

# The last main revision before the first public marketplace release.
BASELINE = "79dd4c354703316f98f8d0926940aff1e8f7a771"
CHANNEL = "refs/heads/marketplace"
CHANGELOG = "skills/clny-configure/references/changelog.md"
VERSION = r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"


def run(*args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, **kwargs)


def command(*args, **kwargs):
    result = run(*args, **kwargs)
    if result.returncode:
        raise SystemExit(result.stderr.strip() or f"{args[0]} exited {result.returncode}")
    return result.stdout.rstrip("\n")


def git(*args, **kwargs):
    return command("git", *args, **kwargs)


def file_at(revision, path):
    return git("show", f"{revision}:{path}")


def suite_version(revision):
    paths = git("ls-tree", "-r", "--name-only", revision, "skills").splitlines()
    entries = [p for p in paths if re.fullmatch(r"skills/[^/]+/SKILL\.md", p)]
    versions = set()
    for entry in entries:
        header = file_at(revision, entry).split("---", 2)[1]
        match = re.search(rf'^  version: "({VERSION})"$', header, re.M)
        if not match:
            raise SystemExit(f"Missing numeric suite version in {entry}")
        versions.add(match[1])
    if len(versions) != 1:
        raise SystemExit("Expected one reviewed suite version")
    version = versions.pop()
    # Publication replays historical revisions using today's verifier.
    expected = {
        "configure", "find-requirements", "plan-requirements",
        "plan-implementation", "implement-change", "review-changes",
    }
    numbers = tuple(map(int, version.split(".")))
    if numbers >= (0, 11, 0):
        expected.add("deliver-outcome")
    if numbers >= (0, 12, 0):
        expected.add("write-for-humans")
    if numbers >= (0, 19, 0):
        expected.add("evaluate-strategies")
    if numbers >= (0, 20, 1):
        expected.update({"discuss-work", "update-viewer"})
    if numbers >= (0, 22, 0):
        expected.add("calibrate-guardrails")
    expected_paths = {f"skills/clny-{name}/SKILL.md" for name in expected}
    if set(entries) != expected_paths:
        raise SystemExit(f"Unexpected skills for suite {version}: {sorted(expected_paths ^ set(entries))}")
    return version


@dataclass(frozen=True)
class Release:
    version: str
    notes: str

    @property
    def tag(self):
        return f"v{self.version}"


def viewer_changed(base, head):
    # A changed installer covers changes to the copy list itself. Otherwise
    # both revisions share one list. Read the candidate without importing it.
    directory = "skills/clny-deliver-outcome/"
    helper = directory + "mobile_service.py"
    changed = set(git("diff", "--no-renames", "--name-only", "-z", base, head,
                      "--", directory).split("\0"))
    tree = ast.parse(file_at(head, helper))
    assignments = [node.value for node in tree.body if isinstance(node, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "FILES" for t in node.targets)]
    if len(assignments) != 1 or not isinstance(assignments[0], ast.Tuple):
        raise SystemExit("Expected one literal viewer FILES tuple in mobile_service.py")
    names = ast.literal_eval(assignments[0])
    if not names or not all(isinstance(name, str) and Path(name).name == name for name in names):
        raise SystemExit("Expected viewer file names in mobile_service.py")
    return helper in changed or any(directory + name in changed for name in names)


def candidate(base, head):
    if not git("diff", "--name-only", base, head, "--", "skills", "marketplace"):
        return None
    version = suite_version(head)
    if tuple(map(int, version.split("."))) <= tuple(map(int, suite_version(base).split("."))):
        raise SystemExit("A shipped change requires a newer reviewed suite version")
    for host in (".claude-plugin", ".codex-plugin"):
        manifest = json.loads(file_at(head, f"marketplace/plugins/clny/{host}/plugin.json"))
        if manifest.get("version") != version or manifest.get("name") != "clny":
            raise SystemExit(f"Plugin identity or version mismatch in {host}")
    catalogs = {
        ".claude-plugin": "./plugins/clny",
        ".agents/plugins": {"source": "local", "path": "./plugins/clny"},
    }
    for directory, expected_source in catalogs.items():
        catalog = json.loads(file_at(head, f"marketplace/{directory}/marketplace.json"))
        sources = [p.get("source") for p in catalog["plugins"] if p.get("name") == "clny"]
        if catalog.get("name") != "clny-skills" or sources != [expected_source]:
            raise SystemExit(f"Marketplace {directory} must resolve clny to the reviewed package")
    text = file_at(head, CHANGELOG)
    sections = re.split(r"^## ", text, flags=re.M)
    releases = [s for s in sections[1:] if re.match(rf"{VERSION} ", s)]
    matching = [s for s in releases if s.startswith(version + " ")]
    if len(matching) != 1 or matching[0] != releases[0]:
        raise SystemExit("Expected one newest changelog entry for the candidate")
    heading, _, notes = matching[0].partition("\n")
    if not re.fullmatch(rf"{VERSION} — \d{{4}}-\d{{2}}-\d{{2}}", heading):
        raise SystemExit("Use a dated release heading without draft qualifiers")
    if not re.search(r"^Blocking: (yes|no)\b", notes, re.M) or not re.search(r"^Acceptance: \S", notes, re.M):
        raise SystemExit("Release notes require blocking status and project migration advice")
    if tuple(map(int, version.split("."))) >= (0, 20, 1) and viewer_changed(base, head):
        if not re.search(r"^Viewer update: Run `clny-update-viewer` [^\s].+", notes, re.M):
            raise SystemExit("Viewer update: Run `clny-update-viewer` ... is required in this release. Explain who needs it and why.")
    return Release(version, notes.strip())


def package_tree(head):
    # Assemble a Git tree from the two reviewed source trees, preserving file modes.
    with tempfile.TemporaryDirectory() as directory:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(directory) / "index"))
        git("read-tree", f"{head}:marketplace", env=env)
        git("read-tree", "--prefix=plugins/clny/skills/", f"{head}:skills", env=env)
        return git("write-tree", env=env)


def remote_ref(ref):
    result = git("ls-remote", "--refs", "origin", ref)
    return result.split()[0] if result else None


def deliver(head, release, parent, repo):
    tree = package_tree(head)
    ref = f"refs/tags/{release.tag}"
    target = remote_ref(ref)
    if target and target != head:
        raise SystemExit(f"{release.tag} already identifies another revision")
    if not target:
        git("push", "origin", f"{head}:{ref}")
    existing = run("gh", "release", "view", release.tag, "-R", repo, "--json", "body,isDraft,isPrerelease")
    if existing.returncode:
        command("gh", "release", "create", release.tag, "-R", repo, "--verify-tag",
                "--title", release.tag, "--notes-file", "-", input=release.notes)
    else:
        published = json.loads(existing.stdout)
        if published["isDraft"] or published["isPrerelease"] or published["body"].strip() != release.notes:
            raise SystemExit(f"Existing release differs from reviewed {release.tag}")
    parents = ["-p", parent] if parent else []
    revision = git("commit-tree", tree, *parents, "-m", f"Publish {release.tag}\n\nCLNY-Source: {head}")
    git("push", "origin", f"{revision}:{CHANNEL}")
    return revision


def publish(head, repo):
    head = git("rev-parse", head)
    parent = remote_ref(CHANNEL)
    since = BASELINE
    if parent:
        git("fetch", "origin", CHANNEL)
        since = git("show", "-s", "--format=%(trailers:key=CLNY-Source,valueonly)", parent).strip()
        if not re.fullmatch(r"[0-9a-f]{40}", since):
            raise SystemExit("Unrecognized marketplace head")
    chain = git("rev-list", "--first-parent", head).splitlines()
    if since not in chain:
        if head in git("rev-list", "--first-parent", since).splitlines():
            return  # A newer workflow already delivered past this run.
        raise SystemExit("Marketplace and release target have diverged")
    pending = list(reversed(chain[:chain.index(since)]))
    index = 0
    while index < len(pending):
        first = pending[index]
        base = f"{first}^1"
        index += 1
        if not git("diff", "--name-only", base, first, "--", "skills", "marketplace"):
            continue
        # A rebase merge can put several commits on main with one reviewed bump.
        merged = merged_pr_heads(repo, first).intersection(pending[index - 1:])
        if len(merged) != 1:
            raise SystemExit(f"Cannot identify one merged PR for shipped revision {first}")
        last = merged.pop()
        while pending[index - 1] != last:
            if last not in merged_pr_heads(repo, pending[index]):
                raise SystemExit("Rebased release commits must belong to the same merged PR")
            index += 1
        release = candidate(base, last)
        if release:
            parent = deliver(last, release, parent, repo)


def merged_pr_heads(repo, sha):
    pulls = json.loads(command("gh", "api", f"repos/{repo}/commits/{sha}/pulls"))
    return {p["merge_commit_sha"] for p in pulls if p["merged_at"] and p["base"]["ref"] == "main"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    check = sub.add_parser("check")
    check.add_argument("base")
    check.add_argument("head")
    publish_cmd = sub.add_parser("publish")
    publish_cmd.add_argument("head")
    publish_cmd.add_argument("repo")
    args = parser.parse_args()
    if args.action == "check":
        release = candidate(args.base, args.head)
        if release:
            print(f"{release.tag}\n\n{release.notes}")
            package_tree(args.head)
        else:
            print("Housekeeping only. No release.")
    else:
        publish(args.head, args.repo)
