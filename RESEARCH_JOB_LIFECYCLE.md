# Durable research lifecycle

`POST /v1/investigations` validates all inputs and file ownership, then atomically persists the investigation, queued job, event sequence 1, dispatch marker and audit record. `Idempotency-Key` is required (8–100 characters), scoped to workspace. Reuse with the same title/request returns the existing job; changed input returns 409. A transaction advisory lock prevents duplicate concurrent creation.

## State transitions

`queued → planning → searching → extracting → processing → analyzing → generating_report → completed | partially_completed`

`failed` and `cancelled` are terminal alternatives. The current owned-upload workflow intentionally ends `partially_completed`: synthesis/public collection is absent. No completed state implies that source content is true. A queued job's `stage` points to planning; after each committed checkpoint `stage` points to the next stage, while `status` identifies the most recently executed stage. The final event identifies the generating-report stage and terminal status.

1. Planning records available connectors and missing capabilities.
2. Search calls registered connector factories with trusted workspace context, selected platforms, bounded result count and source restrictions. Upload search uses PostgreSQL full-text search, or explicitly selected owned file IDs.
3. Extraction validates normalized EvidenceRecord hashes and provenance, persists source versions, search results and exact full-content citation offsets. Unsupported extraction creates a limitation/event rather than content.
4. Processing records deterministic hash/provenance handling.
5. Analysis records explicit absence of AI/entity extraction.
6. Report writes an evidence-ID manifest with limitations and null synthesis, then the terminal event, all in one transaction.

## Invocation, isolation and recovery

Run `python -m lattice.workflows` for up to ten ticks, then exit. `/internal/worker/tick` performs the same bounded batch and retention cleanup, guarded by a separate bearer secret. Neither is a permanently running worker. Production requires a managed scheduled invocation; the browser never invokes the worker. The supplied Supabase Cron script runs once per minute and is not installed automatically.

The HTTP batch stops starting stages after ten seconds, allowing at most one additional 25-second bounded stage. Cleanup uses the remaining time within a roughly 40-second invocation budget and reports `maintenance_pending` if interrupted; tombstones/object deletion are safely retried. This fits the supplied 50-second cron HTTP timeout and 60-second host configuration under normal database responsiveness. The CLI is separately bounded by stage count, not an always-running loop.

Claims serialize briefly through a PostgreSQL advisory transaction lock, honor the global concurrency limit (default two), skip row locks and ignore live leases. A UUID fencing token and 90-second lease are persisted before stage execution. A stage locks its job row, rechecks the token and commits output/checkpoint/events together. No connector stage may exceed 25 seconds or its remaining deadline; connector operations also have individual timeouts. API cancellation waits at most for the bounded stage, clears its token, sets terminal state and emits a real cancellation event. Work never proceeds after a terminal state.

Process death before stage commit rolls the stage back. Death after commit resumes the next checkpoint; expired claims can be reclaimed. A stale executor cannot commit against a newer fencing token. Unique source/content hashes, job/evidence pairs and event sequence constraints prevent duplicate stored results. The current connector has no external billable side effects. A future connector with uncertain external consumption needs durable per-operation reservations before it may be enabled.

Unexpected stage failures roll back their outputs and persist a generic `STAGE_FAILED`, increment attempts and schedule exponential delays of 2, 4… seconds, bounded at 60. Three failures exhaust the default attempt budget. Controlled fail-once injection exists only behind a development/test setting prohibited in production; no public injection endpoint exists. A successful stage clears its transient error. Deadline expiry persists `DEADLINE_EXCEEDED`; retry may resume failed jobs with remaining attempts and a renewed bounded deadline. Cancelled and completed jobs cannot resume. To repeat completed research, create a new investigation with a new idempotency key.

Results committed in earlier stages remain accessible after later failure or cancellation. A failure during an extraction transaction does not publish half that transaction. Polling and reconnects do not restart jobs. The dispatch marker is a transactional work ledger, not an exactly-once delivery claim. Queue age/backlog must be monitored: the default 300-second deadline can expire while hosted execution is paused or overloaded.

Stage limits are suitable for the small upload connector. Browser crawling, large PDFs and long inference require a later isolated workflow design and cannot simply be plugged into this execution budget. No such workload is activated here.
