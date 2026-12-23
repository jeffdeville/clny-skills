"""Create one fictional disputed checkpoint in a new local folder."""
import json
from pathlib import Path
import subprocess
import sys

SKILL = Path(__file__).resolve().parents[2] / "skills/clny-deliver-outcome"
sys.path.insert(0, str(SKILL))
import replay
import work_map


def fixture():
    story = [
        ("release", "Foreman", "Decide whether to open the hall", "Opening still depends on the west entrance."),
        ("hall", "Venue lead", "Check both entrances", "Only one entrance has a working sign."),
        ("signs", "Display lead", "Route guests to their room", "The west sign shows the old room."),
        ("west", "Operator", "Update the west sign", "The preview shows Room 4."),
        ("walk", "Independent observer", "Walk both entrances", "East showed Room 4. West still showed Room 3."),
    ]
    rows, steps = [], []
    parent = None
    for i, (key, role, title, result) in enumerate(story):
        rows.append(dict(id=key, title=title, parent=parent, role=role, trigger=title,
                         start=f"2026-12-21T09:0{i}:00Z", end=f"2026-12-21T09:1{5-i}:00Z",
                         result=result, criteria=["Guests reach Room 4"], evidence=[], findings=[],
                         next="Repeat the walk after the display refresh."))
        if parent:
            steps.append(dict(id=key, title=title, members=[key], branch="venue",
                              why="Guests rely on signs at both doors.", what=result,
                              example="A guest at the west door would go to Room 3.",
                              open="Verify both doors before opening."))
        parent = key
    brief = dict(promise="Guests can find Room 4 from either entrance.",
                 change="The east sign is correct. The west preview changed, but the sign still sends guests to Room 3.",
                 risk="Half the entrances still give the wrong directions.",
                 owner="Venue lead", next="Refresh the west sign and walk both routes again.",
                 decision="Keep the doors closed until both signs agree.",
                 claims=[dict(block="walk", text="One of two entrances passed the walk-through."),
                         dict(block="west", text="The west preview shows Room 4.")],
                 review=dict(by="Simulated reviewer", verdict="disputed",
                             challenge="The preview passed. It cannot establish what guests see."))
    return dict(title="Opening the hall · simulation", summary="Check the entrance signs before opening.",
                revision="rehearsal-2", iterations=rows, work_map=dict(
                    version=1, branches=[dict(id="venue", title="Entrance checks")], steps=steps, brief=brief))


def assessed(journal):
    data = replay.prepare(journal)
    replay.assess(data, None)
    return data


def demo(root, journal=None):
    root.mkdir(parents=True)
    journal = journal or fixture()
    journal["work_map"]["brief"]["binding"] = work_map.brief_binding(assessed(journal))
    (root / "index.json").write_text(json.dumps(journal, indent=2))
    result = subprocess.run([sys.executable, "-B", SKILL / "replay.py", "index.json", "replay.html",
                             "--history", "decisions", "--head", "start", "--record", "Simulated walk"],
                            cwd=root, text=True, capture_output=True, check=True)
    (root / "checkpoint.md").write_text(result.stdout.splitlines()[0] + "\n")
    print(root / work_map.FILE)


if __name__ == "__main__":
    demo(Path(sys.argv[1]).resolve())
