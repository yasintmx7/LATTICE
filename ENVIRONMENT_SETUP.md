# Environment setup

Local implementation verified on Windows with Python 3.12.8, Node 24.19.0 and PostgreSQL 17.12. Use a current supported Python 3.12 patch for deployment. No Docker daemon is available here; the container definition is supplied but its build/run is unverified.

## Local development

From repository root, use Python 3.12 and create/activate `.venv`. On this machine the usable interpreter is `C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe`; the Windows Store `python` shim is not usable.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r services/api/requirements-test.lock
$env:PYTHONPATH = "$PWD/services/api/src"
npm ci --prefix tools/dev-db --ignore-scripts
node scripts/dev-db.mjs start
python scripts/migrate.py
python scripts/serve-api.py
```

The Windows-only database helper uses pinned native PostgreSQL binaries, binds to 127.0.0.1:55432, creates separate development/test databases and a nonsuperuser runtime login, and generates random passwords/session/worker secrets into ignored `.env`. It refuses to overwrite a configuration it did not generate. Do not share or commit `.env`, `.local`, sessions or databases. `node scripts/dev-db.mjs stop` stops the owned local database. It is a development convenience, not required production infrastructure. Linux/macOS can use an ordinary local/container PostgreSQL instance with administrator/runtime URLs and a separately created `_test` database; the Windows binary package is not needed there.

In another terminal:

```powershell
Set-Location apps/web
npm ci
npm run dev
```

Open `http://127.0.0.1:3000`, create a local account with a 12+ character password, upload UTF-8 source text, select it and create research. In a root terminal with the same Python environment, run `python -m lattice.workflows`: it processes at most ten ticks, cleans retention and exits. Jobs persist while the API/browser is stopped. No artificial progress timer or always-on worker is started.

The default frontend API origin is `http://127.0.0.1:8000`. For a different endpoint set public `NEXT_PUBLIC_API_URL` in `apps/web/.env.local` before the build. Next.js does not automatically consume the repository-root `.env` when launched in `apps/web`. Never put service keys or worker tokens in a `NEXT_PUBLIC_*` variable. Production builds use `npm run build`, then `npm start` for the local static server. `/demo/` is the separately labeled fictional design demonstration.

## Automated verification

```powershell
python scripts/check-migrations.py
python scripts/test-api.py -q
python -m ruff check services/api scripts
python -m pip check
```

API fixtures only accept a database ending `_test`, truncate its account-derived data between tests and use a separate `.local/test-uploads` directory. Keep this database disposable. Do not run API fixture cleanup concurrently with browser tests.

For E2E, run `python scripts/serve-api.py --test` against the disposable test database, and build/serve `apps/web` on port 3000. Then from `apps/web` run `npm exec -- playwright install chromium`, `npm test`, `npm run test:e2e`, `npm run lint`, `npm run typecheck`. The browser test reads the ignored root `.env` worker token on the test runner only, never into browser code. Its HTTP worker invocation represents the managed scheduler; the frontend itself never dispatches work. Tests use isolated accounts/documents, not production fixtures.

## Production configuration and manual services

Start from [.env.example](.env.example); it contains placeholder values only and intentionally fails secure-secret validation. Set environment `production`, auth/storage `supabase`, exact HTTPS origins, HTTPS public API URL and independently generated secrets. The production validator rejects local identity/storage and test failure injection.

1. **Supabase account/project:** create manually in the chosen region. Configure email authentication/confirmation and production SMTP delivery. Obtain project HTTPS URL, public publishable/anon key and server-only Storage service key. Create a private `lattice-private` bucket; never make it public. No browser Storage policies/grants are required because only the authorized backend accesses objects. Validate bucket privacy and unauthenticated denial manually before release.
2. **Database credentials:** use a migration administrator to run migrations and create a restricted runtime login. Use encrypted TLS PostgreSQL connections in the deployment (e.g. asyncpg URL `?ssl=require`), compatible Supabase session/transaction pooling and the disabled statement cache. Do not ship administrator credentials to the running API. Test role-switch/RLS behavior through the actual pooler.
3. **API host:** choose the permitted profile in [FREE_TIER_FEASIBILITY.md](FREE_TIER_FEASIBILITY.md). Container entry point is `services/api/Dockerfile`; optional personal Vercel Python entry point is `api/index.py`. Neither was deployed. Cloud Run requires a billing-enabled Google account and explicit approval of that cost exposure; a free allocation is not a spending cap.
4. **Frontend host and domains:** build `apps/web` with the public API URL. Host frontend/API under the same site or reverse proxy `/v1`; Secure SameSite=Lax sessions do not work reliably across unrelated default hosting domains. Domain registration/paid TLS proxy products, if selected, are separate potential costs. Exact CORS origins and cookie behavior must be tested on the deployed origins.
5. **Managed invoker:** enable Supabase pg_cron/pg_net/Vault manually. Save full worker endpoint and a separate random worker token in Vault, then review `deploy/supabase-worker.sql`. It restricts pg_net's temporary decrypted-request queue and schedules bounded calls. Verify invocation, retry after quota interruption, private queue grants and disabled-account behavior before production. No cloud cron was installed here.

No AI account/key, search endpoint, local Ollama, dedicated VPS or permanent worker is required for the implemented owned-upload path. Supabase email delivery, hosted Auth/Storage, Vercel/Cloud Run deployment and managed invocation remain external verification gates. Inngest/Trigger.dev are evaluated alternatives, not required accounts.

## Operational bounds

Default file limit 10 MiB (text extraction additionally ≤500000 characters), retention 30 days, session lifetime eight hours, API 120 requests/IP/minute, auth ten/IP/minute, two concurrent leased jobs, batch ten. Configurable bounds are validated. Set upload limit to 4 MiB or lower for Vercel Hobby's 4.5 MB request ceiling, and adjust the displayed deployment policy before release. Uploads include multipart overhead. Behind a shared proxy the conservative socket-IP rate limit can group users; production should add trusted edge rate limiting rather than trusting arbitrary forwarded-IP headers.

Retention runs during bounded worker invocations. Expired content is denied immediately by API/connector checks even when cleanup is delayed. Deletion tombstones metadata first, removes extracted text/derived evidence and affected manifests, then deletes the object; cleanup retries pending/deleted/expired objects. Pending writes older than one hour are reclaimed. Metadata tombstones remain for audit; this is not a complete account-erasure feature. Keep sensitive data out of logs, backups and browser artifacts, and define backup/restore/account-erasure policy before a public release.

## Phase 4 update - 2026-12-08

The optional AI gateway is implemented. See AI_ARCHITECTURE.md, AI_PROVIDER_SETUP.md, AI_SECURITY.md and AI_EVALUATION_REPORT.md for current behavior. Current schema: 33 tables, migration head 0006_ai_quota. Authenticated /v1/ai routes cover providers/credentials/configuration, metadata tests, job budgets, requests/events/cancellation, bounded tools and usage. Generated OpenAPI is authoritative. Earlier empty-AI and 27-table statements describe historical Phase 3. No live inference is verified.
