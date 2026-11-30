# Architecture and boundaries

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Apply when a change affects responsibility, data ownership, a public interface, trust, release order or recovery. Trace one real consumer through the boundary and name who can authorize the operation, own its state and expose its result. For a consequential change, compare the smallest complete solution with the strongest existing alternative. Consider detection, rollback, recovery of existing state and maintenance cost. Keep a local pure operation when its behavior needs no independently managed lifecycle.

When a caller changes, ask what it can now decide, change or disclose through an existing dependency. Compare one caller before and after, even when exports and dependency counts stay the same. For example, a reporting client that gains approval power through its existing account interface changes who owns that decision.

Test the dangerous order of events, such as a write succeeding immediately before a reply is lost. Establish which effects can repeat and which party decides what has committed. Treat a new database, queue, service or deployment as a project decision with an owner and a verification route. Use the [messaging guide](../messaging/guide.md) for a delivery boundary.

Trace applicable accepted decisions from the owning guide. A durable ADR should name the context, chosen design, drawback, alternative, evidence and reconsideration trigger. When evidence warrants replacement, link the successor in both directions and reconcile current component documentation. Use the project's chosen homes for rationale, current behavior and work status. Check that a human can locate what changed and an editor can locate its constraints without duplicating diagrams.

Exercise a premortem for expensive or irreversible choices. Walk an interrupted deploy, an old reader of new data, a dependency timeout and a duplicated command where relevant. Name the owner who could detect each failure, what existing signal they would see and how they could recover. Use an existing local signal for a small tool when it answers the operational question. A hosted analytics product and a new data flow each require their own project decision.
