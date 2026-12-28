"""Assign a committed change to a review lane using the target revision's policy and fixed governance locks."""
import argparse
import json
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
    "**/AGENTS.md", "**/AGENT.md", "**/AGENTS.override.md", "**/CLAUDE.md", "**/CLAUDE.local.md",
    "**/GEMINI.md", "**/REVIEW.md",
    "**/.claude/**", "**/.codex/**", "**/.agents/**", "**/.agent/**", "**/.clny/**", "**/.gemini/**",
    "**/.cursor/**", "**/.cursorrules", "**/.cursorignore", "**/.windsurf/**", "**/.windsurfrules",
    "**/.clinerules", "**/.clinerules/**", "**/.vscode/**", "**/.mcp.json", "**/opencode.json", "**/.opencode/**",
    "**/.claude-plugin/**", "**/.codex-plugin/**", "**/.kiro/**", "**/.roo/**", "**/.junie/**",
    "**/.continue/**", "**/.amazonq/**", "**/CONVENTIONS.md", "**/.aider.conf.yml",
    "**/charter.md", "**/holdout/**", "**/holdouts/**",
    "**/.githooks/**", "**/.husky/**", "**/.pre-commit-config.*",
    "**/lefthook.*", "**/.lefthook.*",
    ".github/**", "**/action.yml", "**/action.yaml", ".gitlab-ci.yml", ".gitlab/**", ".circleci/**", ".buildkite/**",
    "**/Jenkinsfile", "azure-pipelines.yml", ".travis.yml", "bitbucket-pipelines.yml",
    # Attributes can hide a diff from its reviewer. Owners decide who that reviewer is.
    "**/.gitattributes", "**/.gitmodules", "**/CODEOWNERS",
)
# Files where a client names the hooks and plugins it runs. A link can move them, so names count inside locked folders.
SETTINGS = (
    "**/.claude/*.json", "**/.codex/*.json", "**/.codex/*.toml", "**/.cursor/*.json", "**/.gemini/*.json",
    "**/.windsurf/*.json", "**/.mcp.json", "**/.claude-plugin/*.json", "**/.codex-plugin/*.json",
    "**/.agents/plugins/marketplace.json", "**/opencode.json", "**/.opencode/*.json", "**/.kiro/**/*.json",
    "**/.amazonq/**/*.json", "**/.roo/*.json", "**/.vscode/mcp.json",
)
SETTINGS_NAMES = ("settings.json", "settings.local.json", "hooks.json", "config.toml", "plugin.json", "marketplace.json")
IMPORTERS = ("claude.md", "claude.local.md")


def fold(path):
    visible = "".join(c for c in path if unicodedata.category(c) != "Cf")
    return unicodedata.normalize("NFKC", visible).casefold()


def matcher(patterns, *, contents=False):
    """Match whole repository paths. ** crosses directories, * and ? stay inside one.

    With contents, a pattern naming a directory also covers what is inside it.
    """
    tokens = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
    ending = "(?:/.*)?" if contents else ""
    expressions = [
        re.compile("".join(tokens.get(part) or re.escape(part)
                           for part in re.split(r"(\*\*/|\*\*|\*|\?)", fold(pattern))) + ending, re.S)
        for pattern in patterns
    ]
    # Adding a slash lets a rule for a directory's contents cover a link standing in for it.
    return lambda path: any(e.fullmatch(form) for e in expressions for form in (fold(path), fold(path) + "/"))


def parse(text):
    """Read the small YAML subset the policy uses. Reject anything a full parser might read differently."""
    policy = {}
    items = None
    for number, line in enumerate(re.split(r"\r\n|\r|\n", text), 1):
        if line.isprintable() and (not line.strip(" ") or line.lstrip(" ").startswith("#")):
            continue
        key = re.fullmatch(r"([a-z_]+):(?: ([0-9]+))? *", line)
        item = re.fullmatch(r"  - (?:'((?:[^']|'')+)'|([A-Za-z0-9._/][A-Za-z0-9._/*?-]*)) *", line)
        if key and key[1] not in policy and (key[1] == "version" if key[2] else key[1] in KEYS):
            items = policy[key[1]] = int(key[2]) if key[2] else []
        elif item and line.isprintable() and isinstance(items, list):
            items.append(item[1].replace("''", "'") if item[1] else item[2])
        else:
            raise ValueError(f"{POLICY} line {number} is not a known key or a list item")
    if policy.pop("version", None) != 1 or not all(policy.values()):
        raise ValueError(f"{POLICY} needs version: 1 and at least one item under each key")
    for effect in policy.get("line_by_line_effects", []):
        try:
            re.compile(effect, re.M)
        except (re.error, OverflowError) as error:
            raise ValueError(f"{POLICY} has an invalid effect {effect}: {error}") from error
    for pattern in (p for key, values in policy.items() if key != "line_by_line_effects" for p in values):
        # These read as sensible globs elsewhere and would silently match nothing here.
        if re.search(r"^(\.{0,2}/|!)|/$|[\\{}\[\]]", pattern) or pattern != pattern.strip():
            raise ValueError(f"{POLICY} path {pattern} is unsupported. Use names from the root with **, * or ?")
    return policy


