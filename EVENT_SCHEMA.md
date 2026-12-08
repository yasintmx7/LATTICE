# Research events

Committed events use the generated OpenAPI `EventView`: UUID `id`, `workspace_id`, `job_id`; monotonically increasing job-local `sequence`; `event_type`; JSON `payload`; server `created_at` and `updated_at` UTC timestamps. Events and the job sequence increment commit in the same transaction. Clients order by sequence, not clocks.

Every payload includes actual `status` and `stage`. Event-specific fields are additive and versioned through the `/v1` API. Payloads contain identifiers, safe titles, limitations and operational metadata; no credentials or raw extracted content. Content is retrieved through the authorized evidence API.

| Event | Actual trigger / extra fields |
| --- | --- |
| `research_queued` | Job transaction committed |
| `research_started` | Planning executed |
| `research_plan_created` | Operations and limitations computed |
| `connector_selected` | Connector identifier and actual availability |
| `search_started` | Registered connector search begins |
| `source_discovered` | Actual reference, title and connector returned |
| `source_extracted` | Persisted evidence ID and source ID |
| `evidence_processed` | Deterministic operation identifier |
| `partial_result_available` | Committed extracted evidence ID |
| `connector_failed` | Connector and safe error code, e.g. unavailable PDF extraction |
| `analysis_unavailable` | No integrated analysis capability |
| `retry_scheduled` | Actual attempt and retry timestamp |
| `retry_requested` | Authorized retry persisted |
| `research_failed` | Safe error code |
| `research_cancelled` | Actual terminal cancellation persisted |
| `research_completed` | Terminal status, actual evidence count and limitations |
| `entity_discovered` | Reserved contract event; never emitted until an actual extractor persists evidence-backed entities |

`GET /v1/jobs/{id}/events?after=0&limit=100` returns `{events, cursor, has_more}`. `after` is exclusive; limit is 1–200. Repeat safely, deduplicate on `(job_id, sequence)`, and continue until `has_more=false`. A cursor from another job does not grant access. RLS and the job ownership check precede every event read.

Polling was chosen over SSE and Supabase Realtime: it requires no persistent connection, replication configuration or Realtime quota, and survives static frontend hosting and request-limited Python hosts. The UI polls active work about every 1.5 seconds, recovers the bounded sequence history on reconnect, performs a final fetch on terminal transition and stops status polling. Poll frequency is transport refresh only; it never advances state. SSE can later wrap this durable cursor contract without changing orchestration. Query cache is memory-only and cleared on sign-out.
