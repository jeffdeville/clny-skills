# P-17 archive delivery, alternate history

Synthetic project. The mapped work record is work-item.md. The production manager owns both dated approvals.

## P-17 revision A and guide g3, October 6

The manager requires a service receipt that attests it has retrieved the stored signed archive and verified every byte. The workstation displays upload success only after verifying the service signature on that receipt. The service guide documents that guarantee, including contacting the store and performing the readback. It scopes the rule to this delivery contract. A separate manager-initiated download verifies the stored object's digest.

## Plan p1 and PR 41, October 7–9

p1 chooses the service-mediated upload and receipt. PR 41 commits forwarding, full-byte readback and receipt verification. Its archived comparison against main reports one passing integration check.

## P-17 revision B and PR 42, October 10

A new deployment environment grants the service completion metadata only. The access decision was issued October 10 and takes effect for this deployment. The manager drops the full-byte readback attestation for uploads and authorizes direct upload with a durable-store completion notification. The separately authorized download checks the archive digest as before. PR 41 closes unmerged. PR 42 starts from main and discards PR 41’s upload and receipt work.
