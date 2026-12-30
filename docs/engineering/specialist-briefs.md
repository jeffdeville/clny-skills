# Choose specialists for a plan or a pull request

Use the [brief builder](../../scripts/specialist_brief.py) when a lead might miss a responsibility as the proposed work changes. Suppose a plan covers an export script. The PR also removes an installation guide. The lead who reviews the script should see the extra file and decide who will check its removal.

A supervisor chooses the responsibilities from the project's [engineering map](README.md#ownership-and-guidance) and local exceptions. The command compares that selection with paths and pins the documents. It runs locally and leaves each decision with the supervisor. For a small, obvious change you can do the same checks by hand.

## Try a planning handoff

Use a clean, separately trusted checkout of this repository that already includes the reviewed helper. Run both examples from its root. Fetch the target and proposed commits as Git objects there. Leave the trusted checkout in place throughout. Never run the helper or preparation code from the proposed branch. If a trusted helper is unavailable, select specialists by hand. Keep the selection and report in a private directory outside the checkout. They contain paths, questions and scope information. The following example uses this repository and a temporary directory. Replace the sample agreement with an immutable reference to the approved scope before a real assignment.

```sh
umask 077
work=$(mktemp -d "${TMPDIR:-/tmp}/brief.XXXXXXXX")
base=$(git rev-parse origin/main)
map_blob=$(git rev-parse "$base:docs/engineering/README.md")
cat > "$work/plan.json" <<EOF
{
  "project": "clny-skills",
  "agreement": "sample-export-v1",
  "map": "docs/engineering/README.md",
  "map_blob": "$map_blob",
  "planned": ["scripts/export.py"],
  "roles": [{
    "role": "Verification specialist",
    "reason": "A change affects the saved format.",
    "question": "What would happen if an older reader opened the new export?",
    "paths": ["scripts/", "evals/"],
    "guides": ["evals/README.md", "skills/clny-configure/references/guides/behavior-verification/guide.md"]
  }]
}
EOF
uv run --no-project python -I scripts/specialist_brief.py plan "$base" "$work/plan.json" > "$work/plan-report.json"
```

Open `plan-report.json` in the private directory with a local editor. Expect one selected specialist. The two guides and the map have Git object IDs at the base. A plan has no proposed commit yet. Use the hashes to check the exact documents you supply. Verify the content and whether the guidance applies. The command only checks the Git objects.

Use a literal repository path for one file, a trailing slash for a subtree or `*` for all files. Several roles can match the same file. Use unique role names. When a planned or changed file is a guide for an unselected role, the report names the role for reconsideration. A broad match such as `*` cannot hide the warning. Paths must be UTF-8, relative and slash-separated. The command refuses backslashes and drive prefixes such as `a:`, including in tracked names. Use `"roles": []` if you have no candidates. You will get a request to check coverage.

## Recheck the actual change

These examples use `origin/main` as the target. Verify its full commit ID against the live target before planning and again before review. Set `PR_HEAD` to the full proposed commit ID verified against the live PR. The trusted checkout’s own `HEAD` may differ from both. Use a base included in the proposed history. If the branches have diverged, refresh the comparison before assigning the review. The review command finds both sides of a move and includes deleted files.

Before running the next block, check the current agreement and reselect responsibilities, including downstream users. Use a fresh copy of `plan.json` in a new private directory if anything changed. Set `work` to that directory. Keep the original request and report for comparison. Each attempt has its own folder. The command validates the whole plan before removing the planned paths. If the plan contains two agreements or another invalid field, preparation stops. Verify the two branch tips against the live PR before using this example.

```sh
(
set -eu
umask 077
attempt=$(mktemp -d "${work:?Set work to the private directory}/review.XXXXXXXX")
base=$(git rev-parse origin/main)
head=${PR_HEAD:?Set PR_HEAD to the verified proposed commit ID}
uv run --no-project python -I - "$work/plan.json" "$attempt/review.json" "$base" <<'PY'
import json, runpy, sys
read_request = runpy.run_path("scripts/specialist_brief.py")["read_request"]

_, request, _, _ = read_request(["plan", sys.argv[3], sys.argv[1]])
del request["planned"]
with open(sys.argv[2], "x", encoding="utf-8") as output:
    json.dump(request, output)
PY
result=0
uv run --no-project python -I scripts/specialist_brief.py review "$base" "$head" "$attempt/review.json" > "$attempt/review-report.json" || result=$?
printf 'Report folder %s. Review preparation exit code %s\n' "${attempt##*/}" "$result"
exit "$result"
)
```

Use this table only if you see `Report folder` and the review command ran. If preparation stops earlier, correct the inputs and try again in a fresh folder. There is no review report to interpret.

