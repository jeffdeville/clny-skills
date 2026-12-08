# Architecture and boundaries

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Apply when a change affects responsibility, data ownership, a public interface, trust, release order or recovery. Trace one real consumer through the boundary and name who can authorize the operation, own its state and expose its result. For a consequential change, compare the smallest complete solution with the strongest existing alternative. Consider detection, rollback, recovery of existing state and maintenance cost. Keep a local pure operation when its behavior needs no independently managed lifecycle.

When a caller changes, ask what it can now decide, change or disclose through an existing dependency. Compare one caller before and after, even when exports and dependency counts stay the same. For example, a reporting client that gains approval power through its existing account interface changes who owns that decision.

Test the dangerous order of events, such as a write succeeding immediately before a reply is lost. Establish which effects can repeat and which party decides what has committed. Treat a new database, queue, service or deployment as a project decision with an owner and a verification route. Use the [messaging guide](../messaging/guide.md) for a delivery boundary.

## Assign responsibility

Justify each new or changed boundary by the decision or resource its owner controls today. A single caller can own a rule specific to its work. Before copying an existing implementation for another consumer, distinguish shared decisions from choices specific to the first consumer. Explain which parts to reuse, move or keep separate and why. Keeping the implementations separate is a valid outcome.

## Describe a source module

In each added or modified hand-written source module, state its responsibility in one sentence of at most 200 characters, using the language’s normal module or file documentation. Keep an accurate existing statement. The limit applies to the responsibility sentence alone. Test modules are exempt.

Read the statements for the changed modules together and check them against the code. Include an adjacent owner when a changed module appears to duplicate its decision. Two modules may use the same information: one can report availability while the other decides what runs next. Flag unclear ownership, competing decision makers and statements that omit work the module actually owns.

## Ground an architectural decision in its rationale

Give each decision one authoritative home at the narrowest scope shared by the people who rely on it. Keep a local choice and its rationale in the owning guide. Use a separate ADR when several owners need the same tradeoff or losing its reasoning would make a reversal costly. If choices in one record can change independently, place each with its owner. From other affected guides, tell contributors when to consult that home and link to it.

Identify who depends on the outcome, what could go wrong for them and which source supports that reason. Test the proposed constraint against a simpler implementation. For example, a buyer retrieving another buyer's ticket establishes a need to check ownership before disclosure. If only the desk service reads storage, the incident alone gives no reason to mandate a separate database per buyer.

Record the chosen design, its drawback, and which alternatives a future implementer may still choose. Preserve an explicit owner choice even when its original rationale is missing. Distinguish a present-day justification from evidence available at adoption. Include a reconsideration condition when a concrete change in a premise would change the decision. Otherwise the rationale is sufficient.

Trace applicable accepted decisions from the owning guide. When evidence warrants replacement, link the successor in both directions and reconcile current component documentation. Use the project's chosen homes for rationale, current behavior and work status. Check that a human can locate what changed and an editor can locate its constraints without duplicating diagrams.

Exercise a premortem for expensive or irreversible choices. Walk an interrupted deploy, an old reader of new data, a dependency timeout and a duplicated command where relevant. Name the owner who could detect each failure, what existing signal they would see and how they could recover. Use an existing local signal for a small tool when it answers the operational question. A hosted analytics product and a new data flow each require their own project decision.
