---
name: clny-write-pr-description
description: Draft, rewrite or refresh a pull request description for reviewers from the current diff, repository template and verification evidence. Use directly on an existing PR or during an implementation handoff.
metadata:
  version: "0.10.9"
  status: draft
---

# Write a pull request description

**Where this fits.** Invoke on demand or during step 4 of the change workflow, before independent review. Return the Markdown body to the caller. Publish it only when the request authorizes updating the PR.

On a configured project, compare its charter marker with the installed suite using the [shared version procedure](../clny-configure/references/changelog.md#when-versions-differ). Reuse a current check from the calling loop.

Read the target repository’s PR template, current base-to-head diff, existing body, decisions and verification results. Preserve ticket automation, compatibility requirements, dependencies and rollout limits. Rebuild the explanation around the current behavior. Distinguish proposed checks from observed results.

Write for the person deciding whether to merge. Lead with one sentence saying what someone can now do and why it matters. Aim for a first screen that stands on its own. Use the project's PR template when it has one.

| What the reviewer needs to see | What to show |
| --- | --- |
| A visible interaction changed | A cropped before/after screenshot with a caption naming the difference |
| A request, decision or retry takes a new path | A short labeled arrow sequence or Mermaid diagram showing who does what |
| Results vary by case | A small before/after or case/result table with meaningful values |

Choose the smallest visual that explains the change. A one-line example can carry a tiny PR. Check the rendered body and give images descriptive alt text. Use synthetic or redacted examples.

Give the observed result of the check that matters. State any limit that affects the merge decision. For a slice, link the parent and name what remains and who takes the next step. Link detailed evidence, design history or rollout instructions where needed. Cut file inventories, empty headings and prose that repeats the visual.

## Follow in code

Immediately below each PR diagram, add a **Follow in code** row of ordinary Markdown links. Link each key decision to the smallest code or test line range that explains it. Label the link with the reviewer’s question or the decision shown in the diagram. For example, “When does an empty draft get restored?” should land on the restore condition or the test assertion that demonstrates it. Routine transitions need no link.

Pin each target to the full commit SHA at the current PR head. After a push or rebase, refresh the SHA and line ranges and open each target to check that it still answers its label. Keep the row readable outside the diagram so reviewers can open destinations alongside the PR.

## Link issues and pull requests by title


Every time the description mentions a GitHub issue or pull request, link directly to the item and include its current title in the visible link text. Look up the title and URL on GitHub before publishing. Use the same rule for parent issues, dependencies, earlier PRs and follow-up work, including references in tables and checklists. For another repository, include its owner and name alongside the number.

For example, [Issue #9 — Verify an author's guidance trace during independent review of a real feature](https://github.com/jeffdeville/clny-skills/issues/9) gives the reviewer the verification goal. [PR #7 — Merge Colony guidance into CLNY with project-selected guides and portable planning](https://github.com/jeffdeville/clny-skills/pull/7) identifies the change that delivered it.

If the project uses a GitHub closing keyword, keep its automation syntax and put the titled link beside it. In the rendered preview, check that each reference tells the reader what they will open.

## Give the reviewer a reading order

Add a **Review order** to the PR body. Start with the changed file that makes the purpose easiest to see. That might be an acceptance test, a public interface, or a user-facing entry point. Then follow one concrete behavior through the files that implement it. Put supporting wiring and mechanical changes last, grouping them when one explanation covers them.

Use a short numbered list. At each stop, link the file in the diff and say what to look for there. For a one-file PR, a single linked sentence is enough. For an open GitHub PR, copy each file’s link from Files changed (`pull/NUMBER/files#diff-…`). Before a PR exists, link the corresponding base-to-head comparison. Recheck the route against the final diff after revisions.

## Before handoff

Check the preview, reading order, diagram targets and evidence against the same head. If the head moves before publication, refresh the affected text and links. When updating GitHub, read back the body and head after the edit. Return the description, reviewed head and any verification limits to the calling workflow.

**Example PR body**

> Editors can now recover an unsent draft after closing the browser tab.
>
> Type → close tab → reopen in the same browser → **draft restored**
>
> **Follow in code** · `[When is the saved draft restored?](https://github.com/OWNER/REPO/blob/FULL_HEAD_SHA/src/editor.ts#L41-L48)` *(illustrative link syntax)*
>
> **Review order** *(illustrative paths)*
>
> 1. `tests/reopen-draft.spec.ts` — Read the close-and-reopen scenario to see what the editor should recover.
> 2. `src/editor.ts` — Follow a keystroke into storage and see when the editor reloads the draft.
> 3. `src/draft-store.ts` — Check how storage keys keep drafts for different documents separate.
>
> **Verified** in the browser test with a saved paragraph and an empty draft. Both reopened with the expected contents.
>
> **Next** — The editor team owns the remaining cross-device sync work.
