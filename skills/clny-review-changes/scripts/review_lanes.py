"""Assign a committed change to a review lane using the target revision's policy and fixed governance locks."""
import argparse
import json
import os
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import unicodedata


POLICY = "review-lanes.yaml"
EVIDENCE, INTENT, EVERY_LINE = 1, 2, 3
KEYS = {
    "governance", "line_by_line", "line_by_line_effects",
    "evidence_only", "evidence_only_new_files",
}
# A policy can add locks. It cannot remove these. Matching ignores case because
# some checkouts load agents.md as AGENTS.md.
GOVERNANCE = (
    POLICY,
    "**/AGENTS.md", "**/AGENTS.override.md", "**/CLAUDE.md", "**/CLAUDE.local.md",
    "**/GEMINI.md", "**/SKILL.md", "**/.cursorrules", "**/.mcp.json",
    "**/.claude/**", "**/.codex/**", "**/.agents/**", "**/.clny/**", "**/.cursor/**",
    "**/.githooks/**", "**/.husky/**", "**/.pre-commit-config.yaml", "**/lefthook.yml",
    ".github/workflows/**", ".github/actions/**", ".github/instructions/**",
    ".github/copilot-instructions.md", ".gitlab-ci.yml", ".circleci/**",
    # Attributes can hide a diff from its reviewer. Owners decide who that reviewer is.
    "**/.gitattributes", "**/.gitmodules", "**/CODEOWNERS",
)


def fold(path):
    return unicodedata.normalize("NFKC", path).casefold()


def matcher(patterns):
    """Match whole repository paths. ** crosses directories, * and ? stay inside one."""
    tokens = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
    expressions = [
        re.compile("".join(tokens.get(part) or re.escape(part)
                           for part in re.split(r"(\*\*/|\*\*|\*|\?)", fold(pattern))), re.S)
        for pattern in patterns
    ]
    # A pattern for a directory's contents also covers a link or submodule standing in for it.
    return lambda path: any(e.fullmatch(fold(path)) or e.fullmatch(fold(path) + "/") for e in expressions)


def parse(text):
    """Read the small YAML subset the policy uses. Reject anything a full parser might read differently."""
    policy = {}
    items = None
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key = re.fullmatch(r"([a-z_]+):(?: (\d+))?\s*", line)
        item = re.fullmatch(r"  - (?:'((?:[^']|'')+)'|([A-Za-z0-9._/][A-Za-z0-9._/*?-]*))\s*", line)
        if key and key[1] not in policy and (key[1] == "version" if key[2] else key[1] in KEYS):
            items = policy[key[1]] = int(key[2]) if key[2] else []
        elif item and isinstance(items, list):
            items.append(item[1].replace("''", "'") if item[1] else item[2])
        else:
            raise ValueError(f"{POLICY} line {number} is not a known key or a list item")
    if policy.pop("version", None) != 1 or not all(policy.values()):
        raise ValueError(f"{POLICY} needs version: 1 and at least one item under each key")
    for effect in policy.get("line_by_line_effects", []):
        try:
            re.compile(effect)
        except re.error as error:
            raise ValueError(f"{POLICY} has an invalid effect {effect}: {error}") from error
    return policy


def read_policy(git, revision):
    listed = git("ls-tree", "-z", revision, "--", POLICY).stdout
    if not listed:
        return None
    mode, kind, _ = listed.split(b"\t")[0].split()
    if kind != b"blob" or mode == b"120000":
        raise ValueError(f"{POLICY} must be a regular file")
    try:
        return parse(git("cat-file", "blob", f"{revision}:{POLICY}").stdout.decode())
    except UnicodeDecodeError as error:
        raise ValueError(f"{POLICY} must be UTF-8 text") from error


def linked_guidance(git, revision, governed):
    """Follow governed symlinks so editing the file behind AGENTS.md takes the same lane."""
    links = {}
    for entry in git("ls-tree", "-r", "-z", revision).stdout.split(b"\0")[:-1]:
        meta, name = entry.split(b"\t", 1)
        if meta.startswith(b"120000"):
            path = os.fsdecode(name)
            target = os.fsdecode(git("cat-file", "blob", meta.split()[2].decode()).stdout)
            links[path] = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))

    def inside(path, folders):
        return any(fold(path + "/").startswith(fold(folder + "/")) for folder in folders)

    targets = {target for path, target in links.items() if governed(path)}
    while added := {t for path, t in links.items() if inside(path, targets)} - targets:
        targets |= added
    return lambda path: inside(path, targets)


