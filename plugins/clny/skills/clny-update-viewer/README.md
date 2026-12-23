# Update the hosted work map

> Use clny-update-viewer to update the viewer on this Mac and check my existing bookmark.

After updating Colony, run this on each Mac that hosts a private viewer. The login item keeps its own copy so it can keep running when a client clears its plugin cache. Updating it can briefly interrupt access. Your address, approved projects and journals stay in place.

For a read-only comparison, ask “Is the hosted viewer on this Mac up to date?” If you use a terminal session, keep its original command and run restrictions available.

```mermaid
flowchart TD
    A[Check the installed release and viewer] --> B{Update requested?}
    B -->|No| C[Report differences]
    B -->|Yes| D{Existing viewer?}
    D -->|Managed login item| E[Check identity and stage changed files]
    D -->|Foreground| F[Restart with the same approved settings]
    D -->|Absent or uncertain| G[Leave settings unchanged and explain]
    E --> H[Check job and original private URL]
    F --> I[Check the original private URL]
    H --> J[Compare an approved checkpoint on the phone]
    I --> J
```

For first setup or recovery, see the [phone viewer guide](../clny-deliver-outcome/mobile.md). [Workflow instructions](SKILL.md)