def decode_path(name):
    return name.decode("utf-8", "surrogateescape")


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


def resolve(path, links):
    """Find where a path leads through every tracked link. None when it loops or leaves the repository."""
    pending = path.split("/")[::-1]
    real = []
    followed = 0
    while pending:
        part = pending.pop()
        if part == ".." and not real:
            return None
        if part == "..":
            real.pop()
        elif part not in ("", "."):
            target = links.get("/".join([*real, part]))
            if target is None:
                real.append(part)
            elif target.startswith("/") or followed == 40:
                return None
            else:
                followed += 1
                pending += target.split("/")[::-1]
    return "/".join(real)


def imports(text):
    """List what @path imports could name, with and without the punctuation around them in a sentence."""
    for name in re.findall(r"@((?:\\.|[^\s`\\])+)", text):
        name = re.sub(r"\\(.)", r"\1", name)
        for form in (name, name.split("#")[0]):
            yield form
            yield form.rstrip(".,;:!?)]}>*_\"'")


def mentions(text):
    """List every path ending in a settings file, so a variable before it does not hide a hook script."""
    for word in re.split(r"[\s\"'\\;|&()<>=,`]+", text.replace("\\\\", "/")):
        # Embedded images and tokens are long and full of slashes. Links name other sites.
        if len(word) <= 1024 and "://" not in word:
            parts = word.split("/")
            yield from ("/".join(parts[n:]) for n in range(len(parts)))


def plugin_folders(path, text):
    """Name the folders a plugin manifest or marketplace catalog makes active."""
    name = posixpath.basename(fold(path))
    home = posixpath.dirname(posixpath.dirname(path))
    if fold(path).endswith("-plugin/plugin.json"):
        return {home}
    if name != "marketplace.json":
        return set()
    if fold(home).endswith(".agents"):
        home = posixpath.dirname(home)
    try:
        catalog = json.loads(text.lstrip("\ufeff"))
        shared = (catalog.get("metadata") or {}).get("pluginRoot") or ""
        sources = [plugin.get("source") for plugin in catalog["plugins"]]
        names = [s.get("path") if isinstance(s, dict) else s for s in sources]
        return {posixpath.join(home, root, name) for name in names if isinstance(name, str) for root in ("", shared)}
    except (ValueError, LookupError, TypeError, AttributeError):
        return set()


def dependents(git, revision, governed, risky):
    """Extend locked paths to what they rely on: link targets, imports, hook scripts, plugins and skill files."""
    links, regular = {}, {}

    def content(blob):
        return git("cat-file", "blob", blob).stdout

    for entry in git("ls-tree", "-r", "-z", revision).stdout.split(b"\0")[:-1]:
        meta, name = entry.split(b"\t", 1)
        mode, _, blob = meta.decode().split()
        if mode == "120000":
            links[decode_path(name)] = decode_path(content(blob))
        elif mode != "160000":
            regular[decode_path(name)] = blob

    reached = {posixpath.dirname(p) for p in regular if posixpath.basename(fold(p)) == "skill.md"}
    tracked = {fold(p): p for p in regular}
    is_settings = matcher(SETTINGS)
    imported = {resolve(p, links) for p in {*regular, *links} if posixpath.basename(fold(p)) in IMPORTERS}
    scanned = set()

    def covered(path):
        return any(not place or fold(path + "/").startswith(fold(place + "/")) for place in reached)

    def named_files(folder, names):
        found = (resolve(posixpath.join(folder, name), links) for name in names)
        return {tracked[fold(name)] for name in found if name and fold(name) in tracked}

    def relied_on(path):
        text = content(regular[path]).decode(errors="replace")
        folder = posixpath.dirname(path)
        if path in imported:
            named = named_files(folder, imports(text))
            imported.update(named)
            return named
        # A nested project's settings name paths from that project.
        names = set(mentions(text))
        named = named_files("", names) | named_files(posixpath.dirname(folder), names)
        return named | {resolve(name, links) for name in plugin_folders(path, text)}

    while True:
        found = {resolve(p, links) for p in links if governed(p) or risky(p) or covered(p)}
        settings = {p for p in regular
                    if is_settings(p) or (posixpath.basename(fold(p)) in SETTINGS_NAMES and covered(p))}
        for path in (settings | imported) & regular.keys() - scanned:
            scanned.add(path)
            found |= relied_on(path)
        found.discard(None)
        if found <= reached and not (imported & regular.keys()) - scanned:
            return covered
        reached |= found


