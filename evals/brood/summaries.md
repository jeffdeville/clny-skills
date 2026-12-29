# Read the evidence behind the GitHub tree

[Open an interactive local map](viewer.md) to inspect the same evidence one branch at a time.

Run `uv run --no-project python -m evals.brood.issue_summaries` from the repository root with GitHub CLI signed in. The [reader](issue_summaries.py) checks the same public issues as the [assignment resolver](contract.md). It prints local JSON. Nothing is published. Project 9 is private and outside this view.

## Read the result

- Start at `root`. Follow `children` by stable ID. A node’s `url` supports the title, issue state and assigned responsibility. The latest change points at a record, including changes below the current branch. Child closure counts never decide the parent outcome.
- `review` is Colony’s interpretation of the public record at `reviewed_at`. Read its finding, limit and next question together. Follow `evidence` to the latest reviewed report or original brief. The `sources` list includes the brief and each reviewed comment in order. For example, the [shared session store limitation](https://github.com/jeffdeville/clny-skills/issues/85#issuecomment-8193854011) precedes the [integration result](https://github.com/jeffdeville/clny-skills/issues/85#issuecomment-8193925381). An accessible report establishes what someone reported. The reader does not independently verify claims inside linked documents.
- `decisions` preserves the Goal, launch and owner amendment separately. The [merge amendment](https://github.com/jeffdeville/clny-skills/issues/65#issuecomment-8193887381) supersedes [the earlier instruction](https://github.com/jeffdeville/clny-skills/issues/66#issuecomment-8193868170). Later progress does not remove that decision. A missing or changed decision invalidates the sequence. Check the root directly in that case.
- `attention` marks a local gap. Show `unresolved` on ancestors. Treat retained annotations as historical when a new comment or status change needs review. Follow `latest` or the issue URL to read the new evidence. If `check_scope` is true, verify the path and owner instructions before relying on the summary. If `incomplete` is true, the tree or its counts may be partial. No output grants permission to act.

## Review a revision

[The bounded review](reviewed.json) contains human interpretations keyed to public records. It contains no editable parent links. Removing the interpretations leaves the hierarchy intact. The original [map projection](../../skills/clny-deliver-outcome/work_map.py) starts with journal iterations and authored groups. Its [project panel](../../skills/clny-deliver-outcome/work_map.js) displays linked tracker items. This evaluation keeps private journal contents out of the issue reader.

Review the issue body, every comment and current decisions before updating an interpretation. Use `sources(row)` on the fresh reply, check that all notes are present and eligible, then compute `review_key(row, notes)`. Save the count, issue update time and digest with the reviewed finding, contrary evidence or limit, next action and responsible role. Verify each owner decision independently and pin that comment with `fingerprint`. Do not infer authority from usernames, chronology or a changed checksum. Do not refresh digests without reading the changes.

The pilot requires human review on each changed source. It excludes raw bodies, arbitrary link targets and unseen prose from the output. A restricted comment, more than 50 comments or an incomplete page withholds the affected interpretation. A new comment after a reviewed prefix leaves the prior summary visible with a warning. Private repositories fail closed.

## Repeat the checks

Run `uv run --no-project python -m unittest discover -s evals/foreman -p 'test_issue*.py'`. The [synthetic cases](../foreman/test_issue_summaries.py) include a changed owner instruction, missing evidence, a move, a reopened child and an unresolved parent whose children are closed.

On December 29, 2026 the first read at 17:43 UTC returned 22 records and three decisions. A new process at 17:44 UTC detected [a new report](https://github.com/jeffdeville/clny-skills/issues/74#issuecomment-8194426401) on #74. The review count changed under both #67 and #65 and the three decisions remained visible. Current results depend on later activity.
