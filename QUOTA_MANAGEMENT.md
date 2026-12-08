# Quotas and durable accounting

PostgreSQL advisory locking makes eligibility, quota checks and attempt reservation atomic. Global concurrency defaults to two, with per-account concurrency capped at two. Admission checks model calls and tokens per job, daily/monthly user limits and per-account minute/day/month request and token windows.

The owner supplies a stable `quota_scope` for the upstream account/project, shared across all its keys and workspaces. Its provider-bound hash persists on attempts; rotating keys does not reset account consumption. Credential fingerprints separately enforce key revocation and cache boundaries. Incorrectly declaring different scopes for one account would invalidate this protection; administrators must use actual upstream quota boundaries.

Input UTF-8 bytes plus overhead are a conservative reservation estimate, not provider token usage. Maximum output is reserved before HTTP. Returned usage is recorded when available; missing totals retain conservative charges. Unknown, interrupted and crashed calls do not refund ambiguous consumption. UTC day/month windows and rolling minute windows govern local limits; upstream remaining quota is unknown unless independently verified.

Retries and fallbacks consume the same job/user/account budgets. Exhaustion is explicit; a reset within the deadline may defer a task. Deadlines and hard job limits take precedence. No unbounded loops, worker sleeps or API-key cycling are used.

Private exact cache hits avoid model calls and record zero incremental inference, explicitly labeled cache. Keys include workspace, credential, model metadata, approval, prompt version, selected evidence/context and policy/budget configuration. TTL is bounded to 24 hours. Key/configuration changes and source deletion invalidate relevant entries. Retention maintenance removes expired entries; authorization/expiry checks apply before reuse.

The usage API groups actual attempts by provider, model, user and research job. Reported tokens and conservative charged tokens remain distinct. Latency, rate limits, validation failures, cache hits and unknown usage are visible; no synthetic health or cost figures are presented as measurements.
