# Reference repository audit

Reviewed: 2026-12-08. Scope: upstream repository pages, license files, dependency/build manifests, representative implementation and deployment files linked below. This is a source-level architecture review, not an exhaustive code/security audit. No repositories were cloned, installed, executed, merged, or vulnerability-scanned. No upstream test suite or connector was run. Browser-indexed branch snapshots can differ; links below identify the inspected branch, not an immutable release pin. Pin exact revisions and generate a dependency/license inventory before integration.

## Decisions

| Repository | Decision | Initial runtime dependency? | Main reason |
| --- | --- | --- | --- |
| Agent Reach | Reference only | No | Desktop/browser/CLI assumptions and platform access risks |
| Crawl4AI | Optional isolated extraction adapter | No | Browser resource and security footprint; attribution review |
| SearXNG | Optional remote HTTP connector | No | Needs an authorized instance; no free reliable public API promise |
| LiteLLM | Optional SDK behind owned policy abstraction | No | Useful compatibility; cost eligibility remains application-owned |
| GPT Researcher | Reference only | No | Full framework duplicates orchestration; license metadata conflict |
| RSSHub | Optional remote feed adapter | No | Route-specific permissions and deployment limits; current AGPL |
| Perplexica → Vane | Reference only | No | Existing full-stack product and local persistence assumptions |
| spaCy | Deferred Python batch library | No | Useful entities later; memory/language/model-license costs |
| Telethon | Blocked/deferred library candidate | No | Upstream moved; session and Telegram content-use restrictions |

No complete upstream application, persistent LiteLLM proxy, local LLM server, dedicated Redis cluster, or bundled social scraping CLI is necessary for the first release. Integration means a small adapter at a documented boundary, not a wholesale fork.

## Agent Reach

