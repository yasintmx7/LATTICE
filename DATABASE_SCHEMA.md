# Database schema design

## Executed Phase 3 schema

See [DATABASE_MIGRATIONS.md](DATABASE_MIGRATIONS.md) and `services/api/src/lattice/models.py` for the actual 27-table migration contract, roles, constraints and locally verified RLS. The design below is the broader target; embeddings, provider reservations and advanced claim/entity extraction are deferred. UUIDs are currently stored as bounded UUID strings; API UUID validation and composite tenant foreign keys apply. Provider usage stores integer micro-USD constrained to zero in Phase 3. No semantic index is installed.

Proposed PostgreSQL/Supabase schema, 2026-12-08. This is a logical schema and migration contract, not executed SQL. UUID primary keys unless noted; timestamps are `timestamptz` in UTC; money uses `numeric`, never float; token/unit counters use nonnegative `bigint`. Every tenant-owned row has `workspace_id NOT NULL`. No cross-tenant shared source/cache tables initially.

## Identity and authorization

| Table | Important columns / constraints |
| --- | --- |
| `profiles` | `id PK FK auth.users`, display_name, created_at; no replicated passwords |
| `workspaces` | id, name, created_by FK profiles, settings jsonb, created_at, deletion_state |
| `memberships` | workspace_id FK, user_id FK profiles, role enum owner/admin/member/viewer, PK(workspace_id,user_id) |
| `credentials` (private schema) | id, workspace_id, provider_id, encrypted_payload bytea, nonce, key_version, scope_metadata jsonb, state, last_used_at, rotated_at; no client-readable secret columns |
| `audit_events` | id, workspace_id, actor/service identity, action, object_type/id, redacted_metadata, occurred_at; append-only |

Use an audited membership predicate for RLS. Users may read their workspace membership; only authorized owners/admins change it, and no ordinary update may remove the last owner or grant oneself greater authority. Avoid recursive membership policies using a narrowly scoped security-definer helper with fixed search_path. Credential ciphertext remains inaccessible to client roles; only masked metadata view and write/revoke server endpoints are exposed.

## Research and durable jobs

| Table | Important columns / constraints |
| --- | --- |
| `research_runs` | id, workspace_id, created_by, mode, query, immutable_request jsonb, date_from/to, selected_operations jsonb, status, stop_reason, budget_policy jsonb, policy_hash, idempotency_key, created/started/completed_at; UNIQUE(workspace_id,created_by,idempotency_key) |
| `research_plans` | id, workspace_id, run_id, version, questions/source_strategy jsonb, model_attempt_id nullable, validated_at; UNIQUE(run_id,version) |
| `run_steps` | id, workspace_id, run_id, stage, input_hash, input_refs jsonb, state, attempt_count, next_attempt_at, lease_token, lease_generation, leased_until, heartbeat_at, output_refs jsonb, error_code; UNIQUE(run_id,stage,input_hash) |
| `step_dependencies` | workspace_id, run_id, step_id, depends_on_step_id; unique pair, same run/workspace, no cycles via application validation |
| `run_events` | id, workspace_id, run_id, sequence bigint, kind, safe_payload jsonb, occurred_at; UNIQUE(run_id,sequence) |
| `dispatch_outbox` | id, workspace_id, run_id/step_id, invocation_type, state, attempt_count, next_attempt_at, delivery_id; unique deduplication key |
| `connector_attempts` | id, workspace_id, run_id/step_id, connector_id/version, operation, request_hash, cursor, outcome, http_status, upstream_request_id, result_count, duration_ms, observed_at |
| `connector_test_records` | id, connector_id/version, operation, environment/region, tested_at, access_tier, outcome, sanitized_evidence_refs; controlled by deploy administrators, no public credentials |

Store event sequence allocation atomically per run. Jobs are at-least-once; commit outputs with matching lease token/generation and step state. Large raw responses do not belong in job JSON. User input and errors are length-limited; request hashes exclude secrets.

## Evidence, versions and citations

