# Write a pull request description

Apply [Write for humans](../../clny-write-for-humans/SKILL.md) to the PR. Lead with what someone can do and why it matters. Show the decisive check and any remaining merge risk. Keep the review route with the human account, ahead of any agent handoff. Cut file inventories and empty headings.

## Follow in code

Immediately below each PR diagram, add a **Follow in code** row of ordinary Markdown links. Link each key decision to the smallest code or test line range that explains it. Label the link with the reviewer’s question or the decision shown in the diagram. For example, “When does an empty draft get restored?” should land on the restore condition or the test assertion that demonstrates it. Routine transitions need no link.

Pin each target to the full commit SHA at the current PR head. After a push or rebase, refresh the SHA and line ranges and open each target to check that it still answers its label. Keep the row readable outside the diagram so reviewers can open destinations alongside the PR.

## Link issues and pull requests by title


Use the [shared title and link rules](../../clny-write-for-humans/SKILL.md#link-issues-and-pull-requests-by-title) throughout the description, including parent, dependency and follow-up links.

## Give the reviewer a reading order

Add a **Review order** to the PR body. Start with the changed file that makes the purpose easiest to see. That might be an acceptance test, a public interface, or a user-facing entry point. Then follow one concrete behavior through the files that implement it. Put supporting wiring and mechanical changes last, grouping them when one explanation covers them.

Use a short numbered list. At each stop, link the file in the diff and say what to look for there. For a one-file PR, a single linked sentence is enough. Recheck the route against the final diff after revisions.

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
