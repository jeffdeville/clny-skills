"""Verify the portable release metadata, component routes and existing unit suites."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
CONFIGURE = SKILLS / "clny-configure"


# Defer the slow multi-process journeys and optional host fixtures. New modules
# run locally by default. Full CI discovery never consults this list.
FOREMAN = ROOT / "evals/foreman"
CI_ONLY = {
    FOREMAN / f"test_{name}.py" for name in (
        "brood_driver", "integration", "investigations", "mobile", "mobile_service",
        "publish", "recovery", "review_roles", "specialist_brief", "strategies",
        "tracking", "work_map",
    )
} | {CONFIGURE / "evals/test_boundary_surface.py"}


def run(*args):
    # Fixture checkpoints must never inherit a developer's live storage or guard.
    env = {name: value for name, value in os.environ.items() if not name.startswith("CLNY_PUBLISH_")}
    result = subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, env=env,
                            capture_output=True, text=True)
    # Keep each module's diagnostics together.
    print(f"{args[-1]}\n{result.stdout}{result.stderr}", file=sys.stderr, flush=True)
    result.check_returncode()


def test_commands(folder, *, ci):
    discover = ("-m", "unittest", "discover", "-s", folder)
    entries = list(folder.iterdir())
    modules = sorted(p for p in entries if p.is_file() and p.match("test*.py"))
    # Only split flat suites. Never omit a package or interpret a filename as a glob.
    if (not modules or any(p.is_dir() and (p / "__init__.py").is_file() for p in entries)
            or any(not re.fullmatch(r"test\w*\.py", p.name) for p in modules)):
        if not ci and any(p.parent == folder for p in CI_ONLY):
            sys.exit(f"Update local test selection for {folder} before splitting this suite.")
        yield discover
        return
    for module in modules:
        if ci or module not in CI_ONLY:
            yield (*discover, "-p", module.name)


def run_checks(commands):
    # Tests change cwd and the environment. Threads only launch isolated processes.
    with ThreadPoolExecutor(max_workers=4) as pool:
        checks = [pool.submit(run, *args) for args in commands]
        for check in checks:
            check.result()


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ci", action="store_true", help="include the full integration suites in CI")
    args = parser.parse_args()
    versions = set()
    entry_points = sorted(SKILLS.glob("*/SKILL.md"))
    readme = (ROOT / "README.md").read_text()
    for entry in entry_points:
        metadata = entry.read_text().split("---", 2)[1]
        name = re.search(r"^name: (\S+)$", metadata, re.M)
        version = re.search(r'^  version: "([\d.]+)"$', metadata, re.M)
        if not name or name[1] != entry.parent.name or not version:
            sys.exit(f"Invalid release metadata in {entry}")
        if name[1] not in readme:
            sys.exit(f"Workflow missing from README: {name[1]}")
        versions.add(version[1])
    if len(versions) != 1:
        sys.exit(f"Expected one suite version, found {sorted(versions)}")
    version = versions.pop()
    if not re.search(r"^## " + re.escape(version) + r"\s", (CONFIGURE / "references/changelog.md").read_text(), re.M):
        sys.exit(f"Missing changelog entry for {version}")
    guides = sorted((CONFIGURE / "references/guides").glob("*/guide.md"))
    if not guides:
        sys.exit("Missing component catalog")
    check = CONFIGURE / "scripts/check_guidance.py"
    components = [p.relative_to(ROOT) for p in guides]
    commands = [
        (check, "README.md", *components, "docs/merger-migration.md",
         "skills/clny-configure/references/planning-records.md"),
        (check, "AGENTS.md", *components),
        ("-m", "unittest", "discover", "-s", "scripts", "-p", "test_release_suite.py"),
        (CONFIGURE / "scripts/select_migrations.py", "--first-setup", "--installed-version", version),
    ]
    for folder in sorted(SKILLS.glob("*/evals")):
        if any(folder.glob("test_*.py")):
            commands.extend(test_commands(folder, ci=args.ci))
    commands.extend(test_commands(FOREMAN, ci=args.ci))
    if not args.ci:
        print("Deferred to CI:", ", ".join(sorted(p.name for p in CI_ONLY)), flush=True)
    run_checks(commands)
    mode = "Full CI" if args.ci else "Local"
    print(f"{mode} checks passed in {time.monotonic() - started:.1f}s. "
          f"Verified suite {version}, {len(entry_points)} workflows and {len(guides)} components.")


if __name__ == "__main__":
    main()
