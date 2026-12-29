# Read the issue tree and check a prior assignment

For decisions, contrary evidence and changes since the last review, [read the public issue summaries](summaries.md).

[How Colony checks which GitHub issue an agent may work on (#70)](https://github.com/jeffdeville/clny-skills/issues/70#what-the-contract-says) gives [the map](https://github.com/jeffdeville/clny-skills/issues/67) and [the orchestration lead](https://github.com/jeffdeville/clny-skills/issues/66) one way to trace a decision to the root. For example, #70 reports to #66 under #65. If #70 moves, the map needs the new path and a worker holding the old assignment needs to stop for reconciliation.

## Read the public example

From the repository root with GitHub CLI signed in to GitHub.com, run the [reader](issue_contract.py).

```sh
uv run --no-project python evals/brood/issue_contract.py
```

The command makes one read-only GitHub query for the declared inventory of #65 through #86 and #98. It starts from the stable ID of #65. Each record has the current URL, issue state, update time and ordered path of issue IDs from the root. The observation time covers this read only. An empty path means the relationship is unresolved. Keep gaps visible even if other branches resolve. A zero exit means the declared hierarchy checked out. **No result grants permission to dispatch.**

On December 29, 2026 at 17:34 UTC, the query returned 22 issues and 21 reciprocal links with no gaps. The [Goal](https://github.com/jeffdeville/clny-skills/issues/65#issuecomment-8193474041) covers 21 issues. The extra survey #84 remains visible and on hold. Issue state alone cannot tell the reader that. Check current decisions and Project 9 separately.

The inventory gives the reader a way to find a child even when a provider cannot list it under its parent. This bounded example flags unexpected native children and incomplete pages, including lists beyond the first 100. It cannot discover an unlisted child with only a fallback link. Reconcile changes to the inventory before relying on the result. The reader requests no issue text or execution data.

## Compare an assignment privately

The existing [tracker comparison](../../skills/clny-deliver-outcome/tracking.md) checks a run's root and assigned items. Its flat records omit immediate parents. This evaluation leaves saved journals unchanged and compares the same resolved path used for reporting.

1. Call `resolve` with the GraphQL reply, declared alias-to-URL inventory and stable root ID. Use native parent and child links first. Only for a child independently known to exceed nesting support, include its ID in `unsupported` and supply a single `parentReference` on the child with the parent's ID and URL. A denied or missing parent field cannot establish that exception.
2. For each ID on the path, keep the prior `Binding` with its URL, immediate parent and approved `Mandate`. Supply a separate current mandate from verified decisions covering authority, scope, criteria, powers, assignment version and hold status. Compare actual execution parents by tracker ID, including an explicit empty parent for the root. Keep these inputs private.
3. At wake, before dispatch and before controlled effects, refresh the sources and check `discrepancies`. Hold affected work on differences or unavailable evidence. The owner controls the root and release of owner holds. Managers can commission or replace immediate children within delegated scope. A reporting link creates no prerequisite. A child return still needs its parent's decision.

An empty list means the supplied facts agree. The comparison cannot authenticate those facts, detect omitted decisions, establish an exclusive claim or prevent later changes. Follow the [project rules](../../skills/clny-configure/references/planning-records.md) for authority and reconciliation.

## Repeat the synthetic checks

```sh
uv run --no-project python -m unittest discover -s evals/foreman -p test_issue_contract.py
```

The [fixtures](../foreman/test_issue_contract.py) simulate two native levels followed by twelve fallback levels. They check the deepest descendant in the report and the private comparison. They also exercise denied and partial reads, conflicting links, moves, changed mandates, ancestor holds and execution-parent disagreement. These are synthetic inputs. GitHub writes, lost replies, Brood claims, duplicate charges, Jira and repository-only integrations remain unverified here.
