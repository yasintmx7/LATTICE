# Deployment and cost feasibility

## Phase 3 deployment artifacts and current decision

The API now has a digest-pinned Python container definition, optional personal Vercel entry point and a manual Supabase Cron/Vault bootstrap. None is deployed. [FREE_TIER_FEASIBILITY.md](FREE_TIER_FEASIBILITY.md) supersedes older numerical limits below, including current Vercel Fluid compute and workflow quotas. [ENVIRONMENT_SETUP.md](ENVIRONMENT_SETUP.md) lists actual account/credential requirements, cookie-domain constraints and verification gates. A strict zero-billing commercial FastAPI hosting path remains unresolved; Cloud Run billing was not enabled.

Reviewed 2026-12-08. No accounts inspected or infrastructure provisioned. Prices/limits below are public documentation observations, not account entitlements or promises. Keep **free without billing**, **free allowance on billable infrastructure**, **expiring trial**, and **paid/persistent infrastructure** separate.

## Service classification

| Service | Classification / billing requirement | Suitable role | Constraint / decision |
| --- | --- | --- | --- |
| Supabase Free | Genuine limited free plan; no paid subscription required for baseline | PostgreSQL, Auth, private small object storage | Documented 500 MB DB, 1 GB files, 5 GB egress, two active projects; inactivity pause after one week. Shared resources; no production SLA/managed backup assumption |
| Vercel Hobby | Genuine free tier for eligible personal/noncommercial use | Next.js frontend and short control requests | Legal use restriction excludes assuming free commercial hosting; function/time/usage caps and suspensions apply. No deep research loop here |
| Cloudflare Pages static assets | Free static-hosting candidate; deployment limits apply | Statically exported Next.js workspace | Removes Next.js server-only features; secrets and server actions remain elsewhere. Validate current Pages limits before release |
| Cloudflare Workers Free | Free constrained runtime | Optional lightweight TS control/cron edge layer, not full Python/browser workload | Public pricing lists 100k daily requests and 10 ms CPU/request. No blanket FastAPI/spaCy/Chromium compatibility claim |
| Workers AI Free | Limited free inference allocation, with model exceptions | Eligible model calls | Separate from hosting quota; use only verified free-compatible models and hard-stop plan |
| Google Cloud Run | Free allowance on billing-enabled cloud; overage possible | Recommended conditional FastAPI API and bounded Python jobs | Requires billing account for continued service; min instances 0. Jobs/services billing differ; egress/build/registry/logs and other services may charge |
| Cloud Scheduler / other managed triggers | Separate cloud product, account/usage-specific free allowance | Dispatch and reconciliation for Cloud Run jobs | Do not assume included with Cloud Run; verify SKU/region/account limits. Monthly scheduling allowance is not an exact-time SLA |
| GitHub Actions | Standard public runners free for permitted use; private usage has plan allowance | CI, smoke tests and possibly modest repository-related scheduled refresh | Not a general-purpose always-on application worker fleet. Private quota can exhaust; scheduled runs can be delayed/dropped/disabled |
| Crawl4AI hosted service | Advertised limited hosted credits; entitlement untested | Optional extraction after terms/quota qualification | Do not depend on trial/free marketing quotas for baseline capacity; no automatic upgrade |
| SearXNG / RSSHub self-hosting | Free source code; compute/cache/browser costs remain | Optional externally operated service | No new always-on instance in baseline; public instances provide no entitlement/SLA |
| NVIDIA prototyping / Cerebras trial | Developer/prototyping or expiring entitlement | Optional experiments only | Not production free-capacity assumptions; see AI matrix |
| Dedicated server / GPU inference / local Ollama | Excluded | None | Conflicts with user's core constraints |

