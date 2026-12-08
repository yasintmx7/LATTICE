# UI architecture

Phase 2 prototype: Next.js App Router, TypeScript strict mode, Tailwind CSS v4 plus semantic custom CSS, locally bundled Geist, Lucide icons, cmdk, React Resizable Panels, React Flow and Recharts. Native controls and small owned shadcn-style primitives preserve a custom visual system. No backend, SDK credentials, database client or network search is introduced.

## Structure and boundaries

`apps/web/src/app` contains static page/layout/global styles. `components/intelligence-app.tsx` owns the prototype shell, navigation and local preferences. `components/ui` holds reusable primitives. Separate graph and analytics modules load through `next/dynamic` only when the associated view is opened. `src/demo` contains synthetic case data and manual execution events. `src/lib` contains types and pure input/filter/export helpers. Demo content is only imported through the explicit prototype boundary. No `/api` routes or production adapters exist.

The app is a frontend review artifact, statically exportable. A visible demo toggle switches to an empty production preview; fixtures are never merged into that state. No network provider calls or hidden retries occur. Theme/layout/budget preferences may persist locally; query text, uploaded files and credentials do not persist. Files stay in memory and object URLs are revoked on removal/unmount.

## Screen model

Primary screens: research homepage; investigation workspace; execution; results; graph; image intelligence; report; history; provider settings; general settings. Sidebar also exposes saved research, collections and monitoring design states. Investigation subviews share selected source/entity state so selecting an item opens the same evidence inspector. Navigation is represented in the URL hash to support browser back/forward and direct local review links.

The global command palette uses cmdk's dialog, focus handling, filtering and arrow-key navigation. Ctrl/Cmd+K opens it; Escape dismisses it and returns focus. Commands navigate, select modes/platform controls, search demo history, change theme and open provider settings. Native form submission supports Enter where appropriate; Shift+Enter preserves multi-line input.

Desktop panels use the installed React Resizable Panels public API; no home-grown pointer splitter. Panel collapse controls remain outside hidden content. On narrow screens the library shell is replaced by drawers/tabs and content sizing, avoiding unusably compressed panes. Graph nodes have evidence IDs, types and relationship labels. Read-only edges cannot be created by connecting arbitrary nodes. Node click selects the inspector; expansion exposes predefined demo evidence only.

## State and event contracts

Run UI states: idle, planning, searching, extracting, analyzing, writing, completed, waiting_quota, partial, failed, cancelled. Prototype playback advances a clearly labeled fixture sequence, manually or using optional replay. Production preview never replays events. Source counts derive from the fixture events/records, never a random counter. A future event adapter must accept durable ordered events and deduplicate sequence IDs; it will be implemented only after backend approval.

Connector settings separate available-in-demo from actual implementation/access/test state. All real connectors remain unverified or restricted. Provider health, model catalog, token usage and rate-limit values are unknown until integrated; illustrative usage charts are explicitly labeled synthetic. Zero-cost policy is locked on; paid fallback is unavailable. BYOK explains the future server-side endpoint but accepts no keys here.

## Performance and checks

Graph and charts are separate lazy chunks; no graph runtime loads on the initial homepage. Result lists are bounded to six demonstration records with filtering/sorting; real pagination and virtualization are deferred until backend volume requirements exist. Graph size is intentionally small and bounded; large-network layout is deferred until measured. No font CDN or external image request is needed. Reduced motion, responsive breakpoints, focus management and accessible graph-list fallback are required. Build, ESLint and TypeScript scripts are separate checks. Browser QA covers all screens, core interactions, desktop/tablet/mobile, themes and screenshots; actual results are recorded in `FRONTEND_VALIDATION.md`.
