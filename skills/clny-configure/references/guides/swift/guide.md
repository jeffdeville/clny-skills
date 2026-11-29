# Swift contracts and persistence

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

For a changed API, inspect its actual caller and the actor or task responsible for mutable state. Explain actor isolation at the interface that requires it. With async throws, distinguish cancellation before a request from cancellation after remote acceptance. Exercise a replay or relaunch where an ambiguous reply would affect user-visible state.

For a persisted Codable value, identify how previously written records decode. Check absence, explicit null and schema evolution where they have different meaning. Reopen an actual prior-format fixture and inspect the value the caller sees. A private transient view model seldom needs a migration contract. Follow the project's deployment target and existing persistence and concurrency choices.

State which behavior was observed on a simulator, which requires a provisioned device, and who owns permissions. Device capability, storage accessibility class and service provider belong in the local engineering guide. Changes that affect consumers in another language should also follow that scope's adopted guidance.
