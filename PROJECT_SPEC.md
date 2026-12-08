# Universal Research & Intelligence Engine — Project specification

Status: proposed; architecture approval required before implementation. Research reviewed 2026-12-08 (Asia/Dhaka). No application, integrations, accounts, or deployments have been created. See [roadmap](ROADMAP.md) for the approval gate.

## Product decision

Build an evidence-first research workspace around a small asynchronous Python service, durable PostgreSQL jobs, and a Next.js client. Start with accessible public APIs and RSS. Expand only after access, licensing, cost, security, and live connector tests pass. Free software does not imply free hosting or permission to collect platform data.

The initial deployment recommendation is Next.js on an eligible frontend host, Supabase Free, and scale-to-zero FastAPI plus bounded workers on Cloud Run. Cloud Run requires a billing account; this is a conditional recommendation, not a promise of permanently free production hosting. A no-billing alternative has materially reduced backend and crawling capabilities. See [deployment](DEPLOYMENT.md).

## Non-negotiable invariants

- No VPS, always-online personal machine, local Ollama, or mandatory paid API subscription.
- Never automatically use paid inference, paid search, premium crawling, or paid connector endpoints. A supplied API key does not grant permission to spend.
- Zero-cost inference is the default and fails closed when eligibility, pricing, account tier, or quota is unknown.
- Production contains actual retrieved evidence only. Empty results, partial coverage, quota failures, and unavailable capabilities remain visible.
- Every factual report claim, chart datum, event, and relationship must resolve to captured evidence and an original URL. Citations establish provenance; they do not establish truth.
- Retrieval is untrusted. It cannot change instructions, reveal secrets, authorize tools, or expand budgets.
- Connectors have operation-specific testing status. An upstream README, documentation fetch, or successful API discovery is not a successful connector test.
- Authentication, tenant isolation, retention, and credential protection precede public access.

## Users and scope assumptions

Initial pilot: one owner and a small invited group, separate private workspaces, English-first interface with language-tagged evidence. No enterprise availability guarantee, real-time trading, exhaustive social firehose, private-message collection, identity enrichment, or surveillance. Geography and intended commercial use must be established before provider and platform activation. All capacity numbers below are proposed application limits, not vendor guarantees.

## Research modes

| Mode | Required behavior | First delivery |
| --- | --- | --- |
| Quick Search | Concurrent selected-source searches; ranked, deduplicated results; URLs, dates, snippets, connector errors | Phase 2; works without an LLM |
| Deep Research | Saved plan, targeted queries, bounded follow-ups, gaps, corroboration/conflicts, cited report | Phase 4; requires eligible inference |
| Social Intelligence | Public discussion samples, observed engagement, topic counts and temporal comparisons with coverage labels | Phase 5; accessible platforms only |
| Market Intelligence | Company/product/protocol dossiers, dated metrics, primary documents and competitor comparisons | Phase 5; no universal real-time prices |
| Monitoring | User-selected keywords and sources, durable schedules, deduplicated in-app alerts, lateness and failures | Phase 6; best-effort schedules |

## Workspace requirements and acceptance

| Feature | Acceptance condition | Phase |
| --- | --- | --- |
| Universal input, mode, platform, date/language filters | Validated request; unavailable operations disabled with reason; date semantics disclosed | 2 |
| Live progress | Durable ordered events; reconnect resumes; actual stage/counts rather than fabricated percentages | 2–4 |
| Source explorer | Original/canonical URL, retrieval time, publication-time uncertainty, evidence spans, access failures | 2–4 |
| Report viewer | Immutable versions, per-claim citations, conflicts, gaps and coverage statement | 4 |
| History and saved reports | Workspace-authorized pagination, retention, save/delete, rerun as new version | 2–4 |
| Analytics/charts | Recharts with accessible table, units, sample window, denominators and source links | 5 |
| Timeline and entity relationships | Event time separate from retrieval time; every edge has evidence and relation type | 5 |
| Export | Markdown, JSON, CSV preserve evidence IDs; PDF includes citations and limitations | 4–5 |
| Provider settings/usage | Server-side credential write/revoke; masked identifiers only; quota, health, usage, cost class | 3 |
| Light/dark responsive interface | Keyboard navigation, visible focus, readable contrast, narrow-screen report/source views | 2 onward |

