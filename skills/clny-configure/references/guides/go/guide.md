# Go contracts and concurrency

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Keep a consumer-owned interface small and discover error semantics through real callers. Preserve errors.Is and errors.As behavior across wrapping. Pass context through blocking work and test cancellation at the boundary where the caller expects it. Give each goroutine a clear owner, shutdown signal and way to observe failure. Look for blocked senders after early returns.

Use the repository's Go version, module layout, formatting and test commands. Where concurrent state changes, exercise the affected path with the project's race-check setup. A simple synchronous library gains little from introducing concurrency or bespoke test doubles.

For package boundaries, identify the decision each package hides and the consumer of its exports. Keep command entry points thin. For a concurrency change, walk the early error path as well as normal completion. A channel works for handoff, a lock for shared state, and an error-propagating group for coordinated workers. Confirm launcher shutdown after cancellation and inspect what happens if a receiver leaves early.
