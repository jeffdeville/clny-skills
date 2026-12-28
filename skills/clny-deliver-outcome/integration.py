"""Inspect visible work and hand an exact, independently authorized proposal to a project merge destination."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

import recover
from recover import require
import work_map


def fingerprint(value):
    return recover.digest(json.dumps(value, sort_keys=True).encode())


def dependencies(steps, branches, selected):
    """Expand explicit ordering edges. Context links and file overlap confer no ownership."""
    required = set(selected)
    pending = list(selected)
    while pending:
        step = steps[pending.pop()]
        earlier = branches[step["branch"]].get("after", [])
        parents = set(step.get("after", []))
        for branch in earlier:
            members = {k for k, s in steps.items() if s["branch"] == branch}
            require(members, "missing prerequisite branch evidence")
            parents.update(members)
        pending.extend(parents - required)
        required.update(parents)
    return required


def overview(view, selected):
    steps = {
        s["id"]: s
        for s in view["steps"]
        if not s.get("status") and not s["id"].startswith("~")
    }
    branches = {b["id"]: b for b in view["branches"]}
    rows = {r["id"]: r for r in view["rows"]}
    require(set(selected) <= steps.keys(), "block unavailable or requires review")
    needed = dependencies(steps, branches, selected)
    blocks = {}
    owners = {}
    for key, step in steps.items():
        refs = set()
        for change in step.get("changes", []):
            if change["kind"] == "Commit":
                ref = change["ref"]
                refs.add(ref)
                owners.setdefault(ref, []).append(
                    dict(block=key, assignment=change["by"])
                )
        if key in needed:
            blocks[key] = dict(
                scope=view["scopes"][key],
                commits=sorted(refs),
                decisions=step.get("decisions", []),
                open=[k for k in step["members"] if not rows[k]["end"]],
                gaps=[
                    f["id"]
                    for k in step["members"]
                    for f in rows[k]["findings"]
                    if f["gap"]
                ],
                context=step.get("informed_by", []),
            )
    return blocks, owners


def summarize(blocks, owners, selected, git):
    commits = set(git["commits"])
    direct = {ref for key in selected for ref in blocks[key]["commits"]}
    required = {ref for b in blocks.values() for ref in b["commits"]}
    missing = required - commits - set(git["landed"])
    extra = commits - direct
    shared = {
        ref
        for ref in commits
        if any(o["block"] not in selected for o in owners.get(ref, []))
    }
    stops = []
    if not git["tree"] or git["conflicts"]:
        stops.append("Resolve target conflicts")
    if any(p["status"] not in ("clean", "already-included") for p in git["peers"]):
        stops.append("Discuss competing changes")
    if extra or shared:
        stops.append("Split the change or explicitly include every owning block")
    if missing:
        stops.append("Reconcile missing revisions")
    if not commits or any(
        not commits.intersection(blocks[k]["commits"]) for k in selected
    ):
        stops.append("Each selected block needs a change in this proposal")
    if any(b["open"] for b in blocks.values()):
        stops.append("Reconcile unfinished work")
    if any(b["gaps"] for b in blocks.values()):
        stops.append("Resolve or independently verify outstanding findings")
    return dict(
        owners={r: owners.get(r, []) for r in sorted(commits | required)},
        extra=sorted(extra),
        shared=sorted(shared),
        missing=sorted(missing),
        unmapped=sorted(commits - owners.keys()),
        stops=stops,
    )


def line_review_stops(lanes, selected, blocks):
    """A Lane 3 proposal needs each selected block's approval to state that a person read every line."""
    if not lanes or lanes["lane"] < 3:
        return []
    paths = ", ".join(f["path"] for f in lanes["files"] if f["lane"] == 3)
    return [
        f"Lane 3, record a line-by-line human approval for {key} ({paths})"
        for key in selected
        if (blocks[key]["decisions"] or [{}])[-1].get("review") != "line-by-line"
    ]


