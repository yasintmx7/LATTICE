# Phase 3 verification report

Verified locally on 2026-12-08, Windows, Python 3.12.8, Node 24.19.0, PostgreSQL 17.12. No cloud deployment or live Supabase account was available. Passing local checks do not certify hosted availability, third-party platform access or research quality.

## Backend and database

`python scripts/test-api.py -q`: **9 passed**. Tests use a separate `lattice_test` database, real asyncpg transactions and the nonsuperuser runtime login with explicit roles. Fixtures truncate account-derived rows between tests and remove known private test objects. They reject non-test database names and production/remote storage adapters.

| Test | Verified behavior |
| --- | --- |
| Validation/security unit checks | Private/ambiguous URLs rejected, zero-spend budgets enforced, spoofed signatures/invalid JSON rejected, CSV parsing, real scrypt verification, AES-GCM context separation |
| Auth/upload/lifecycle/isolation | Real signup/session, owned text upload/extraction, stored evidence hashes, terminal partial result, cursor recovery, cross-user job/evidence/file denial, saved investigation, signed download session binding, deletion and CSRF denial |
| Cancellation/retry/timeout/idempotency | Controlled stage rollback, persisted retry count/checkpoint, successful recovery, queued cancellation, expired deadline, authorized retry, matching-key reuse and conflicting-key rejection, logout |
| Direct RLS/integrity | Cross-user SQL reads invisible, cross-workspace writes denied, private auth table access denied, all 23 public account/tenant tables have both enabled and forced RLS, paid provider enablement rejected |
| Connector/retention/unsupported extraction | Registry-created upload connector search/fetch/metadata/health/auth context; null unknown metadata; unsupported profiles; expired file denial and idempotent cleanup; PDF extraction explicitly unavailable; image spoof rejected |
| Concurrent claims/leases | Eight concurrent invocations, expired persisted lease recovery, unique event sequences and one start/completion, expired sessions denied |
| Supabase contract/production guard | MockTransport verifies fixed HTTPS identity origin/path without external calls; production local adapter rejected; private-target resolver rejected. This is a contract test, not a live Supabase Auth test |
| Rate limiting/redaction | Persisted auth quota returns 429; password validation errors do not echo submitted values |
| Login/settings/upload bounds | Wrong password rejected, real login restores account, HttpOnly cookie, preference persistence, size-limit rejection, untrusted Origin denied, consistent missing-route error |

`python scripts/check-migrations.py`: **passed** upgrade → guarded destructive downgrade of the disposable test database → fresh upgrade → repeated upgrade. Initial snapshot is frozen; revision chain is `0001_core → 0002`. No development/production data is downgraded.

`ruff check services/api scripts api`: **passed**. `ruff format --check`: **passed**. `pip check`: **passed**. Hash-locked dependency installation dry-run: **passed**. Actual installed versions and published artifact hashes are in the lockfiles and Python inventory. No Python vulnerability database scan was performed; dependency consistency is not a security audit.

## Frontend components

`npm test`: **2 passed** with Vitest/jsdom/Testing Library. Tests verify the email/password/signup form contract and safe presentation of an authentication API error without showing a research workspace. Network responses in these component tests are isolated mocks; production data is not mocked.

`npm run lint`, `npm run typecheck`, `npm run build`: **passed**. Static export contains `/`, `/demo` and the not-found page. Next.js webpack compilation and TypeScript checks passed; local fonts avoid a build-time font service dependency. No production demo results are seeded. Exact npm releases are locked; `npm audit --omit=dev` reported **0 vulnerabilities** at verification time, not a guarantee against unknown vulnerabilities.

## Browser acceptance

`npm run test:e2e`: **2 Chromium tests passed** against the compiled static frontend and actual FastAPI/PostgreSQL test environment.

The application test creates a real test account, uploads a real UTF-8 test document, creates a queued investigation, arms a one-time failure directly through a guarded test-runner script, invokes the bounded worker, observes a real `retry_scheduled` event, waits for actual backoff/recovery and sees persisted evidence and `partially_completed`. It opens the connected evidence inspector, saves research, reloads the browser, restores the investigation through history, cancels a second queued job, switches to 390×844 and checks status visibility/no horizontal document overflow. The second test confirms the separate demo route remains explicitly labeled.

The worker bearer token stays in the test runner; it is never sent to frontend JavaScript. Test injection is prohibited by production configuration and has no public API route. No paid inference, external collection or artificial frontend progress is used. Browser traces are disabled to avoid retaining session credentials.

Reviewed screenshots: [desktop evidence and inspector](artifacts/screenshots/phase3-evidence-desktop.png), [mobile cancellation](artifacts/screenshots/phase3-mobile.png). Screenshots show isolated test uploads, not public research claims. The approved typography, dark palette, three-panel shell, responsive navigation and reduced-motion/theme controls remain in place. Responsive switching initially lost the active investigation; state now lives above the responsive layout and the browser test verifies the correction.

## Remaining external verification and limits

- Live Supabase signup/confirmation/refresh, production SMTP, bucket privacy, Storage API operations and actual Supabase pooler/RLS behavior need user-owned credentials and a hosted project.
- Docker image build/run and Vercel/Cloud Run deployment are unrun because no Docker daemon/cloud account was configured. The base image digest is pinned; supplied entry points remain deployment artifacts, not deployed services.
- Managed Cron/Vault invocation, temporary pg_net queue permissions, quota interruption/recovery, same-site production cookies/CORS/TLS and cost acceptance require a deployed smoke test. No always-on local process is claimed as production infrastructure.
- Expired lease recovery is modeled in the real database; no remote container was deliberately killed. Production failover, load/soak tests, backups/restores and complete account erasure remain release-hardening work.
- No AI provider, remote search, OCR/PDF decoding, entity inference, semantic embeddings, multi-platform collection or scheduled monitoring is enabled. Source content remains unverified; reports are deterministic evidence manifests with null synthesis.
- Strict zero-billing commercial Python hosting remains unresolved; see [FREE_TIER_FEASIBILITY.md](FREE_TIER_FEASIBILITY.md). Personal no-billing and billing-enabled container profiles have explicit tradeoffs.

All nine Phase 3 deliverable documents and `.env.example` are present. Architecture, security, database, connector matrix, roadmap, contributor instructions and README identify implemented behavior separately from the earlier long-term plan. **Stop for Phase 3 review before Phase 4 activation.**
