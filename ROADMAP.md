# Implementation roadmap and approval gate

## Current Phase 4 status — 2026-12-08

The user authorized and received the optional multi-provider gateway on `ai-infrastructure`: nine transports, retired GitHub status, credential-bound model discovery, strict free-only receipts, durable bounded routing/fallback, atomic shared-account quotas, private cache, structured output validation and provider controls in the existing interface. See [AI_EVALUATION_REPORT.md](AI_EVALUATION_REPORT.md) for separate mocked/local/live status. No live inference is verified. This supersedes the Phase 3 stop instruction below. **Stop after Phase 4; do not start crawling, social integration or autonomous deep research.**

## Current Phase 3 status — 2026-12-08

The user authorized Phase 3 after the planning/interface phases. The application foundation is implemented on `backend`: real development authentication, production Supabase adapters, 27-table PostgreSQL migrations/RLS, private uploads, normalized evidence, durable checkpoint jobs, polling/events and approved-shell integration. Local checks are recorded in [TEST_REPORT.md](TEST_REPORT.md). These results supersede the historical planning-only status below.

Production Supabase credentials, private bucket and email delivery, deployed cookie/CORS behavior, cloud API invocation, retention scheduling and hosting cost acceptance remain unverified external gates. No cloud service was provisioned. The local adapter is explicitly development-only; no inference or public multi-platform collection is enabled.

**Stop after Phase 3 for review.** Phase 4 should qualify provider entitlements, atomic usage reservations, fallback/capability behavior and isolated connector egress before activating any AI or public collection. Preserve unavailable states until real operation tests pass. Deployment approval does not follow merely from a passing local test.

## Historical planning baseline

Status: planning complete pending review, 2026-12-08. **Stop here: do not scaffold, install dependencies, create cloud accounts, deploy, or implement the application without approval of the proposed sequence.** This boundary comes from the user's initial assignment. No dates or effort estimates are promised before the feasibility gates.

## Recommended sequence

0. Resolve hosting/cost/access assumptions and run bounded feasibility spikes after approval.
1. Establish authentication, tenant isolation, evidence schema and durable execution.
2. Deliver real selected-source Quick Search and the research workspace.
3. Qualify free-only inference and usage controls.
4. Add bounded Deep Research with validated claim citations and exports.
5. Add evidence-backed social/market analytics, timelines and entities.
6. Add permitted scheduled monitoring and in-app alerts.
7. Harden the pilot and reassess operating capacity before a broader release.

Each phase is independently releasable only when its stated tests pass. Restricted-platform access is a separate track and cannot block delivery of the accessible-source core. No phase may replace a failed test with fabricated results. All tests below are planned, not executed.

## Phase 0 — feasibility and policy decisions

Dependencies: architecture approval only. Deliver a decision record selecting deployment Profile A (billing-enabled Python pilot with bounded costs) or reduced Profile B; establish personal/commercial use, target region, invited-user scale, backup destination and allowed source/provider accounts. Validate current prices/terms and record exact dependency revisions. Resolve GPT Researcher license conflict only if any reuse is proposed; otherwise leave it reference-only. Review Crawl4AI attribution and RSSHub AGPL if selected.

Acceptance:

- Build and run a minimal pinned FastAPI container on the chosen host with the personal computer offline; measure cold start, memory, timeout and actual cost class. Profile B must explicitly record any Python/backend scope change.
- Demonstrate durable worker termination/restart with an external database and a verified scheduled trigger, or mark deep/monitoring unavailable under the reduced profile.
- Confirm at least one approved free inference route and source API from the deployment region; no paid completion or signup occurs automatically.
- For broad web search, test a permitted endpoint with JSON access and actual original URLs. If unavailable, retain the explicit selected-source-search scope.
- Record no unresolved blocker for the first implementation phase; later connector/platform gates remain visibly deferred.

Exit: concrete pilot scope/cost/access record. If no acceptable Python host exists under chosen cost rules, stop dependent implementation and present that evidence rather than assume hosting.

## Phase 1 — secure foundation and durable core

Dependencies: Phase 0 host/identity decisions. Deliver repository structure, pinned toolchains, OpenAPI contract, Supabase Auth, schema migrations/RLS, private storage, credential encryption, run/step/event/outbox/lease models and redacted observability. Production remains invite-only; connectors/inference can remain disabled.

Acceptance:

- Two tenants cannot read/mutate each other's DB rows, sources, secrets, progress, reports or storage objects, including guessed IDs and signed export requests.
- Fresh install and populated migration pass; encrypted credential rotation/revoke works without plaintext logs or client responses.
- Killing a worker after a checkpoint permits fenced recovery; duplicated invocation creates no duplicate final output or unbounded retries. Cancellation terminates future dispatch and preserves usage uncertainty.
- Atomic reservation concurrency tests prevent budget overcommit. Restore a populated backup and its required encryption-key access in an isolated environment.
- SSRF URL policy, request validation and shared rate limits pass before any user-supplied URL can be fetched.

Exit: secure empty workspace and durable job runner with real state transitions; no fake research shown.

## Phase 2 — real Quick Search and workspace

Dependencies: Phase 1. Deliver at least three independently tested accessible source operations, prioritizing Wikipedia, GitHub, Crossref, RSS and Bluesky. Static public URL extraction is separate from search. Add input/mode/platform/date controls, progress, source explorer, history, save/delete and responsive light/dark views. Deep mode remains explicitly unavailable until Phase 4.

Acceptance:

- Actual deployment-region runs across at least three selected source types return original URLs and validated normalized fields; operation test records are stored.
- Duplicate URL/native-ID/content handling preserves provenance; dates/timezones/unknown dates, pagination and language fields pass contract tests.
- One failed/rate-limited connector leaves other results usable with a visible coverage warning. No hidden platform fallback.
- Query without any AI key still returns actual selected-source results. Empty results are an honest empty state.
- On a recorded 20-query pilot set, report p50/p95 stage latency and manually judged top-10 relevance. Proposed target p95 ≤15 seconds for a bounded three-connector search under normal upstream conditions; disclose failures instead of claiming a guarantee.
- Keyboard-only navigation, source links, narrow-screen views and light/dark contrast pass review.

Exit: useful selected-source research, without claiming universal web or restricted social coverage.

## Phase 3 — free-only inference gateway

Dependencies: Phase 1; can follow Phase 2 to keep the source baseline useful first. Deliver Gemini/Groq/Workers AI qualification as eligible, optional OpenRouter free fallback, model registry, task selection, health, cache, reservations and provider/usage screens. Retired/paid-only providers remain disabled with explanations.

Acceptance:

- At least two independently eligible routes pass real bounded completion and capability tests; if only one is available, release single-provider mode explicitly without claiming fallback works.
- Discovery cannot auto-enable a new model. Unknown price, stale entitlement, paid model, paid built-in tool, trial expiration and account-tier ambiguity all block dispatch.
- Forced 429/5xx tests produce bounded retries and eligible-only fallback; exhausting all routes yields checkpoint/waiting status and never a paid call.
- Concurrent quota reservations, cache hits, provider usage parsing and secret redaction are verified; every attempt has observed or explicitly estimated/uncertain usage.
- Cache cannot leak another workspace's query/evidence. BYOK revocation prevents new requests.

Exit: documented tested routing capabilities, not a claim that every listed provider is free or integrated.

## Phase 4 — bounded Deep Research and reports

Dependencies: Phases 2 and 3. Deliver typed plans, capped query fan-out/follow-ups, evidence extraction, independent-source clustering, conflicts/gaps, structured writer, claim/evidence validator, immutable reports and Markdown/JSON/CSV exports. PDF follows a sandboxed renderer qualification within this phase or the next; do not show it as working before then.

Acceptance:

- A fixed evaluation set of 20 varied research questions, including conflicting claims and insufficient evidence, completes or stops with accurate reason/coverage. Human reviewers judge sampled evidence entailment and answer relevance using a recorded rubric.
- Every factual claim in a final report maps to eligible evidence or a documented calculation/inference with inputs. Deterministic citation reference integrity is 100%; unsupported factual claims cannot pass the publish gate. Semantic review is recorded separately from URL validity.
- Exact retry/call/token/page/wall limits hold under adversarial plan expansion and worker crashes; reports resume after browser disconnect and independent worker termination.
- Prompt-injected pages cannot cause secret disclosure, arbitrary URLs/tools, paid routing or budget escalation in the adversarial test corpus.
- Exports preserve source URLs, evidence IDs, timestamps and limitations; CSV formula safety, Markdown sanitization and PDF external-resource blocking pass when the corresponding format is enabled.
- Quota exhaustion returns actual collected evidence and explicit missing analysis, with no synthetic replacement facts.