[Repository/maintenance surface](https://github.com/Panniantong/Agent-Reach), [manifest](https://raw.githubusercontent.com/Panniantong/Agent-Reach/main/pyproject.toml), [X implementation](https://raw.githubusercontent.com/Panniantong/Agent-Reach/main/agent_reach/channels/twitter.py).

MIT; manifest version 1.6.1, Python ≥3.10, requests/loguru/PyYAML and a pinned yt-dlp dependency. The inspected X adapter is experimental and delegates to OpenCLI with Node/Chrome prerequisites and a dedicated logged-in browser. Its setup checks do not prove a platform connector works from a cloud IP. Repository has development/test infrastructure; deployment reliability was not tested.

Use capability declarations and diagnostics as design references. Do not invoke installer/setup scripts in production or inherit browser sessions. CLI subprocesses, changing upstream tools, cookie access, platform restrictions and IP blocking create a poor multi-tenant serverless boundary. Official API adapters should fail on denied access instead of falling back to this browser path. No authentication-free universal coverage claim is adopted.

## Crawl4AI

[Repository](https://github.com/unclecode/crawl4ai), [license including attribution addendum](https://github.com/unclecode/crawl4ai/blob/main/LICENSE), [manifest](https://github.com/unclecode/crawl4ai/blob/main/pyproject.toml), [crawler implementation](https://raw.githubusercontent.com/unclecode/crawl4ai/main/crawl4ai/async_webcrawler.py).

Repository advertises a recent 0.9.6 release and optional hosted service; these are not runtime validation. Python ≥3.10; Playwright/Chromium, native libraries, extraction packages and a vendor-prefixed LiteLLM dependency enlarge the image. Async crawler exposes caching and batch dispatch. Upstream describes Apache-2.0 but its license file also includes an attribution requirement: preserve notices and resolve the exact pinned terms before distribution.

Integrate only after static extraction proves insufficient, through a separately permissioned ephemeral worker. Disable arbitrary JS/hooks, file/raw schemes and uncontrolled browser subrequests. It needs no login for ordinary public pages; authenticated sites require separate permission. Hosted API requires its own key and quota; hosted free credits are not assumed in capacity. Cloud container compatibility is plausible, but sandbox, memory, cold-start and egress tests are release gates. Never use antibot options to bypass access restrictions.

## SearXNG

[Repository](https://github.com/searxng/searxng), [license](https://github.com/searxng/searxng/blob/master/LICENSE), [requirements](https://raw.githubusercontent.com/searxng/searxng/master/requirements.txt), [web API implementation](https://raw.githubusercontent.com/searxng/searxng/master/searx/webapp.py), [search API](https://docs.searxng.org/dev/search_api.html).

AGPL-3.0-or-later. Python/Flask, lxml, curl_cffi and Valkey client dependencies; limiter/cache deployment needs separate evaluation. Current documentation is dated December 2026, a maintenance signal rather than an uptime guarantee. Search JSON is configurable; many instances do not permit it. Query engines can be blocked or require authentication, and aggregation does not grant downstream data rights.

Use an authorized configurable HTTPS endpoint with timeouts and capability tests. No random public-instance rotation, no uptime dependency on volunteer endpoints, and no first-party persistent instance in the baseline. A scale-to-zero container is technically possible but has cold starts and upstream-IP reliability concerns. Keep modified AGPL service source obligations and distribution notices visible; API separation is not a substitute for assessing license obligations. No local/cloud instance was tested.

## LiteLLM

[Repository](https://github.com/BerriAI/litellm), [license boundaries](https://raw.githubusercontent.com/BerriAI/litellm/main/LICENSE), [manifest](https://raw.githubusercontent.com/BerriAI/litellm/main/pyproject.toml), [router](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/router.py).

Core MIT; enterprise directory has separate terms. Manifest version 1.114.0 supports Python ≥3.10,<3.16 with HTTP/OpenAI clients, tokenizers and many dependencies; proxy extras add a wider service stack. Current router delegates to configuration/core layers, so older integration examples need version validation. Large code/test activity indicates ongoing maintenance, not absence of supply-chain risk.

Keep optional SDK integration behind our own async protocol. A persistent proxy is unnecessary initially. Provider API keys are still required; compatibility never implies free usage. Never inherit an unrestricted fallback list, remote pricing updates, telemetry, arbitrary base URLs or enterprise-only controls. Before adoption pin hashes, review install artifacts and release advisories, disable unused callbacks, and run provider contract and paid-route-denial tests. Quota reservations and free-route authorization belong outside the library. No SDK/provider test performed.

## GPT Researcher

[Repository](https://github.com/assafelovic/gpt-researcher), [current main manifest](https://raw.githubusercontent.com/assafelovic/gpt-researcher/main/pyproject.toml), [license](https://raw.githubusercontent.com/assafelovic/gpt-researcher/main/LICENSE), [agent](https://raw.githubusercontent.com/assafelovic/gpt-researcher/master/gpt_researcher/agent.py), [deep research](https://raw.githubusercontent.com/assafelovic/gpt-researcher/main/gpt_researcher/skills/deep_research.py).

Important mismatch: repository LICENSE is Apache-2.0 while inspected main package metadata says MIT. Main manifest version 0.17.0 requires Python ≥3.12; older master snapshot reports 0.15.1 and ≥3.11. Do not combine these snapshots as one release. Broad LangChain/LangGraph, document, browser, provider and export dependencies need transitive license review.

Use planning, bounded investigation and research/writer separation as references. Its framework would duplicate our durable execution and source ledger. Search and model credentials depend on configured retrievers/providers; never assume defaults meet zero-cost policy. Configurable URLs, scraping and optional tools expand SSRF/injection exposure. Current repository activity exists; actual maintenance response and security posture were not tested. Full-stack deployment is possible on containers but does not itself provide scale-to-zero resumability or free hosting. Resolve the license mismatch before copying code or installing.

## RSSHub

[Repository](https://github.com/DIYgod/RSSHub), [license](https://raw.githubusercontent.com/DIYgod/RSSHub/master/LICENSE), [manifest](https://raw.githubusercontent.com/DIYgod/RSSHub/master/package.json), [Telegram route](https://raw.githubusercontent.com/DIYgod/RSSHub/master/lib/routes/telegram/channel.ts), [Worker configuration](https://raw.githubusercontent.com/DIYgod/RSSHub/master/wrangler.toml).

Current manifest/license are AGPL-3.0, not the MIT license found in older descriptions. TypeScript/Node runtime, route-specific fetch/parsing, cache and browser/MTProto options. Repository documents continuing route maintenance; each route remains independently fragile. Inspected Worker configuration distinguishes CPU-limited free execution from browser bindings requiring paid capability; this is not universally free deployment.

Consume expressly permitted remote feeds through the RSS adapter, preserving original item links and route provenance. Prefer publisher-native feeds. Do not install all routes, transmit social cookies to third-party instances or treat feed availability as data-use permission. Self-host only after route, license and capacity review. A Telegram RSS conversion does not resolve Telegram AI/content restrictions. Test exact routes, content dates, pagination, deletion and rate limits before enabling. No feed route tested.

## Perplexica / Vane

[Supplied URL redirects to Vane](https://github.com/ItzCrazyKns/Perplexica), [package manifest](https://raw.githubusercontent.com/ItzCrazyKns/Vane/master/package.json), [license](https://raw.githubusercontent.com/ItzCrazyKns/Vane/master/LICENSE), [deployment composition](https://raw.githubusercontent.com/ItzCrazyKns/Vane/master/docker-compose.yaml), [implementation tree](https://github.com/ItzCrazyKns/Vane/tree/master/src/lib).

MIT; inspected package version 1.12.2. Next.js, provider SDKs, Playwright, Readability/jsdom, local SQLite and optional Ollama dependency. The deployment mounts a data volume and restarts the application; it is a full application with persistence expectations, not a serverless research library. Repository is available under its new name; no runtime build or issue-response assessment performed.

Reference the source/report interaction and search workspace patterns. Do not merge its UI/backend or assume old Perplexica SearXNG deployment instructions describe current Vane. External inference needs provider credentials and cost review; local inference is excluded. Replacing SQLite, authentication and job lifecycle would be more invasive than a small purpose-built service. Public URL extraction and HTML rendering require independent security controls. No mandatory component from this repository is needed.

## spaCy

[Repository](https://github.com/explosion/spaCy), [license](https://raw.githubusercontent.com/explosion/spaCy/master/LICENSE), [runtime dependencies](https://raw.githubusercontent.com/explosion/spaCy/master/setup.cfg), [build manifest](https://raw.githubusercontent.com/explosion/spaCy/master/pyproject.toml), [pipeline implementation](https://raw.githubusercontent.com/explosion/spaCy/master/spacy/language.py).

Library MIT; model packages have their own license/version/language metadata and must be assessed separately. Python/Cython, NumPy and Thinc introduce native wheel compatibility and model-memory concerns. Repository exposes contemporary Python/build support; we did not benchmark accuracy or installation. No external account or paid inference is required for installed CPU models.

Defer until social/entity phases, then use an optional batch adapter in a container with a pinned small model. Persist mention offsets and model version; do not equate NER with identity resolution, relationship truth or sentiment validation. Run only required pipeline components, restrict document size and avoid runtime model downloads/custom untrusted pipeline code. Scale-to-zero CPU jobs are suitable subject to measured cold starts and memory. Multilingual coverage and model accuracy are outstanding gates.

## Telethon

[Requested repository](https://github.com/LonamiWebs/Telethon), [move notice/usage](https://raw.githubusercontent.com/LonamiWebs/Telethon/v1/README.rst), [MIT license](https://raw.githubusercontent.com/LonamiWebs/Telethon/v1/LICENSE), [message client](https://raw.githubusercontent.com/LonamiWebs/Telethon/v1/telethon/client/messages.py), [new upstream](https://codeberg.org/Lonami/Telethon).

GitHub repository is archived (2026-02-21); README points to Codeberg. Codeberg contents were unavailable through the research tool, so current successor maintenance/version is unverified. Async MTProto client; requires Telegram application ID/hash and usually a logged-in account/session for user-history access. Bot access is narrower. Session material grants account access and must be encrypted and serialized per account; respect flood waits.

Do not integrate for the initial release. Future bounded polling could use a verified maintained release without a permanent listener, but not a shared SQLite session file across workers. Review dependency and package provenance at that time. More fundamentally, [Telegram content licensing](https://telegram.org/tos/content-licensing) restricts AI-related collection/use: public channel status is insufficient permission. Keep both Telethon and RSS-derived Telegram AI ingestion blocked until the required rights/consents are documented. No account/API tests performed.

## Adoption gate for every dependency

Capture immutable revision, package/image hash, actual dependency lockfile and SBOM; review source/license discrepancies and security advisories; run isolated install/build and relevant contract tests; document notice obligations, secret access and outbound hosts. Current branch review does not satisfy this gate. Select only the minimum required extras. Release approval requires no unexplained critical/high reachable vulnerabilities and a recorded mitigation for accepted findings.
