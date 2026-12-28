"""Rebuild local assignments and reconcile a verified journal before any Foreman handoff."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import re
import tempfile

import decision_history as history
import investigations
import strategy_review
import trial_evidence
import replay
import work_map
import tracking


def require(ok, message):
    if not ok:
        raise ValueError(message)


def decode(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(pairs) == len(obj), "duplicate JSON field")
        return obj

    def invalid(value):
        raise ValueError("invalid JSON constant")

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def digest(data):
    return sha256(data).hexdigest()


def writer_pin():
    """An interrupted run continues with the same research rules and writer."""
    folder = Path(__file__).parent
    names = ("publish.py", "decision_history.py", "tracking.py", "replay.py", "work_map.py",
             "recover.py", "investigations.py", "strategy_review.py", "trial_evidence.py",
             "SKILL.md", "supervision.md", "evaluation.md", "../clny-evaluate-strategies/SKILL.md")
    return digest("".join(digest((folder / n).read_bytes()) for n in names).encode())


def local(root, name):
    replay.nonempty(name)
    path = root / name
    require(
        Path(name).as_posix() == name
        and not Path(name).is_absolute()
        and ".." not in Path(name).parts
        and path.resolve().is_relative_to(root)
        and path.resolve() == path,
        "expected local relative path without links",
    )
    return path


def fingerprint(root, name):
    return digest(local(root, name).read_bytes())


def pins(root):
    manifest = local(root.parent, "SHA256SUMS")
    if not manifest.exists():
        return None
    raw = manifest.read_bytes()
    entries = raw.decode().splitlines()
    require(entries, "empty pin manifest")
    for line in entries:
        expected, path = line.split(maxsplit=1)
        require(fingerprint(root.parent, path) == expected, "pinned input changed")
    return dict(count=len(entries), sha256=digest(raw))


def assessed(root):
    data = replay.prepare(decode(local(root, "index.json").read_bytes()))
    review = local(root, "review.json")
    replay.assess(data, decode(review.read_bytes()) if review.exists() else None)
    return data


def basis(root, snapshot):
    checkpoint = local(root, "checkpoint.md").read_bytes()
    heads = re.findall(r"^History head ([a-f0-9]{64})$", checkpoint.decode(), re.M)
    require(heads, "missing independent legacy receipt")
    costs = local(root, "costs.md")
    return dict(
        legacy=heads[-1],
        checkpoint=digest(checkpoint),
        costs=digest(costs.read_bytes()) if costs.exists() else None,
        pins=pins(root),
        index=digest(json.dumps(snapshot, sort_keys=True).encode()),
    )


def load_history(root, expected):
    folder = local(root, "decisions")
    successor = local(folder, "v2")
    chain, base = history.read_chain(folder, successor=successor)
    require(chain and base == expected, "legacy receipt mismatch")
    entries, head = [], base
    if successor.exists():
        entries, head = history.read_chain(successor, anchor=base)
        require(entries, "empty successor, inspect interrupted adoption")
    history.timeline_for(chain + entries, head)
    return chain, entries, head


def hints(root, row):
    # Legacy free text is a locator only. Never open files inferred from prose.
    refs = re.findall(r"(?<![\w./-])([\w.-]+(?:/[\w.-]+)*\.md)\b", row["result"] or "")
    refs += [f"{row['id']}.md", f"{row['id'].lower()}/journal.md"]
    found = []
    for ref in dict.fromkeys(refs):
        try:
            path = local(root, ref)
            if path.is_file():
                found.append(ref)
        except (ValueError, OSError, RuntimeError):
            continue
    return found


def inventory(root, snapshot, role=None):
    registry = {}
    opened = []
    packets = []
    for row in snapshot["iterations"]:
        if not row["end"]:
            opened.append(dict(id=row["id"], role=row["role"], next=row["next"]))
        if row["parent"] is None:
            continue
        bucket = registry.setdefault(row["role"], {"closed": [], "unresolved": []})
        bucket["closed" if row["end"] else "unresolved"].append(row["id"])
        if role == row["role"]:
            packet = {
                k: row[k]
                for k in (
                    "id",
                    "parent",
                    "title",
                    "criteria",
                    "trigger",
                    "start",
                    "end",
                    "next",
                    "result",
                    "evidence",
                )
            }
            packet["local_hints"] = hints(root, row)
            packets.append(packet)
    require(role is None or packets, "unknown historical role")
    return dict(
        open=opened,
        roles=registry,
        history_for_foreman=packets,
        iterations=len(snapshot["iterations"]),
        issues=len(snapshot["issues"]),
        gaps=sum(f["gap"] for r in snapshot["iterations"] for f in r["findings"]),
    )


def fields(obj, keys):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), "invalid recovery fields")


def strings(values):
    return [replay.nonempty(v) for v in replay.array(values)]


def control(root, inputs):
    doc = decode(local(root, "control.json").read_bytes())
    fields(doc, "version run owner state basis restrictions holds remaining_cents operations"
           + (" investigations" if "investigations" in doc else ""))
    require(doc["version"] == 2 and doc["basis"] == inputs, "unsupported version or stale basis")
    for k in ("run", "owner", "state"):
        replay.nonempty(doc[k])
    for k in ("restrictions", "holds"):
        strings(doc[k])
    require(isinstance(doc["operations"], dict), "expected operations by stable ID")
    attempts = set()
    for key, task in doc["operations"].items():
        replay.nonempty(key)
        fields(task, "assignment attempt role mandate state depends_on sources cost_cents")
        for k in ("assignment", "attempt", "role", "mandate", "state"):
            replay.nonempty(task[k])
        identity = task["assignment"], task["attempt"]
        require(identity not in attempts, "attempt already bound to another operation")
        attempts.add(identity)
        strings(task["depends_on"])
        require(isinstance(task["sources"], dict), "expected evidence map")
        for path, checksum in task["sources"].items():
            local(root, path)
            require(re.fullmatch("[a-f0-9]{64}", checksum), "invalid evidence digest")
    return doc


def verified(root, sources, seen=None):
    """Check evidence digests. A caller can share seen within one pass to hash each file only once."""
    seen = {} if seen is None else seen

    def current(name):
        if name not in seen:
            seen[name] = fingerprint(root, name)
        return seen[name]

    try:
        return all(current(name) == value for name, value in sources.items())
    except (OSError, ValueError, RuntimeError):
        return False


def classify(root, snapshot, policy, effects, blocked):
    rows = {r["id"]: r for r in snapshot["iterations"]}
    tasks = policy["operations"]
    holds = set(policy["holds"])
    balance = policy["remaining_cents"]
    seen = {}
    busy = {e["assignment"] for e in effects.values() if "return" not in e or not verified(root, e["return"], seen)}

    def status(key, visiting):
        if key in holds:
            return "held"
        if key in visiting or key not in tasks:
            return "unresolved"
        task = tasks[key]
        assignment = task["assignment"]
        if assignment in holds or task["state"] != "ready":
            return "held"
        row = rows.get(assignment)
        if not row:
            return "unresolved"
        while row:
            if row["id"] in holds:
                return "held"
            if row["end"] and key not in effects:
                return "closed"
            row = rows.get(row["parent"])
        if key in blocked:
            return blocked[key]
        if any(status(dep, visiting | {key}) != "returned" for dep in task["depends_on"]):
            return "dependency"
        if not verified(root, task["sources"], seen):
            return "evidence"
        if key in effects:
            proof = effects[key].get("return")
            return "returned" if proof and verified(root, proof, seen) else "reconcile"
        if assignment in busy:
            return "reconcile"
        if policy["state"] != "active":
            return "paused"
        # This helper never allocates money, even with a positive balance.
        if (
            type(balance) is not int
            or balance < 0
            or type(task["cost_cents"]) is not int
            or task["cost_cents"] != 0
        ):
            return "budget"
        return "eligible"

    return {key: status(key, set()) for key in tasks}


def effects_from(entries):
    effects = {}
    for entry in entries:
        require(entry["format"] == 2, "unsupported recovery format")
        policy, event = entry["control"], entry["event"]
        require(policy["run"] == entries[0]["control"]["run"], "run changed")
        op = event.get("operation")
        if event["kind"] == "claim":
            require(op not in effects, "duplicate operation")
            effects[op] = dict(policy["operations"][op], owner=policy["owner"])
        elif event["kind"] == "return":
            require(op in effects and "return" not in effects[op], "unmatched return")
            effects[op]["return"] = event["proof"]
        else:
            require(event["kind"] in ("adopt", "record"), "unknown event")
    return effects


def external(root, base):
    path = local(root, "recovery.head")
    return path.read_text().strip() if path.exists() else base


def save_head(root, head):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        path = Path(tmp) / "receipt"
        path.write_text(head + "\n", encoding="ascii")
        path.replace(local(root, "recovery.head"))


@contextmanager
def writer(root):
    lock = root / ".recovery-writer"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("writer present or interrupted, reconcile before takeover") from None
    try:
        yield
    finally:
        lock.rmdir()


def authorize_event(args, root, policy, effects, statuses):
    require(args.owner == policy["owner"], "owner mismatch")
    if args.claim is not None:
        require(statuses.get(args.claim) == "eligible", "operation unavailable or already claimed")
        return dict(kind="claim", operation=args.claim)
    if args.finish:
        op, path = args.finish
        require(op in effects and "return" not in effects[op], "no unresolved intent")
        raw = local(root, path).read_bytes()
        ack = decode(raw)
        fields(ack, "run operation assignment attempt verified_by evidence")
        task = effects[op]
        require(
            ack["operation"] == op
            and ack["run"] == policy["run"]
            and ack["assignment"] == task["assignment"]
            and ack["attempt"] == task["attempt"]
            and ack["verified_by"] == args.owner,
            "wrong return identity",
        )
        proof = ack["evidence"]
        require(
            isinstance(proof, dict)
            and proof
            and path not in proof
            and path not in task["sources"]
            and not set(proof).intersection(task["sources"])
            and verified(root, proof),
            "missing or changed return evidence",
        )
        return dict(kind="return", operation=op, proof={path: digest(raw), **proof})
    if args.adopt:
        return dict(kind="adopt", writer=writer_pin(), supervised="investigations" in policy)
    return dict(kind="record", reason=replay.nonempty(args.record))


def publish(root, entry, count):
    folder = root / "decisions" / "v2"
    if count:
        return history.publish(folder, count + 1, entry)
    # No visible empty generation, even if interrupted during preparation.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        staged = Path(tmp) / "v2"
        staged.mkdir()
        head = history.publish(staged, 1, entry)
        staged.rename(folder)
        return head


def review_view(root, receipt, *, locked=False, tracker=None, executing=False):
    """Use the same read checks for the block reader and the ordinary recovery report."""
    return recover(SimpleNamespace(
        records=root, head=receipt, tracker=tracker, confirm=None, write=False, basis=False, record=None,
        executing=executing,
        html=False, through=None, refresh_map=False, brief=None, adopt=False,
        handoff_from=None, finish=None,
    ), for_review=True, locked=locked)


def recover(args, *, for_review=False, locked=False):
    root = args.records.resolve(strict=True)
    snapshot = assessed(root)
    inputs = basis(root, snapshot)
    chain, entries, head = load_history(root, inputs["legacy"])
    last = (entries or chain)[-1]
    receipt = external(root, inputs["legacy"])
    effects = effects_from(entries)
    if entries and (args.write or args.refresh_map or args.brief is not None or locked
                    or getattr(args, "executing", False)):
        require(entries[0]["event"].get("writer") == writer_pin(),
                "use the pinned writer or start an authorized fresh run after reconciliation")
    if args.confirm is not None:
        require(
            entries
            and args.confirm == head
            and receipt == last["previous"]
            and args.head == receipt
            and args.owner == last["control"]["owner"],
            "reconcile the exact previous and missing receipts",
        )
        # Repair only the external anchor. Newer local holds stay in place.
        # Any policy mismatch will still block operations until checkpointed.
        save_head(root, head)
        return dict(confirmed=head, dispatch=False)
    require(receipt == head, f"receipt mismatch, inspect head {head} before confirmation")
    if args.write:
        require(args.head == head and args.owner, "write needs current --head and --owner")
    if args.head is not None:
        require(args.head == head, "inspection head mismatch")
    if args.basis:
        return dict(mode="proposed-inputs", head=head, basis=inputs, dispatch=False)
    if args.record is not None:
        require(entries, "explicit adoption required")
        history.changes(last["snapshot"], snapshot)
    else:
        require(snapshot == last["snapshot"], "current journal or review differs from recorded history")
    report = dict(head=head, basis=inputs, decisions=len(chain) + len(entries), dispatch=False)
    if args.html:
        return replay.html_for(history.timeline_for(chain + entries, head))
    if args.through is not None:
        require(1 <= args.through <= report["decisions"], "unknown decision")
        snapshot = (chain + entries)[args.through - 1]["snapshot"]
        return dict(report, mode="historical", through=args.through, **inventory(root, snapshot, args.role))
    record = snapshot.get("work_map", {}).get("tracking")
    tracker_path = getattr(args, "tracker", None)
    require(record or not tracker_path, "no tracker binding in this checkpoint")

    def reconcile():
        observed = decode(tracker_path.read_bytes()) if tracker_path else None
        return tracking.compare(record, observed, receipt=head, checkpoint=last["at"])

    blocked_steps, blocked_rows = set(), set()
    if record:
        holds = reconcile()
        blocked_steps, blocked_rows = tracking.blocked(snapshot, holds, work_map.restricted)
        report["tracking"] = dict(holds=holds, blocked=sorted(blocked_steps))

    def projected(policy, statuses):
        require(locked or not (root / ".recovery-writer").exists(), "reconcile pending writer")
        data = work_map.project(snapshot, head=head, root=root, policy=policy,
                                stale=work_map.outdated(chain + entries), at=last["at"],
                                updates=work_map.revisions(chain + entries))
        # Never hand hidden references to the renderer. Only block proposals
        # that overlap them, without naming an unavailable co-owner.
        hidden = {s["id"] for s in data["steps"] if s.get("status")}
        private = {c["ref"] for s in snapshot.get("work_map", {}).get("steps", [])
                   if s["id"] in hidden for c in s.get("changes", []) if c["kind"] == "Commit"}
        data["incomplete"] = [s["id"] for s in data["steps"]
                              if any(c["kind"] == "Commit" and c["ref"] in private
                                     for c in s.get("changes", []))]
        rows = {r["id"]: r for r in snapshot["iterations"]}
        def open_assignment(key):
            while key is not None:
                if key not in rows or rows[key]["end"]:
                    return False
                key = rows[key]["parent"]
            return True

        active = {op: dict(effect, status=statuses[op], open=open_assignment(effect["assignment"]))
                  for op, effect in effects.items()}
        if record:
            data["tracker_blocks"] = sorted(blocked_steps)
            if "brief" in data:
                # Reading a settled result requires a current observation.
                # Completion still blocks writes and merge selection.
                data["tracker_current"] = not holds
        return data, snapshot["revision"], policy, active

    if not entries and for_review:
        return projected({}, {})
    if not entries and not args.write:
        args.protected = snapshot.get("work_map", {}).get("sources", {})
        require(not args.refresh_map, "use replay.py for an original journal")
        require(args.brief is None, "no verified operations in legacy history")
        return dict(
            report,
            mode="inspect-only",
            authority="unknown",
            operations={},
            **inventory(root, snapshot, args.role),
        )
    require(args.adopt == (not entries), "expected explicit adoption only once")
    policy = control(root, inputs)
    if args.adopt:
        require(("investigations" in policy) != args.fixed,
                "adopt research with supervision or declare an explicitly fixed task with --fixed")
    elif entries and "supervised" in entries[0]["event"]:
        require(entries[0]["event"]["supervised"] == ("investigations" in policy),
                "the run type was fixed at adoption")
    if entries:
        prior = last["control"]
        require(policy["run"] == prior["run"], "different run")
        for key in ("pins", "costs"):
            require(prior["basis"][key] is None or inputs[key] is not None, "missing prior " + key)
        if policy["owner"] != prior["owner"]:
            require(
                args.record is not None and args.handoff_from == prior["owner"],
                "reconcile prior owner before handoff",
            )
        elif args.handoff_from is not None:
            raise ValueError("handoff requires a new owner")
        if args.record is None:
            require(prior == policy, "control changed, review and record first")
        for op, effect in effects.items():
            task = policy["operations"].get(op)
            require(
                task
                and all(
                    task[k] == effect[k]
                    for k in (
                        "assignment",
                        "attempt",
                        "role",
                        "mandate",
                        "depends_on",
                        "sources",
                        "cost_cents",
                    )
                ),
                "preserve existing operation identity",
            )
    claims = {e["event"]["operation"]: e["event"].get("strategy")
              for e in entries if e["event"]["kind"] == "claim"}
    memory, blocked, bindings = investigations.review(
        policy, last.get("control", {}), snapshot, effects, claims, held_rows=blocked_rows)
    if memory and args.record is not None:
        strategy_review.check_trial_ids(policy, entries)
    if memory and not args.write and not for_review:
        report["strategy"] = memory
    statuses = classify(root, snapshot, policy, effects, blocked)
    if record:
        tracking.restrict(policy["operations"], statuses, blocked_rows)
    if not (args.write or args.refresh_map or locked) and (root / ".recovery-writer").exists():
        raise ValueError("writer present or interrupted, reconcile before takeover")
    if memory:
        def read_score(operation, path):
            try:
                data = local(root, path).read_bytes()
                if effects[operation]["return"].get(path) == digest(data):
                    return decode(data)
            except (OSError, ValueError, RuntimeError):
                return None

        invalid = trial_evidence.check(policy["investigations"],
            last.get("control", {}).get("investigations", {}), policy["operations"],
            statuses, claims, bindings, read_score)
        for key, node in policy["investigations"].items():
            review = node.get("evaluation", {}).get("review")
            previous = last.get("control", {}).get("investigations", {}).get(key, {})
            if review and review != previous.get("evaluation", {}).get("review"):
                require(args.record and statuses.get(review) == "returned"
                        and policy["operations"][review]["role"] == "Strategy reviewer"
                        and claims.get(review) == dict(lead=key, epoch=node["epoch"])
                        and previous.get("decision") != node["decision"],
                        "record the lead response only after a current strategy review returns")
        waiting = trial_evidence.discovery_plans(policy["investigations"], policy["operations"],
                                                 bindings, entries, statuses)
        if waiting or invalid:
            for op in waiting:
                blocked[op] = "review"
            trial_evidence.suspend(memory, bindings, invalid, blocked)
            statuses = classify(root, snapshot, policy, effects, blocked)
            if record:
                tracking.restrict(policy["operations"], statuses, blocked_rows)
    if for_review:
        return projected(policy, statuses)
    if args.brief is not None:
        require(statuses.get(args.brief) == "eligible", "no eligible briefing")
        task = policy["operations"][args.brief]
        return dict(
            head=head,
            run=policy["run"],
            operation=args.brief,
            **task,
            restrictions=policy["restrictions"],
            holds=policy["holds"],
            dispatch=False,
        )
    def map_status(receipt, *, inspect=False):
        try:
            protected = {p for task in policy["operations"].values() for p in task["sources"]}
            protected.update(p for op in effects.values() for p in op.get("return", {}))
            if args.finish:
                protected.update(event["proof"])
            protected.update(snapshot.get("work_map", {}).get("sources", {}))
            args.protected = protected
            if not inspect and hasattr(args, "uploads"):
                from publish import begin

                args.progress = begin(root, receipt, protected)
            return work_map.refresh(snapshot, head=receipt, policy=policy, root=root, protected=protected,
                                    at=entries[-1]["at"], updates=work_map.revisions(chain + entries),
                                    stale=work_map.outdated(chain + entries), inspect=inspect,
                                    uploads=getattr(args, "uploads", None))
        except Exception as exc:
            return dict(status="unavailable", error=str(exc), head=receipt)

    if args.refresh_map:
        require(args.owner == policy["owner"] and args.head == head, "refresh requires current owner and receipt")
        return dict(report, work_map=map_status(head))
    if not args.write:
        return dict(
            report,
            work_map=map_status(head, inspect=True),
            mode="review",
            run=policy["run"],
            owner=policy["owner"],
            state=policy["state"],
            restrictions=policy["restrictions"],
            holds=policy["holds"],
            remaining_cents=policy["remaining_cents"],
            operations=statuses,
            claims=effects,
            pending=[op for op, e in effects.items() if "return" not in e or not verified(root, e["return"])],
            **inventory(root, snapshot, args.role),
        )
    history.require_ids(snapshot)
    event = authorize_event(args, root, policy, effects, statuses)
    at = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    require(at >= last["at"], "event predates last checkpoint")
    entry = dict(
        format=2,
        previous=head,
        snapshot=snapshot,
        at=at,
        control=policy,
        event=event,
        reason=event.get("reason", " ".join([event["kind"], event.get("operation", "")]).strip()),
    )
    if args.claim:
        if record:
            require(holds == reconcile(), "project record changed during claim")
        if bindings:
            event["strategy"] = bindings[args.claim]
        require(classify(root, snapshot, policy, effects, blocked)[args.claim] == "eligible", "evidence drift")
    if args.finish:
        require(verified(root, event["proof"]), "receipt drift")
    require(
        control(root, basis(root, assessed(root))) == policy and external(root, inputs["legacy"]) == head,
        "inputs changed before append",
    )
    new_head = publish(root, entry, len(entries))
    save_head(root, new_head)
    entries.append(entry)
    return dict(head=new_head, event=event, dispatch=False, work_map=map_status(new_head))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    parser.add_argument("--html", action="store_true", help="print recorded decision replay to stdout")
    parser.add_argument(
        "--check", action="store_true", help="exit 1 on review gaps or pending reconciliation"
    )
    parser.add_argument("--basis", action="store_true", help="proposed input fingerprints for review only")
    parser.add_argument("--role", help="Foreman-only historical briefing")
    parser.add_argument("--through", type=int, help="inspect a historical prefix")
    parser.add_argument("--tracker", type=Path, help="fresh authorized project observation for this receipt")
    parser.add_argument("--brief", metavar="OP", help="print only one eligible worker packet")
    parser.add_argument("--handoff-from", help="prior owner for a reviewed transfer")
    parser.add_argument("--owner", help="verified current Foreman identity")
    parser.add_argument("--head", help="expected external receipt for a mutation")
    parser.add_argument("--fixed", action="store_true", help="adopt fixed work without research authority")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--adopt", action="store_true", help="explicitly seal a quiescent v1 journal")
    group.add_argument("--record", metavar="REASON", help="checkpoint a reviewed journal or policy change")
    group.add_argument("--claim", metavar="OP", help="reserve one authorized operation without executing it")
    group.add_argument(
        "--finish", nargs=2, metavar=("OP", "RECEIPT"), help="link a verified local effect receipt"
    )
    group.add_argument("--confirm", metavar="HEAD", help="repair one lost receipt after inspection")
    group.add_argument("--refresh-map", action="store_true", help="repair this run’s map without a decision")
    args = parser.parse_args()
    args.uploads = []
    args.progress = None
    args.write = any(
        [args.adopt, args.record is not None, args.claim is not None, args.finish, args.confirm is not None]
    )
    try:
        require(
            sum(
                [
                    args.basis,
                    args.html,
                    args.brief is not None,
                    args.role is not None or args.through is not None,
                ]
            )
            <= 1,
            "choose only one report",
        )
        require(not args.fixed or args.adopt, "--fixed applies only to adoption")
        require(args.handoff_from is None or args.record is not None, "handoff requires --record")
        if args.refresh_map:
            require(args.head and args.owner and not (args.check or args.html or args.basis or args.role
                    or args.through is not None or args.brief is not None), "refresh requires owner and head")
        if args.check:
            require(
                not (
                    args.write
                    or args.html
                    or args.basis
                    or args.brief is not None
                    or args.through is not None
                ),
                "--check expects an inspection",
            )
        if args.write or args.refresh_map:
            require(
                not args.html
                and not args.basis
                and args.role is None
                and args.through is None
                and args.brief is None,
                "inspection options with write",
            )
            if args.confirm is None:
                from publish import check_permission

                check_permission()
            with writer(args.records):
                report = recover(args)
        else:
            report = recover(args)
            if not args.html and report.get("mode") in ("inspect-only", "review"):
                from publish import inspect_publication

                status = inspect_publication(args.records.resolve(), report["head"], args.protected)
                if status:
                    report["publication"] = status
        print(report if args.html else json.dumps(report, indent=2, ensure_ascii=False), flush=True)
        # The run is released and its receipt is out. An interrupted upload costs only the upload.
        if (args.write or args.refresh_map) and args.confirm is None:
            from publish import finish

            finish(args.uploads, args.progress)
        if args.check and (report["issues"] or report["gaps"] or report.get("pending")
                           or report.get("tracking", {}).get("holds")):
            return 1
    except (OSError, KeyError, IndexError, ValueError, TypeError, RuntimeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