def charters(git, revision):
    """Find charters by their marker, wherever the project keeps them."""
    found = git("grep", "-l", "-z", "-a", "-E", "-e", "clny_guidance[\"']? *:", revision, "--", allow_one=True).stdout
    return {decode_path(name).split(":", 1)[1] for name in found.split(b"\0")[:-1]}


def changed_text(git, old, new, path):
    # Attributes in the change must not hide its own content from an effect.
    diff = git("--literal-pathspecs", "diff", "--text", "--no-ext-diff", "--no-textconv", "--no-renames",
               "--no-color", "-U0", old, new, "--", path).stdout.decode(errors="replace")
    lines = diff.split("\n")
    first = next((n for n, line in enumerate(lines) if line.startswith("@@")), len(lines))
    text = "\n".join(line[1:] for line in lines[first:] if line[:1] in ("+", "-"))
    # UTF-16 source hides ASCII words behind NUL bytes.
    return text + "\n" + text.replace("\0", "")


def classify(git, target, old, new):
    """Return the strictest lane among the changed files, or None when neither side adopts lanes.

    The policy comes from target, so a change cannot relax the rules that route it.
    Pass the integrated tree as new. A branch head alone can hide what the merge does.
    git is a callable isolated from user configuration, taking arguments and allow_one.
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

    locked = matcher([*GOVERNANCE, *policy.get("governance", [])], contents=True)
    risky = matcher(policy.get("line_by_line", []), contents=True)
    relied_on = [dependents(git, revision, locked, risky) for revision in (old, new)]
    marked = charters(git, old) | charters(git, new)
    effects = [(e, re.compile(e, re.M)) for e in policy.get("line_by_line_effects", [])]
    evidence = matcher(policy.get("evidence_only", []))
    evidence_new = matcher(policy.get("evidence_only_new_files", []))

    def route(path, before, after, status):
        reasons = [problem] if problem else []
        if locked(path) or path in marked:
            reasons.append("governance")
        elif any(covers(path) for covers in relied_on):
            reasons.append("part of a skill or plugin, or used by a locked path")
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
        path = decode_path(name)
        lane, reasons = route(path, before, after, status)
        files.append(dict(path=path, lane=lane, reasons=reasons))
    return dict(lane=max((f["lane"] for f in files), default=INTENT), files=files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", help="current target revision, whose policy applies")
    parser.add_argument("head", help="proposed revision")
    parser.add_argument("--repository", type=Path, default=Path("."))
    parser.add_argument("--hold-lane-3", action="store_true",
                        help="exit 1 when the change needs line-by-line human approval")
    args = parser.parse_args()

    # Skills install together. Route the simulated merge, as integration does.
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "clny-deliver-outcome"))
    from merge_preview import preview

    def rev_parse(*query):
        result = subprocess.run(["git", "rev-parse", *query], cwd=args.repository, capture_output=True, text=True)
        if result.returncode:
            raise ValueError(result.stderr.strip())
        return result.stdout.removesuffix("\n")

    base, head = (rev_parse("--verify", "--end-of-options", r + "^{commit}") for r in (args.base, args.head))
    merged = preview(Path(rev_parse("--show-toplevel")), base=base, head=head, peers=[], mapped=[])
    if merged["conflicts"]:
        raise ValueError("Resolve conflicts with the target first: " + ", ".join(merged["conflicts"]))
    lanes = merged.get("lanes")
    print(json.dumps(dict(base=base, head=head, review=lanes), indent=2))
    return int(args.hold_lane_3 and lanes is not None and lanes["lane"] == EVERY_LINE)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, ImportError) as error:
        print(f"Lane unknown. Review line by line. {error}", file=sys.stderr)
        sys.exit(2)
