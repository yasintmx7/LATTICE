# Universal Research & Intelligence Engine

An evidence-first research platform, currently at the architecture and interactive frontend prototype stage. The interface uses the working identity **Lattice**.

## Current scope

- Architecture, security, connector/provider assessments, database and deployment plans.
- Next.js/TypeScript frontend with research workspace, evidence inspector, graph, charts, command palette, image preview and settings.
- Clearly labeled fictional demonstration data. No real search, inference, credentials, OCR or backend integrations are connected.

![Lattice interface](artifacts/screenshots/final-home-desktop.jpg)

## Run the frontend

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
| `backend` | Starting point for future backend work; no backend is implemented yet |

All branches begin at the same initial project snapshot. Backend implementation and real service activation remain pending design approval and the documented hosting/access gates.
