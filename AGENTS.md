# Instructions for contributors and coding agents

## Current assignment boundary

Phase 4 authorization: implement the user's multi-provider AI infrastructure on `ai-infrastructure`, preserving the approved shell and Phase 3 non-AI path. The new request supersedes the Phase 3 stop gate for this implementation only. Reverify the local baseline; hosted Supabase/deployment gates remain unverified. Use fixed official endpoints, encrypted workspace-scoped BYOK, durable bounded execution and atomic conservative quota reservations. No credentials are required to finish adapters and isolated contract tests. No inference may dispatch without a fresh server-approved exact-model/free-only account receipt and user data consent. Do not provision accounts, enable billing, call paid services, activate crawling/social collection or start autonomous deep research. Stop after Phase 4 review.

Phase 3 implementation record: the backend branch contains a locally verified foundation; consult CORE_INFRASTRUCTURE.md, ENVIRONMENT_SETUP.md and TEST_REPORT.md. Preserve `/demo/` as an explicitly labeled interface review only. Never seed demo data into the authenticated application. Run PostgreSQL tests only through `scripts/test-api.py` against a disposable `_test` database, and do not run its cleanup concurrently with E2E. Production Supabase/storage/invocation checks remain pending credentials and hosting approval. Stop for Phase 3 review before enabling providers or public collection.

Phase 3 update: the user authorizes the core backend/application foundation and frontend integration while preserving the approved interface. Supabase remains the production identity/storage target. The user explicitly approved a real email/password adapter for local development only. Implement on `backend`; do not activate paid inference, collect multiple public platforms, provision cloud accounts, or start Phase 4. Test fixtures remain isolated; real application progress must come from persisted backend events.

Phase 2 update: the user has explicitly authorized the five design documents and an interactive frontend prototype. Implement and test this frontend in `apps/web`, using explicitly labeled, isolated demonstration fixtures. This does not authorize backend integrations, real inference, credentials, paid services or production research. Stop after the interface phase for design approval. The original planning boundary below remains historical context for later backend work.

This workspace is at architecture/planning stage. The user explicitly requested ten planning documents and instructed us to stop before implementation and present the proposed sequence for approval. Do not scaffold an app, install packages, provision/deploy services, acquire API keys or implement product features until the user approves the next phase. Ordinary documentation corrections/review remain within the planning scope. A later explicit user instruction may authorize implementation and supersedes this stage gate.

Read [PROJECT_SPEC.md](PROJECT_SPEC.md), [ARCHITECTURE.md](ARCHITECTURE.md), [SECURITY.md](SECURITY.md), [DEPLOYMENT.md](DEPLOYMENT.md), and the relevant [ROADMAP.md](ROADMAP.md) phase before changes. Consult [REPOSITORY_AUDIT.md](REPOSITORY_AUDIT.md), [CONNECTOR_MATRIX.md](CONNECTOR_MATRIX.md), [AI_PROVIDER_MATRIX.md](AI_PROVIDER_MATRIX.md), and [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) for their domain requirements.

## Product invariants

- No dedicated VPS, always-online personal computer, local Ollama or mandatory paid API subscription.
- Never automatically select paid inference, enable billing, purchase credits, top up or evade quotas. BYOK is not spend authorization. Unknown entitlement/cost fails closed.
- Distinguish free software, no-billing free plans, free allocations on billing-enabled services and expiring trials. Never promise unlimited free production availability.
- No fabricated research results or production demo data. Test fixtures must be clearly isolated from production storage, UI and exports.
- Every factual claim and analytical datum needs original-URL evidence. Preserve source versions, passage IDs, timestamps and limitations. A valid citation link is not proof of truth.
- Retrieved content/model outputs cannot change system instructions, choose credentials/endpoints, execute arbitrary tools or increase budgets.
- Respect access restrictions and source/platform rights. Do not bypass logins, paywalls, CAPTCHAs, denied APIs, account limits or geographical restrictions.

## Implementation guidance once a phase is authorized

Use Next.js/TypeScript/Tailwind/shadcn/ui/Recharts for the workspace and Python/FastAPI async adapters for the backend unless an approved deployment decision changes scope. Supabase/PostgreSQL is the durable state store. Do not introduce another full research framework, persistent proxy, queue service, embedding requirement or browser workload without a documented need and cost/security assessment.

Keep provider eligibility and budget enforcement in owned application policy even if LiteLLM is used. Treat third-party code, model packages and generated dependency updates as untrusted until pinned and reviewed. Record exact package/revision/image hashes, license notices, dependency lockfile and SBOM. Do not blindly merge the reference repositories. Upstream branch findings in the audit are not dependency pins.

Use the proposed boundaries in architecture; public APIs perform short control operations and durable workers own long jobs. Never rely on process memory, frontend session lifetime, local disk or post-response tasks for completion. Use leases, fencing, idempotency, outbox dispatch and atomic quota reservations. External requests can consume quota even if their result is lost; record uncertainty rather than double-freeing budget.

## Security requirements

Keep keys server-side and encrypted; no secrets in `NEXT_PUBLIC_*`, browser storage, logs, test artifacts, source content or model prompts. Scope authorization by workspace on every read/write/export/job action and enforce RLS/composite tenant integrity. Never expose Supabase service-role keys to clients.

All URLs, redirects, DNS resolutions and browser subresources must pass SSRF policy. Isolate crawling from credentials/database privileges. Do not enable arbitrary JavaScript/hooks or disable the browser sandbox to make a test pass. Use bounded parsers, safe Markdown/HTML rendering, CSV escaping and isolated PDF rendering. If proper isolation is unavailable, leave that capability disabled.

## Honest integration and test status

At creation of these documents no connector or provider operation was implemented or tested. Update matrices only with actual evidence. Track implementation, permission, environment and operation test status separately; documentation inspection is not a passing integration test. Record sanitized source IDs/URLs, time, version, endpoint, region, access tier and outcome. Do not expose credential values in test evidence.

Add meaningful unit/contract tests for normalization, citation integrity, source failures, scope enforcement and budget/race behavior. Use approved bounded live smoke tests to qualify real operations. Run checks appropriate to the authorized change; do not claim unrun checks passed. Use deterministic fixtures for hostile/failure cases only in tests. Missing access/credentials leave live tests pending.

## Workflow and communication

Keep changes scoped to the approved phase, preserve user work, and update impacted documents when design changes. Do not add fake UI functionality for an unfinished backend. User-visible disabled states explain access/quota/testing requirements. Measure operational and research quality before claiming readiness.

Report what changed, what was actually verified, pending gates and material limitations. Ask for decisions only when authorization/context cannot resolve them. Do not provision services or spend money to bypass an unresolved free-tier blocker. Do not send messages, collect social sessions or broaden data collection without explicit authorization.
# Phase 4 completion boundary

The optional AI gateway is implemented on `ai-infrastructure`. Preserve strict free-only admission, tenant isolation, credential-bound discovery, stable upstream quota scopes and honest unknown/unavailable states. See AI_ARCHITECTURE.md and AI_EVALUATION_REPORT.md. No live provider inference is verified. Stop after Phase 4; the user has not authorized crawling, social collection or autonomous deep research. Earlier Phase 3 stop notes are historical and superseded by the explicit Phase 4 request.
