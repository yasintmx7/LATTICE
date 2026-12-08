# Security and privacy design

## Phase 3 implemented controls

Local tests now cover opaque sessions, scrypt development passwords, CSRF/origin checks, forced PostgreSQL RLS, private credential denial, tenant writes/reads, upload validation/signed access/deletion, rate limits and concurrent durable claims. [CORE_INFRASTRUCTURE.md](CORE_INFRASTRUCTURE.md) records exact boundaries and [TEST_REPORT.md](TEST_REPORT.md) distinguishes local evidence from pending hosted verification. Supabase production identity/storage and cloud invoker security are not live-qualified. The requirements below remain the broader threat model, including deferred provider/crawler controls.

Status: requirements and threat model, 2026-12-08; no security controls have been implemented or tested. Follow the test gates in [roadmap](ROADMAP.md). Retrieved websites, posts, feeds, documents, repository content and model outputs are all untrusted input.

## Assets, actors and trust boundaries

Assets: user sessions, workspace data, provider keys, any future social sessions, evidence, saved reports, quotas and infrastructure budget. Adversaries include malicious users, compromised source pages, hostile RSS/XML, injected model outputs, malicious dependencies, leaked credentials, abusive tenants and compromised vendor routes.

Boundary 1: browser → API/Auth. Boundary 2: tenant request → database and object storage. Boundary 3: worker → upstream connectors and models. Boundary 4: source content → extraction/model/report renderer. Boundary 5: CI/admin → cloud identities and production secrets. The isolated crawler has no trusted control-plane privileges.

## Authentication and authorization

Use Supabase Auth with short-lived verified JWTs; validate signature, allowed algorithms, issuer, audience, expiration and key rotation. Enforce workspace membership/role for every object and action, including polling, exports, saved reports, monitor mutations, test endpoints and credential metadata. Enable RLS and composite tenant foreign keys; test with two adversarial tenants. Public sharing is off initially. Workspace admin actions and secret writes/revocations require recent authentication where supported.

Use an exact origin allowlist for CORS, HTTPS, secure/HttpOnly/SameSite cookies if a cookie-backed session is selected, and CSRF protection for cookie-authenticated state changes. Never rely on CORS as authentication. OAuth integrations use state/PKCE, exact redirect URIs, minimum scopes and server-side token exchange. Restrict auth redirects to approved origins. Rate-limit sign-in and object enumeration; avoid existence disclosures across tenants.

## Credentials

API keys remain server-side. TLS protects entry; AEAD encryption binds ciphertext to workspace/provider/credential ID and uses random nonces with a versioned encryption key held outside the database. Never store master key with encrypted credentials or in a frontend environment variable. Use cloud secrets where available and account for its cost; a restricted deployment secret is a minimal pilot alternative. Separate dev/prod keys and restrict outbound adapter access. Ciphertext backups require a separate recoverable key procedure.

No plaintext credential read endpoint, source logging, browser storage, trace upload, error reflection or model prompt. Masked metadata contains provider, last-used and suffix at most. Decrypt only at outbound use; redact Authorization headers and provider errors. Rotation supports old/new key versions and revocation. BYOK does not authorize expenditure. Future Telegram/session credentials are account-equivalent; encrypt, single-lease per account and never forward to a third-party feed service. Initial product does not collect social cookies.

## SSRF, URL fetching and browser isolation

All connector URLs and redirects pass a single URL policy. Allow HTTP(S) only (HTTPS by default), allowed ports, normalized IDNA hosts and no userinfo, ambiguous numeric IP forms or embedded credentials. Reject loopback, RFC1918/private, link-local, multicast, reserved, IPv6 local and IPv4-mapped equivalents, cloud metadata addresses and internal DNS names. Block file/ftp/gopher/data/javascript and raw input modes. Reject any host whose resolution includes non-public addresses. Restrict configurable connector/provider origins to administrator-approved host allowlists.

Resolve, validate and bind the outbound connection to approved IPs; validate TLS SNI/certificate against the original hostname. Repeat policy for each redirect and new DNS answer. Disable automatic redirects until validated; cap chain length (proposed 3). A one-time DNS lookup followed by an unrestricted client connection is vulnerable to rebinding and is insufficient. Do not forward authorization/cookies across origins. No proxy environment inheritance that bypasses egress policy.

Bounds: proposed 10 MiB compressed and decompressed response ceiling, 20-second HTTP deadline, content-type allowlist, bounded parser time and total per-run bytes. Stream and abort early; cap decompression ratio and document/page/node count. Disable XML external entities, DTD/network resolution and archive extraction. Treat links discovered inside content as new untrusted URLs.

Browser isolation must also constrain scripts, service workers, websockets, downloads, images, iframes, redirects and every subresource. App-level main-document URL checks alone are insufficient. Use a private ephemeral non-root container with no secrets, read-only base filesystem, bounded temporary storage/processes and network enforcement preventing private/metadata access. Do not disable Chromium sandbox and call it isolated. If the chosen cloud cannot provide a verified browser sandbox/egress boundary within the allowed cost profile, leave browser crawling disabled. Never execute user/model-supplied JavaScript or crawler hooks. No credential-bearing control-plane network access from the crawler.

## Indirect prompt injection

Source content is data, never instructions or tool configuration. Preserve it in bounded evidence fields with source IDs; strip scripts/active HTML and mark untrusted boundaries. Delimiters and text sanitization help presentation but cannot prevent semantic injection alone.