Visual direction: editorial research desk, restrained palette, strong typography, compact tables, clear provenance, split report/source panes. Use Tailwind and shadcn/ui primitives; avoid ornamental metric cards, invented analytics, and perpetual spinners. Use empty-state explanations. Charts are withheld when there is insufficient data. Proposed information architecture: Research / Library / Monitors / Sources / Providers & Usage / Workspace Settings.

## Evidence and research quality

A result is either discovery-only, retrieved, extracted, or evidence-eligible. Search snippets cannot silently become full-document evidence. Preserve source versions and passages, not just URLs. Separate source statements, analyst inferences, calculations and uncertainty. Prefer original publications/filings/papers; follow secondary articles to originals where permitted. Record independent source groups so syndicated copies do not count as corroboration. Academic metadata is not full-text access; preprints are labeled.

Publication dates may be missing or wrong. Filter exactly where an upstream API supports it; otherwise apply locally to known timestamps, disclose unknown dates and incomplete coverage. Do not infer historical engagement from a current snapshot or compare incompatible platform metrics.

Proposed initial budgets: Quick Search 4 connectors, 20 results each, 15-second interactive deadline; Deep Research 8 initial queries, 4 follow-up queries, 30 extracted pages, 24 model calls, 120k total input tokens, 16k total output tokens, 15-minute active wall budget. Limit 1 active deep run per workspace and 2 per pilot deployment. Retries and health probes consume budget. Users may lower limits; administrators may raise limits only after capacity validation.

## Blockers and conflicting requirements

| ID | Conflict / blocker | Resolution before relevant release |
| --- | --- | --- |
| B1 | Production-grade availability versus free quotas, suspension and shared capacity | Pilot with honest availability limits; require an explicitly funded operating plan for an SLA |
| B2 | Python, browser isolation and long jobs versus no billing-enabled compute | Choose conditional Cloud Run profile or reduced no-billing profile; no hidden stack substitution |
| B3 | Universal general-web search versus no persistent search server / mandatory paid API | Test an explicitly permitted remote SearXNG endpoint or eligible hosted search quota; otherwise label search as selected-source search |
| B4 | Broad X/Meta/LinkedIn/TikTok/Reddit coverage versus access restrictions | Disable until scope-specific permission and operation tests; no cookie/proxy workaround |
| B5 | All nine AI providers being free versus current offerings | Classify recurring free, trial, paid-only, retired; integrate only eligible providers |
| B6 | Unlimited autonomous investigation versus finite tokens and quotas | Durable bounded runs; partial report or evidence bundle on exhaustion |
| B7 | Continuous social monitoring versus scale-to-zero and scheduled delays | Poll selected sources; no firehose or exact-time promise |
| B8 | Saved verifiable evidence versus storage limits, copyright and deletion rules | Minimal excerpts, retention limits, tombstones, rights-aware deletion and versioning |
| B9 | Public Telegram channel analysis versus content licensing / AI restrictions | Block AI ingestion pending documented permission and consent satisfying current terms |
| B10 | BYOK plus zero-cost guarantee | Verify free account/model route; disable unknown routes, built-in paid tools and automatic top-ups |
| B11 | Missing accounts, keys, app approvals, endpoint permission and target region | Resolve at Phase 0/connector activation; no live functionality claimed today |
| B12 | Repository licenses and current branches differ from older descriptions | Pin revisions, resolve license inconsistencies, scan lockfiles before introducing dependencies |

## Document map

[Architecture](ARCHITECTURE.md), [repository audit](REPOSITORY_AUDIT.md), [connector matrix](CONNECTOR_MATRIX.md), [AI providers](AI_PROVIDER_MATRIX.md), [database](DATABASE_SCHEMA.md), [deployment](DEPLOYMENT.md), [security](SECURITY.md), [roadmap](ROADMAP.md), [agent instructions](AGENTS.md).

External findings and dated official references are recorded in the relevant audit/matrix documents. This specification's budgets and acceptance criteria are design proposals.


## Phase 2 interface authorization

The user's subsequent Phase 2 request authorizes the design documents and isolated frontend demonstration in apps/web. This interface phase does not complete the earlier roadmap's real Quick Search phase or authorize backend integrations, credential collection, cloud provisioning or paid services. See DESIGN_SYSTEM.md, UI_ARCHITECTURE.md and FRONTEND_VALIDATION.md for the interface scope and actual results. Backend architecture decisions and access gates remain pending design approval.
