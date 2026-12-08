# AI provider matrix and routing policy

Reviewed 2026-12-08. Phase 4 implements nine transport adapters and a retired GitHub descriptor. **No authenticated live discovery or inference has been run**; isolated adapter and policy tests are reported in AI_EVALUATION_REPORT.md. Service terms change; recheck account, region, model, data handling and pricing at activation. A catalog listing is not free entitlement. Chat subscriptions are not API credits. Historical candidate decisions below are superseded by the implemented strict policy: trial and paid routes are blocked; no trial execution mode is exposed.

Official DeepSeek has an implemented compatible adapter but is paid and excluded from strict routing: [official pricing](https://api-docs.deepseek.com/quick_start/pricing/). The public OpenRouter catalog check found no DeepSeek `:free` model; see the timestamped artifact. No alternative free DeepSeek route was verified.

## Provider assessment

| Provider | Current free-access assessment | Credentials / API approach | Discovery and limits | Decision and actual test status |
| --- | --- | --- | --- | --- |
| Google Gemini | Selected models have a free API tier; paid-only models/tools also exist. Free-tier content-use rules require review | AI Studio API key; native API adapter | Models list/get provides functionality/context metadata; pricing and account quota require separate evidence. Limits depend on project/model | Priority candidate with free-only project and reviewed data policy; NOT RUN |
| Groq | Free plan exists with model-specific request/token limits | Groq key; OpenAI-compatible adapter | Official model listing plus account limits/response headers; organization quotas are shared. Do not assume all catalog models or built-in tools are free | Priority candidate; NOT RUN |
| NVIDIA NIM | Developer Program hosted endpoints offered for prototyping; not an assured free production service | NVIDIA developer key; hosted catalog adapter | Catalog/model card plus documented endpoint support; model license and production entitlement individually reviewed. `/models` support must be tested | Experimental only, excluded from production routing until production-use eligibility proven; NOT RUN |
| OpenRouter | Explicit `:free` variants can work without purchasing credits; shared daily/minute limits and availability constraints | OpenRouter key; OpenAI-compatible API | Model catalog pricing/capabilities plus key/account limits. Use explicit free variants and zero-priced routes; never auto/default routing | Optional recurring-free fallback after policy tests; NOT RUN |
| Cerebras | Current offering is a bounded trial: verified payment method, $5 credit expiring after 30 days; no permanently recurring free tier | Cerebras key; compatible adapter candidate | Official model catalog and account limits; trial expiry/remaining entitlement must be known | Excluded from recurring zero-cost baseline; optional trial-only mode after separate activation; NOT RUN |
| GitHub Models | Retired July 30, 2026; catalog, inference and BYOK unavailable | No active integration | No discovery to implement for retired service | Unavailable; no automatic migration to Azure/paid service; NOT RUN |
| Hugging Face Inference Providers | Current free-user plan includes no monthly inference credits; credits purchase or paid plan required | HF token; routed API candidate | Provider/model metadata is not free entitlement; dedicated Endpoints are separate paid hosting | Disabled in zero-cost baseline; interface reserved only; NOT RUN |
| Cloudflare Workers AI | Workers Free includes 10,000 neurons/day; some models require a paid method or prepaid credits | Scoped Cloudflare token/account ID or server-side Worker binding | Account model catalog; inspect free-compatible model and neuron usage. UTC daily reset; fail when quota exceeded | Priority candidate on Workers Free with restricted model allowlist; NOT RUN |
| Mistral | Current Free mode has no API usage; API requests require prepaid pay-as-you-go or eligible paid plan | Mistral key; compatible adapter candidate | Catalog and org limits; creating a key in Free mode does not grant inference | Disabled in zero-cost baseline; NOT RUN |

## Evidence and freshness

- [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) documents limited free-model access and data-use differences; [model discovery](https://aistudio.google.com/api-reference/models) exposes metadata, not billing entitlement.
- [Groq rate limits](https://console.groq.com/docs/rate-limits) lists Free plan request/token caps; [models](https://console.groq.com/docs/models) describes supported catalog discovery. Account-specific quota is authoritative.
- [NVIDIA NIM FAQ](https://docs.api.nvidia.com/nim/docs/product) describes free prototyping access; [hosted API quickstart](https://docs.api.nvidia.com/nim/docs/api-quickstart) separates NVIDIA-hosted endpoints from downloaded NIM deployment. Self-hosted GPU NIM is excluded.
- [OpenRouter free variants](https://openrouter.ai/collections/free-models/) and [limits](https://openrouter.ai/docs/api_reference/limits): the free-variant allowance is limited; buying credits for higher caps is not part of the zero-cost plan.
- [Cerebras rate-limit and trial documentation](https://inference-docs.cerebras.ai/support/rate-limits) explicitly distinguishes the expiring trial from permanent free access.
- [GitHub Models retirement](https://docs.github.com/en/github-models) is the reason to disable this provider rather than promise an integration.
- [Hugging Face pricing](https://huggingface.co/docs/inference-providers/pricing) currently lists no included credits for free users.
- [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) describes free daily allocation, paid overage and model exceptions.
- [Mistral plan/usage limits](https://docs.mistral.ai/admin/billing-usage/usage-limits) states that Free mode API requests fail until eligible paid access is enabled.

Older free-provider lists conflict with several current official pages. Do not hard-code old claims or current marketing model names as durable policy.

## Provider abstraction

Internal operations: `discover_models`, `health`, `generate`, optional `embed`, `estimate_usage`, `normalize_error`. Normalize model ID/revision, context, supported modalities, structured output/tool support, max output, licensing/data restrictions, price components, account entitlement, expiry and provenance of that metadata. Native Gemini and Cloudflare adapters can coexist with compatible HTTP adapters. LiteLLM SDK remains optional; no hosted proxy required. Unsupported discovery falls back to a reviewed static registry marked `discovery_unavailable`, not guessed models.

Catalog refresh on activation and at most daily; cache catalog 24 hours. Price/entitlement eligibility expires sooner (proposed 24 hours; immediately invalidate on billing/tier changes). Newly discovered models default disabled pending review. Do not execute inference simply to discover models. A cheap test completion is still quota-consuming and must be explicitly budgeted. Health records distinguish auth, quota, outage, model retirement and feature incompatibility; health failure never authorizes a paid substitute.

## Zero-cost policy

Every request must pass all of these checks before a vendor call:

1. Provider and exact model/route are enabled by the workspace and deployment policy; all relevant terms permit this use and data class.
2. Known recurring free entitlement is current, or a separately enabled trial entitlement is valid. Trials never silently enter the default fallback pool.
3. The account is free-only/hard-stop where supported. For a metered free allocation (for example Workers AI) verify plan and remaining budget; a published nonzero unit price is permissible only inside a provider-enforced free allocation with no enabled overage.
4. All billable surfaces are covered: input/output/reasoning/cache writes, web grounding, images, tools, embeddings, search and routing fees. Unknown pricing blocks the call. Provider tools and hosted browsing default off.
5. Atomic quota/token reservations cover the maximum allowed request, including completion/reasoning caps and retry overhead. Cost budget remains USD 0.
6. The transport uses a fixed approved HTTPS origin and a bounded timeout. No arbitrary BYOK endpoint, model-specified URL or provider auto-router.

Never auto-top-up, enable billing, purchase credits, expand accounts or choose a paid replacement model. For OpenRouter restrict both requested model and routing choices to verified zero-priced variants; disallow unspecified downstream fallbacks. A BYOK account that can accrue charges and lacks verifiable enforcement is disabled in strict mode, even if the user labels it free.

Application controls cannot prevent a user changing their vendor account outside the application, nor guarantee an upstream billing system. Therefore claim zero-cost enforcement only for verified free-only/hard-stop routes. Recheck entitlement before dispatch; disable on uncertainty. Cloud infrastructure billing is a separate issue described in deployment.

## Task selection, fallback and rate limits

Select by task requirements first: small structured model for query planning/classification; context-capable model for evidence extraction; best evaluated grounded writing model for synthesis; deterministic code for numeric aggregation. Do not choose on advertised speed alone. Store task-specific eval scores and capability tests; no model is pre-certified here. Smaller contexts require explicit chunking; never silently truncate evidence or user constraints.

Candidate order is configured and deterministic after filtering for entitlement, privacy, required features/context, task budget, health and quota. Cache hit is considered before dispatch. Start with at most one retry per route and two alternative eligible providers per task, all within run limits. A fallback revalidates the same eligibility policy and records its reason/model.

Respect Retry-After and relevant reset headers, use jittered exponential backoff, and persist a future attempt time. Shared buckets are keyed to provider organization/project/credential scope, not individual model aliases where limits are shared. A 401/403 disables credentials/operation pending correction; do not retry as an outage. A 402 disables the route without purchasing credits. Repeated 5xx/timeouts open a circuit; half-open probes are bounded. A timeout has uncertain usage; retain a conservative reservation. Never rotate accounts or identities to evade quotas.

When all eligible routes are exhausted, checkpoint as `waiting_quota` with known retry time or `partial` at the deadline. Return retrieved evidence and an explicit missing-synthesis notice; do not generate a fake report. Quick Search remains available on accessible connectors without AI.

## Usage, caching and BYOK

Maintain append-only attempts with provider/model/revision, credential reference, run/step/task, reserved and observed input/output/reasoning/cached tokens, neuron units where relevant, latency, errors, monetary cost class and provider request ID. Unknown usage remains marked estimated/uncertain. Sum reservations atomically across concurrent workers and tenants; reconcile actual responses without double counting. Display observed versus estimated usage separately.

Cache key: workspace/privacy scope + provider/model revision + task/prompt version + policy hash + normalized user input + evidence hashes + structured-output parameters. Never reuse across tenants by default. Invalidate on source deletion, policy/revision changes or source-specific rights constraints. Proposed TTL: 1 hour for transient extraction/summaries, up to 24 hours for stable evidence tasks; financial/social freshness may require shorter or no cache. Cache retrieval is recorded but consumes no new inference tokens.

Credentials enter over TLS to a server endpoint, are AEAD-encrypted under an externally held versioned key, and are referenced by opaque ID. Decrypt only inside the authorized adapter. No plaintext read endpoint, client storage, logs or model context. Workspace admins can revoke/rotate and view last-used metadata. Secret scanning and cross-tenant tests precede public BYOK. Trial/paid provider settings may show unavailable explanations but cannot activate expenditure in strict mode.

## Provider qualification tests

For each activated route: authenticated catalog, small real completion, capability/context checks, usage parsing, secret redaction, denied paid model, 429 handling, quota exhaustion, account-tier unknown, model retirement, cache isolation and fallback with all paid alternatives excluded. Use controlled failure fixtures in tests plus actual deployment-region smoke tests. No provider is marked functional until these records exist.
