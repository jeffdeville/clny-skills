"""Compute local Git ancestry and merge-commit previews without changing the source repository."""

import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

# Skills install together. The review skill owns the lane rules for every consumer.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "clny-review-changes/scripts"))
try:
    import review_lanes
except ModuleNotFoundError as error:
    raise SystemExit("Hold integration. Install clny-review-changes beside clny-deliver-outcome.") from error


def _scratch_git(scratch, algorithm):
    # Use only the source object store. Its refs, replace objects, config, drivers,
    # and working copy must not influence the result or receive preview writes.
    env = {
        "PATH": os.environ["PATH"],
        "HOME": scratch,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_ATTR_NOSYSTEM": "1",
        "GIT_ALLOW_PROTOCOL": "",
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_AUTHOR_NAME": "Preview",
        "GIT_AUTHOR_EMAIL": "preview@example.invalid",
        "GIT_COMMITTER_NAME": "Preview",
        "GIT_COMMITTER_EMAIL": "preview@example.invalid",
        # Conflict names may include the synthetic commit ID.
        "GIT_AUTHOR_DATE": "2000-01-01T00:00:00Z",
        "GIT_COMMITTER_DATE": "2000-01-01T00:00:00Z",
    }

    def git(*args, data=b"", allow_one=False, discard=False):
        result = subprocess.run(
            ["git", *args],
            cwd=scratch,
            env=env,
            input=data,
            stdout=subprocess.DEVNULL if discard else subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if result.returncode and not (allow_one and result.returncode == 1):
            if args[0].startswith("--attr-source="):
                raise ValueError(
                    "check related histories and git --attr-source merge-tree --write-tree support"
                )
            raise ValueError(
                f"git {args[0]} failed, check local history and Git support"
            )
        return result

    git("init", "--bare", "--template=", "--object-format=" + algorithm, ".")
    return git


def _objects(git, repository):
    # Resolve a worktree's gitfile without starting Git inside the source checkout.
    metadata = repository / ".git"
    if not metadata.exists():
        metadata = repository
    directory = Path(
        git("rev-parse", "--resolve-git-dir", str(metadata))
        .stdout.decode()
        .removesuffix("\n")
    )
    common = directory / "commondir"
    if common.is_file():
        directory = directory / common.read_text().removesuffix("\n")
    if (directory / "shallow").exists():
        raise ValueError("preview requires complete, non-shallow history")
    objects = (directory / "objects").resolve(strict=True)
    if "\n" in str(objects) or "\r" in str(objects):
        raise ValueError("unsupported object directory path")
    return objects


def _check_history(git, revisions):
    batch = "".join(oid + "\n" for oid in revisions).encode()
    types = git("cat-file", "--batch-check=%(objecttype)", data=batch)
    if types.stdout.splitlines() != [b"commit"] * len(revisions):
        raise ValueError("every preview revision must be a locally available commit")
    # A tree comparison can succeed while unchanged blobs or older parents are missing.
    git(
        "rev-list",
        "--objects",
        "--no-object-names",
        "--stdin",
        data=batch,
        discard=True,
    )


def _merge(git, target, head):
    # Without the target's tracked attributes Git may silently text-merge binary files.
    result = git(
        "--attr-source=" + target,
        "merge-tree",
        "--write-tree",
        "--no-messages",
        "--name-only",
        "-z",
        target,
        head,
        allow_one=True,
    )
    tree, *paths = result.stdout.decode().removesuffix("\0").split("\0")
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", tree):
        raise ValueError(
            "expected git --attr-source and merge-tree --write-tree support"
        )
    if result.returncode:
        return None, sorted(paths)
    return tree, []


def _included(git, oid, target):
    return (
        git("merge-base", "--is-ancestor", oid, target, allow_one=True).returncode == 0
    )


def _peer(git, combined, peer):
    conflicts = []
    if combined is None:
        status = "unavailable"
    elif _included(git, peer, combined):
        status = "already-included"
    else:
        tree, conflicts = _merge(git, combined, peer)
        status = "clean" if tree else "conflict"
    return dict(head=peer, status=status, conflicts=conflicts)


def preview(
    repository: Path, *, base: str, head: str, peers: list[str], mapped: list[str]
) -> dict:
    """Preview the default Git merge and test each peer independently against both parents.

    Only the tree ID survives cleanup. A conflict has no integrated tree or file delta.
    """
    revisions = [base, head, *mapped, *peers]
    if (
        not all(
            isinstance(oid, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid)
            for oid in revisions
        )
        or len({len(oid) for oid in revisions}) != 1
    ):
        raise ValueError("supply full commit IDs in one object format")
    algorithm = "sha1" if len(base) == 40 else "sha256"
    with tempfile.TemporaryDirectory() as scratch:
        git = _scratch_git(scratch, algorithm)
        objects = _objects(git, repository.resolve(strict=True))
        (Path(scratch) / "objects/info/alternates").write_text(str(objects) + "\n")
        _check_history(git, revisions)
        commits = (
            git("rev-list", "--topo-order", head, "--not", base)
            .stdout.decode()
            .splitlines()
        )
        landed = [oid for oid in mapped if _included(git, oid, base)]
        tree, conflicts = _merge(git, base, head)
        files = []
        lanes = None
        combined = None
        if tree:
            names = git("diff", "--name-only", "--no-renames", "-z", base, tree, "--")
            files = names.stdout.decode().split("\0")[:-1]
            lanes = review_lanes.classify(git, base, base, tree)
            if peers:
                # A tree alone loses the ancestry needed for the next merge base.
                combined = (
                    git("commit-tree", tree, "-p", base, "-p", head, "-m", "preview")
                    .stdout.decode()
                    .strip()
                )
        return dict(
            commits=commits,
            landed=landed,
            tree=tree,
            files=files,
            conflicts=conflicts,
            peers=[_peer(git, combined, peer) for peer in peers],
            # Omitted without adoption, so existing proposal digests stay valid.
            **({"lanes": lanes} if lanes else {}),
        )
