# Which reviews are missing?

A pull request can have an approval and still lack a security review. The [GitHub report](github-reviews.md) shows submitted reviews. The [role reader](../../scripts/review_roles.py) starts with the roles the project expects, so a missing check has its own row.

Run the reader locally from the root of a clean, trusted checkout. You need the Git objects for both commits, Python 3.10 or later and a signed-in GitHub CLI. Use the supervisor’s current private round file outside the repository.

```sh
uv run --no-project python -m scripts.review_roles "$CURRENT_ROUND"
```

| Result | What to do |
| --- | --- |
| No matching check or queued | Hold and reconcile the supervisor’s records. GitHub cannot say whether someone sent the request. This report does not authorize retry. |
| Request sent | The App reports dispatch. Wait for the result or check the worker. |
| Changes requested | The reviewer returned findings. Resolve them and review the changed comparison. |
| Favorable review | Verify the actual reviewer, [comparison](review-comparison.md) and open conversations. |
| Other result | Investigate the failure, cancellation or incomplete assignment. Dispatch is unconfirmed here. |

Exit 0 means every expected role has a favorable report with no scope warnings. Exit 1 means at least one role or scope needs attention. Exit 2 means no reliable report. **None grants permission to merge.** The reader makes no GitHub writes, starts no agents and cannot verify the App’s account of events.

## How the supervisor prepares a round

1. Verify the current public GitHub PR, project agreement and target tip. This version supports open PRs against main with the base included in the proposed history. Use the [project policy](../../.clny/review-roles.json) already on that base. Each role uses the [specialist brief](specialist-briefs.md) selectors and guides. The independent provider duty always applies. Give that reviewer the current agreement, [project review instructions](../../skills/clny-review-changes/SKILL.md), all applicable guides and the exact comparison. Ask which obligations the changes meet and which remain unresolved. Review overlaps, gaps, changed guides and new risks before dispatch. A proposed policy cannot select its own reviewers. Compare the governing map against the policy’s `map_blob`. If it changed, reconsider the assignments before updating that pin with `git hash-object docs/engineering/README.md`. Roles covering `skills/` also receive the affected skills’ instructions.
2. Under one supervisor, save an immutable private round and atomically update the current record before posting checks. Include `repository` (owner/repo), `number` (PR number), `target` (main), `base` and `head` (full commit IDs), `criteria` (the [criteria digest](review-comparison.md)) and `round` (positive integer). Also include `additional`, an array of extra required roles. Use `[]` when there are none. Extras use the policy role fields with `paths` set to `["*"]`. Approve each public role name first. An extra role cannot remove an existing one or silence an uncovered path. A retry increments the round for **all** roles. This can repeat work. Never infer the latest round from visible checks. Stop if the current record is missing or uncertain.
3. Add `--json` for private briefs and each role’s generated `queued` payload. The approved App publisher uses just that payload to create a check. Confirm each check by reading it back before sending the assignment. Reconcile uncertain writes by the generated ID before taking further action. Any duplicate generated ID from the expected App stops the report, even when one record matches. A record with that App and generated ID but the wrong name or head also stops the report. Inspect both runs and their receipts before replacing a round. Preserve private dispatch receipts and record shared work once.
4. Only after confirming dispatch, update that check to `in_progress`. The App reports a returned favorable verdict as `success` and a returned request for changes as `action_required`. Both attest that dispatch occurred. Use a separate failure or cancellation conclusion if the worker did not return a verdict. Retain the actual provider evidence separately. The reader checks the project’s App ID, check name, head and assignment ID twice. It trusts the supervisor for current criteria and round. Recheck if anything changes.

## Supervised rollout

Start with a new supervised round after the target branch adopts the policy. Before publishing, the supervisor checks the selected roles, guides, criteria and tested revisions against the approved handoff. After PR creation, generate the roster again against the actual PR and compare it with the frozen [draft handoff](draft-handoff.md). Hold on any disagreement and reconcile outstanding work. Do not silently replace the frozen handoff.

Use each exact generated `queued` payload for an authorized check publication. Do not reconstruct its assignment ID or substitute an older check. Keep older `clny-supervised-` checks in their original rounds. They cannot satisfy a `clny-v1-` assignment. A missing check leaves dispatch uncertain.

Hold and reconcile with the supervisor when the target is unsupported, the report is ambiguous or publication or dispatch is uncertain. Neither this procedure nor the reader authorizes a retry, worker launch or merge. Keep independent provider evidence and owner approval separate.

The [tests](../../evals/foreman/test_review_roles.py) cover stale approvals, partial results, conflicting assignment records, historical IDs, draft handoff selection, the repository map pin and an attempt to change the selection in a PR.