| Table | Important columns / constraints |
| --- | --- |
| `sources` | id, workspace_id, connector_id, native_id nullable, original_url, canonical_url, canonical_url_hash, publisher, source_type, created_at, deletion_state; UNIQUE(workspace_id,connector_id,canonical_url_hash) with explicit collision handling |
| `source_versions` | id, workspace_id, source_id, fetched_at, published_at nullable, updated_at nullable, date_confidence, http_status, content_hash, normalized_text_ref, permitted_excerpt, mime_type, language, extraction_status, rights_metadata jsonb, expires_at, deleted_at; UNIQUE(source_id,content_hash) where available |
| `run_sources` | workspace_id, run_id, source_version_id, discovery_query, rank, relevance/freshness/quality scores, discovery_only, independent_origin_group; PK(run_id,source_version_id) |
| `evidence_spans` | id, workspace_id, source_version_id, char_start/end, excerpt, excerpt_hash, extraction_method/version; CHECK end>start≥0; offsets reference immutable normalized text |
| `claims` | id, workspace_id, run_id, report_version_id nullable, text, kind enum source_assertion/inference/calculation, status enum single_source/corroborated/disputed/unsupported, method jsonb |
| `claim_evidence` | workspace_id, claim_id, evidence_span_id, relation enum supports/contradicts/context, validation_state, reviewer/version; unique triple |
| `reports` | id, workspace_id, run_id, version, title, structured_body jsonb, markdown_ref, evidence_manifest_hash, prompt/policy hashes, coverage jsonb, gaps jsonb, validation_state, created_at; UNIQUE(run_id,version) |
| `report_claims` | workspace_id, report_id, claim_id, block_id, citation_label; references same run/tenant |
| `saved_reports` | workspace_id, user_id, report_id, saved_at; composite PK |
| `exports` | id, workspace_id, report_id, format enum pdf/md/json/csv, state, object_path, content_hash, expires_at, created_by |

`source_versions` are immutable once cited. A changed page creates another version; never overwrite evidence beneath a saved report. Source removals produce tombstones and invalidate affected caches/exports/reports as policy requires. Rights-driven deletion can remove stored text while retaining the minimal permitted provenance and a deletion notice; do not claim that a removed passage remains verifiable. URLs and content are not automatically licensed for redistribution.

Citation integrity requires same workspace AND same run association, an eligible extraction state, matching passage hash, and valid report/block links. Use composite foreign keys `(workspace_id,id)` and `(workspace_id,run_id,id)` where appropriate to enforce scope at the database boundary; application checks alone are insufficient. Add deferred constraints/transactional validation for report/claim creation order. The renderer resolves citation labels from this ledger, never from arbitrary model-generated Markdown URLs.

## Providers, quotas and cache

| Table | Important columns / constraints |
| --- | --- |
| `provider_models` | provider_id/model_id/revision PK, capabilities jsonb, pricing_components jsonb, entitlement_requirements jsonb, source_url, discovered_at, eligibility_expires_at, admin_enabled |
| `workspace_provider_routes` | id, workspace_id, credential_id, provider/model/revision FK, account_tier, free_entitlement_proof jsonb, proof_expires_at, state; unique route within workspace |
| `provider_health` | route_id PK, status, error_class, checked_at, retry_after, circuit_state, consecutive_failures |
| `usage_reservations` | id, workspace_id, run_id/step_id, route_id, quota_scope, input/output/unit upper_bounds, expires_at, state, uncertain_dispatch; unique attempt_id |
| `model_attempts` | id, workspace_id, run_id/step_id, route_id, task, request_hash, provider_request_id, reserved/actual input/output/reasoning/cache counters, native_units, usage_quality, cost_usd, cost_class, latency_ms, outcome, created_at |
| `quota_buckets` | scope_key and window_start PK, window_end, request/token/unit limits, reserved/consumed, reset_at; internal only |
| `response_cache` | workspace_id, cache_key PK pair, route/model/prompt/policy/evidence hashes, encrypted_or_private_object_ref, expires_at, invalidation_reason |

