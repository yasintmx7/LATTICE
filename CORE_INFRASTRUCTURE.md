# Phase 3 core infrastructure

Implemented 2026-12-08 on `backend`. The application is locally verified; no cloud account, deployment, paid inference or public collection was activated. Production Supabase Auth and private Storage adapters are implemented but await credentials and a hosted smoke test. The user approved the local-only email/password adapter for development.

## Boundaries

| Subsystem | Implementation / replacement boundary |
| --- | --- |
| Frontend | `apps/web`, approved Next.js shell; TanStack Query handles server state, retries and reconnects |
| API | `services/api/src/lattice/app.py`, short versioned HTTP operations and OpenAPI |
| Identity | `auth.py`, server-mediated Supabase email/password + encrypted refresh tokens; local scrypt adapter prohibited in production |
| Persistence | `models.py`, `db.py`, PostgreSQL async SQLAlchemy and frozen Alembic migrations |
| Orchestration | `workflows.py`, durable stage transactions, leases, fencing, bounded retry/backoff and terminal state |
| Connectors | `connectors.py`, context-bound factories and capability registry; only owned uploads registered |
| Evidence | `evidence.py`, strict normalized records, content hashes, source versions and original references |
| Providers | `providers.py`, model/capability interface and empty registry; no inference implementation |
| Storage | `storage.py`, private local development or server-only Supabase adapter; `retention.py` cleanup |
| Contracts | `packages/contracts/openapi.json`, generated `apps/web/src/lib/generated-api.d.ts` |
| Entity extraction / analytics | Persistence and read APIs exist; inference, geographic claims and production graphs are explicitly unavailable |
| Tests | Real isolated PostgreSQL API tests, Vitest components, Playwright Chromium workflow |

Requests create investigations, jobs, initial events, audit entries and dispatch markers atomically. A separate bounded CLI invocation or authenticated worker HTTP invocation claims durable jobs. No browser timer advances research; polling reads committed events. The dispatch outbox records outstanding work; the database queue is authoritative, so no external message publication is necessary in this phase.

Production stores no research files on instance disk. Local database binaries and files are development tools only. Hosted invocation can use Supabase Cron + pg_net and Vault, with the reviewed SQL in `deploy/supabase-worker.sql`. It remains manually unconfigured. Shutdown or quota exhaustion delays work; it never produces successful simulated results.

## Decisions against the references

All sixteen requested repository pages and relevant official documentation were inspected. No reference repository was vendored or copied. Lockfiles pin installed releases; inventories record hashes/licenses, rather than treating the latest repository branch as an installed revision.

