# clny-skills

Portable delivery skills for Codex and Claude Code. Investigate intended behavior, interview owners when decisions remain, plan implementation, review changes, and maintain the codebase's documented story.

## Workflows and order

Three delivery workflows share a writing step. The outcome and change workflows also share a strategy decision. You can also use it on its own.

| Skill | When to use it |
| --- | --- |
| [clny-write-for-humans](skills/clny-write-for-humans/README.md) | Before sharing anything a person will read. Lead with the outcome, show a concrete example and explain what remains open. In issues and PRs put agent details second. Keep README and AGENTS separate. |

Try “Use clny-write-for-humans to rewrite this issue so a maintainer can decide what to do without opening its links.”

**Repository workflow.** Run Configure to reassess the project from its entry points, even with a completed charter. Name a topic to investigate and revise its standing guidance.

| Skill | Responsibility |
| --- | --- |
| [clny-configure](skills/clny-configure/README.md) | Establish the charter of what the repository is responsible for; establish missing guidance or reconcile existing repository and inline explanations. |

**Outcome workflow (experimental).** For a delegated business result spanning multiple investigations or changes, start here. This coordinator uses the existing workflows as needed.

| Skill | Responsibility |
| --- | --- |
| [clny-deliver-outcome](skills/clny-deliver-outcome/README.md) | [Delegate research decisions](skills/clny-deliver-outcome/investigate.md), [discover strategies](skills/clny-deliver-outcome/discover.md) and [review priorities](skills/clny-deliver-outcome/oversight.md). [Read the executive brief](skills/clny-deliver-outcome/brief.md), [explore the work map](skills/clny-deliver-outcome/work-map.md), [register local journals in place](skills/clny-deliver-outcome/mobile.md#register-a-journal-in-place), [switch between projects and runs on your phone](skills/clny-deliver-outcome/mobile.md), [start the viewer at macOS login](skills/clny-deliver-outcome/mobile.md#run-at-login-on-a-mac) or [recover assignments after an interruption](skills/clny-deliver-outcome/recovery.md). Follow a progress update to a block, ask about the evidence and [preview what would land](skills/clny-deliver-outcome/integration.md). Challenge each criterion and verify the combined result. |
| [clny-evaluate-strategies](skills/clny-evaluate-strategies/README.md) | At substantial kickoff or a consequential fork, discover credible alternatives, delegate comparisons and decide what the evidence supports. Also available for standalone advice before planning. |
| [clny-discuss-work](skills/clny-discuss-work/README.md) | Follow up on a reported claim, judgment fork or blind spot during or after delivery. Check its evidence, responsible assignments and disagreement without changing the work. |
| [clny-update-viewer](skills/clny-update-viewer/README.md) | After a suite upgrade, check or refresh the existing private work map viewer on each host. Also runs independently. |

**Change workflow.** Start at the first unresolved decision. Answer read-only questions directly. A small authorized edit with settled intent can proceed directly to implementation and proportionate verification. See the [routing guidance](skills/clny-find-requirements/references/intent-contract.md#choose-the-smallest-useful-next-step).

| Step | Skill | Responsibility | Skip when |
| --- | --- | --- | --- |
| 1 | [clny-find-requirements](skills/clny-find-requirements/README.md) | Investigate reports and existing evidence; distinguish defects, intended behavior, misunderstandings, and unresolved intent. | The request is plainly new behavior, or requirements are already adequate. |
| 2 | [clny-plan-requirements](skills/clny-plan-requirements/README.md) | Establish new requirements for a change or resolve remaining product decisions with the owner. | Existing evidence already settles the required behavior. |
| 3 | [clny-plan-implementation](skills/clny-plan-implementation/README.md) | Convert established intent into bounded implementation, documentation, and validation work. | The change is already implemented, or a small edit has a clear implementation. |
| 4 | [clny-implement-change](skills/clny-implement-change/README.md) | Deliver the agreed outcome, diagnose and retest failures, and resume from the issue and PR after feedback. | The change already exists and only needs review. |
| 5 | [clny-review-changes](skills/clny-review-changes/README.md) | Review an existing change against current guidance and evidence for each accepted product claim. | For an explicitly low-risk edit outside a PR, follow the repository’s lightweight review rules. Review every PR. Projects can opt into [review lanes](skills/clny-review-changes/references/review-lanes.md) to direct human attention. |

An authorized change with settled intent can start at step 4. A request for new behavior starts at step 2 when consequential decisions remain. A bug report starts at step 1 and needs step 2 only if product decisions remain. An authorized repair or follow-up edit on an existing PR resumes at step 4. A request for a verdict on a PR with adequate requirements goes directly to step 5. Unclear requirements send it back to step 1. The change workflow reads the guidance that the repository workflow maintains and returns guidance and charter findings to it.

The [shared intent contract](skills/clny-find-requirements/references/intent-contract.md) preserves requirements, discretion, and evidence limits. Every change explicitly reviews affected documentation, including inline explanations. Required corrections accompany the change; a justified no-edit conclusion is valid.

Guidance starts from a [repository charter](skills/clny-configure/references/repository-charter.md): the business functions the repository carries and the owner's recorded decisions about each, including what was declined. The guidance skill reads the charter's state from the repository instead of being told whether a setup is new, and interviews the owner only on the difference. The skills share one version. A configured repository records the version it satisfied, and omits that version during first configuration. When the installed suite is newer, skills summarize intervening releases and offer to update the repository. When the repository is newer, they preserve its charter and suggest updating the installation. See the [suite changelog](skills/clny-configure/references/changelog.md). A practice the owner adopts but that does not yet exist is recorded as such and becomes an ordinary change request.

Project engineering guidance owns reflection triggers and consequential project conventions. A fresh strategist compares approaches from the requirements and project guidance. The original chat reconciles that assessment with earlier suggestions and returns a decision brief, illustrating changed boundaries and consequential behavior as needed. Configure, planning acceptance, and final review of every PR check that a human can judge consequential changes and an editor can find the rules and checks that govern them. Requirements planning surfaces a materially cheaper, narrower promise for the owner to judge. For large initiatives, implementation planning sequences decisions and defaults to one draft PR with reviewable increments. Implementation handoffs require independent review of each bounded increment or PR. Large initiatives also require whole-feature review before the first main merge. Review explains feature costs and compares credible simpler approaches. Guidance revalidation examines relevant changes since the last supported assessment; use alone does not renew a rule. See the [decision-record contract](skills/clny-plan-implementation/references/decision-records.md) and [revalidation procedure](skills/clny-configure/references/project-decisions.md).

## Select shared guidance for a project

The [component catalog](skills/clny-configure/references/guides/README.md) ships inside configure and covers languages, architecture, engineering practices and business work. Install the workflow once in each client. Configure adopts guides by responsibility and records local decisions in the project's engineering map. When a change crosses a boundary, the implementer follows the newly affected scope before editing; the independent reviewer selects guidance again from the final diff and actual callers.

For example, an iOS change can use both Swift and naming guidance, while a Python reader of the changed wire format also uses Python guidance. A project using operational metrics keeps its chosen mechanism. A local utility can use a visible exit status. Adopting a general review question grants no authority to install an external service.

To keep selected guides accessible offline across workflow upgrades, run the following from a pinned CLNY checkout, replacing the destination with the project's chosen **new** directory:

```sh
uv run --no-project python skills/clny-configure/scripts/install_guides.py \
  --destination /path/to/project/docs/shared-guides/clny-0.8.2 swift python naming
```

Link the resulting `<component>/guide.md` paths and any scoped exceptions from the engineering map. The snapshot carries its adoption rules, required local links, linked assets and a manifest of hashes. Repeating an identical install is safe. Choose a fresh directory for an upgrade, compare changed obligations and carry forward local decisions before switching the map. The linked or copied workflow directories already include the whole catalog. A separate snapshot is useful when the project wants to pin its guidance independently of the workflow.

For a reviewer-facing example, see [how to write a pull request description](skills/clny-implement-change/references/pr-descriptions.md).

[Deliver Outcome](skills/clny-deliver-outcome/tracking.md) connects the project's existing issue or work record to local assignments and Git evidence. The coordinator checks current decisions before resuming and publishes the agreed milestones. The journal retains individual trials under project rules.

Configure records the project's [planning and ADR mapping](skills/clny-configure/references/planning-records.md). A new contributor can resume tracked work from an issue, Jira key or repository record with its agreed acceptance baseline. An operator migrating an existing Colony installation can follow the [cutover and rollback guide](docs/merger-migration.md).

## Install on each computer

### Automatic updates

After the first [GitHub Release](https://github.com/jeffdeville/clny-skills/releases), register the published branch once per client. Use the [cutover procedure](docs/merger-migration.md#switch-an-existing-clny-install-to-marketplace-updates) first if you already have links, copies or project-scoped installs.

```sh
codex plugin marketplace add jeffdeville/clny-skills --ref marketplace --sparse .agents/plugins --sparse plugins
codex plugin add clny@clny-skills
claude plugin marketplace add 'jeffdeville/clny-skills#marketplace'
claude plugin install clny@clny-skills
```

Codex checks out the catalog and plugin directories explicitly because the source branch also contains a directory named `marketplace`.

In Claude Code open `/plugin`, select **Marketplaces → clny-skills** and turn auto-update on. Start a fresh session and invoke `/clny:clny-configure` in Claude Code or `$clny:clny-configure` in Codex. The [two-version walkthrough](evals/client-walkthrough/marketplace-updates.md) records the observed startup and background refresh behavior. A machine can keep its previous version while offline. Project-specific migration advice comes from the installed changelog when you next use a workflow.

### Claude cloud sessions

A plugin installed on a computer does not reach Claude Code cloud sessions. Those load the plugins enabled on your claude.ai account. On [claude.ai/customize/plugins](https://claude.ai/customize/plugins), select **Add → Add marketplace**, enter `jeffdeville/clny-skills` and add **clny**. Start a new cloud session to load it. The [root catalog](.claude-plugin/marketplace.json) on the default branch points that page at the published `marketplace` branch.

Keep the install above on each computer as well. Project hooks can run the guidance recorder from that installed marketplace, and Claude Code loads the installed copy ahead of the account copy when both exist.

### Update the hosted viewer

Marketplace updates leave the macOS login viewer on its own copy. When the [changelog](skills/clny-configure/references/changelog.md) calls for a viewer update, run [clny-update-viewer](skills/clny-update-viewer/README.md) on each host from the updated suite. Use `$clny:clny-update-viewer` in Codex or `/clny:clny-update-viewer` in Claude Code. A phone that only opens the bookmark needs no install.

### Linked or copied development installs

Clone the release or review revision you intend to use:

```sh
git clone git@github.com:jeffdeville/clny-skills.git
cd clny-skills
```

From this checkout, link each skill into the desired personal skill directory. These commands are for macOS/Linux. They refuse to replace existing destinations; resolve a collision explicitly rather than overwriting it.

Codex:

```sh
mkdir -p "$HOME/.agents/skills"
for skill in "$PWD"/skills/clny-*; do
  target="$HOME/.agents/skills/$(basename "$skill")"
  if [ -e "$target" ] || [ -L "$target" ]; then
    printf 'Already exists; leaving unchanged: %s\n' "$target"
  else
    ln -s "$skill" "$target"
  fi
done
```

Claude Code:

```sh
mkdir -p "$HOME/.claude/skills"
for skill in "$PWD"/skills/clny-*; do
  target="$HOME/.claude/skills/$(basename "$skill")"
  if [ -e "$target" ] || [ -L "$target" ]; then
    printf 'Already exists; leaving unchanged: %s\n' "$target"
  else
    ln -s "$skill" "$target"
  fi
done
```

Alternatively copy every directory under `skills/` and refresh the copies after updates. Restart the client and verify all eleven skill names appear, including `clny-discuss-work` and `clny-update-viewer`. In Codex invoke `$clny-find-requirements`. In Claude Code invoke `/clny-find-requirements`. Automatic selection is also allowed.

For project-scoped use, copy all eleven directories into `.agents/skills/` for Codex or `.claude/skills/` for Claude Code, following your repository's policy. Avoid duplicate installations of the same names.

For linked upgrades, rerun the link loop to pick up missing directories, including `skills/clny-update-viewer`, `skills/clny-discuss-work`, `skills/clny-evaluate-strategies`, `skills/clny-deliver-outcome` and `skills/clny-write-for-humans`. When upgrading from 0.8.x, also link the new `skills/clny-implement-change` directory into each client’s skill root alongside its siblings.

To update a linked installation, run `git pull --ff-only` in this checkout and start a fresh client session. Keep the checkout at the same location or recreate its links. Each computer has its own clone and installation; no private tickets, credentials, or machine settings belong in this repo.

Three skills were renamed on 2026-11-19: `clny-revise-guidance` is now `clny-configure`, `clny-interview-owner` is now `clny-plan-requirements`, and `clny-find-requirements` was `clny-infer-intent`. Remove links to the old names and link the new directories.

This package supersedes the responsibilities of `delivery-product`, `delivery-plan`, and `delivery-guidance`. It does not automatically delete existing installations. After validating the new suite, remove the old copies from discovery to avoid overlapping triggers; retain history in version control rather than keeping compatibility skills.

Official installation references: [Codex skills](https://learn.chatgpt.com/docs/build-skills), [Claude Code skills](https://code.claude.com/docs/en/skills).

## Development and evaluation

Start with [the project engineering map](docs/engineering/README.md) and [CONTRIBUTING.md](CONTRIBUTING.md). This is an initial draft, not a claim of behavioral reliability across clients. The [verification guide](evals/README.md) identifies the checks we maintain and the failures they exposed.

The [merger plan](docs/plans/merge-colony-plugins.md) and [source inventory](docs/plans/colony-workflow-inventory.md) record which Colony responsibilities moved into CLNY, what remains project-owned and which integrations have been rehearsed.

During project setup, configure [selects guidance and identifies uncovered responsibilities](skills/clny-configure/references/component-coverage.md) and [sets up local read tracing](skills/clny-configure/references/guidance-tracing.md). The editing and review workflows then use the project's selected components without a separate tracing invocation.