def proposal(args, view, revision, policy):
    from merge_preview import preview

    selected = sorted(work_map.strings(args.block))
    blocks, owners = overview(view, selected)
    require(
        not set(view["incomplete"]).intersection(blocks),
        "incomplete ownership, reconcile before preview",
    )
    mapped = sorted({c for b in blocks.values() for c in b["commits"]})
    git = preview(
        args.repository,
        base=args.base,
        head=args.head,
        peers=sorted(work_map.strings(args.peer)),
        mapped=mapped,
    )
    report = summarize(blocks, owners, selected, git)
    if set(view.get("tracker_blocks", [])).intersection(selected):
        report["stops"].append("Reconcile current project records")
    if "tracker_blocks" in view:
        tracker = view.get("tracking")
        if not tracker:
            report["stops"].append("Verify restricted project records separately")
        else:
            for key in selected:
                item = tracker["items"][tracker["bindings"][key]]
                pulls = item["pulls"] or tracker["items"][tracker["parent"]]["pulls"]
                if pulls and not any(
                    pr["head"] == args.head and pr["base"] == args.base and pr["state"] == "open"
                    for pr in pulls
                ):
                    report["stops"].append("Verify open review and exact revisions for " + key)
    change = dict(
        run=policy.get("run"),
        revision=revision,
        destination=args.destination,
        target=args.target,
        source=args.source,
        base=args.base,
        head=args.head,
        strategy="merge-commit",
        selected=selected,
        prerequisites=sorted(blocks.keys() - set(selected)),
        blocks={
            k: {f: v for f, v in b.items() if f != "decisions"}
            for k, b in blocks.items()
        },
        owners=report["owners"],
        **git,
    )
    operation = fingerprint(change)
    approvals = {}
    for key, block in blocks.items():
        last = block["decisions"][-1] if block["decisions"] else {}
        if key in selected:
            ready = last.get("kind") == "approve" and last.get("proposal") == operation
        else:
            # No change from these prerequisite blocks can ride along without selection.
            ready = last.get("kind") in ("accept", "approve")
        if ready and last.get("current"):
            approvals[key] = last
        else:
            report["stops"].append("Review " + key + " for this scope")
    report["stops"] += line_review_stops(git.get("lanes"), selected, blocks)
    return dict(
        receipt=view["head"],
        proposal=operation,
        change=change,
        approvals=approvals,
        **{k: v for k, v in report.items() if k != "owners"},
    )


def request(adapter, action, operation, **extra):
    """Only the operator can name the trusted program. No repository or map commands."""
    require(adapter.is_absolute(), "supply the absolute trusted project executable")
    body = dict(version=1, action=action, proposal=operation, **extra)
    try:
        output = subprocess.run(
            [str(adapter)],
            input=json.dumps(body).encode(),
            capture_output=True,
            timeout=90,
            check=True,
        )
        result = recover.decode(output.stdout)
        require(
            isinstance(result, dict)
            and result.get("proposal") == operation
            and result.get("action") == action,
            "wrong destination response",
        )
        return result
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise ValueError(
            "uncertain response, reconcile with status before any retry"
        ) from exc


def status(adapter, operation):
    require(re.fullmatch("[0-9a-f]{64}", operation), "invalid proposal ID")
    reply = request(adapter, "status", operation)
    state = reply.get("state")
    require(
        state in ("absent", "pending", "merged", "blocked"), "unknown destination state"
    )
    result = dict(proposal=operation, state=state)
    if state == "merged":
        require(work_map.text(reply.get("receipt")), "missing destination receipt")
        result["receipt"] = reply["receipt"]
    return result


def check_claim(args, effects):
    claim = effects.get(args.proposal, {})
    require(
        claim.get("status") == "reconcile"
        and claim.get("open")
        and "return" not in claim
        and claim.get("role") == args.executor
        and claim.get("attempt") == args.delegation
        and claim.get("owner") == args.owner
        and claim.get("cost_cents") == 0,
        "need the exact open executor claim, its current inputs and authorization",
    )
    require(
        all(
            "return" in e and recover.verified(args.records.resolve(), e["return"])
            for op, e in effects.items()
            if op != args.proposal
        ),
        "reconcile outstanding effects",
    )