Atomically reserve quota with row locks or serializable transactions before outbound calls. Include deployment-wide and per-workspace budgets. A stale worker cannot release another generation's reservation. At dispatch ambiguity, retain conservative upper bounds. Never derive actual billed cost solely from model name. Separate zero monetary usage from consumed free tokens/neurons. Provider health/model metadata without secrets may be global; account quotas and user evidence remain private.

## Monitoring and analytics

| Table | Important columns / constraints |
| --- | --- |
| `monitors` | id, workspace_id, created_by, query/keywords, source_operations jsonb, schedule expression, timezone, enabled, next_due_at, last_success_at, lateness_state, budget_policy |
| `monitor_runs` | id, workspace_id, monitor_id, scheduled_for, run_id, state; UNIQUE(monitor_id,scheduled_for) |
| `monitor_cursors` | workspace_id, monitor_id, connector_id/target, cursor, last_observed_at; unique target key |
| `alerts` | id, workspace_id, monitor_id, source_version_id/run_id, fingerprint, reason, observed_at, read_at; UNIQUE(monitor_id,fingerprint) |
| `entities` | id, workspace_id, entity_type, display_name, authoritative_identifiers jsonb, resolution_state |
| `entity_mentions` | id, workspace_id, entity_id, evidence_span_id, confidence, method/model_version |
| `entity_relationships` | id, workspace_id, from_entity_id, to_entity_id, relation_type, claim_id, observed_at; no evidence-free edges |
| `observations` | id, workspace_id, source_version_id, entity_id nullable, metric, value numeric, unit, currency, period_start/end, observed_at, methodology, chain_id/block_number/hash nullable |
| `timeline_events` | id, workspace_id, run_id, claim_id, event_time nullable, precision, label; event time separate from retrieval time |

## Indexes, storage and RLS

Index memberships by user; all main listings by `(workspace_id,created_at DESC,id)`; due steps/outbox by partial `(next_attempt_at)` for queued/retry states; lease expiry for running steps; events by `(run_id,sequence)`; source hashes; monitor due times and observation metric/time. Add GIN tsvector on permitted title/excerpt text for initial lexical search. Query plans and database size determine later indexes; do not index every JSON field.

Optional `passage_embeddings`: workspace_id, evidence_span_id, model_id/revision, dimension, vector, created_at. Use separate dimension-compatible tables/indexes and mandatory tenant filtering; benchmark pgvector retrieval and storage before enabling. No embedding provider or dimensions are assumed.

All application tables enable RLS, with authenticated access requiring membership and appropriate role. API verifies Supabase JWT issuer/audience/signature/expiry; derive workspace authorization server-side. Do not trust request workspace_id, object IDs or role claims alone. Service-role keys bypass RLS: never put them in browser code or general request handlers. Prefer a limited backend DB role plus transaction-scoped user context; workers have restricted claim/write functions and explicit tenant filters. Audit security-definer functions and object-storage policies.

Private object paths: `workspace_uuid/run_uuid/object_uuid`, never user-supplied filesystem paths. Signed URLs are short-lived (proposed 60 seconds) and issued after authorization. Bucket objects and metadata must have matching tenant policy. Upload restrictions and content limits apply independently of database RLS.

## Retention and recovery proposal

Default raw fetch content 7 days, extracted passages 30 days unless saved and legally retainable, transient cache ≤24 hours, exports 24 hours, operational events 30 days; saved report retention is explicit and capped by workspace storage. Source-specific terms override these defaults. Retain only permitted excerpts necessary for provenance. A cited source version cannot be silently garbage-collected: invalidate/revise dependent reports with clear notices or preserve authorized spans.

At 70% database/storage budget warn, at 85% stop optional ingestion, at 95% reject new research while preserving read/delete/export access where possible. These are application thresholds. Build restore-tested encrypted backups to an approved independent destination; free hosted plans are not a backup strategy. Account deletion cascades owned data subject to documented audit/legal retention, cancels jobs, revokes credentials and removes storage objects. Migration tests cover fresh install, populated upgrade, RLS isolation, lease races, deletion and restore.
