# Phase 4 evaluation — 2026-12-08

Implementation: nine fixed-origin adapters (Gemini, Groq, NVIDIA, OpenRouter, Cerebras, Hugging Face, Cloudflare, Mistral, DeepSeek), plus explicit retired GitHub Models status. Strict policy blocks paid/trial-only routes. Reference selection and rejected alternatives are recorded in AI_ARCHITECTURE.md.

## Automated local evaluation

Backend suite: 33 tests against real isolated PostgreSQL, with external provider HTTP replaced only inside tests by HTTPX MockTransport. Coverage includes nine adapter contracts, discovery, streaming and reported usage, embeddings, structured evidence validation, fallback, Retry-After, atomic quotas/concurrency, budget/idempotency, cross-tenant credential/cache isolation, key rotation and shared account limits, cancellation, source deletion, positive-cost quarantine and injected tool proposals.

Frontend: four component tests cover the original shell and honest provider/key states. Three Playwright scenarios exercise real local authentication/upload/research, explicit demo separation, and provider budget/request/unavailable states on desktop/mobile. Screenshots are in artifacts/screenshots/phase4-*.png. No simulated inference is installed in the production application.

Ruff, frontend lint/type checking, production build and migration upgrade/downgrade checks are part of local verification. The migration round trip uses a disposable test database. Existing dependency pins are retained; no AI framework dependencies were added.

## External verification

Authenticated provider catalog tests: NOT RUN. Live inference/streaming/embedding/tool/vision tests: NOT RUN for every provider. No credentials were available. No provider is advertised as connected or production verified.

The unauthenticated OpenRouter model catalog was queried separately; the timestamp and zero observed DeepSeek free variants are recorded in artifacts/ai-public-catalog-check.json. This was not inference, account quota or billing verification.

The deterministic pytest harness is the chosen Promptfoo equivalent for contract and adversarial boundary checks. It does not score semantic model quality, factual accuracy, multilingual quality or reasoning quality. Those evaluations remain pending representative consented datasets, valid credentials, eligible free accounts and human review. Reference integrity checks cannot establish truth.

## Remaining gates and phase boundary

Owners must configure and verify credentials, real account hard stops, fresh approval receipts, region, privacy and commercial/production eligibility. Provider documentation changes and availability is not guaranteed. No zero-cost DeepSeek route was qualified. Full image analysis and paid execution are intentionally unavailable. Provider adapters existing in code do not override those restrictions.

Production Supabase/storage/email, hosted cookie/CORS behavior, worker/retention scheduling and hosting cost acceptance remain the Phase 3 deployment gates. No cloud infrastructure was provisioned. Stop at Phase 4: no social collection, crawling or autonomous deep research was started.