def execute(args, report, policy, effects):
    operation = report["proposal"]
    require(operation == args.proposal, "proposal changed")
    require(not report["stops"], "resolve review stops before delegation")
    require(
        policy.get("state") == "active" and policy.get("owner") == args.owner,
        "need active adopted run and current owner",
    )
    check_claim(args, effects)
    previous = status(args.adapter, operation)
    if previous["state"] != "absent":
        return previous

    handoff = dict(
        report=report,
        owner=args.owner,
        executor=args.executor,
        delegation=args.delegation,
        restrictions=policy["restrictions"],
    )
    binding = fingerprint(handoff)
    check = request(args.adapter, "check", operation, handoff=handoff, binding=binding)
    require(
        check.get("binding") == binding and check.get("authorized") is True,
        "destination did not authorize this exact handoff",
    )
    evidence = {
        key: check.get(key)
        for key in ("review", "tests", "parent", "authority", "expires")
    }
    require(all(map(work_map.text, evidence.values())), "missing project evidence")
    expiry = datetime.fromisoformat(evidence["expires"].replace("Z", "+00:00"))
    # Reinspect after the potentially slow check. The destination must compare again
    # atomically, including revocations, current references and the combined tree.
    with recover.writer(args.records):
        fresh, revision, current, claims = recover.review_view(
            args.records, args.receipt, locked=True, tracker=args.tracker
        )
        check_claim(args, claims)
        require(
            policy == current and proposal(args, fresh, revision, current) == report,
            "inputs changed",
        )
        require(
            expiry.tzinfo and expiry > datetime.now(timezone.utc), "delegation expired"
        )
        request(
            args.adapter,
            "apply",
            operation,
            handoff=handoff,
            binding=binding,
            evidence=evidence,
        )
    result = status(args.adapter, operation)
    require(result["state"] != "absent", "effect unconfirmed, reconcile before retry")
    return result


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("inspect", "preview", "execute", "status"):
        cmd = commands.add_parser(action)
        if action in ("status", "execute"):
            cmd.add_argument("--adapter", type=Path, required=True)
            cmd.add_argument("--proposal", required=True)
        if action == "status":
            continue
        cmd.add_argument("records", type=Path)
        cmd.add_argument("--receipt", required=True)
        cmd.add_argument("--tracker", type=Path, help="fresh authorized project observation")
        cmd.add_argument("--block", required=True, action="append")
        if action == "inspect":
            continue
        cmd.add_argument("--repository", type=Path, required=True)
        cmd.add_argument("--peer", action="append", default=[])
        for field in ("destination", "source", "target", "base", "head"):
            cmd.add_argument("--" + field, required=True)
        if action == "preview":
            cmd.add_argument(
                "--map",
                action="store_true",
                help="print a separate local review map as HTML",
            )
        if action == "execute":
            for field in ("owner", "executor", "delegation"):
                cmd.add_argument("--" + field, required=True)
    args = parser.parse_args()
    for field, value in vars(args).items():
        if isinstance(value, str) and not value.strip():
            parser.error("empty " + field)
    return args


def run(args):
    if args.action == "status":
        return status(args.adapter, args.proposal)
    view, revision, policy, effects = recover.review_view(
        args.records, args.receipt, tracker=args.tracker, executing=args.action == "execute"
    )
    if args.action == "inspect":
        require(len(args.block) == 1, "inspect one block")
        blocks, _ = overview(view, args.block)
        return dict(receipt=view["head"], block=args.block[0], **blocks[args.block[0]])
    report = proposal(args, view, revision, policy)
    if args.action == "preview":
        if args.map:
            require(
                not any(r.get("hidden") for r in view["rows"]),
                "keep Git evidence separate from a restricted map",
            )
            return work_map.render(dict(view, preview=report))
        return report
    return execute(args, report, policy, effects)


if __name__ == "__main__":
    try:
        result = run(arguments())
        print(result if isinstance(result, str) else json.dumps(result, indent=2))
    except (
        ValueError,
        TypeError,
        AttributeError,
        KeyError,
        OSError,
        OverflowError,
    ) as error:
        print("Hold integration. " + str(error), file=sys.stderr)
        raise SystemExit(2) from None
