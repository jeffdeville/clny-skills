"""Verify the portable release metadata, component routes and existing unit suites."""
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
CONFIGURE = SKILLS / "clny-configure"


def run(*args):
    # Fixture checkpoints must never inherit a developer's live storage or guard.
    env = {name: value for name, value in os.environ.items() if not name.startswith("CLNY_PUBLISH_")}
    subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, check=True, env=env)


def main():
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
    run(CONFIGURE / "scripts/select_migrations.py", "--first-setup", "--installed-version", version)
    guides = sorted((CONFIGURE / "references/guides").glob("*/guide.md"))
    if not guides:
        sys.exit("Missing component catalog")
    check = CONFIGURE / "scripts/check_guidance.py"
    run(check, "README.md", *[p.relative_to(ROOT) for p in guides],
        "docs/merger-migration.md", "skills/clny-configure/references/planning-records.md")
    run(check, "AGENTS.md", *[p.relative_to(ROOT) for p in guides])
    run("-m", "unittest", "discover", "-s", "scripts", "-p", "test_release_suite.py")
    run("-m", "unittest", "discover", "-s", "evals/foreman")
    for folder in sorted(SKILLS.glob("*/evals")):
        if any(folder.glob("test_*.py")):
            run("-m", "unittest", "discover", "-s", folder)
    print(f"Verified suite {version}, {len(entry_points)} workflows and {len(guides)} components.")


if __name__ == "__main__":
    main()
