# Ship a project migration

Add one Markdown file named `MAJOR.MINOR.PATCH-descriptive-slug.md`. Use the release that introduced the obligation. Keep published names stable. Within one release the selector orders entries by slug. This README is the only non-entry in the directory.

Entries apply on upgrades crossing their version. To include an entry on first configuration, put this header at the start of its file:

```yaml
---
first_setup: true
---
```

Omit the header for upgrade-only work. If used, the header accepts only the single boolean field above or `first_setup: false`.

Describe how to recognize applicable project state, perform the authorized work and verify its outcome. Link an existing procedure relative to the entry where appropriate. Explain how to recognize effects that already landed during an interrupted run and when a decision must go back to the owner. The version marker stays at its previous value throughout the pass. Release notes can use the same verified result as acceptance evidence.

Use the [Configure workflow](../SKILL.md) to run published entries. Place synthetic migrations used for testing in disposable copies.
