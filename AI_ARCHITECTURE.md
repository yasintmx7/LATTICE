# Phase 4 AI architecture

Implemented 2026-12-08 on `ai-infrastructure`. The existing FastAPI/PostgreSQL worker and Next.js interface now provide an optional, tenant-scoped AI gateway. Upload research continues without AI credentials. No provider inference has been verified live.

The gateway separates adapters, discovered model metadata, deployment-owner free-access receipts, routing policy, durable tasks, atomic quota reservations, validated outputs and private cache entries. HTTP runs outside database transactions. Workers perform bounded ticks; no dedicated VPS, local model, autonomous research loop or permanent worker is required. Existing scheduled worker invocation remains a deployment prerequisite.

Nine real transport adapters implement discovery, generation and supported streaming/embedding operations. GitHub Models is represented as retired, without a fabricated transport. Provider metadata does not establish billing entitlement. Unsupported or unknown capabilities stay unavailable. Vision header validation is preparatory; image analysis remains disabled for the later phase.

Six new tables bring the schema to 33 tables. Migrations `0003_ai` through `0006_ai_quota` add the gateway, reported cost accounting, credential-bound model discovery and shared account quota scopes. Private credentials use authenticated encryption and forced tenant RLS. Tasks, attempts, chunks and cache entries persist across worker invocations.

## Reference assessment

Reviewed the requested official repositories and documentation; none was installed as a new dependency. Existing pinned HTTPX and Pydantic provide the equivalent bounded adapter and validation layer, avoiding overlapping proxy frameworks and additional runtime services. This is an architectural assessment, not an upstream security audit.

| Reference | Decision |
| --- | --- |
| [LiteLLM](https://docs.litellm.ai/docs/) | Useful unified-provider design; a proxy and broad dependency surface are unnecessary for nine bounded adapters. |
| [Pydantic AI](https://ai.pydantic.dev/) | Typed results inform the design; no agent framework or autonomous loop is needed. |
| [Instructor](https://python.useinstructor.com/) | Existing Pydantic validates explicit schemas; retries are persisted by the worker. |
| [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) | Existing durable SQL workflow owns checkpoints; avoid a second orchestration system. |
| [AISuite](https://github.com/andrewyng/aisuite) | Similar abstraction; native Gemini/Cloudflare and local quota policy need explicit control. |
| [Vercel AI SDK](https://ai-sdk.dev/docs/introduction) | Python backend owns secrets and inference; browser polls persisted chunks. |
| [Hugging Face Tokenizers](https://huggingface.co/docs/tokenizers/index) | No tokenizer/model downloads. Conservative UTF-8 byte reservations are explicitly estimates. |
| [GPTCache](https://gptcache.readthedocs.io/en/latest/) | Private exact PostgreSQL cache avoids embedding costs and semantic cross-tenant matches. |
| [Langfuse](https://langfuse.com/docs) | Local metadata ledger and structured logs suffice; no external content telemetry. |
| [Promptfoo](https://www.promptfoo.dev/docs/intro/) | Pytest supplies deterministic contract/adversarial checks. Semantic model evaluation awaits live access. |
| [Guardrails](https://github.com/guardrails-ai/guardrails) | Bounded Pydantic schemas and evidence reference checks; no remote validators. |
| [Tenacity](https://tenacity.readthedocs.io/en/latest/) | Retry concepts retained; durable retry timestamps replace sleeping inside ephemeral workers. |

No new dependency licenses are introduced; existing lockfiles and notices remain authoritative. Reconsider framework adoption only when measured complexity justifies it. OpenTelemetry export is not configured; private research is not exported to external observability.

See [routing](AI_ROUTING_POLICY.md), [security](AI_SECURITY.md), [setup](AI_PROVIDER_SETUP.md) and [evaluation](AI_EVALUATION_REPORT.md).
