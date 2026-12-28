"""Validate the Foreman's per-run explanations and derive a local, read-only graph from a verified checkpoint."""

from copy import deepcopy
from datetime import datetime
from graphlib import TopologicalSorter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit

import tracking

FILE = "work-map.html"
MARK = "<!doctype html>\n<!-- Colony work map v1 -->\n"
KINDS = ("Commit", "ADR", "Boundary", "Tool", "Strategy", "Trade-off")
STORY = "why what how example open reviewed"


def require(ok, message):
    if not ok:
        raise ValueError("work map: " + message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def fields(record, *, required, optional=""):
    keys = set(required.split())
    require(
        isinstance(record, dict)
        and keys <= record.keys() <= keys | set(optional.split()),
        "expected " + required + " with optional " + optional,
    )


def items(value):
    require(isinstance(value, list), "expected a list")
    return value


def strings(value):
    values = items(value)
    require(
        all(map(text, values)) and len(values) == len(set(values)),
        "invalid or repeated item",
    )
    return values


def graph(nodes, *, branches=None):
    lookup = {}
    for node in items(nodes):
        fields(
            node,
            required="id title" + (" branch members" if branches is not None else ""),
            optional="after informed_by "
            + STORY
            + (" changes handoffs significance decisions" if branches is not None else ""),
        )
        key = node["id"]
        require(
            text(key) and key not in lookup and not key.startswith("~"),
            "invalid or repeated group",
        )
        for field in ("title " + STORY + " significance").split():
            require(field not in node or text(node[field]), "invalid " + field)
        if branches is not None:
            require(node["branch"] in branches, "unknown branch")
        lookup[key] = node
    edges = {
        k: strings(v.get("after", [])) + strings(v.get("informed_by", []))
        for k, v in lookup.items()
    }
    for key, refs in edges.items():
        for ref in refs:
            require(
                ref in lookup
                and lookup[key].get("branch") == lookup[ref].get("branch"),
                "use branch links for cross-branch dependencies",
            )
    TopologicalSorter(edges).prepare()
    return lookup


def source(path):
    require(
        text(path) and not any(ord(c) < 32 or c == "\\" for c in path), "invalid source"
    )
    parts = urlsplit(path)
    if parts.scheme:
        require(
            path.startswith("https://") and parts.hostname and parts.username is None,
            "expected HTTPS",
        )
    else:
        require(
            re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", path)
            and not {".", ".."}.intersection(path.split("/")),
            "expected a relative report path",
        )


def check_change(change, members):
    fields(change, required="kind text by", optional="ref status source files")
    kind = change["kind"]
    require(
        kind in KINDS and text(change["text"]) and change["by"] in members,
        "each indicator needs an explanation and a member",
    )
    if "source" in change:
        source(change["source"])
    if kind in ("Commit", "ADR"):
        require(text(change.get("ref")), "missing revision or decision reference")
    if kind == "Commit":
        require(
            re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", change["ref"]),
            "expected full commit ID",
        )
    if kind == "ADR":
        require(text(change.get("status")), "missing decision status")
    for key in ("ref", "status"):
        require(key not in change or text(change[key]), "invalid " + key)
    strings(change.get("files", []))


def validate(spec, iterations):
    """Keep the recorded representation unchanged. Missing map fields in older journals stay absent."""
    fields(
        spec,
        required="version",
        optional="branches steps roles sources withheld overview tracking awaiting_input brief",
    )
    require(type(spec["version"]) is int and spec["version"] == 1, "unknown schema")
    require(type(spec.get("awaiting_input", False)) is bool, "expected boolean awaiting_input")
    ids = {row["id"] for row in iterations}
    require(
        set(strings(spec.get("withheld", []))) <= ids, "unknown withheld assignment"
    )
    for key in ("roles", "sources", "overview"):
        require(isinstance(spec.get(key, {}), dict), "invalid " + key)
    for key, value in spec.get("overview", {}).items():
        require(key in STORY.split() and text(value), "invalid overview")
    for path, digest in spec.get("sources", {}).items():
        source(path)
        require(
            path != FILE
            and not path.startswith("https:")
            and text(digest)
            and re.fullmatch("[a-f0-9]{64}", digest),
            "expected local source with SHA-256",
        )
    for actor, role in spec.get("roles", {}).items():
        fields(role, required="job", optional="context")
        require(
            actor in ids and all(map(text, role.values())), "invalid responsibility"
        )
    branches = graph(spec.get("branches", []))
    steps = graph(spec.get("steps", []), branches=branches)
    if "brief" in spec:
        validate_brief(spec["brief"], steps)
    if "tracking" in spec:
        tracking.validate(spec["tracking"], steps)
    assigned = set()
    decisions = set()
    for step in steps.values():
        validate_decisions(step, decisions)
        members = set(strings(step["members"]))
        require(
            members and members <= ids and not assigned & members,
            "missing, unknown or repeated membership",
        )
        assigned.update(members)
        handoffs = {key: [] for key in members}
        for link in items(step.get("handoffs", [])):
            fields(link, required="from to text")
            require(
                link["from"] in members
                and link["to"] in members
                and text(link["text"]),
                "invalid handoff",
            )
            handoffs[link["to"]].append(link["from"])
        TopologicalSorter(handoffs).prepare()
        for change in items(step.get("changes", [])):
            check_change(change, members)
            path = change.get("source")
            require(
                not path
                or path.startswith("https:")
                or path in spec.get("sources", {}),
                "unbound local evidence " + str(path),
            )
    return spec


def validate_reversibility(reversibility):
    fields(reversibility, required="status note")
    require(
        reversibility["status"] in ("revertible", "flagged", "irreversible_present")
        and text(reversibility["note"]),
        "invalid brief reversibility",
    )


def validate_forks(forks, steps):
    items_list = items(forks)
    require(1 <= len(items_list) <= 4, "provide one to four judgment forks")
    seen = set()
    required = (
        "id block question context option_a option_b "
        "flip_condition rework_cost agent_choice agent_rationale"
    )
    for fork in items_list:
        fields(fork, required=required)
        require(all(text(fork[k]) for k in required.split()), "incomplete judgment fork")
        require(fork["id"] not in seen, "duplicate judgment fork id")
        require(fork["block"] in steps, "unknown judgment fork block")
        require(fork["agent_choice"] in ("A", "B"), "invalid judgment fork agent_choice")
        seen.add(fork["id"])


def validate_blind_spots(blind_spots, steps):
    items_list = items(blind_spots)
    require(1 <= len(items_list) <= 5, "provide one to five blind spots")
    kinds = (
        "unverified",
        "substitute",
        "unresolved_disagreement",
        "irreversible",
        "low_confidence",
    )
    ranks = {"high": 0, "medium": 1, "low": 2}
    required = "block kind blast_radius gap cheapest_check"
    last_rank = 0
    for spot in items_list:
        fields(spot, required=required)
        require(all(text(spot[k]) for k in required.split()), "incomplete blind spot")
        require(spot["block"] in steps, "unknown blind spot block")
        require(spot["kind"] in kinds, "invalid blind spot kind")
        require(spot["blast_radius"] in ranks, "invalid blind spot blast_radius")
        rank = ranks[spot["blast_radius"]]
        require(rank >= last_rank, "order blind spots by blast_radius from high to low")
        last_rank = rank


def validate_brief(brief, steps):
    labels = "promise change risk owner next decision"
    fields(
        brief,
        required=labels + " claims",
        optional="review binding mandate reversibility forks blind_spots folded_count",
    )
    require(all(text(brief[k]) for k in labels.split()), "incomplete brief")
    claims = items(brief["claims"])
    require(1 <= len(claims) <= 5, "provide one to five claims")
    seen = set()
    for claim in claims:
        fields(claim, required="block text")
        key = claim["block"]
        require(text(key) and key in steps and key not in seen and text(claim["text"]),
                "invalid or duplicate claim block")
        seen.add(key)
    if "mandate" in brief:
        require(text(brief["mandate"]), "invalid brief mandate")
    if "reversibility" in brief:
        validate_reversibility(brief["reversibility"])
    if "forks" in brief:
        validate_forks(brief["forks"], steps)
    if "blind_spots" in brief:
        validate_blind_spots(brief["blind_spots"], steps)
    if "folded_count" in brief:
        folded = brief["folded_count"]
        require(type(folded) is int and folded >= 0, "invalid brief folded_count")
    if "review" in brief:
        review = brief["review"]
        fields(review, required="by verdict challenge")
        require(all(map(text, review.values())) and review["verdict"] in ("supported", "disputed"),
                "invalid brief review")
    if "binding" in brief:
        require(text(brief["binding"]) and re.fullmatch("[a-f0-9]{64}", brief["binding"]),
                "invalid brief binding")


def brief_binding(snapshot):
    """Bind the assessed checkpoint and exact wording. No history, clock or self-reference."""
    keys = "title summary revision iterations work_map reviewer sources issues"
    payload = deepcopy({k: snapshot.get(k) for k in keys.split()})
    payload["work_map"]["brief"].pop("binding", None)
    return sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def validate_decisions(step, seen):
    for choice in items(step.get("decisions", [])):
        keys = "id kind by at source reason scope"
        if choice.get("kind") == "approve":
            keys += " proposal"
        fields(choice, required=keys, optional="review" if choice.get("kind") == "approve" else "")
        require(choice.get("review") in (None, "line-by-line"), "unknown review depth")
        require(all(map(text, choice.values())), "incomplete decision")
        require(choice["kind"] in ("accept", "approve", "revoke"), "unknown decision")
        require(choice["id"] not in seen, "reuse the existing decision")
        seen.add(choice["id"])
        require(datetime.fromisoformat(choice["at"].replace("Z", "+00:00")).tzinfo,
                "include decision time zone")
        for key in ("scope", "proposal"):
            if key in choice:
                require(re.fullmatch("[0-9a-f]{64}", choice[key]), "invalid " + key)


def account(step):
    return {k: v for k, v in step.items() if k != "decisions"}


def block_scope(step, rows, revision, sources, tracker):
    # A new checkpoint alone must not invalidate a decision. A changed account must.
    reports = {c["source"]: sources[c["source"]] for c in step.get("changes", [])
               if c.get("source") in sources}
    payload = [revision, account(step), [rows[k] for k in step["members"]], reports]
    if tracker:
        payload.append(tracking.scope(tracker, step["id"]))
    return sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def revisions(chain):
    previous = {}
    changes = []
    for entry in chain:
        rows = {r["id"]: r for r in entry["snapshot"]["iterations"]}
        for key in rows.keys() & previous.keys():
            old, row = previous[key], rows[key]
            if old["findings"] != row["findings"] or (
                old["end"] and (old["result"], old["end"]) != (row["result"], row["end"])
            ):
                changes.append(dict(id=key, at=entry["at"]))
        previous = rows
    return sorted(changes, key=lambda c: (c["at"], c["id"]))


def outdated(chain):
    """Changed assignments need fresh synthesis. A correction may explicitly reaffirm unchanged words."""
    stale = set()
    previous = {}
    for entry in chain:
        current = entry["snapshot"]
        before = previous.get("work_map", {})
        after = current.get("work_map", {})
        if before and after:
            old = {row["id"]: row for row in previous["iterations"]}
            changed = {r["id"] for r in current["iterations"] if old.get(r["id"]) != r}
            if "brief" in after:
                # A corrected lower-level result invalidates unchanged parent
                # explanations even when the leaf account was updated with it.
                parents = {r["id"]: r["parent"] for r in current["iterations"]}
                for key in list(changed):
                    while parents[key] and parents[key] not in changed:
                        key = parents[key]
                        changed.add(key)
            prior = {s["id"]: s for s in before.get("steps", [])}
            for step in after.get("steps", []):
                key = step["id"]
                if account(prior.get(key, {})) != account(step):
                    stale.discard(key)
                elif changed.intersection(step["members"]):
                    stale.add(key)
        previous = current
    return stale


def changed_reports(root, bindings):
    changed = set()
    for name, expected in bindings.items():
        path = root / name
        try:
            if (
                path.resolve() != path
                or sha256(path.read_bytes()).hexdigest() != expected
            ):
                changed.add(name)
        except (OSError, RuntimeError):
            changed.add(name)
    return changed


def propagate(nodes, keys):
    nodes_by_id = {node["id"]: node for node in nodes}
    for key in TopologicalSorter(
        {n["id"]: n.get("after", []) for n in nodes}
    ).static_order():
        if keys.intersection(nodes_by_id[key].get("after", [])):
            keys.add(key)
    return keys


def downstream(steps, branches, keys):
    affected = propagate(steps, keys)
    affected_branches = {s["branch"] for s in steps if s["id"] in affected}
    propagate(branches, affected_branches)
    dependent = {
        b["id"] for b in branches if affected_branches.intersection(b.get("after", []))
    }
    return affected | {s["id"] for s in steps if s["branch"] in dependent}


def restricted(policy, rows, declared, steps, branches):
    """Keep operation holds, including dependent operations, separate from journal findings."""
    held = declared | set(policy.get("holds", []))
    tasks = policy.get("operations", {})
    blocked = set()
    while True:
        count = len(blocked), len(held)
        for row in rows:
            if row["parent"] in held:
                held.add(row["id"])
        locked = downstream(
            steps, branches, {s["id"] for s in steps if held.intersection(s["members"])}
        )
        for step in steps:
            if step["id"] in locked:
                held.update(step["members"])
        for op, task in tasks.items():
            if (
                op in held
                or task["assignment"] in held
                or task["state"] != "ready"
                or (blocked | held).intersection(task["depends_on"])
            ):
                blocked.add(op)
                held.add(task["assignment"])
        if (len(blocked), len(held)) == count:
            return locked, held


def visible_finding(finding, hidden):
    # Replay attaches the repair and reviewer evidence to the original finding.
    # Keep the obligation and its status even when its follow-up is status only.
    if finding.get("action") not in hidden:
        return finding
    return {
        key: finding[key]
        for key in ("id", "text", "criterion", "action", "state", "gap")
    }


def project(snapshot, *, head, root, policy, stale, at=None, updates=(), full=False):
    """With full, include withheld and held work. Stale explanations still need review."""
    spec = snapshot.get("work_map", {})
    rows = snapshot["iterations"]
    declared = set() if full else set(spec.get("withheld", []))
    policy = {} if full else policy
    steps = deepcopy(spec.get("steps", []))
    branches = deepcopy(spec.get("branches", []))
    assigned = {key for step in steps for key in step["members"]}
    roots = [r["id"] for r in rows if not r["parent"] and r["id"] not in assigned]
    missing = [
        row for row in rows if row["id"] not in assigned and row["id"] not in roots
    ]
    if missing or not branches:
        branches.append(dict(id="~pending", title="Needs grouping"))
        for i, row in enumerate(missing):
            steps.append(
                dict(
                    id=f"~{i}",
                    branch="~pending",
                    title=row["title"],
                    members=[row["id"]],
                )
            )
    blocked, held = restricted(policy, rows, declared, steps, branches)
    references = {
        s["id"]: {c.get("source") for c in s.get("changes", [])} for s in steps
    }
    used = {p for key, paths in references.items() if key not in blocked for p in paths}
    drift = changed_reports(
        root, {k: v for k, v in spec.get("sources", {}).items() if k in used}
    )
    stale = downstream(
        steps,
        branches,
        set(stale) | {k for k, paths in references.items() if drift & paths},
    )
    hidden = held.intersection(row["id"] for row in rows)
    if "brief" in spec:
        # A parent account can repeat a protected child result. Restrict the
        # synthesis up the tree without treating siblings as descendants of a hold.
        def ancestors(keys, restricted_rows):
            while True:
                before = len(keys), len(restricted_rows)
                for step in steps:
                    if step["id"] in keys:
                        restricted_rows.update(step["members"])
                restricted_rows.update(r["parent"] for r in rows
                                       if r["id"] in restricted_rows and r["parent"])
                keys.update(s["id"] for s in steps if restricted_rows.intersection(s["members"]))
                keys.update(downstream(steps, branches, keys))
                if before == (len(keys), len(restricted_rows)):
                    hidden.update(restricted_rows)
                    break

        ancestors(blocked, set(hidden))
        ancestors(stale, set())
    affected = set()
    warnings = []
    if missing:
        warnings.append(f"{len(missing)} assignments need grouping")
    for i, step in enumerate(steps):
        key = step["id"]
        if key in blocked or key in stale:
            affected.add(step["branch"])
            hidden.update(step["members"])
            status = "Held" if key in blocked else "Review required"
            steps[i] = dict(
                id=key,
                title=status,
                branch=step["branch"],
                members=step["members"],
                status=status,
            )
            if key not in blocked:
                warnings.append(f"{key} needs review")
            continue
        kinds = {change["kind"] for change in step.get("changes", [])}
        if "how" not in step and (step.get("significance") or kinds - {"Commit"}):
            warnings.append(f"{key} needs a mechanism explanation")
        if not key.startswith("~") and not all(
            step.get(k) for k in ("why", "what", "example", "open")
        ):
            warnings.append(f"{key} has an incomplete summary")
    # A dependent branch can already contain a summary before its first assignment.
    propagate(branches, affected)
    for branch in branches:
        if branch["id"] in affected:
            branch["title"] = "Restricted branch"
            for k in STORY.split():
                branch.pop(k, None)
    brief = spec.get("brief")
    current = bool(brief and not held and not blocked and not missing and not stale
                   and "review" in brief and brief.get("binding") == brief_binding(snapshot)
                   and not changed_reports(root, spec.get("sources", {})))
    visible = []
    for row in rows:
        key = row["id"]
        if key in hidden:
            visible.append(
                dict(id=key, title="Status only", parent=row["parent"], hidden=True)
            )
            continue
        item = {
            k: row[k]
            for k in (
                "id",
                "parent",
                "role",
                "title",
                "trigger",
                "result",
                "end",
                "next",
                "evidence",
            )
        }
        item["findings"] = [visible_finding(f, hidden) for f in row["findings"]]
        item.update(spec.get("roles", {}).get(key, {}))
        if brief and not current and key in roots:
            # A pending aggregate must not repeat the previous executive account.
            item.update(title="Outcome under review", result="Review pending" if row["end"] else None,
                        next="Check the latest evidence.", trigger="Review the outcome.")
            for name in ("job", "context"):
                item.pop(name, None)
        visible.append(item)
    by_id = {r["id"]: r for r in visible}
    scopes = {s["id"]: block_scope(s, by_id, snapshot.get("revision"), spec.get("sources", {}), spec.get("tracking"))
              for s in steps if not s.get("status") and not s["id"].startswith("~")}
    for step in steps:
        decisions = step.get("decisions", [])
        if decisions:
            scope = scopes[step["id"]]
            for choice in decisions:
                choice["current"] = choice is decisions[-1] and choice["scope"] == scope
    project_records = {}
    if brief and not held and not blocked:
        if current:
            project_records["brief"] = {k: v for k, v in brief.items() if k != "binding"}
            project_records["revision"] = snapshot.get("revision")
        else:
            project_records["brief_pending"] = True
            warnings.append("Brief needs review")
    suppress = hidden or project_records.get("brief_pending")
    if not hidden and spec.get("awaiting_input"):
        project_records["awaiting_input"] = True
    if not hidden and "tracking" in spec:
        record = spec["tracking"]
        project_records["tracking"] = dict(record, pending=dict.fromkeys(record["pending"], True))
    return dict(
        head=head,
        scopes=scopes,
        **project_records,
        at=at,
        revisions=[c for c in updates if c["id"] in by_id and c["id"] not in hidden],
        roots=roots,
        title="Work map" if hidden else snapshot["title"],
        summary="" if suppress else snapshot["summary"],
        overview={} if suppress else spec.get("overview", {}),
        branches=branches,
        steps=steps,
        rows=visible,
        warnings=warnings,
        issues=len(snapshot["issues"]),
        gaps=sum(f["gap"] for r in rows for f in r["findings"]),
    )


def render(data):
    template = Path(__file__).with_name("map_template.html").read_text(encoding="utf-8")
    require(
        template.startswith(MARK) and template.count("__DATA__") == 1, "bad template"
    )
    script = Path(__file__).with_name("work_map.js").read_text(encoding="utf-8")
    require(template.count("__MAP_SCRIPT__") == 1, "bad script slot")
    return template.replace("__MAP_SCRIPT__", script).replace(
        "__DATA__", json.dumps(data, sort_keys=True).replace("<", "\\u003c")
    )


def refresh(
    snapshot, *, root, head, policy=None, stale=(), protected=(), inspect=False, at=None, updates=(), uploads=None
):
    """A projection failure never undoes a successful receipt or authorizes repeating the operation.

    Pages to publish are added to uploads. The caller sends them after it releases the run.
    """
    try:
        path = root / FILE
        require(
            FILE not in protected and not path.is_symlink(),
            "reserved map destination in use",
        )
        manifest = root.parent / "SHA256SUMS"
        if manifest.exists():
            require(
                not any(
                    line.split(maxsplit=1)[-1] == root.name + "/" + FILE
                    for line in manifest.read_text().splitlines()
                ),
                "pinned map destination",
            )
        if path.exists():
            require(
                path.is_file() and path.read_bytes()[: len(MARK)] == MARK.encode(),
                "preserve existing " + FILE,
            )
        data = project(snapshot, head=head, root=root, policy=policy or {}, stale=stale,
                       at=at, updates=updates)
        encoded = render(data).encode()
        same = path.exists() and path.read_bytes() == encoded
        if not same and not inspect:
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                output = Path(tmp) / FILE
                output.write_bytes(encoded)
                if path.exists():
                    output.replace(path)
                else:
                    os.link(output, path)
        mobile = {}
        if not inspect:
            try:
                from mobile_registry import register

                run_id = register(root, head)
                if run_id:
                    mobile["mobile"] = run_id
            except Exception:
                # Registration cannot roll back a receipt or invalidate an offline map.
                mobile["mobile"] = "unavailable"
            if uploads is not None:
                from publish import prepare

                upload = prepare(root, lambda: render(project(
                    snapshot, head=head, root=root, policy={}, stale=stale, at=at, updates=updates, full=True,
                )).encode(), snapshot["title"])
                if upload:
                    uploads.append(upload)
        return dict(
            **mobile,
            status="stale" if inspect and not same else "current",
            warnings=len(data["warnings"]),
            head=head,
        )
    except Exception as exc:
        return dict(status="unavailable", error=str(exc), head=head)
