# Architecture

## Implemented Phase 3 record

The approved interface now uses the core described in [CORE_INFRASTRUCTURE.md](CORE_INFRASTRUCTURE.md). FastAPI/SQLAlchemy/Alembic and PostgreSQL provide the implemented foundation; Supabase production adapters await hosted verification. TanStack Query supplies polling/recovery; a bounded database worker replaces a mandatory external workflow service. Only owned UTF-8 uploads execute. Providers, crawling, entity inference, analytics and monitoring remain deferred. The proposed architecture below remains the longer-term plan, not a claim that every subsystem exists.

Status: proposed, 2026-12-08. Decisions follow the [repository audit](REPOSITORY_AUDIT.md); none of its projects is merged or deployed.

## System boundary

```mermaid
flowchart LR
    U[Next.js workspace] --> A[FastAPI control API]
    U --> AU[Supabase Auth]
    A --> DB[(Postgres: RLS, evidence, jobs)]
    T[Managed scheduled trigger] --> A
    A --> W[Bounded job invocations]
    W --> DB
    W --> C[Connector adapters]
    W --> P[Inference policy gateway]
    C --> X[Permitted public APIs / RSS]
    C --> F[Isolated fetch / optional browser worker]
    F --> S[External websites]
    P --> L[Explicitly eligible free provider routes]
    W --> O[Private evidence/export storage]
```

Cloud Run is the conditional Python compute target. API invocations finish quickly. Deep research executes in bounded worker invocations with persisted checkpoints, independent of any user's browser. Next.js does not run the research loop. No FastAPI BackgroundTasks, untracked asyncio tasks, in-memory queue, process timer, local disk, or persistent websocket is relied upon for completion. PostgreSQL replaces Redis/Celery initially; introduce dedicated queue infrastructure only after measured need.

## Components and ownership

Proposed monorepo: `apps/web` (Next.js/TypeScript/Tailwind/shadcn/ui/Recharts); `services/api` (FastAPI/Pydantic); `services/worker` (shared Python domain package, executable job runner); `services/fetcher` (credential-free URL retrieval); `packages/contracts` (OpenAPI-generated client); `db/migrations`; `tests`; `docs`. Python 3.12 is the initial compatibility target; verify all chosen pinned wheels. No code scaffolding is created by this planning assignment.

| Component | Responsibility | Forbidden responsibility |
| --- | --- | --- |
| Control API | JWT validation, workspace authorization, budgets, job creation, source/report read APIs | Open proxy, arbitrary code execution, long research loops |
| Orchestrator | State machine, step graph, bounded planning, follow-ups and citation gate | Unbounded recursion or changing security policy from model output |
| Connector | Upstream authentication, capabilities, pagination, normalization, quotas | Inventing data or silently scraping when an API denies access |
| Fetcher | Approved HTTP retrieval/extraction with egress restrictions | Provider credentials, database superuser access, user-defined JS |
| Inference gateway | Eligibility, task selection, usage reservations, retries, cache | Guessing free pricing from a model name |
| Evidence service | Immutable source versions, passages, citations, report validation | Treating a generated URL as evidence |

## API contracts

`POST /v1/runs` accepts query (1–4000 characters), mode enum, selected connector operations, UTC date boundaries, language, budget overrides bounded by policy, and idempotency key. Return `202 {run_id,status,coverage,warnings}` after atomically creating the run and initial steps. Quick runs may complete within the request window, but retain the same durable representation.

`GET /v1/runs/{id}`, `/events?after=sequence`, `/sources`, `/reports/{version}` and `POST /v1/runs/{id}/cancel` enforce workspace membership. `GET /v1/connectors` exposes per-operation availability/testing reasons. `PUT/DELETE /v1/credentials/{provider}` writes/revokes secrets without returning them. `/v1/models` returns policy-filtered catalog entries; `/v1/usage` returns tenant-scoped aggregates. `POST /v1/monitors` validates the selected operations and bounded schedule. Export creation is an authorized job; download requires short-lived authorization.

Progress uses paginated event polling initially (2–5-second foreground interval with backoff). Add SSE as a convenience with sequence replay, never as a job-lifetime dependency. OpenAPI is the schema source; frontend enums and contracts are generated. Standard errors: `AUTH_REQUIRED`, `FORBIDDEN`, `UNSUPPORTED_OPERATION`, `ACCESS_APPROVAL_REQUIRED`, `QUOTA_EXHAUSTED`, `BUDGET_EXHAUSTED`, `SOURCE_BLOCKED`, `UPSTREAM_UNAVAILABLE`, with retryability and retry-after fields.

## Connector interface

Each adapter declares `id`, version, supported operations (`search`, `fetch`, `account_activity`, `metrics`, `poll`), timestamp/date semantics, pagination, credentials, privacy/retention rules, cost class, per-operation test evidence, and upstream host allowlist. Methods are asynchronous and accept a deadline, cancellation token, cursor, result cap and budget context. `health()` must use a non-inference metadata endpoint when possible.

Normalized result: connector/native ID, original/canonical URL, title, author/public account when necessary, language, published/updated/retrieved timestamps, snippet, optional content reference, metrics with units and observation time, pagination cursor, extraction state and restrictions. Keep provenance through normalization. A failed connector returns a typed error alongside successful connector results; it does not cancel the entire fan-out. Per-host semaphores and shared account quota buckets constrain concurrency.

## Durable execution and recovery

Run states: `queued → planning → searching → extracting → analyzing → writing → validating → completed`; alternative terminal states `partial`, `failed`, `cancelled`, with resumable `waiting_quota` and `waiting_capacity`. Steps have their own states and immutable input hashes. Set `next_attempt_at` rather than sleeping a worker for long backoff.

