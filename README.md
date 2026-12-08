# Universal Research & Intelligence Engine

An evidence-first research application with a locally verified Phase 3 backend foundation. The interface uses the working identity **Lattice**.

## Current scope

- Approved Next.js interface connected to authentication, private uploads, settings, history, saved investigations, durable jobs and persisted events.
- PostgreSQL migrations/RLS, FastAPI v1, connector/provider contracts and a real owned-upload evidence pipeline.
- Supabase production adapters implemented; live cloud verification awaits credentials. Local email/password development authentication is available.
- No AI inference, public collection or OCR. The labeled fictional interface is isolated at `/demo/`.

![Lattice Phase 3 workspace using an isolated test upload](artifacts/screenshots/phase3-evidence-desktop.png)

## Run the frontend

For the full application, follow [ENVIRONMENT_SETUP.md](ENVIRONMENT_SETUP.md) to start PostgreSQL and the API first. The commands below start the frontend only; the sign-in screen reports an unavailable API honestly.

Requires Node.js 20.9 or later and npm. Tested with Node 24.19.0.

```sh
cd apps/web
npm ci
npm run dev
```

Open `http://127.0.0.1:3000`. For a compiled static preview, run `npm run build` followed by `npm start` from the same directory.

Checks: `npm run lint`, `npm run typecheck`, and `npm run build`.

## Documentation

- [Project specification and planning index](PROJECT_SPEC.md)
- [Core implementation and repository decisions](CORE_INFRASTRUCTURE.md)
- [Application setup and manual service requirements](ENVIRONMENT_SETUP.md)
- [API reference](API_REFERENCE.md)
- [Phase 3 verification and pending cloud gates](TEST_REPORT.md)
- [Current free-tier feasibility](FREE_TIER_FEASIBILITY.md)
- [Frontend architecture](UI_ARCHITECTURE.md)
- [Design system](DESIGN_SYSTEM.md)
- [Repository decisions](DESIGN_REPOSITORY_AUDIT.md)
- [Actual verification results and limitations](FRONTEND_VALIDATION.md)
- [Implementation roadmap](ROADMAP.md)
- [Contributor and agent instructions](AGENTS.md)

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Reviewed project snapshot |
| `develop` | Integration work |
| `frontend` | Frontend interface development |
| `backend` | Phase 3 application foundation and frontend integration |

Branches began from the initial approved interface snapshot. Phase 3 work is on `backend`; merging to `main` and activating cloud services remain separate review steps. Phase 4 AI and multi-platform collection are not started.
# Phase 4 AI gateway

Optional provider controls now support nine adapters with strict free-only admission. No AI credentials are required for uploaded-source research. Start with [AI_PROVIDER_SETUP.md](AI_PROVIDER_SETUP.md), review [AI_EVALUATION_REPORT.md](AI_EVALUATION_REPORT.md), and keep all provider keys server-side. Live inference remains unverified. The historical Phase 3 notes below describe the foundation; current schema has 33 tables and migration head `0006_ai_quota`.
