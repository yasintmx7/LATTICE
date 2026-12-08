# PostgreSQL schema and migrations

The implemented schema has 27 application tables: 23 public tenant/account tables and four private infrastructure tables. PostgreSQL is required in development and tests; SQLite cannot establish the same isolation guarantees. Migrations were exercised on PostgreSQL 17.12 locally. Hosted Supabase compatibility and administrator permissions still require a credentialed smoke test.

## Installed records

Public: profiles, workspaces, workspace_memberships, investigations, research_jobs, research_queries, research_events, uploaded_files, sources, evidence, search_results, citations, entities, entity_relationships, research_reports, connector_configurations, provider_configurations, provider_usage, monitoring_configurations, saved_collections, collection_items, audit_logs, dispatch_outbox.

Private `app_private`: local_identities, auth_sessions, rate_buckets and provider_credentials. Supabase identity IDs map to profile UUID strings; development identities use independently generated UUIDs. Private identities are never used in production. Credentials are not public configuration fields.

All application records have UUID keys and server timestamps except rate-bucket composite keys. Tenant records reference a workspace and expose a unique `(workspace_id,id)` pair. Composite foreign keys on relationships, citations, reports, results and job records prevent cross-workspace references even if application logic errs. Hash/reference and version uniqueness deduplicate real source content; job-local event sequence and result constraints prevent duplicates. Job status, attempts, upload size, citation ranges, disabled provider configuration and zero-cost usage have database checks.

GIN indexes support `simple` full-text search over actual evidence and uploaded text. History indexes cover workspace/time; event indexes cover job/sequence; job indexes cover due work and leases. No embedding vectors or pgvector extension are installed. Add them only after a measured need and approved provider path.

## Revisions

| Revision | Behavior |
| --- | --- |
| `0001_core` | Frozen `schema_v1.json` creates tables/indexes, roles, grants, forced RLS policies and integrity checks |
| `0002` | Adds worker SELECT privilege on rate-window metadata so bounded DELETE cleanup can evaluate its predicate |

The initial snapshot contains literal compiled DDL, so later model edits cannot silently change historical migrations. `scripts/freeze-schema.py` refuses to overwrite it. Future schema changes need new reviewed revisions; `create_all()` is never used by the application.

## Privilege boundary

Migration administrator creates `lattice_api`, `lattice_auth`, `lattice_worker` as NOLOGIN/NOBYPASSRLS roles. A separately created nonsuperuser runtime login receives membership through `scripts/migrate.py`. Each server transaction sets exactly one trusted role. API transactions set `app.user_id` from the verified session using transaction-local `set_config`, preventing pool reuse from carrying identity across requests. Public `anon`/`authenticated` and PUBLIC table grants are revoked, including Supabase defaults.

All 23 public tables enable and force RLS. Profiles match the user ID; memberships expose only the user's membership rows; workspace/tenant policies use an invoker membership helper to avoid recursive policies. Auth role can provision accounts; worker role can process tenant data. Those roles and database login credentials are server-only, not client authorization tokens. The private schema is not a public Data API surface.

## Apply and verify

From repository root with the Python environment active and configured:

```sh
python scripts/migrate.py
python scripts/check-migrations.py
python scripts/test-api.py -q
```

The migration command uses `LATTICE_DATABASE_ADMIN_URL`; runtime requests use `LATTICE_DATABASE_URL`. Do not provide the administrator URL to the application deployment. The check script deliberately round-trips only the disposable `lattice_test` database, or an explicit `LATTICE_TEST_DATABASE` ending `_test`. It upgrades, downgrades to base, upgrades from empty and repeats upgrade. Never point that script at valuable data, even if a name ends `_test`.

Normal upgrades preserve records; deployment needs a backup and staging verification before schema changes. Initial downgrade is destructive, guarded by `-x allow_destructive=true`; roles/private schema may remain because they are cluster-wide or shared boundaries. A backup must be verified before production downgrade. The portable migrations do not install cloud cron, Vault, buckets, SMTP or cloud accounts. Apply the optional deployment bootstrap only after that separate configuration has been reviewed.

## Phase 4 update - 2026-12-08

The optional AI gateway is implemented. See AI_ARCHITECTURE.md, AI_PROVIDER_SETUP.md, AI_SECURITY.md and AI_EVALUATION_REPORT.md for current behavior. Current schema: 33 tables, migration head 0006_ai_quota. Authenticated /v1/ai routes cover providers/credentials/configuration, metadata tests, job budgets, requests/events/cancellation, bounded tools and usage. Generated OpenAPI is authoritative. Earlier empty-AI and 27-table statements describe historical Phase 3. No live inference is verified.