Claim due steps with a short transaction and `FOR UPDATE SKIP LOCKED`; issue a lease token/generation and expiry. Commit results only if the lease token still matches. Heartbeat during bounded work; an expired lease becomes claimable. Use unique `(run_id, stage, input_hash)` keys and deterministic content hashes. Exactly-once external inference is not promised: a crash after dispatch may consume quota without a recorded response. Reserve the full allowance, record an uncertain attempt, and do not release its quota reservation until reconciliation or conservative expiry.

Creation and dispatch use a transactional outbox; a dispatcher marks delivery only after the managed invocation is accepted. Duplicate deliveries are safe because worker claims are fenced. A scheduled reconciler retries outbox deliveries, recovers stale leases, detects stalled runs and expires abandoned reservations. Cancellation is checked before each outbound call and between streamed chunks; an in-flight vendor request may still finish and be counted.

Cloud Run Jobs can process a bounded number of due steps, then exit. A single job execution may handle a short run but checkpoints after every expensive boundary. API service identity may launch only the approved job template with job/run IDs, never arbitrary command/env overrides. A managed trigger periodically launches the dispatcher/reconciler. See deployment for billing and reduced-profile limits.

## Research pipeline

1. Validate intent and scope; keep original user query and selected sources immutable.
2. Produce a typed plan of questions, source choices and coverage targets. Validate the plan against budgets and selected capabilities. Without eligible inference, Quick Search uses the user query directly and Deep Research returns `waiting_quota` or an explicit unavailable state.
3. Generate targeted queries within plan bounds and execute connector searches concurrently.
4. Normalize and preserve discovery results; fetch only permitted approved URLs. Use static HTTP extraction first. Browser rendering is optional and isolated.
5. Canonicalize URLs conservatively (remove known tracking keys, preserve content-significant keys), deduplicate native IDs and content hashes, and cluster near-duplicates. Retain all provenance and syndicated relationships.
6. Rank using lexical relevance, known freshness and configurable source-quality signals. Proposed initial weights: 0.60 relevance, 0.20 freshness, 0.20 quality, normalized per query; missing dates are neutral with an uncertainty flag. Test relevance before adopting weights; rank is not factual confidence.
7. Extract evidence passages and proposed claims; preserve character offsets into immutable normalized text. For numeric observations preserve unit, period, currency, chain/block and methodology as relevant.
8. Identify unanswered plan questions and contradictory evidence. Allocate at most one initial follow-up round (4 queries); terminate on budget, cancellation, insufficient new evidence or completeness.
9. Cross-reference by independent publisher/origin groups. Distinguish corroborated, single-source, disputed and unsupported statements; absence of disagreement is not corroboration.
10. Generate a structured report using evidence IDs. Model-produced URLs never enter the citation registry automatically.
11. Validate evidence existence, tenancy, passage hashes, reference integrity and coverage for every factual sentence and derived datum. Remove or mark unsupported claims; fail/partial rather than publish an uncited final report.
12. Save an immutable version with evidence manifest, model/connector versions, prompt and policy hashes, coverage, gaps, usage and stop reason.

Citation validation has two layers: deterministic reference checks and semantic entailment review. An optional second eligible model can help flag unsupported paraphrases but cannot certify truth. Before release use human-reviewed benchmark claims and adversarial sources. Display source assertions versus calculated/inferred conclusions explicitly.

## Model routing and analytical workloads

Use a lightweight internal provider protocol over `httpx` initially. Add LiteLLM SDK only if provider-specific differences justify its dependency and security footprint; keep eligibility and spend enforcement outside it. This decision avoids a permanent gateway and preserves a compatible interface. See [provider matrix](AI_PROVIDER_MATRIX.md) for discovery, fallback and quota logic.

No mandatory vector database or embedding call: begin with PostgreSQL full-text retrieval and passage IDs. Add pgvector only after a retrieval benchmark shows benefit, with embedding model/version/dimension and separate indexes. spaCy is a deferred batch NLP adapter for evidence-backed entity mentions; do not run heavy models in frontend/serverless edge functions. Entity identity merging requires explicit identifiers or review; a name match is insufficient.

## Operational boundaries

Structured redacted logs and tenant/run/step traces; measure queue age, stage latency, error classes, provider quota waits, citation validation rate and storage headroom. Keep raw content out of logs. Persist diagnostics before terminal states. Validate restore, migration rollback and stalled-job recovery before a pilot; proposed service objectives are in the roadmap, not current guarantees. Scale workers only within shared provider/database limits. Restrict per-tenant admission to prevent one account exhausting the deployment's free allowance.


## Phase 2 interface authorization

The user's subsequent Phase 2 request authorizes the design documents and isolated frontend demonstration in apps/web. This interface phase does not complete the earlier roadmap's real Quick Search phase or authorize backend integrations, credential collection, cloud provisioning or paid services. See DESIGN_SYSTEM.md, UI_ARCHITECTURE.md and FRONTEND_VALIDATION.md for the interface scope and actual results. Backend architecture decisions and access gates remain pending design approval.

## Phase 4 update - 2026-12-08

The optional AI gateway is implemented. See AI_ARCHITECTURE.md, AI_PROVIDER_SETUP.md, AI_SECURITY.md and AI_EVALUATION_REPORT.md for current behavior. Current schema: 33 tables, migration head 0006_ai_quota. Authenticated /v1/ai routes cover providers/credentials/configuration, metadata tests, job budgets, requests/events/cancellation, bounded tools and usage. Generated OpenAPI is authoritative. Earlier empty-AI and 27-table statements describe historical Phase 3. No live inference is verified.