Sources: [Supabase pricing](https://supabase.com/pricing), [Vercel Hobby](https://vercel.com/docs/plans/hobby) and [legal terms](https://vercel.com/legal/terms), [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/), [Workers AI](https://developers.cloudflare.com/workers-ai/platform/pricing/), [Cloud Run pricing](https://cloud.google.com/run/pricing), [Google Cloud free program](https://docs.cloud.google.com/free/docs/free-cloud-features), [Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage) and [schedule behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). Additional products need fresh checks before provisioning; no numeric entitlement is inferred from their names.

## Profile A — recommended Python pilot, conditional on billing acceptance

Frontend: Vercel Hobby only if personal/noncommercial, otherwise static Next.js export on an eligible Cloudflare Pages plan. Database/Auth: Supabase Free in a region selected for privacy, latency and cross-cloud egress. API: Cloud Run service. Worker: one bounded Cloud Run Job image using the shared Python domain package. A second isolated fetcher job/service is credential-free; browser image deferred. Dispatcher/reconciler invoked by a verified managed trigger; outbox prevents reliance on successful immediate dispatch.

Start with one API instance maximum for pilot admission, worker parallelism 1, one active deep run per workspace, no warm minimum instances and a short job execution cap. Exact CPU/memory is determined by an image/load test, initially budget around 1 vCPU / 512 MiB for API and 1 vCPU / 1 GiB for static workers. Browser rendering may need 2 GiB or more and is not enabled until measured. These are sizing proposals, not vendor minimums or measured results. Leave headroom for connection pools, cold starts and retry spikes.

Use request-based CPU for the short API and job-appropriate billing for workers. Never run background work after the API response assuming CPU remains allocated. Use database pooling with short transactions; avoid holding a DB connection through a model/crawl request. Startup uses packaged dependencies; no runtime pip/model/browser downloads. Container filesystem is temporary. Artifacts/evidence/checkpoints are persisted externally.

Use dedicated service identities, Workload Identity/OIDC from CI, narrowly scoped job-invocation rights and private worker ingress. Do not expose a raw job dispatch endpoint. Fetcher receives only approved URL/opaque task ID and returns a bounded sanitized payload through an authenticated channel; no database service key/provider secrets. A stronger egress proxy or network boundary for browser subresources may incur extra costs and is a prerequisite for untrusted browser crawling.

This profile satisfies no VPS and no personal-machine dependency, but cannot guarantee zero infrastructure cost. Billing alerts, max instances and app quotas reduce risk; they are not hard monetary caps. Do not label billing-enabled services genuinely free. Never use the Gemini free API project as the Cloud Run billing-enabled project without rechecking inference entitlement.

## Profile B — no billing-enabled compute, reduced product

Static Next.js on Cloudflare Pages, Supabase Free, optional narrow Workers Free API/cron logic, and eligible free inference. No Python production service is promised in this profile. It can support authentication, saved results and a small set of API-only search/poll operations if CPU/subrequest/auth/DB access benchmarks pass. No browser crawler, heavy spaCy pipeline, unrestricted deep research or exact-time monitoring.

Keeping the preferred FastAPI/Python stack while forbidding any billing-enabled cloud compute remains an unresolved hosting blocker. Investigate a documented free Python serverless host only in an independently tested spike; do not silently replace it with a persistent free VM or use GitHub Actions as a public on-demand backend. If Profile B is selected, revise scope and architecture explicitly before implementation. A partial deployment must not present disabled research features as complete.

## Capacity and cost envelope

Proposed private pilot allowance: 10 deep runs/day, 50 quick runs/day, 5 monitors on 6-hour polling. At 5 active compute-minutes per deep run, 300 monthly deep runs imply 90,000 vCPU-seconds and, at 1 GiB, 90,000 GiB-seconds before API/other overhead. These are illustrative assumptions, not measurements. Each run at 30 extracted pages of 100 KiB would generate about 0.9 GiB/month of raw text before compression, versions and indexes, so full raw retention already pressures free storage.

AI budget at the proposed per-run maximum would be 36M input and 4.8M output tokens/month for 300 deep runs. There is no evidence that free providers can supply this mix continuously. Start substantially below limits and let quota admission stop runs. A model's context maximum is unrelated to available daily throughput. Retry, validation and provider-probe tokens count.

Capacity worksheet before launch must include measured CPU/RAM/cold start, API/job billing categories, actual model token/neurons, database indexes, evidence/export storage, all outbound traffic, build minutes, image registry, secret management, logging, scheduler and backup costs. Free capacity is shared across projects/accounts according to service rules. Reject or queue work before free limits where enforceable. Never buy capacity automatically.

## Monitoring and schedule reliability

Store user's timezone and schedule; calculate occurrences in UTC with DST handling. Claim each `(monitor_id,scheduled_for)` once; checkpoint cursor only after durable results. Proposed minimum polling interval 6 hours for pilot. Surface `next_due`, `last_success`, lateness and missed coverage. One managed trigger scans due monitors; never provision one cloud schedule per user monitor initially.

GitHub Actions is acceptable for CI and modest project-maintenance refresh only after terms review. Scheduled jobs use the default branch, can be delayed under load and can be disabled for inactivity; do not rely on them for a customer alert SLA. If used, employ least-privilege credentials, pinned actions and a bounded dispatch request, not arbitrary multi-tenant crawling. No schedule or automation is created by this assignment.

## Release, rollback and recovery gates

1. Create separate dev/staging/production configurations after approval; no production secrets in preview builds. Record region, plan, retention and cost entitlement.
2. Build reproducible pinned images and web artifacts; scan dependencies, image and secrets; publish immutable digests.
3. Apply additive database migrations, verify RLS and backup restore before deploying dependent code. Never roll back a destructive migration without a tested restore plan.
4. Deploy API/worker revisions with compatible contracts; run actual connector/provider smoke tests and paid-route denial tests. Test worker termination, replay, stale leases, outbox dispatch failure and cancellation.
5. Roll out invite-only with conservative quotas; monitor storage, latency, source coverage and failure rates. Revert image/web revisions on regression while preserving evidence and compatible DB schema.
6. A paused DB or unavailable free host stops admission and shows a clear unavailable state. Reconcile stale jobs after recovery; do not fabricate completion or issue duplicate monitor alerts.

Proposed pilot recovery targets: data loss at most 24 hours for unsaved transient state with daily backup, recovery within one business day after a recoverable outage. These require an approved independent backup destination and an observed restore test; no guarantee is made on free vendor availability. Critical saved evidence and secrets require backup/key recovery procedures before public use.
