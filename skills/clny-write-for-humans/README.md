# Write for humans

Use `clny-write-for-humans` on a draft, a published page or a pile of notes. Tell Colony who will read the result and what they need to decide. Other Colony workflows use this same check before presenting their work.

> Rewrite this investigation for the person deciding whether to ship. Keep the reproduction steps available to the next engineer. Return a draft only.

```mermaid
flowchart TD
    A[Identify the reader and decision] --> B[Check what actually happened]
    B --> C[Explain the result with an example]
    C --> D{Clear without following links?}
    D -->|No| C
    D -->|Yes| E[Check details against the evidence]
    E --> G[Check disclosure for both audiences]
    G --> F[Return to the requested task]
```

## Example issue update

**Keep the library search trial open.** Readers could find a newly added book in a small catalog. After importing 8,000 more books, the title vanished from search even though its saved page still opened. The search team will check which books reached the index before recommending a release.

| Same title | Direct page | Search |
| --- | --- | --- |
| Before import | Opened | Found |
| After import | Opened | Missing |

<details>
<summary>Agent handoff for this fictional example</summary>

Criterion C2 remains open. Reproduce with catalog fixture B and book ID 734. Compare the stored and indexed IDs after import. Recheck C2 with a fresh search before closing the parent.

</details>

A collapsed section has the same readers as the main text. Report an approved conclusion such as “The reviewer could not verify which guide the author read.” Keep private traces out of the update.

For a README, keep the user's steps in the README and the editor's instructions in AGENTS. For an issue or PR, keep the readable account above any handoff. A request for clearer wording alone leaves the original record unchanged.

[Writing instructions](SKILL.md) · [Pull request review order](../clny-implement-change/references/pr-descriptions.md#give-the-reviewer-a-reading-order)
