# Check whether a review still describes the pull request

Before relying on a review, compare what the reviewer saw with what GitHub shows now. The same author commit can target a different branch, include a new base or be subject to a revised requirement. This local tool looks for contradictions in two private records that the supervising maintainer prepares. A consistent pair still needs independent confirmation.

**Keep merges on hold.** Anyone who controls both files can make them agree. The command cannot authenticate a provider or a receipt, prove that all authors were listed, prevent a change after the last read, or enforce anything on GitHub. Never use exit code 0 as a required status check or as permission to merge.

## Before running the command

Replace `/trusted/checkout` below with an absolute path to a separately verified installation. Use a trusted copy of the tool outside the proposed change. Keep records outside the checkout. Never copy credentials, prompts or raw client logs into either file.

1. Read the live GitHub PR and save its comparison as `before`. Check the target branch’s current tip independently. Stop if it disagrees with the PR base. Retrieve the currently approved requirements, owner corrections and applicable guide revisions from their authoritative sources now. Compute the live criteria digest from those current versions. Compare the complete GitHub patch, including paths, with the local diff from the verified base and head. A connector may return just hunks. If the full comparison cannot be verified, stop.
2. Check the author history, including fixes. Use the actual authenticated client sessions and Brood returns to identify every contributor’s provider, client and model. An account name, commit email or requested model alone is insufficient. Use null for a missing provider, client or model. Set `authenticated` to false for an unverified login. Mark incomplete coverage explicitly.
3. Separately recover the exact comparison that the reviewer received from the original handoff. Verify the reviewer’s authenticated route and resolved model, that the reviewer worked independently before seeing other findings, and that the return and any repairs were checked. Use the verdict from that review. Never copy today’s PR values over older review evidence.
4. Read the PR and target tip again as `after`. Fetch the currently approved requirements, owner corrections and applicable guides again. Rebuild both digests independently, even if the commits stayed the same. A changed requirement needs a new review. Run the comparison and investigate every reason it gives. Restart collection if the two live reads differ.

```sh
uv run --no-project python /trusted/checkout/scripts/compare_review.py /path/to/live.json /path/to/review.json
```

## The two records

Use UTF-8 JSON with exactly the fields shown. Replace each capitalized placeholder with the corresponding object described below.

- Live record — `{"before":COMPARISON,"after":COMPARISON,"authors":[IDENTITY],"authors_complete":true}`
- Review record — `{"reviewed":COMPARISON,"reviewer":IDENTITY,"independent":true,"complete":true,"verdict":"pass","unresolved":0,"brood":true}`

A **comparison** contains `repository` (owner/name), positive integer PR `number`, `target` branch, full lowercase 40-digit Git commit IDs for `base` (target branch tip) and `head` (proposed commit), and two lowercase 64-digit SHA-256 values. Use `diff_sha256` for the exact bytes of `git diff --no-color --no-ext-diff --no-textconv --full-index --binary BASE...HEAD` provided for review. Preserve the Git version and diff settings used at review. Stop if you cannot reproduce the complete patch.

For `criteria_sha256`, preserve the review handoff’s manifest of source names, versions and file order together with its exact byte framing. For example, hash a sequence of UTF-8 JSON lines, one compact array per source containing its name, revision and the SHA-256 of its exact bytes, each ending in a single LF. Use the same framing and order across all three comparisons. For `reviewed` use the documents actually supplied then. For both live reads use the currently applicable sources and revisions, including any added requirements. Never reuse the old bundle as the live source. If you cannot establish the current agreement or reconstruct the original framing, stop.

An **identity** contains `provider`, `client`, `model` and the boolean `authenticated`. The tool recognizes OpenAI with Codex and a gpt- or codex- model, Anthropic with Claude Code and a claude- model, and Google with Antigravity and a gemini- model. These are spelling checks only. A different client or model from an author’s provider still blocks the review. A mixed-author PR needs a provider outside the entire set.

For a review in progress, set `complete` to false and `verdict` to `incomplete`. Other verdicts are `changes_requested` and `pass`. Count unresolved material findings in `unresolved`. Use true for `brood` only if you verified the review ran through Brood. The [command tests](../../evals/foreman/test_compare_review.py) contain runnable examples using synthetic identities.

## Interpret the result

- Exit 2 means the records cannot be read or are malformed. Check the file format and recover missing evidence.
- Exit 1 lists reasons to stop. For a changed comparison or a shared provider, request a new independent review. For missing provenance, verify the original source. For unresolved findings, repair and recheck the affected work.
- Exit 0 means `independent_confirmation_required`. A separate trusted reviewer must still verify the evidence and freshness. All project checks, owner decisions and merge controls remain in force.

The [optional local push check](../../skills/clny-review-changes/references/local-review-gate.md) uses a Git note for a commit. It cannot establish which provider reviewed which PR comparison.
