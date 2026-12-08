# Connector matrix

## Implemented Phase 3 exception

The owned-upload connector is implemented and locally tested for workspace-scoped text/CSV/JSON search, extraction, metadata, health and authentication context. It preserves null unknown authors/publication/engagement and actual hashes. Images/PDFs are privately stored but extraction remains unavailable. See [CONNECTOR_SDK.md](CONNECTOR_SDK.md) and [TEST_REPORT.md](TEST_REPORT.md). All public platform rows below remain proposed/unrun; no Agent Reach, Crawl4AI, SearXNG or RSSHub collection is activated.

Reviewed 2026-12-08. Every row is a proposed adapter, not a functioning integration. **Actual local test status for all operations in every row: NOT IMPLEMENTED / NOT RUN.** Official documentation and source-code inspection are research evidence only. No credentials, platform approvals, authorized search instance or target deployment exist in this workspace.

## Status and activation rules

Keep separate `implementation_state`, `access_state`, `test_state` and per-operation `enabled` values. A connector may fetch URLs without supporting search, or search without access to full text or metrics. Metadata-only discovery is never labeled full-content research. A checked badge requires a dated test record identifying adapter version, operation, endpoint, deployment region, credential tier (no secret), result IDs/URLs, pagination, normalized fields and failures. Revalidate when upstream or access policy changes; stale evidence is marked stale. Unsupported operations return typed errors, never silent substitutions.

| Source / planned phase | Candidate operations | Authentication and dependencies | Limits, permissions, cost and coverage | Initial disposition / tests |
| --- | --- | --- | --- | --- |
| X / Twitter — gated | Official post search, public account activity, available engagement snapshots | Developer app/bearer or OAuth; HTTP API | Current access is credit-based pay-per-use; no guaranteed recurring free research access. No session-cookie scraper | Disabled in zero-cost mode; NOT RUN |
| Facebook — gated | Approved Page search/posts/comments/engagement | Meta app, access token, scope/app review; Graph API | Public Page access feature is scoped; no universal people/group feed. Approval and allowed use must match product | Disabled pending review; NOT RUN |
| Instagram — gated | Authorized professional-account media/comments/insights; permitted discovery only | Meta app and relevant Instagram login/scopes; HTTP | Professional-account management access is not a universal public-post search license; fields vary by permission | Disabled pending operation review; NOT RUN |
| Reddit — gated | Approved public posts/comments/community activity or researcher access | Approved application, OAuth or designated research program | Research requires RFR; commercial use requires permission/contract. Do not promise ordinary Data API eligibility for this product | Disabled pending written access classification; NOT RUN |
| YouTube — 5 | Video/channel search, metadata, public comments, engagement snapshots; authorized captions | API key for public data; OAuth where required; Data API | Per-project quotas and policy refresh/deletion requirements. Caption download needs edit permission; no arbitrary-video transcript promise | Candidate after quota/access checks; NOT RUN |
| GitHub — 2 | Repository/issue searches, public releases/issues/discussions where API permits, repository activity | HTTP REST/GraphQL; scoped token recommended; code search may require authentication | Public resource visibility, search-specific and secondary limits; no private repo ingestion by default | Initial candidate; NOT RUN |
| LinkedIn — gated | Approved organization/member-authorized activity and analytics within product scopes | Approved LinkedIn product, OAuth and organization roles | Broad public profile/post scraping is excluded. Marketing API approval is not universal social intelligence access | Disabled; NOT RUN |
| Telegram public channels — blocked | Potential authorized bounded history/polling; public message links | App ID/hash and user session with Telethon or a permitted source-specific endpoint | AI/content licensing and consent gate; sessions/flood waits; public preview/RSS is not a bypass. No private chats/member enumeration | Blocked pending permission and maintained upstream review; NOT RUN |
| TikTok — gated | Approved Research Tools queries or authorized account display | Research approval / client credentials or product OAuth | Research eligibility is limited by institution/use/geography; not general commercial access. Display API does not imply global search | Disabled; NOT RUN |
| Bluesky — 2/5 | Public post search, author feed, thread, available public counts | Public AppView HTTPS where supported; authenticated route only if required | Endpoint authentication and search coverage must be tested; no complete firehose/history guarantee; counts are observations | Initial candidate for selected-source search; NOT RUN |
| General websites — 2/4 | User-supplied public URL fetch and extraction; optional web search | HTTP + safe parser; optional permitted remote SearXNG; optional isolated Crawl4AI | No login/paywall/CAPTCHA bypass; robots and terms checks; browser/subresource SSRF defense. URL fetch is not general-web search | Static fetch candidate; search conditional; NOT RUN |
| News — 2/5 | Publisher RSS, permitted article fetch, feed-local keyword search | Native feeds/HTTP; publisher-specific rights | No universal news wire; syndication clustering; paywalls and redistribution rights; feed snippets may be all that is available | Initial RSS coverage candidate; NOT RUN |
| RSS / Atom — 2/6 | Fetch, discover known feeds, poll with ETag/Last-Modified, search collected items | HTTP + feed parser; optional approved RSSHub endpoints | No global search from RSS alone; disable external XML entities; preserve item GUID/link; route-specific permissions | Initial candidate; NOT RUN |
| Wikipedia — 2 | Text search, page content/revisions and references | MediaWiki API, identifying User-Agent | Citation/attribution and share-alike obligations for copied text; secondary source; preserve revision permalink and language | Initial candidate; NOT RUN |
| Academic — 2/5 | Crossref metadata search/DOI lookup; later arXiv/OpenAlex adapters | HTTP; service-specific identification/key where required | Metadata/abstract rights differ from full text; label preprints/retractions; no paywall bypass. Additional services need separate tests | Crossref initial, other services deferred; NOT RUN |
| Financial markets — 5 | SEC filings/XBRL initially; optional approved macro/price APIs | SEC identifying User-Agent; other sources may need free keys/licenses | SEC is not a real-time price feed. Price latency, exchange redistribution and corporate-action coverage need separate evaluation | Filings candidate; real-time markets deferred; NOT RUN |
| Blockchain / DeFi — 5 | DefiLlama public protocol/TVL endpoints; optional CoinGecko Demo prices; later bounded RPC reads | Public HTTPS; Demo key for relevant CoinGecko service; RPC source config | Free/Pro endpoints separate; timestamps/units/chain/block required; RPC quotas and reorgs. No full-chain indexing or premium endpoint fallback | Candidate subset only; NOT RUN |

