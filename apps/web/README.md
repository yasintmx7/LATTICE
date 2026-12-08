# Lattice intelligence interface

Phase 2 frontend prototype. No backend integrations, real search, OCR, model calls, credentials or scheduled jobs. The persistent demonstration ribbon labels fictional data. Switch to production preview to inspect empty/unavailable states.

Requirements: Node ≥20.9 (tested with Node 24.19.0), npm. From `E:\IER\apps\web`:

```powershell
npm ci
npm run dev
```

Open `http://127.0.0.1:3000`. For the compiled static version:

```powershell
npm run typecheck
npm run lint
npm run build
npm start
```

The static build is in `out/`; `npm start` uses a local-only Node HTTP server. Use `PORT` to choose another port if 3000 is occupied. `next start` is not used for static export. No environment variables or API keys are required. Do not enter real credentials.

Webpack is selected deliberately because the managed Windows sandbox blocked Turbopack's PostCSS loopback workers. This is a build-tool choice, not a change to Next.js or the frontend architecture.

Graph and analytics load on demand. React Flow is the only graph library; Recharts is the only chart library. cmdk provides keyboard command search and React Resizable Panels provides pointer/keyboard resizing. Geist fonts are local. Native controls, shadcn-style owned primitives, custom CSS tokens and named Lucide imports implement the visual system.

Only appearance preferences persist in `localStorage` under `lattice.preferences.v1`. Research inputs, uploaded files, saved demonstration records and provider settings remain session-only. Images use local object URLs; there is no upload server. Exported files identify their synthetic origin. Print / Save as PDF uses the browser print dialog; no server PDF renderer exists.

Ctrl/Cmd+K opens commands; N starts a new inquiry when focus is outside editable fields; Escape closes dialogs/fullscreen graph. Resize handles support arrow keys. Source/citation/entity selection opens evidence, with a native dialog on mobile. The graph has an accessible list equivalent. System and explicit reduced-motion preferences disable auto replay.

See root design documents, `FRONTEND_VALIDATION.md`, `artifacts/screenshots`, and the dependency/license inventory for decisions, actual checks and limitations. The prototype is ready for design review, not production research deployment.
