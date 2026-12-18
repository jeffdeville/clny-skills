---
name: clny-write-for-humans
description: >-
  Draft, rewrite or review material for people. Use on demand or before presenting a human-facing answer, issue, pull request, comment, README, research report, decision or handoff. Explain the outcome and its limits in plain language. Keep operational details recoverable.
metadata:
  version: "0.14.1"
  status: draft
---

# Write for humans

For a [delegated outcome](../clny-deliver-outcome/work-map.md), use the existing return. Write the reason, change, concrete example and remaining limit once. Explain how the mechanism works when it affects the reader’s understanding. Name each changed tool and both sides of each trade-off.

**Where this fits.** Shared writing step in every workflow, also usable on its own. Apply it directly whenever someone will read the result. Keep a small answer small. Do not start another delivery loop.

## Establish the facts

Identify the reader and what they need to decide or do. Read the request, current artifact and supporting evidence. Preserve the owner's scope, decision history, contrary results, uncertainty and project template. Distinguish observed behavior from a proposal or demonstration. If sources disagree, explain the conflict. Never invent evidence to smooth the story.

Stay within the requested mode. In review, report specific comprehension gaps and corrections. In drafting or rewriting, return usable copy. Only the calling workflow or user can authorize editing, publishing, contacting someone or changing status. Omit private material from both audiences, including hidden sections.

## Make the opening useful on its own

- Lead with the consequence for the reader. What can they do now, what changed or failed, and why does it matter? Name the next action and owner when work remains.
- Explain unfamiliar terms on first use. Walk through one realistic, safe example. For alternatives, compare what each actually does with the same input. Give units, counts, denominators and the limits that affect the decision. Identify any simulated or skipped step.
- Put the decisive evidence here. For a comparison use a small table, for a path a labeled diagram, for a visible change a captioned before/after image with alt text. A sentence can carry a small change. Use synthetic or redacted examples and descriptive alt text. State the takeaway in words and check the rendered visual when available.
- Use links for depth. Link directly to results rather than a directory where the reader must hunt for them. Label evidence by what it proves. Name a revision by the behavior it changed and put the hash in the destination or operational details. Explain the result before linking to a separate report.

## Link issues and pull requests by title

For GitHub references verify the current title and URL. Include the title in the visible link even in tables, name the repository for cross-project references and keep required automation syntax beside the descriptive link. If lookup is unavailable, give verified context and flag missing verification. Never leave a number or hash as the reader's only clue.

## Keep both audiences aligned

- **Issues and pull requests.** Put the human account first, including the result of child work, what remains unresolved for the parent and who owns it. Then put any agent handoff under a separate heading or collapsed details. Keep only identifiers, criteria, commands and automation markers permitted for that audience. For [guidance traces](../clny-configure/references/guidance-tracing.md#independent-review), share only the permitted conclusion or mark attribution unknown. Keep raw traces, session identities, phase times and private evidence local, including when writing a collapsed handoff. Preserve parseable blocks and keep machine directives in their required positions. For PRs apply the distinct code-link and reading-order checks in the [review route](../clny-implement-change/references/pr-descriptions.md).
- **Updates.** Refresh stale summaries when authorized. Keep dated history distinguishable from the current verdict. Preserve others' edits and follow [project write-back rules](../clny-configure/references/planning-records.md).
- **Repository guides.** Keep the [README and AGENTS entry points](../clny-configure/references/contract-and-rubric.md#readmemd-and-agentsmd) separate. Let a user perform and verify the normal operation from the README. Keep editing constraints and checks discoverable from AGENTS. Preserve precise agent instructions and structured formats.

## Read it cold

Hide links and agent details. Can a newcomer explain the result, evidence, risk and next decision without reading code? Repair any gap. Then check that the exact evidence and recovery instructions still agree with the human account. Remove duplication. If a check was unavailable, say which conclusion remains uncertain.
