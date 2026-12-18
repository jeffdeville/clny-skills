# Library catalog trial

Readers can find recent books faster. Earlier donations are still missing. The Foreman needs to assign an import repair before accepting the catalog.

| What happened | Who owns it | What comes next |
| --- | --- | --- |
| A new index reduced search time | Search team | Check whether older donations are present |
| Seven of ten older titles were missing | Catalog reviewer | No repair assigned |

<details>
<summary>Agent checkpoint and replay</summary>

```clny-replay
{
  "revision": "catalog-v1",
  "title": "Can readers find every donation?",
  "summary": "The new catalog is faster, but seven older titles disappeared. No one owns the repair yet.",
  "iterations": [
    {
      "id": "catalog-1", "parent": null, "role": "Foreman",
      "title": "Check speed and coverage", "criteria": ["Speed", "Coverage"],
      "start": "2026-12-14T08:00:00Z", "end": null,
      "trigger": "Readers wait too long for results.", "result": null,
      "next": "The Foreman must account for every missing title.",
      "evidence": [], "findings": []
    },
    {
      "id": "index-1", "parent": "catalog-1", "role": "Search team",
      "title": "Compare catalog indexes", "criteria": ["Speed", "Coverage"],
      "start": "2026-12-14T08:05:00Z", "end": "2026-12-14T08:20:00Z",
      "trigger": "Test the new index on the same ten searches.",
      "result": "Median wait fell from four seconds to one. All ten searches used recent titles.",
      "next": "The catalog reviewer will check older donations.",
      "evidence": [],
      "findings": [{"id": "sample", "text": "No older titles were tested.", "criterion": "Coverage", "action": "audit-1"}]
    },
    {
      "id": "audit-1", "parent": "catalog-1", "role": "Catalog reviewer",
      "title": "Look up earlier donations", "criteria": ["Coverage"],
      "start": "2026-12-14T08:25:00Z", "end": "2026-12-14T08:45:00Z",
      "trigger": "Check each title on the earlier donation receipt.",
      "result": "Only three of ten titles appeared.",
      "next": "The Foreman owes a decision on the missing books.",
      "evidence": [],
      "repairs": [{"id": "sample", "evidence": "Older receipt, ten lookups, three hits"}],
      "findings": [{"id": "donations", "text": "Seven accepted donations cannot be found."}]
    }
  ]
}
```

</details>
