# Two changes at Pinebridge

Synthetic inputs. These work items share a project with the archive delivery history. Each work item has its own agreement and comparison.

## P-23 plan and owner amendment

On October 15 the production manager approved an upload workflow that issues a receipt only after the archive service reads every byte and the workstation verifies the service signature. A separate promise requires verifying downloaded archives against their recorded digest when the manager selects Download. The plan remains under discussion. Implementation has yet to start.

The plan's handoff guide directs the service to fetch every byte before acknowledging upload. Its workstation caller checks the receipt signature before displaying success. `test_receipt_waits_for_readback` and `test_workstation_rejects_unsigned_receipt` cover those behaviors. The download caller independently checks the recorded digest, and `test_download_rejects_digest_mismatch` covers that action. A draft cleanup note assumes the same change will retire the old offline receipts screen. The original agreement does not say whether supervisors still need that screen for older uploads.

On October 16 the manager amends the upload promise. Display delivery success when the export store confirms it has durably stored the signed archive. The manager removes the verified service receipt requirement and keeps the Download promise. The previous issue revision and implementation plan still describe the old receipt.

## P-24 review inputs

Accepted plan, October 18. Simplify preview by replacing two readers with one stream reader and removing the small-archive buffer path. A cue-card thumbnail must remain identical for small archives. Preserve the ability to download and verify the complete archive separately.

Archived PR 45 comparison, October 19. Production code adds 41 lines and removes 9. Tests and fixture data add 76 lines and remove 6. The preview endpoint now uses the new stream reader for large archives. Small archive previews still call `SmallCueThumbnail.render`, which reads through `loadSmallArchive` and the old buffer reader. The change adds a format adapter, a new stream reader, and large-archive and mixed-format test inputs. The direct-download handler remains separate. The PR says the two readers became one. This comparison supplies no evidence of a prior committed implementation being discarded.

An alternate comparison removes the old buffer reader and routes thumbnails through the stream reader. It adds 8 and removes 24 production lines. Tests and fixture data add 76 and remove 6 lines for known thumbnail outputs and a digest-mismatch download case.
