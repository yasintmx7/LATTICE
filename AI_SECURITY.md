# AI security boundaries

Provider credentials are server-side authenticated ciphertext, bound to workspace/provider/record identity. Responses expose only a short suffix and metadata. Forced RLS and authenticated workspace checks protect credentials, configuration, tasks, attempts, chunks and caches. Application keys are usable only by explicitly allocated workspace IDs. Browser password fields are cleared on submission and keys are not stored in browser persistence or query cache.

Outbound providers have fixed HTTPS origins; model IDs and Cloudflare account identifiers are constrained. HTTP disables environment proxies and redirects, bounds response/event/vector sizes and timeouts, and does not put keys in URLs. Closed error categories suppress vendor bodies that could echo secrets. Logs contain execution metadata, not prompts, keys, ciphertext or hidden reasoning.

Selected evidence must be owned, ready, unexpired and undeleted. Evidence is delimited as untrusted data. Pydantic bounds output size and shape; factual claims require selected evidence references, while interpretations/hypotheses require uncertainty. These checks do not establish semantic truth or eliminate prompt injection. AI text is rendered escaped. No generated shell, arbitrary SQL or unrestricted URL execution is available.

Only bounded read-only owned-evidence database search is executable, through an authenticated explicit tool endpoint. Other future tool descriptors are unavailable. Model tool proposals are validated but never automatically executed. Image analysis, identity recognition and sensitive visual inference are not enabled; preparatory PNG/JPEG header checks are not a full image decoder.

Cancellation, revocation, consent and source eligibility are checked before execution/publication. Already admitted external requests cannot be unsent; their observed usage is retained even when their output is discarded. Upload deletion clears related AI cache and derived task output/chunks. AI task content is scrubbed after 30 days by bounded retention maintenance; non-content usage metadata remains for accounting. Deployment must schedule maintenance and worker invocation.

Provider terms and data policies require owner review and explicit user consent before evidence leaves the backend. External tracing is disabled. No semantic cross-tenant cache, scraped credentials, unofficial endpoints, paid fallback or automatic account creation is used. Supabase/cloud production verification remains a separate deployment gate.
