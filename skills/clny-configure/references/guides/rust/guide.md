# Rust boundaries and resources

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Read public error and ownership contracts from a consuming crate. Reserve panics for invariants the implementation controls. Give recoverable failures useful variants or context. Use a newtype, enum or borrowing relationship when it prevents a concrete invalid state; prefer simple ownership when a lifetime abstraction adds no value.

Across async boundaries, check cancellation safety, task ownership and Send requirements. For unsafe code state the precise invariant at the unsafe block and show how every safe caller preserves it. Validate the actual feature combinations and compiler versions supported by the workspace. Run existing formatting, clippy, tests and doctests as configured. Adopt additional supply-chain or benchmark tooling through project decisions.

For a library consumed by other crates, evaluate whether a new enum variant, trait method or error type breaks downstream matches and implementations. Prefer a typed recoverable error when callers branch on it; application wiring can add operational context. Check whether holding a guard across an await can deadlock or make a spawned future non-Send. If optimizing an allocation or clone, measure the representative path before adding shared ownership or unsafe code. Coordinate workspace lint inheritance, MSRV, feature flags and lockfile behavior with supported consumers.