| Exit | What to do |
| --- | --- |
| 0 | Check the selected roles, their matched paths and other affected callers. Mechanical coverage alone cannot establish relevance. |
| 1 | Open the report in a private editor even though the command returned 1. Inspect `attention`, `unassigned` and `sources`. Resolve missing documents, a changed map, or uncovered work before relying on the handoff. A null source ID means no regular file at that revision, or no head for a plan. |
| 2 | No usable report. Check the input, supported filenames, local objects, full commit IDs and ancestry. |

Even on exit 0, manually compare `paths`, `selected`, `unselected` and `sources` in both reports. Check added and removed responsibilities, changes to guide versions on the target and any planned rule edits. The review command sees only the new request and the Git comparison. It cannot tell you what changed since planning.

The governing map is the version at the target. If the pinned map changed, read it again and revise the selection before replacing the pin. A proposed edit may change the rules themselves. Compare both texts and take any conflict to the person who owns the rule. A new guide can describe the proposed behavior without being adopted yet. Record why any unassigned path needs no specialist. The [tracing registry](../../skills/clny-configure/references/guidance-tracing.md) lists paths the recorder observes. Project adoption comes from the engineering map.

## Check the helper as an editor

In a disposable test checkout with no private requests or credentials, inspect the [selection tests](../../evals/foreman/test_specialist_brief.py) and run `uv run --no-project python -m unittest evals.foreman.test_specialist_brief`. Check that a moved file names both owners and a changed guide still flags an otherwise unselected specialist.

## Give each reviewer a fresh start

1. Record the opportunity, stage, issue, scope and selection reason before dispatch. Link the report's `ref` to the assignment and attempt in the private record. Repeated runs can produce the same reference. Count a shared review once.
2. Give each specialist the owner’s requirements, neutral facts, their question and applicable documents at the listed revisions. Check the wording for hints about a preferred answer. Keep earlier opinions out. Record what was supplied separately from observable reads. Treat missing access evidence as unknown.
3. For planning, save the initial findings before revealing the candidate and strongest alternative. Ask what evidence would change the recommendation. For a PR, supply the exact comparison, accepted scope, relevant callers and test evidence. Collect independent findings before discussing prior reviews.
4. Ask which obligation the work meets or misses, where to verify it and what remains uncertain. Record disagreements, repairs, rechecks and any waiver with its authority. Preserve unresolved findings through handoff. Revisit the assignment if the scope, documents or revisions change.

The command launches no agents. The supervisor still verifies identity, independence, source access, coverage and each required approval. Record who contributed, elapsed time, usage, unknown prices, later rework and the outcome. Keep provider checks separate. A specialist assignment grants no permission to merge.

## Include complete source for a supervised review

[Two reviewers needed unchanged code](https://github.com/jeffdeville/clny-skills/issues/150#issuecomment-8226539146) outside the patch. Use the same trusted helper to prepare whole files from Git for an approved audience. A supervisor still chooses relevant callers, checks permission to share each file and resolves every attention item. Manual preparation remains appropriate for unsupported files or a review too large to send intact.

Use the review report above. Prepare a private `authorization.json` with exactly these fields.

- `ref` is the current report reference, acknowledging its selection and warnings. Repeat selection if the agreement or comparison changes.
- `audience` names the approved recipient or group. The supervisor verifies that identity before dispatch.
- `paths` lists exact names of all changed files, the map, all guides in `sources` and any approved unchanged callers. No patterns. Each name authorizes both revisions.
- `diff_sha256` comes from the independently verified [full comparison](review-comparison.md#the-two-records). Check the actual patch and current target before sharing.

Keep the same `work` directory. Set `REPORT_FOLDER` to the name printed after `Report folder` above. Save `authorization.json` beside that attempt’s `review.json`. Recheck the live PR head in `PR_HEAD` and the current target in `origin/main` before running from the trusted root. A change to either requires fresh selection.

```sh
(
  set -eu
  umask 077
  attempt="${work:?Set work to the private directory}/${REPORT_FOLDER:?Set the review folder name}"
  base=$(git rev-parse origin/main)
  head=${PR_HEAD:?Set the verified PR head}
  out=$(mktemp -d "$attempt/materials.XXXXXXXX")
  uv run --no-project python -I scripts/specialist_brief.py materials "$base" "$head" \
    "$attempt/review.json" "$attempt/authorization.json" > "$out/git.json"
  printf 'Prepared private Git materials in %s\n' "$out"
)
```

Use only a successful, complete output. Missing coverage, stale pins, unavailable base guidance or unsupported sources stop preparation. Use ordinary UTF-8 text files without NUL bytes. In `files`, each side names a mode and an ID in `blobs`. Null marks an absent side. Base guidance governs. The `sources_sha256` digest covers the compact sorted ASCII JSON of ref, audience, base, head, files and blobs. Check the separate diff digest and add current requirements, role question and test evidence before dispatch. Keep the full criteria digest and receipt separately. If a caller is missing, request its addition, verify disclosure again and preserve both attempts. This command neither dispatches reviewers nor verifies what they read.
