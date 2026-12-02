# Write a pull request description

Write for the person deciding whether to merge. Lead with one sentence saying what someone can now do and why it matters. Aim for a first screen that stands on its own. Use the project's PR template when it has one.

| What the reviewer needs to see | What to show |
| --- | --- |
| A visible interaction changed | A cropped before/after screenshot with a caption naming the difference |
| A request, decision or retry takes a new path | A short labeled arrow sequence or Mermaid diagram showing who does what |
| Results vary by case | A small before/after or case/result table with meaningful values |

Choose the smallest visual that explains the change. A one-line example can carry a tiny PR. Check the rendered body and give images descriptive alt text. Use synthetic or redacted examples.

Give the observed result of the check that matters. State any limit that affects the merge decision. For a slice, link the parent and name what remains and who takes the next step. Link detailed evidence, design history or rollout instructions where needed. Cut file inventories, empty headings and prose that repeats the visual.

## Give the reviewer a reading order

Add a **Review order** to the PR body. Start with the changed file that makes the purpose easiest to see. That might be an acceptance test, a public interface, or a user-facing entry point. Then follow one concrete behavior through the files that implement it. Put supporting wiring and mechanical changes last, grouping them when one explanation covers them.

Use a short numbered list. At each stop, link the file in the diff and say what to look for there. For a one-file PR, a single linked sentence is enough. Recheck the route against the final diff after revisions.

**Example PR body**

> Editors can now recover an unsent draft after closing the browser tab.
>
> Type → close tab → reopen in the same browser → **draft restored**
>
> **Review order** *(illustrative paths)*
>
> 1. `tests/reopen-draft.spec.ts` — Read the close-and-reopen scenario to see what the editor should recover.
> 2. `src/editor.ts` — Follow a keystroke into storage and see when the editor reloads the draft.
> 3. `src/draft-store.ts` — Check how storage keys keep drafts for different documents separate.
>
> **Verified** in the browser test with a saved paragraph and an empty draft. Both reopened with the expected contents.
>
> **Next** — Sync across devices remains open in parent issue #42. The editor team owns that slice.