| Repository | Decision and license assessment |
| --- | --- |
| [Next.js](https://github.com/vercel/next.js) | Retain approved frontend, static export and local fonts; MIT |
| [FastAPI](https://github.com/fastapi/fastapi) | Selected async API, validation and generated OpenAPI; MIT |
| [Supabase](https://github.com/supabase/supabase) | Production managed PostgreSQL, Auth and private Storage; Apache-2.0 top-level, component/service terms separate |
| [Pydantic](https://github.com/pydantic/pydantic) | Strict request/evidence/response contracts; MIT |
| [SQLAlchemy](https://github.com/sqlalchemy/sqlalchemy) | Async sessions and transaction boundaries; MIT |
| [Alembic](https://github.com/sqlalchemy/alembic) | Explicit migration chain and destructive downgrade guard; MIT |
| [TanStack Query](https://github.com/TanStack/query) | Selected cache/reconnect layer; MIT |
| [Zustand](https://github.com/pmndrs/zustand) | Not installed; React state already owns visual controls, avoiding a second server cache; MIT |
| [Inngest](https://github.com/inngest/inngest) | Evaluated durable steps, deferred hosted dependency. SDKs Apache-2.0; server/CLI SSPL with delayed Apache publication, not blanket permissive licensing |
| [Trigger.dev](https://github.com/triggerdotdev/trigger.dev) | Evaluated managed compute, deferred extra runtime/account; Apache-2.0 repository, hosted credits separate |
| [pgvector](https://github.com/pgvector/pgvector) | Deferred: no embedding provider or measured semantic-search requirement; PostgreSQL license; GIN full-text indexes installed instead |
| [HTTPX](https://github.com/encode/httpx) | Selected fixed-origin Supabase requests, finite timeouts, no redirects or ambient proxies; BSD-3-Clause |
| [Tenacity](https://github.com/jd/tenacity) | Deferred: persisted retries survive process death, in-memory decorators do not; Apache-2.0 |
| [Playwright](https://github.com/microsoft/playwright) | Real browser acceptance tests; Apache-2.0 |
| [pytest](https://github.com/pytest-dev/pytest) | Backend unit/integration tests with isolated fixtures; MIT |
| [OpenTelemetry Python](https://github.com/open-telemetry/opentelemetry-python) | API arrives transitively through current FastAPI. No collector/exporter or source-content capture enabled; Apache-2.0 |

Runtime dependencies are permissively licensed with retained upstream notices; the inventory identifies transitive exceptions such as certifi's MPL-2.0. No certifi code is modified. Distribution must retain package notices. `artifacts/python-sbom.json` is a custom inventory; `artifacts/web-sbom.cdx.json` is CycloneDX. Windows PostgreSQL 17.12 binaries come from the pinned embedded-postgres packaging release; its beta packaging label does not imply a beta production database, and it is never shipped in the API image.

## Security and practical scope

Opaque HttpOnly sessions, origin/client-header checks, CSRF HMAC, exact CORS allowlists and persisted rate buckets protect control operations. Public tenant tables force RLS; user identity is transaction-local and derived from the verified session. Composite tenant foreign keys reject mixed-workspace relationships. Private session/identity/credential tables have no application-user grants. Worker/auth roles are trusted server boundaries, never browser roles. The runtime login is restricted and is not an administrator.

Credentials are AES-GCM encrypted with session-specific associated data and a versioned envelope. The key is environment-managed; rotating it invalidates existing encrypted sessions, requiring sign-in. Future provider credential storage is private but has no entry/read/call API yet. Requests and errors never log passwords, cookie values, token values, raw source content or signed download query strings. Test diagnostics print exception type and frame names only.

URL inputs are syntactically validated against local/private/ambiguous targets. A DNS helper rejects any non-public resolved address. No arbitrary URL fetch is enabled: a future connector must add a pinned-address transport, validate every redirect, isolate egress and pass contract tests before activation. DNS validation alone is not claimed to prevent rebinding. Uploaded content is data only; it cannot execute tools or override instructions. PDF/image files are signature-checked opaque attachments, not decoded, rendered or analyzed.

The authenticated application defaults to real empty state. `/demo/` retains the approved labeled fictional interface and exports; no demo fixture is inserted into the database. Public internet collection, AI synthesis, OCR, entity extraction, monitoring and collection membership editing remain visibly unavailable. The Phase 3 report is an evidence manifest, not an intelligence conclusion.

See [environment setup](ENVIRONMENT_SETUP.md), [lifecycle](RESEARCH_JOB_LIFECYCLE.md), [free-tier assessment](FREE_TIER_FEASIBILITY.md) and [verification](TEST_REPORT.md).

## Phase 4 update - 2026-12-08

The optional AI gateway is implemented. See AI_ARCHITECTURE.md, AI_PROVIDER_SETUP.md, AI_SECURITY.md and AI_EVALUATION_REPORT.md for current behavior. Current schema: 33 tables, migration head 0006_ai_quota. Authenticated /v1/ai routes cover providers/credentials/configuration, metadata tests, job budgets, requests/events/cancellation, bounded tools and usage. Generated OpenAPI is authoritative. Earlier empty-AI and 27-table statements describe historical Phase 3. No live inference is verified.
