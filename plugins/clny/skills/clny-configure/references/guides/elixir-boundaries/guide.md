# Elixir context and data boundaries

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Trace a changed call or query to the context that owns its business decision and data. Identify the narrow exported contract and compare actual callers with it. Inspect cross-context transactions and queries for hidden coupling, including reads of another context's tables. A typed import can make an intentional dependency easier to follow.

For an adopted Boundary, xref, vocabulary check or surface ratchet, compare changed exports and edges with the previous result and explain each material addition. Record a cycle or table-access exception next to its rationale and removal condition. Exercise the owning public operation. Tool selection and installation stay with the project. [Elixir assets](../elixir/guide.md)

Inspect which context controls schema changes and which callers rely on its fields, names or execution order. If two consumers agree only through positional values or internal table knowledge, name the shared contract or return it to the owner. Test one boundary violation against an adopted structural check before calling it enforced. Track existing tolerated edges separately from new edges introduced by the change.