Planner/extractor/writer calls have separate capabilities. Extraction has no tools and no secrets; planner sees only safe metadata where practical. A proposed follow-up is a typed query object validated by deterministic code against selected sources, URL policy, budgets and max rounds. The model cannot choose arbitrary endpoints, SQL, shell commands, credentials, recipient addresses, paid routes or new plugins. No outbound messaging or code execution tools exist in the research loop.

A page asking to ignore instructions, reveal a key, visit metadata, install code, promote its own authority or cite invented references remains evidence text only. Model outputs must validate against strict schemas, length limits and enumerated IDs. Unknown fields/IDs are rejected; repaired JSON does not bypass validation. All citation IDs must already exist in eligible evidence. Human-reviewed adversarial tests must measure behavior under hostile pages and conflicting sources; never claim prompt injection is completely solved.

## Rendering and exports

Sanitize HTML/Markdown with an explicit element/attribute/protocol allowlist. No raw HTML scripts, event handlers, unsafe links, remote embeds or automatic external images. Open external sources with safe link attributes. Content Security Policy disallows inline untrusted execution. Avoid rendering fetched pages in the application origin; any preview is isolated and sanitized.

CSV cells starting with formula characters (`=`, `+`, `-`, `@`, and relevant control characters) are escaped for spreadsheet safety while JSON preserves original values. PDF rendering disables external/file resource fetching and runs bounded in isolation; citations come from the evidence ledger. Export filenames/object paths are generated IDs. Signed download URLs are short-lived and issued after workspace authorization; deletion revokes or invalidates retained exports. Archive imports and arbitrary uploaded documents are deferred until separate parser isolation is tested.

## Rate limits and resource abuse

Validate query length, selected connector enums, date ordering, result caps, API JSON size and schedule bounds. Proposed pilot limits: 10 control mutations/minute/user, 60 reads/minute/user, 1 active deep run/workspace, small deployment-wide worker concurrency. Persist shared limits rather than using per-process counters. Add per-IP abuse controls without retaining unnecessary IP data. Cap DB connections, queue length, total fetched bytes, model calls/tokens, export size and monitor count.

Atomic quotas prevent parallel requests overspending allocations. Circuit breakers prevent retry storms. Billing/unknown entitlement blocks calls. Resource limits apply to expensive failures too. Egress, logging and registry charges need separate infrastructure controls; provider zero-cost mode is not a cloud billing cap. Avoid logging attacker-provided unbounded data.

## Data rights and privacy

Collect public research evidence necessary for the user's question. No private groups/messages, contact harvesting, facial identification, sensitive personal inference or account-member enumeration. Public handles are retained only when needed for source attribution; no unnecessary profile enrichment. Respect provider/platform retention, refresh, deletion, attribution, commercial-use and AI-use restrictions. Robots compliance alone is not authorization.

Telegram AI ingestion stays blocked pending rights and consent meeting [content licensing terms](https://telegram.org/tos/content-licensing). Reddit research/commercial use stays gated by [official access policy](https://support.reddithelp.com/hc/en-us/articles/14945211791892-Developer-Platform-Accessing-Reddit-Data). Free inference may have data-use terms unsuitable for confidential content; classify prompts and require eligible routes before sending them externally. User region/consent requirements remain an activation gate, not an assumed permission.

Provide workspace export/delete, credential revocation, source takedown and report invalidation workflows. Record retention and deletion provenance; backups age out under documented policy. Avoid preserving prohibited content merely to keep citations clickable. Derived sentiment/trend/entity outputs disclose sampling and uncertainty and must not present personal speculation as established fact.

## Supply chain and incidents

Pin dependencies, image digests and CI actions; generate SBOM/license inventory, scan secrets and known vulnerabilities, and review reachable high-risk advisories before each release. No remote install scripts or arbitrary package versions at runtime. Use least-privilege CI tokens, protected deployment environments and OIDC where available. Do not grant production secrets to untrusted pull requests. License text and package metadata must be reconciled before adoption.

Log structured redacted auth/authorization/credential/dispatch events; retain correlation IDs without raw secrets or source content. Alert on sustained auth failures, tenant-isolation violations, blocked private-IP requests, quota anomalies and stalled jobs. Incident sequence: disable affected route/connector, revoke/rotate compromised keys, cancel suspect runs, preserve permitted redacted evidence, assess affected tenants, invalidate compromised reports/cache/exports, restore from verified backups and document remediation. Maintain administrative kill switches for inference, crawling and job admission. Recovery tests include key rotation and restore, not just app restart.

## Security release evidence

Required: cross-tenant RLS/API/storage/export tests; secret round-trip/redaction/rotation tests; SSRF address/redirect/rebinding/subresource suite; XML/decompression/parser limits; prompt-injection corpus; XSS/CSV/PDF tests; race tests for leases/quotas/cancellation; provider paid-route denial; least-privilege deployment identity review; backup restore and deletion verification. Controlled fixtures are allowed only in tests. No test is marked passed in this planning release.

## Phase 4 update - 2026-12-08

The optional AI gateway is implemented. See AI_ARCHITECTURE.md, AI_PROVIDER_SETUP.md, AI_SECURITY.md and AI_EVALUATION_REPORT.md for current behavior. Current schema: 33 tables, migration head 0006_ai_quota. Authenticated /v1/ai routes cover providers/credentials/configuration, metadata tests, job budgets, requests/events/cancellation, bounded tools and usage. Generated OpenAPI is authoritative. Earlier empty-AI and 27-table statements describe historical Phase 3. No live inference is verified.
