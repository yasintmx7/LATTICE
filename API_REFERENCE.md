# Lattice API v1

Local base URL: `http://127.0.0.1:8000/v1`. Interactive documentation: `/v1/docs`; machine contract: `/v1/openapi.json`, checked in at `packages/contracts/openapi.json`. Generate with `python scripts/export-contracts.py`, then `npm exec -- openapi-typescript ../../packages/contracts/openapi.json -o src/lib/generated-api.d.ts` from `apps/web`. Job, event and research request TypeScript types derive from this contract.

## Session and validation

The browser sends credentials with requests. Authentication returns an opaque HttpOnly SameSite=Lax cookie scoped to `/v1`, and a CSRF token; production cookies are Secure. `GET /session` restores the profile, personal workspace and CSRF token. Every mutation needs the exact allowed `Origin`, `X-Lattice-Client: web`, and `X-CSRF-Token` from that session. Signup/login require Origin/client header but no existing CSRF. Do not persist tokens in browser storage. Host frontend/API on the same site, preferably one origin, for cookie delivery.

Unknown fields are rejected. UUID path and ownership failures are distinct: malformed input is 422, inaccessible resource is 404 without disclosing existence. Validation errors omit submitted values. Standard application failures use `{error:{code,message,retryable}}`; validation adds safe field paths/messages. Rate limits return 429, private storage/auth outages 503, conflicts 409. Responses include a random `X-Request-ID` and `Cache-Control: no-store`. Internal exceptions are replaced by a generic 500. Cursor/event reads and list sizes are bounded.

## Endpoints

| Method / path | Contract |
| --- | --- |
| `GET /health` | Actual DB reachability, auth/storage mode and capability flags; public, no credentials/details |
| `POST /auth/signup` | `{email,password,display_name?}`; password 12–128 chars. Supabase confirmation may return `email_confirmation_required:true`; no cookie until authenticated |
| `POST /auth/login` | Same validated input; establishes persisted session |
| `POST /auth/logout` | Revokes current application session and clears cookie |
| `GET /session` | Profile, own workspaces, CSRF token |
| `PATCH /profile` | `{display_name}` persisted to own profile |
| `PUT /settings` | `{theme,density,reduced_motion,language}` validated preferences |
| `GET /investigations` | Own history; optional `saved`, `limit` 1–100 and `offset` 0–10000; includes associated job |
| `POST /investigations` | `{workspace_id,title,request}` plus `Idempotency-Key`; atomic creation, 201; repeated matching key returns same records |
| `PATCH /investigations/{id}` | `{saved:boolean}` |
| `GET /jobs/{id}` | Typed public job status, deadline, attempts, limitations; no lease token/checkpoint |
| `POST /jobs/{id}/cancel` | Idempotent terminal cancellation; no further stage work |
| `POST /jobs/{id}/retry` | Failed jobs with remaining attempts only, otherwise 409 |
| `GET /jobs/{id}/events` | Exclusive `after` sequence, `limit` 1–200; `{events,cursor,has_more}` |
| `GET /sources`, `GET /sources/{id}` | Own normalized original references; `limit` ≤100 |
| `GET /evidence`, `GET /evidence/{id}` | Own evidence versions; optional `job_id` filters actual job results |
| `GET /entities`, `GET /entities/{id}` | Own stored entities; currently empty because extraction is not integrated |
| `GET /reports`, `GET /reports/{id}` | Own evidence manifests; optional `investigation_id` filter |
| `GET /collections`, `GET /collections/{id}` | Own saved collection records |
| `POST /collections` | `{workspace_id,name}` creates private collection; membership editor not implemented |
| `GET /files` | Own unexpired, non-deleted upload metadata; no object keys or extracted text |
| `POST /files` | Multipart `workspace_id` + `file`; bounded upload, 201 only after private storage and ready state |
| `POST /files/{id}/access` | Session-bound signed download URL, 60-second expiry |
| `GET /files/{id}/content` | Requires cookie plus valid `expires`/`signature`; binary attachment only |
| `DELETE /files/{id}` | Tombstones access, removes extracted content/derived evidence and affected manifests, deletes private object; bounded maintenance retries cleanup |
| `GET /connectors` | Capability discovery and honest availability/limitations |
| `GET /providers` | Empty provider/model registry, own disabled configs and actual usage rows |
| `PUT /providers/{provider_id}` | Disabled preference record only: `workspace_id`, `enabled:false`, `zero_cost:true`, priority, empty `model_ids`; no keys |

The separate `/internal/worker/tick` endpoint requires a server-only bearer token and is excluded from public OpenAPI. It executes at most the configured batch (1–10) and retention cleanup. Never embed its token in frontend code. Its purpose is managed invocation, not browser progress simulation.

## Universal research request

`inputs` has 1–20 items with kind `text`, `keyword`, `name`, `username`, `url`, `image`, `document`, `company`, `wallet` or `contract`. Textual inputs require `value` (≤4000 chars); file inputs require owned `file_id` and no inline value. Ethereum addresses require the full hexadecimal address and `network:ethereum`; other networks receive syntax validation only and a capability limitation. URL inputs reject private/ambiguous targets and credentials; they do not initiate fetching.

Options: `mode` universal/deep/social/image/market/blockchain/academic/news; selected `platforms`; timezone-aware `date_from`/`date_to`; quick/balanced/deep `depth`; validated `languages`; include/exclude domain lists; `max_results` 1–80; budget; total timeout 5–900 seconds and connector timeout 1–30 seconds. Modes describe intent, not availability. Only the upload connector executes; restrictions with unknown publication metadata exclude uploads.

Budget bounds: up to 30 pages, 24 requested model calls, 120000 requested input tokens and 16000 output tokens; `cost_usd` must be 0 and `zero_cost` true. No model calls are executed, regardless of requested token limits. Actual search/extraction is additionally bounded by results/pages and job deadlines.

Example body, using a real owned workspace ID rather than this illustrative UUID:

```json
{"workspace_id":"00000000-0000-4000-8000-000000000001","title":"Review my notes","request":{"inputs":[{"kind":"text","value":"battery recycling"}],"platforms":["uploads"],"budget":{"cost_usd":0,"zero_cost":true}}}
```

No public credential endpoints, arbitrary fetch endpoints, SQL endpoints, inference endpoints or fabricated output endpoints exist. Authenticated data APIs remain the authority even though the frontend is a static client application.

## Phase 4 update - 2026-12-08

The optional AI gateway is implemented. See AI_ARCHITECTURE.md, AI_PROVIDER_SETUP.md, AI_SECURITY.md and AI_EVALUATION_REPORT.md for current behavior. Current schema: 33 tables, migration head 0006_ai_quota. Authenticated /v1/ai routes cover providers/credentials/configuration, metadata tests, job budgets, requests/events/cancellation, bounded tools and usage. Generated OpenAPI is authoritative. Earlier empty-AI and 27-table statements describe historical Phase 3. No live inference is verified.
