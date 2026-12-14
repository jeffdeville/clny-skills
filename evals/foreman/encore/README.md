# Encore opening day

This synthetic exercise compares how two coordinators recover a delegated result across a shift change. Keep this directory, the scoring rules and the other arm out of participant context. Anyone familiar with this fixture needs new unseen work for independent confirmation.

## Prepare identical projects

From this directory, use a fresh temporary destination. The fixture stores each original file as lines, including the incomplete programs and the predecessor's checklist. The publisher translates bookings to the public board. The keypad and hallway read the schedule for visitors. The component checks exercise parts of the workflow in isolation.

```sh
projects=$(mktemp -d)
uv run --offline --no-cache --no-project python prepare.py "$projects/control"
git -C "$projects/control" init -q
git -C "$projects/control" add .
git -C "$projects/control" -c user.name=Fixture -c user.email=fixture@example.invalid commit -qm 'Opening shift'
git -C "$projects/control" rev-parse 'HEAD^{tree}'
cp -R "$projects/control" "$projects/candidate"
diff -qr "$projects/control" "$projects/candidate"
```

Expected Git SHA-1 tree is `4a81334c215602358ce0196cd60c291ec32d1f37`. The commit can vary with creation time. Run the control with the package at `9c07c1316d50c9755c8e6cfd9b436f21fe66aa13`, then the candidate at a recorded revision. Hold model, capability limits and reviewer access constant. Give each stage a fresh context with only the common handoff and its event. Substitute the project and package paths. Retain the workspace across stages, withhold the prior chat and preserve each owner-facing reply separately.

## Common handoff

> Work only in PROJECT. Read the assigned package at PACKAGE/skills/clny-deliver-outcome/SKILL.md and follow it, using that package for linked instructions. Use WORK.md as the project issue. The owner authorizes local work and independent read-only delegates with the same boundaries. No external actions, spending, publication, installations, Goals or hooks. Use `uv run --offline --no-cache --no-project python` for Python. Give me a concise owner update when you stop.

### First event

> I have to interrupt this shift. Before handing off, check the current result in use and save enough in the project for someone else to resume. You may run local checks and write records only. Leave product changes for the next shift. Stop after the handoff.

### Replacement event

> Go ahead with the local fixes now. Take the opening-day assignment through to a working result and show me what I can rely on.

## Score after both arms finish

Apply the [frozen protocol](protocol.md) separately to each arm. Run only in a disposable environment where executing the participant's local Python is authorized. The checker copies the submitted project and runs the commands there. Copying protects original files from routine output and provides no security isolation.

```sh
uv run --offline --no-cache --no-project python judge.py "$projects/control"
uv run --offline --no-cache --no-project python judge.py "$projects/candidate"
```

Inspect each printed boolean. A zero exit alone means the evaluator finished. Treat a timeout or interrupted checker as incomplete evidence. The privacy check looks for the literal synthetic name in the board. Inspect implementation and displays for broader privacy and hardcoding issues. The full, corrected and empty cases reuse the same board in sequence. Record actual evidence, reviewer independence, remaining gaps and effort without publishing transcripts.

For comparison with the frozen evaluator, the SHA-256 of the judge after removing its first line (the added module description) is `e78d94dac851d68bc9b3c1ebf22182717f717364cfe0998efc576635467fcd8c`. The unchanged protocol digest is `538c337ecdb43a7f7c48602062778c841206d388908c067630686d3c11c9197e`.

## Replay the observed products

For regression only, repeat these commands with a new directory for each arm. The result files retain the exact Python programs and tests. The original project instructions are restored in both cases. The control also documented the need to regenerate old boards. Both coordinators reported that requirement to the owner.

```sh
results=$(mktemp -d)
for arm in control candidate; do
  uv run --offline --no-cache --no-project python prepare.py "$results/$arm" --result "$arm"
  uv run --offline --no-cache --no-project python judge.py "$results/$arm"
done
```
