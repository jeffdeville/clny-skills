# Choose specialists for a plan or a pull request

Use the [brief builder](../../scripts/specialist_brief.py) when a lead might miss a responsibility as the proposed work changes. Suppose a plan covers an export script. The PR also removes an installation guide. The lead who reviews the script should see the extra file and decide who will check its removal.

A supervisor chooses the responsibilities from the project's [engineering map](README.md#ownership-and-guidance) and local exceptions. The command compares that selection with paths and pins the documents. It runs locally and leaves each decision with the supervisor. For a small, obvious change you can do the same checks by hand.

## Try a planning handoff

Use a trusted copy of the command in a complete local Git checkout. Start in the repository root. Keep the selection and report in a private directory outside the checkout. They contain paths, questions and scope information. The following example uses this repository and a temporary directory. Replace the sample agreement with an immutable reference to the approved scope before a real assignment.

```sh
umask 077
work=$(mktemp -d "${TMPDIR:-/tmp}/brief.XXXXXXXX")
base=$(git rev-parse HEAD)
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
uv run --no-project python scripts/specialist_brief.py plan "$base" "$work/plan.json" > "$work/plan-report.json"
```

Open `plan-report.json` in the private directory with a local editor. Expect one selected specialist. The two guides and the map have Git object IDs at the base. A plan has no proposed commit yet. Use the hashes to check the exact documents you supply. Verify the content and whether the guidance applies. The command only checks the Git objects.

Use a literal repository path for one file, a trailing slash for a subtree or `*` for all files. Several roles can match the same file. Use unique role names. When a planned or changed file is a guide for an unselected role, the report names the role for reconsideration. A broad match such as `*` cannot hide the warning. Paths must be UTF-8, relative and slash-separated. The command refuses backslashes and drive prefixes such as `a:`, including in tracked names. Use `"roles": []` if you have no candidates. You will get a request to check coverage.

## Recheck the actual change

Obtain the current target and proposed commit IDs from the PR and verify them in the local repository. Use a base included in the proposed history. If the branches have diverged, refresh the comparison before assigning the review. The review command finds both sides of a move and includes deleted files.

Before running the next block, check the current agreement and reselect responsibilities, including downstream users. Use a fresh copy of `plan.json` in a new private directory if anything changed. Set `work` to that directory. Keep the original request and report for comparison. Each attempt has its own folder. The command validates the whole plan before removing the planned paths. If the plan contains two agreements or another invalid field, preparation stops. Verify the two branch tips against the live PR before using this example.

```sh
(
set -eu
umask 077
attempt=$(mktemp -d "${work:?Set work to the private directory}/review.XXXXXXXX")
base=$(git rev-parse origin/main)
head=$(git rev-parse HEAD)
uv run --no-project python - "$work/plan.json" "$attempt/review.json" "$base" <<'PY'
import json, sys
from scripts.specialist_brief import read_request

_, request, _, _ = read_request(["plan", sys.argv[3], sys.argv[1]])
del request["planned"]
with open(sys.argv[2], "x", encoding="utf-8") as output:
    json.dump(request, output)
PY
result=0
uv run --no-project python scripts/specialist_brief.py review "$base" "$head" "$attempt/review.json" > "$attempt/review-report.json" || result=$?
printf 'Report folder %s. Review preparation exit code %s\n' "${attempt##*/}" "$result"
exit "$result"
)
```

| Exit | What to do |
| --- | --- |
| 0 | Check the selected roles, their matched paths and other affected callers. Mechanical coverage alone cannot establish relevance. |
| 1 | Open the report in a private editor even though the command returned 1. Inspect `attention`, `unassigned` and `sources`. Resolve missing documents, a changed map, or uncovered work before relying on the handoff. A null source ID means no regular file at that revision, or no head for a plan. |
| 2 | No usable report. Check the input, supported filenames, local objects, full commit IDs and ancestry. |

The governing map is the version at the target. If the pinned map changed, read it again and revise the selection before replacing the pin. A proposed edit may change the rules themselves. Compare both texts and take any conflict to the person who owns the rule. A new guide can describe the proposed behavior without being adopted yet. Record why any unassigned path needs no specialist. The [tracing registry](../../skills/clny-configure/references/guidance-tracing.md) lists paths the recorder observes. Project adoption comes from the engineering map.

## Give each reviewer a fresh start

1. Record the opportunity, stage, issue, scope and selection reason before dispatch. Link the report's `ref` to the assignment and attempt in the private record. Repeated runs can produce the same reference. Count a shared review once.
2. Give each specialist the owner’s requirements, neutral facts, their question and applicable documents at the listed revisions. Check the wording for hints about a preferred answer. Keep earlier opinions out. Record what was supplied separately from observable reads. Treat missing access evidence as unknown.
3. For planning, save the initial findings before revealing the candidate and strongest alternative. Ask what evidence would change the recommendation. For a PR, supply the exact comparison, accepted scope, relevant callers and test evidence. Collect independent findings before discussing prior reviews.
4. Ask which obligation the work meets or misses, where to verify it and what remains uncertain. Record disagreements, repairs, rechecks and any waiver with its authority. Preserve unresolved findings through handoff. Revisit the assignment if the scope, documents or revisions change.

The command launches no agents. The supervisor still verifies identity, independence, source access, coverage and each required approval. Record who contributed, elapsed time, usage, unknown prices, later rework and the outcome. Keep provider checks separate. A specialist assignment grants no permission to merge.