## Source documentation supporting the access assessment

- [X developer access and current pricing](https://developer.x.com/): metered access is incompatible with a default promise of free social search.
- [Meta Page Public Content Access](https://developers.facebook.com/documentation/development/features-reference/page-public-content-access) and [Instagram Platform](https://developers.facebook.com/documentation/instagram-platform): permissioned access to specified content, not unrestricted social indexing.
- [Reddit developer and research access](https://support.reddithelp.com/hc/en-us/articles/14945211791892-Developer-Platform-Accessing-Reddit-Data): research-program and commercial-permission gates determine eligibility.
- [YouTube quotas](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits) and [caption downloads](https://developers.google.com/youtube/v3/guides/implementation/captions): quota allocation is project-specific; caption download requires authorized editing access.
- [GitHub REST limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api): shared account, search and secondary limits must be respected.
- [LinkedIn increasing access](https://learn.microsoft.com/en-us/linkedin/marketing/increasing-access): product-tier approval is required for expanded capabilities.
- [Telegram API terms](https://core.telegram.org/api/terms) and [content licensing](https://telegram.org/tos/content-licensing): access to public content does not grant general AI ingestion rights.
- [TikTok Research Tools](https://developers.tiktok.com/products/research-api/): qualified researchers in listed regions can apply; the product is not blanket commercial access.
- [Bluesky public API guidance](https://docs.bsky.app/docs/api/app-bsky-feed-get-feed) and [current endpoint reference](https://endpoints.bsky.app/): operation authentication/capability must be confirmed at integration.
- [SearXNG API](https://docs.searxng.org/dev/search_api.html), [RSSHub audit](REPOSITORY_AUDIT.md), [MediaWiki search](https://www.mediawiki.org/wiki/API:Search), [Crossref REST](https://www.crossref.org/documentation/retrieve-metadata/rest-api/).
- [SEC developer resources](https://www.sec.gov/about/developer-resources), [DefiLlama API](https://api-docs.defillama.com/), [CoinGecko API](https://docs.coingecko.com/). Metrics must disclose their source and availability window.

## Required connector tests before enabling an operation

1. With approved credentials and an identified target, return actual source IDs and original URLs; validate normalized schema and sample content against upstream.
2. Exercise empty, missing/deleted content, pagination, duplicates, date boundary/unknown date, language and public/private visibility cases.
3. Verify 401/403/429, Retry-After, timeout, circuit breaker, cancellation, per-account concurrency and partial fan-out behavior. No retries on permanent denial.
4. Test malicious URLs, redirects, DNS rebinding, oversized/compressed responses and HTML/XML injection. A connector using provider-supplied links still passes URL policy.
5. Verify observed engagement time, missing-field semantics, item edits/deletions and source-specific retention/attribution. Missing metrics stay null, not zero.
6. Run a small deployment-region smoke test to expose cloud-IP blocking; record actual cost/quota consumption and confirm no paid endpoint was reachable.

Tests may use controlled fixtures for deterministic failures, clearly separated from live qualification; fixtures must never appear in production research. Unavailable credentials/access leave tests pending, not passed.
