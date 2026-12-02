# Write a pull request description

Write for the person deciding whether to merge. Lead with one sentence saying what someone can now do and why it matters. Aim for a first screen that stands on its own. Use the project's PR template when it has one.

| What the reviewer needs to see | What to show |
| --- | --- |
| A visible interaction changed | A cropped before/after screenshot with a caption naming the difference |
| A request, decision or retry takes a new path | A short labeled arrow sequence or Mermaid diagram showing who does what |
| Results vary by case | A small before/after or case/result table with meaningful values |

Choose the smallest visual that explains the change. A one-line example can carry a tiny PR. Check the rendered body and give images descriptive alt text. Use synthetic or redacted examples.

Give the observed result of the check that matters. State any limit that affects the merge decision. For a slice, link the parent and name what remains and who takes the next step. Link detailed evidence, design history or rollout instructions where needed. Cut file inventories, empty headings and prose that repeats the visual.

**Example PR body**

> Editors can now recover an unsent draft after closing the browser tab.
>
> Type → close tab → reopen in the same browser → **draft restored**
>
> **Verified** in the browser test with a saved paragraph and an empty draft. Both reopened with the expected contents.
>
> **Next** — Sync across devices remains open in parent issue #42. The editor team owns that slice.
