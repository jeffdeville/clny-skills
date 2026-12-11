# Write a PR description

Use `clny-write-pr-description` when a reviewer needs a reading order, a visual explanation, or an accurate account of what was verified. Give it a PR or a base and head. An implementation loop can call it with the comparison and evidence already gathered.

```mermaid
flowchart LR
    Input[Current diff, template and evidence] --> Body[Draft the reviewer’s route]
    Body --> Verify[Check preview and code links at the head]
    Verify -->|Draft requested| Return[Return Markdown to caller]
    Verify -->|Update authorized| Publish[Update PR and verify published body]
```

[Authoring instructions and example](SKILL.md) · [Implementation handoff](../clny-implement-change/README.md) · [Independent review](../clny-review-changes/README.md)