def charters(git, revision):
    """Find charters by their marker, wherever the project keeps them."""
    found = git("grep", "-l", "-z", "-a", "-e", "^clny_guidance:", revision, "--", allow_one=True).stdout
    return {os.fsdecode(name).split(":", 1)[1] for name in found.split(b"\0")[:-1]}


def changed_text(git, old, new, path):
    # Attributes in the change must not hide its own content from an effect.
    diff = git("--literal-pathspecs", "diff", "--text", "--no-ext-diff", "--no-textconv", "--no-renames",
               "--no-color", "-U0", old, new, "--", path).stdout.decode(errors="replace")
    lines = diff.split("\n")
    first = next((n for n, line in enumerate(lines) if line.startswith("@@")), len(lines))
    return "\n".join(line[1:] for line in lines[first:] if line[:1] in ("+", "-"))


def classify(git, target, old, new):
    """Return the strictest lane among the changed files, or None when neither side adopts lanes.

    The policy comes from target, so a change cannot relax the rules that route it.
    git is a callable taking arguments and allow_one, returning a completed process.
    """
    problem = None
    try:
        policy = read_policy(git, target)
    except ValueError as error:
        policy, problem = {}, f"unreadable policy: {error}"
    if policy is None:
        if not git("ls-tree", "-z", new, "--", POLICY).stdout:
            return None
        policy, problem = {}, "adopts review lanes"

    locked = matcher([*GOVERNANCE, *policy.get("governance", [])])
    links = [linked_guidance(git, revision, locked) for revision in (old, new)]
    marked = charters(git, old) | charters(git, new)
    risky = matcher(policy.get("line_by_line", []))
    effects = [(e, re.compile(e)) for e in policy.get("line_by_line_effects", [])]
    evidence = matcher(policy.get("evidence_only", []))
    evidence_new = matcher(policy.get("evidence_only_new_files", []))

    def route(path, before, after, status):
        reasons = [problem] if problem else []
        if locked(path) or path in marked or any(linked(path) for linked in links):
            reasons.append("governance")
        if risky(path):
            reasons.append("line_by_line path")
        if not {before, after} <= {"000000", "100644", "100755"}:
            reasons.append("symlink or submodule")
        if effects:
            text = changed_text(git, old, new, path)
            reasons += [f"effect {source}" for source, effect in effects if effect.search(text)]
        if reasons:
            return EVERY_LINE, reasons
        if after == "100644" and (
            (status == "A" and (evidence(path) or evidence_new(path)))
            or (status == "M" and before == after and evidence(path))
        ):
            return EVIDENCE, ["evidence_only"]
        return INTENT, ["default"]

    fields = git("diff", "--raw", "--no-renames", "--no-ext-diff", "--ignore-submodules=none",
                 "-z", old, new, "--").stdout.split(b"\0")[:-1]
    files = []
    for meta, name in zip(fields[::2], fields[1::2]):
        before, after, _, _, status = meta.decode().lstrip(":").split()
        path = os.fsdecode(name)
        lane, reasons = route(path, before, after, status)
        files.append(dict(path=path, lane=lane, reasons=reasons))
    return dict(lane=max((f["lane"] for f in files), default=INTENT), files=files)


def repository_git(folder):
    def git(*args, allow_one=False):
        result = subprocess.run(["git", "--no-replace-objects", *args], cwd=folder, capture_output=True)
        if result.returncode and not (allow_one and result.returncode == 1):
            raise ValueError(result.stderr.decode(errors="replace").strip() or f"git {args[0]} failed")
        return result
    return git


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", help="current target revision, whose policy applies")
    parser.add_argument("head", help="proposed revision")
    parser.add_argument("--repository", type=Path, default=Path("."))
    parser.add_argument("--hold-lane-3", action="store_true",
                        help="exit 1 when the change needs line-by-line human approval")
    args = parser.parse_args()
    git = repository_git(args.repository)
    root = git("rev-parse", "--show-toplevel").stdout.decode().removesuffix("\n")
    git = repository_git(root)
    base, head = (git("rev-parse", "--verify", "--end-of-options", r + "^{commit}").stdout.decode().strip()
                  for r in (args.base, args.head))
    ancestor = git("merge-base", base, head).stdout.decode().strip()
    result = classify(git, base, ancestor, head)
    print(json.dumps(dict(base=base, head=head, review=result), indent=2))
    return int(args.hold_lane_3 and result is not None and result["lane"] == EVERY_LINE)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        print(f"Lane unknown. Review line by line. {error}", file=sys.stderr)
        sys.exit(2)