Exit: evidence-first Deep Research for a bounded set of accessible sources; no unlimited-autonomy claim.

## Phase 5 — social and market intelligence

Dependencies: Phase 4 and per-operation access tests. Deliver Bluesky/approved YouTube or other permitted social metrics; SEC/approved DeFi observations; source-backed comparison charts, timelines and entity relationships. spaCy and optional embeddings are introduced only after measured value and model/license review. Restricted social adapters remain disabled until separate approval.

Acceptance:

- Every chart value/edge/event resolves to evidence and a method; source, units, observation/publishing dates and sample boundaries are visible.
- Counts are not extrapolated to population sentiment; missing fields remain null; engagement snapshots are not invented historical series.
- Human-checked entity fixture/live samples demonstrate mention accuracy and ambiguity handling; name collisions do not automatically merge identities.
- Financial/DeFi outputs include currency/unit/as-of/source and relevant chain/block/methodology; no false real-time or investment-return claims.
- Each new operation passes the full connector suite, including deletion and terms-specific retention. The UI does not claim unsupported platform parity.

Exit: useful analysis of observed public data with honest coverage.

## Phase 6 — monitoring and alerts

Dependencies: durable scheduler/dispatcher from Phase 0/1, selected tested poll operations, Phase 4 if AI summaries are included. Deliver bounded keyword/source monitors, cursor checkpoints, occurrence deduplication, in-app alerts and monitor health. Email/webhook delivery is a separate future integration with recipient authorization and retry/SSRF controls; no paid messaging assumption.

Acceptance:

- Personal computer and browser are offline while managed triggers execute and results persist.
- Duplicate/delayed triggers, missed periods, timezones/DST, edited/deleted items and upstream quota failures produce correct state and no duplicate alerts.
- Cursor advances only after durable evidence commit; a crash does not silently skip content. Irrecoverable history gaps are reported.
- Paused DB or quota exhaustion shows delayed/missed coverage; no exact-time/SLA claim. Measure scheduling lateness across at least seven days before enabling a pilot monitor.
- Disabling/deleting a monitor stops future work and revokes any associated delivery route.

Exit: best-effort monitoring with explicit limits and measured reliability.

## Phase 7 — release hardening and capacity review

Dependencies: delivered core phases and selected product scope. Deliver deployment runbooks, rollback/restore drills, cost worksheet, security/license reports, retention/deletion workflows, operational dashboards and accessibility review.

Acceptance:

- Full relevant security suite passes with no unexplained reachable critical/high findings. Resolve notices and dependency conflicts for all adopted packages.
- Load test at the declared pilot concurrency; document actual p95 latency, queue age, DB/storage headroom, model quotas and the point where admission closes.
- Restore and rollback drills meet the explicitly approved pilot targets. A free service without an SLA is not represented as SLA-backed infrastructure.
- Run a small real end-to-end set across every enabled connector/provider; all feature labels match current test records.
- Owner reviews measured operating limits and any billing-enabled infrastructure before broadening access; no automated paid expansion.

## Deferred access track

X, Meta, LinkedIn, Reddit, TikTok and Telegram each need a separate operation/use-case review, current approved access, cost classification, privacy/AI rights assessment, retention policy and live test record. Successful access to one platform does not approve another. A connector must remain disabled if permission is absent even when an upstream open-source scraper can technically retrieve it.

## Decisions requested for approval

Approve the sequence above, starting with Phase 0. Recommended: a small private pilot using accessible public sources and recurring free inference, conditional Cloud Run compute, no browser crawling or restricted social collection initially. Before Phase 0 deployment, decide whether a billing-enabled cloud account with controlled potential infrastructure charges is acceptable. If it is not, select reduced Profile B and accept its explicit Python/deep-research limitations. Approval of planning does not authorize paid inference.


## Phase 2 interface authorization

The user's subsequent Phase 2 request authorizes the design documents and isolated frontend demonstration in apps/web. This interface phase does not complete the earlier roadmap's real Quick Search phase or authorize backend integrations, credential collection, cloud provisioning or paid services. See DESIGN_SYSTEM.md, UI_ARCHITECTURE.md and FRONTEND_VALIDATION.md for the interface scope and actual results. Backend architecture decisions and access gates remain pending design approval.
