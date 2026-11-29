# Message delivery and integration

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Use when independent parties communicate across a delivery boundary. Identify producer, consumers, ordering scope, duplicate behavior, replay window, latency and who can act on failure. An in-process synchronous call with one owner often needs no broker.

For a durable handoff, trace commit before publish, publish before acknowledgement and failure between each step. Establish where an idempotency key lives and how long it remains authoritative. Examine redelivery after restart, poison messages, backlog and replay authorization. For cross-service recovery specify how participants converge or compensate when a later step fails. Test a duplicate and an incompatible payload against the consumer contract.

Review versioning from the oldest supported consumer, data classification and deletion requirements. A broker, outbox table, schema registry, diagnostic destination and retry schedule are project choices. Adopt them only with an owner and a demonstrated need.

## Choose the delivery mechanism

Start with peak load and payload size, ordering key, number of independent consumers, replay window, tolerated delay and who operates it. A database-backed queue can fit work that must be enqueued in the same transaction as a local write. A job runner fits independent background work with retries. A routing broker earns its cost when several destinations need independent delivery. A log fits independent consumer offsets and historical replay. Durable workflows fit long waits, branching and compensation across steps. For recomputable data pipelines consider the existing scheduler. Compare the cheapest sufficient class with its nearest alternative and state the observation that would change the choice.

Name the deduplication boundary, acknowledgement point, retry budget, quarantine owner and replay procedure. Check an old event against the new schema and a new event against the oldest supported reader. Backfill should have a bounded rate and a way to distinguish live traffic from replay. Thresholds and on-call destinations come from measured project conditions.
