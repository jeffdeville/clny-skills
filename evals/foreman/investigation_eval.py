"""Build masked decision exercises from explicitly selected results in a local copy of a recovery journal."""

import argparse
import hashlib
import json
from pathlib import Path
import random


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_cases(copy, head, cases):
    """Verify the full chain in bounded memory. Extract no advice or next steps."""
    previous = "start"
    packets = {}
    count = 0
    for folder in (copy / "decisions", copy / "decisions/v2"):
        for position, path in enumerate(sorted(folder.glob("*.json")), 1):
            count += 1
            if path.name != f"{position:08}.json" or path.is_symlink():
                raise ValueError("unexpected history entry")
            raw = path.read_bytes()
            entry = json.loads(raw)
            if entry["previous"] != previous:
                raise ValueError("history diverged")
            previous = digest(raw)
            for name, case in cases.items():
                if case["at"] == count:
                    packets[name] = exercise(entry, case)
    if previous != head or head != (copy / "recovery.head").read_text().strip():
        raise ValueError("receipt mismatch")
    if packets.keys() != cases.keys():
        raise ValueError("unknown cutoff")
    return {name: packets[name] for name in cases}


def exercise(entry, case):
    control = entry["control"]
    rows = {r["id"]: r for r in entry["snapshot"]["iterations"]}
    facts = []
    for key, fragments in case["evidence"].items():
        row = rows[key]
        if not row["end"] or not fragments:
            raise ValueError("expected a closed result and selected evidence")
        for fragment in fragments:
            if not fragment.strip() or fragment not in row["result"]:
                raise ValueError("evidence absent at cutoff")
            facts.append(fragment)
    return dict(state=control["state"], holds=control["holds"], facts=facts,
                question=case["question"], instructions=case["instructions"])


def blind(packets, responses, seed):
    """Keep the key separate. Repeated letters have no stable connection to an arm."""
    if len(responses) < 2 or any(set(v) != set(packets) for v in responses.values()):
        raise ValueError("each arm must answer every exercise")
    rng = random.Random(seed)
    grading, key = {}, {}
    for case, packet in packets.items():
        arms = sorted(responses)
        rng.shuffle(arms)
        key[case] = {str(i): name for i, name in enumerate(arms, 1)}
        answers = {i: responses[name][case] for i, name in key[case].items()}
        if not all(isinstance(a, str) and a.strip() for a in answers.values()):
            raise ValueError("missing decision")
        grading[case] = {"exercise": packet, "answers": answers}
    return grading, key


def write_packets(target, packets):
    target.mkdir(mode=0o700)
    for number, packet in enumerate(packets.values(), 1):
        # Use sequential filenames so question labels are never interpreted as paths.
        (target / f"exercise-{number}.json").write_text(json.dumps(packet, indent=2))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("copy", type=Path, help="isolated copy of records")
    cli.add_argument("head", help="independently retained receipt")
    cli.add_argument("exercises", type=Path, help="reviewed local selection JSON")
    cli.add_argument("destination", type=Path, help="new private directory outside records")
    cli.add_argument("--responses", type=Path)
    cli.add_argument("--seed", type=int)
    args = cli.parse_args()
    packets = read_cases(args.copy, args.head, json.loads(args.exercises.read_text()))
    files = {}
    if args.responses:
        if args.seed is None:
            cli.error("save a private random seed for reproduction")
        files["grading"], files["key"] = blind(packets, json.loads(args.responses.read_text()), args.seed)
    target = args.destination.resolve()
    if target == args.copy.resolve() or args.copy.resolve() in target.parents:
        cli.error("keep exercises outside the copy")
    write_packets(target, packets)
    for name, data in files.items():
        (target / (name + ".json")).write_text(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
