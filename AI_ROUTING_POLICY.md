# AI routing policy

An authenticated request belongs to an owned workspace and research job. A zero-call default budget prevents accidental inference. Requests persist with bounded input, selected owned evidence and an idempotency key; duplicate pending requests share the existing task.

Routing filters by selected/enabled models, consent, key ownership or explicitly allocated application capacity, current credential-bound discovery, fresh free-only approval, region, environment, capability and context fit. Paid, retired, trial-only and unknown-cost routes are rejected. Production also requires explicit production/commercial eligibility; NVIDIA development access cannot qualify for production.

Eligible routes are ordered by user priority/preferences, task capability/context requirements and observed reliability/latency. Simple tasks favor smaller fitting contexts; complex tasks require the appropriate capability. This is deterministic routing, not a learned quality score. Evidence is bounded, chunked and deduplicated before the context-fit check.

Fallback preserves the original capability and zero-cost requirements. At most three attempts per request and two attempts per route are admitted. Authentication, permission and billing failures are not blindly retried. Rate limits honor bounded Retry-After; failures produce persistent cooldowns and limited half-open probes. Waiting uses database timestamps rather than worker sleeps. Job cancellation, key revocation and consent withdrawal are rechecked before calls and publication.

The worker leases and fences tasks, stores actual stream chunks and records attempts before HTTP. Crashed or ambiguous attempts retain their reservation. Partial output is a draft; malformed or unsupported outputs are not published as successful results. Deadlines, quotas and missing eligible routes yield explicit unavailable/failed states while the uploaded-source research remains accessible.

Outputs remain private AI task results, with validated evidence UUIDs and uncertainty requirements. They are not automatically promoted into factual reports or graph entities. Citation integrity is not a truth guarantee. No crawling, social integration or autonomous deep research is implemented.
