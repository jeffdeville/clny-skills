# Recover a synthetic issue after a lost reply

Run the [local drill](../foreman/test_recover_creation.py) from the repository root. It uses temporary files and an in-memory tracker. No GitHub account or worker is involved.

```sh
uv run --no-project python -m unittest evals.foreman.test_recover_creation evals.foreman.test_issue_contract
```

Two siblings have the title “Check index”. The replacement must recover `record-4` while leaving `record-40` alone. The tracker drops each reply after storing the child, adding its project entry and setting its status. The test counts those effects, checks both parent links and verifies that a human correction survives another recovery.

## What the replacement reads

The [reconciler](recover_creation.py) follows the [project tracking rules](../../skills/clny-deliver-outcome/tracking.md). The fixture saves the original intent separately from the receipt. Before each effect it checks the current grant and records the pending operation. Each replacement reloads those files and reads fresh destination records, including the [shared issue paths](contract.md). A missing receipt stops recovery.

An exact work reference must agree with the repository, creator, approved criteria and path. Only a fresh intent with a complete read and no match can create a child. Before attempting creation or adding a board entry, the fixture saves the IDs already present. After a lost reply, the matching record must be the only new ID of its kind. Moving a reference onto an older sibling or finding two new children leaves recovery on hold. Project item IDs must be unique across the full read before a status update.

An unresolved attempt stays on hold. The replacement may fill a missing project entry or initial status under separate permission. Once observed, a removed entry or cleared status needs a new decision. The drill has no automatic restoration path.

## Limits of the evidence

GitHub's [issue creation input](https://docs.github.com/en/graphql/reference/issues#createissueinput) accepts parent and project IDs. The drill assumes a partial result where the issue and parent link are present and the board entry is absent. It verifies [membership and status](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-api-to-manage-projects#adding-an-item-to-a-project) separately. It assumes no duplicate protection from a client mutation ID.

The fixture supplies normalized work references, complete-read indicators and current grants. It assumes one writer and intact local files. It cannot establish GitHub write behavior, prevent a concurrent edit after a read, recover a Brood claim or verify charges. [Issue #70](https://github.com/jeffdeville/clny-skills/issues/70) tracks the remaining evidence.
