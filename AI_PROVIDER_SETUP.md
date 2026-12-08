# Provider setup

No provider credentials are included. The application works without them. Do not paste keys into source files, browser storage, screenshots or chat. Use the signed-in Providers screen to save a BYOK key, grant data consent, test catalog access, select discovered models and enable the provider. The test is metadata-only, not an inference smoke test.

## Official account steps

| Provider | Obtain credentials and verify eligibility |
| --- | --- |
| Gemini | Sign in to [AI Studio](https://aistudio.google.com/apikey), create/select a project and create its API key. Review [pricing](https://ai.google.dev/gemini-api/docs/pricing), [terms](https://ai.google.dev/gemini-api/terms), region and content-use policy. Selected free tiers vary; EEA/Switzerland/UK API clients require paid services under the current terms. A billed project is not a free-only hard stop. |
| Groq | Sign in to [Groq Console](https://console.groq.com/keys), create a project key and inspect its actual organization/model [limits](https://console.groq.com/docs/rate-limits). Review [data handling](https://console.groq.com/docs/your-data). Confirm free plan/no overage in the account. |
| NVIDIA | Sign in to [NVIDIA Build](https://build.nvidia.com/), accept Developer Program/model terms, open an API model and generate an API key. Hosted access is [prototyping access](https://docs.api.nvidia.com/nim/docs/product), not assured free production entitlement. Production routing stays blocked. |
| OpenRouter | Sign in to [OpenRouter keys](https://openrouter.ai/settings/keys), create a key and inspect account limits; do not purchase credits. Select a discovered exact free variant. Current [limits](https://openrouter.ai/docs/api_reference/limits) include 20 requests/minute and 50/day below the historical purchase threshold; higher allowances require prior purchases. Inspect provider retention/ZDR and account controls. |
| Cerebras | [Cloud console](https://cloud.cerebras.ai/) provides keys after account setup. Current [trial](https://inference-docs.cerebras.ai/support/rate-limits) requires a verified payment method, grants $5 for 30 days and is not recurring free access. Do not add a payment method for this phase; strict execution is blocked. |
| GitHub Models | [Retired July 30, 2026](https://docs.github.com/en/github-models). There are no supported activation steps or active adapter. Do not substitute a paid Azure endpoint. |
| Hugging Face | Create a narrowly scoped inference token in [token settings](https://huggingface.co/settings/tokens) if independently needed. Current [pricing](https://huggingface.co/docs/inference-providers/pricing) grants free accounts no included inference credits; strict execution is blocked. Do not buy credits. |
| Cloudflare | In [dashboard](https://dash.cloudflare.com/), select the account and copy Account ID. Create a custom API token scoped to that account with Workers AI Read/Edit permissions following the [REST guide](https://developers.cloudflare.com/workers-ai/get-started/rest-api/). Enter token and Account ID. Workers Free has [10,000 neurons/day](https://developers.cloudflare.com/workers-ai/platform/pricing/); exclude models requiring billing/prepaid access. Review [data usage](https://developers.cloudflare.com/workers-ai/platform/data-usage/). |
| Mistral | [La Plateforme](https://console.mistral.ai/) exposes workspace API keys. Current [Free mode](https://docs.mistral.ai/admin/billing-usage/usage-limits) has no API usage; eligible paid API access is required. Do not fund the account; strict execution is blocked. |
| DeepSeek | [Official platform](https://platform.deepseek.com/) exposes API keys. [Official API inference is paid](https://api-docs.deepseek.com/quick_start/pricing/). The adapter is implemented but strict execution is blocked. Free consumer chat does not grant API access. |

Limits above are documentation observations on 2026-12-08, not tested account entitlements. Review exact model license, commercial/production permission, region and privacy policy before activation. Where eligibility cannot be established, leave the route unavailable.

## Server configuration and approval

Start with `.env.example`: approvals `[]`, application credentials `{}`, region `unverified`, concurrency two. Keep real values in ignored `.env` locally or server secrets in production. Never use a NEXT_PUBLIC variable for credentials. No new cloud service or account is required.

For shared capacity, `LATTICE_AI_APPLICATION_CREDENTIALS` is a JSON object keyed by provider, each containing `api_key`, optional `account_id`, and explicit `workspace_ids`. BYOK is the default; the UI must explicitly choose application capacity. A workspace cannot borrow another user's key.

After catalog discovery, the deployment owner runs `.venv\Scripts\python.exe scripts/ai-credential-fingerprint.py --help` and supplies the owned workspace UUID, provider and key source to obtain the fingerprint without printing the key. Verify account/model hard stops independently. Set `LATTICE_AI_REGION` to the actual permitted region.

`LATTICE_AI_FREE_APPROVALS` is a JSON array matching `FreeApproval` in `services/api/src/lattice/ai/schemas.py`. Every receipt requires `workspace_id`, `provider`, `model_id`, `credential_sha256`, stable upstream account/project `quota_scope`, `key_source`, timezone-aware `reviewed_at` and `expires_at` no more than 24 hours apart, official `source_url`, `region`, and true `account_free_only`, `no_overage`, `data_policy_reviewed`. Also supply verified context/output limits, capabilities, request/token limits for minute/day/month and concurrency (one or two). `production_allowed` and `commercial_allowed` default false and require evidence before enabling production. Do not copy guessed limits or fabricate an approval to bypass unavailable status.

Restart API and worker after environment changes. Save a positive job budget in Providers, select owned evidence and submit a bounded request. Invoke the existing authenticated worker schedule. First live smoke testing must use a minimal non-sensitive prompt, inspect actual reported usage/cost and document the result separately from metadata access. No such inference test has been run in this delivery.

Key rotation requires saving the new key, catalog re-test and a new matching receipt; preserve the same account quota scope. Revoke in the UI and upstream console when compromised. Fresh manual approval is an owner operation, not a requirement to run a permanent local computer; production uses the existing hosted API and bounded worker architecture.
