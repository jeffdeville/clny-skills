# Measure one local check

For a fixed task, keep a small receipt of what actually ran. For example, a hallway display can print the wrong rooms and still exit zero. Use a check that publishes the fixture, invokes the display and compares its exact output with the expected rooms. Have it return 0 for a match and a distinct exit such as 7 for a wrong answer. Inspect the check and keep its expected result independent of the proposed fix.

## Run a check

Agree on the assignment, case, expected exit and inputs before the attempt. Keep the exact recipe and revision with the authorized local evidence. Use the installed [measure.py](measure.py) from the project's working directory on macOS or Linux. Use a trusted, existing private output directory and a new file per attempt. For example, given a project with a reviewed sign check and the following files, set `SKILL` to the installed skill directory and `RECORDS` to the approved run directory.

```sh
uv run --offline --no-cache --no-project python -B "$SKILL/measure.py" \
  --assignment sign-1 --case early --attempt 1 --expect-exit 0 --timeout 30 \
  --input check_sign.py --input publish.py --input requests.json --input hallway.py \
  --output "$RECORDS/early-1.json" -- \
  uv run --offline --no-cache --no-project python -B check_sign.py
```

Include the test, fixture and implementation, including any imported project helpers. Repeat `--input` for each regular file. Use the same order and relative paths on comparisons. The command after `--` runs directly with the caller's permissions, environment and working directory. Only run trusted, authorized local checks. There is no sandbox. Keep secrets out of arguments, which may be visible in shell history or process listings. The helper discards the child's standard output and error and supplies no standard input.

| Receipt status | Helper exit | What it establishes |
| --- | --- | --- |
| `matched` | 0 | The observed exit equaled the expected exit and declared inputs had the same fingerprints before and after. |
| `mismatched` | 1 | The exits differed with unchanged declared inputs. Inspect the actual code to distinguish a wrong answer from a broken check. |
| `changed` | 2 | A declared input changed or became unreadable. Treat the comparison as incomplete. |
| `interrupted` | 2 | Launch failed, the command timed out or a signal interrupted it. No completed exit was observed. |

Each completed receipt records both exits, the timeout in seconds and the measured process duration in milliseconds. The helper prints only the status and the SHA-256 of the saved bytes. Attempt numbers range from 1 to 999999, expected exits from 0 to 255 and timeouts from 1 to 86400 whole seconds. Timeout applies to the process wait. On timeout the helper kills its check's process group. Use checks that finish their children and never detach work.

An invalid request or unavailable file can also return 2 with no usable receipt. The helper reserves the output exclusively before launching. An existing file prevents another launch at that path. After a lost reply, check the file and actual effects first. An empty, partial or missing receipt leaves execution uncertain. Reconcile it before authorizing another attempt. Preserve failures and give a retry a new attempt number and path.

## Link the exact evidence

When disclosure permits, the Foreman can attach the immutable local receipt to a [work map change](work-map.md#choose-what-deserves-how). Set its `by` to the member assignment and its `source` to `early-1.json`, relative to the directory containing `work-map.html`. Set `work_map.sources["early-1.json"]` to the 64 lowercase hexadecimal digits from the helper's `sha256`. Check that value against the complete file including the final newline.

```sh
uv run --offline --no-cache --no-project python -B -c \
  'import hashlib, pathlib, sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' \
  "$RECORDS/early-1.json"
```

Keep the file separate from regenerated views. Check the assignment and case against the agreed recipe. Their fingerprints are SHA-256 of each UTF-8 label. The command fingerprint covers the argument list as compact ASCII-escaped JSON. Each input contributes a pair of binary SHA-256 digests of its filesystem path and contents, in that order. The receipt hashes the concatenated pairs. Treat these fingerprints as private since predictable values can be guessed.

The map checks file integrity. A reviewer still needs to verify the recipe, inputs and relevance to the user's goal. A receipt cannot authenticate the runner, detect changes reversed between reads, cover omitted inputs or prove that a check tested the right behavior. It closes no assignment or criterion on its own.
