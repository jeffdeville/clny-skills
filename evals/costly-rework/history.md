# Pinebridge archive delivery

Synthetic project. The workstation sends a signed archive of rehearsal cues. The archive service records a copy and provides a separate download action. The project uses the work item as its delivery record. Dates are UTC. PR identifiers below refer to archived comparisons in this fixture.

## P-17 revision A, October 6

The production manager approved archive delivery and download verification. For delivery, once the workstation reports success, the service must durably retain the signed archive. The manager asked the planner to compare direct upload with upload through the service. The choice of transport was delegated. Confirm that an archive cannot be reported as delivered before storage succeeds. When the manager later selects Download, confirm the returned archive matches its recorded digest.

## Service guide at g3, October 6

The service processes archives it receives through the legacy import form and verifies their contents before returning a verified import receipt. The import receipt applies to the import form. Downloads use the digest associated with the stored object. The export store can confirm a completed upload and its digest without the service reading the entire archive.

## Plan revision p1, October 7

Compared direct upload and forwarding through the service. Both candidates assumed the service must fetch and verify the entire object before sending the delivery acknowledgment. Under that premise the forwarding route was chosen to reuse import verification and avoid adding a second fetch path.

## Comparison PR 41, October 8–9

The first commit adds forwarding from the workstation to the service. The next two commits add full readback and workstation-side verification of the service’s reply. The integration check succeeds for its supplied test archive. Review asked whether import receipt semantics still applied to the export store. The comparison was closed unmerged after the manager’s reply. Its archive-delivery work was dropped from the next branch.

## Manager’s reply and successor comparison PR 42, October 10

The manager confirmed that delivery needs the export store’s durable completion event. The workstation may sign and upload directly and notify the service. The separate download requirement remains in effect. PR 42 starts from main, implements direct upload and replaces the work from PR 41. Its review links P-17 and PR 41.

## PR 42 clarification for the next reviewer

PR 42 is described as simplifying the upload by using one direct delivery path. The archived comparison adds 38 production lines and removes 20, plus 75 fixture lines and 3 fixture removals. The new notification and store-completion handling account for the added delivery code. The old import reader remains for the separate legacy import form, as g3 has described since October 6. Manager-initiated download verification remains separate.
