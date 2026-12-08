# Zero-cost policy

Zero-cost is mandatory in this phase. There is no paid execution switch. A working API key or a zero price in a public catalog does not prove that an account has free, non-overage access.

The deployment owner must verify the exact account, model, region, data policy, hard spending limit and production/commercial entitlement, then configure a credential-bound receipt expiring within 24 hours. The UI cannot create receipts. Missing, stale, unknown or paid eligibility fails closed. This manual gate is necessary because providers do not expose a universal billing-hard-stop verification API.

OpenRouter additionally requires an exact `:free` ID, known zero prompt/completion pricing and no nonzero price fields. Requests disable upstream fallback, require parameters, deny data collection, request ZDR and set zero maximum prices. These are requested provider controls, not independent proof of provider compliance. Other providers require an account-level free-only hard stop verified by the owner.

Cerebras trial credit, paid Hugging Face access, paid Mistral API and official DeepSeek are blocked. GitHub Models is retired. NVIDIA prototype access is development-only. Cloudflare models requiring billing are excluded even when other Workers AI models have a free allowance. No credits are purchased and no accounts are created by this implementation.

Estimated admitted monetary cost is zero. Vendor-reported cost remains unknown unless actually supplied. A positive reported cost is retained as an anomaly, fails the task and quarantines the route; it is never rewritten to zero. Local guards cannot reverse a provider charge or guarantee an external billing policy, so deployment-owner hard stops are essential.

See [provider evidence](AI_PROVIDER_MATRIX.md) and [quota accounting](QUOTA_MANAGEMENT.md).
