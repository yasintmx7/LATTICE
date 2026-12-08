"""One-time Phase 4 migration snapshot generator; never imported by migrations."""

import json
from pathlib import Path

from lattice.models import Base
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

target = Path("services/api/migrations/versions/schema_v4.json")
if target.exists():
    raise SystemExit("Snapshot exists; add a new migration")
tables = [t for t in Base.metadata.sorted_tables if t.name.startswith("ai_")]
dialect = postgresql.dialect()
sql = [str(CreateTable(t).compile(dialect=dialect)) for t in tables]
sql += [
    str(CreateIndex(i).compile(dialect=dialect))
    for t in tables
    for i in sorted(t.indexes, key=lambda i: i.name)
]
sql += [
    "ALTER TABLE public.provider_configurations DROP CONSTRAINT free_only",
    "ALTER TABLE public.provider_configurations ADD CONSTRAINT free_only CHECK(zero_cost=true)",
]
for column, definition in {
    "data_consent": "boolean NOT NULL DEFAULT false",
    "key_source": "varchar(20) NOT NULL DEFAULT 'byok'",
}.items():
    sql.append(
        f"ALTER TABLE public.provider_configurations ADD COLUMN {column} {definition}"
    )
for column, definition in {
    "suffix": "varchar(4) NOT NULL DEFAULT ''",
    "account_id": "varchar(32)",
    "scope_hash": "varchar(64) NOT NULL DEFAULT ''",
    "revoked_at": "timestamptz",
    "tested_at": "timestamptz",
    "test_status": "varchar(40) NOT NULL DEFAULT 'untested'",
}.items():
    sql.append(
        f"ALTER TABLE app_private.provider_credentials ADD COLUMN {column} {definition}"
    )
sql += [
    "ALTER TABLE app_private.provider_credentials ADD CONSTRAINT credential_workspace_provider UNIQUE(workspace_id,provider_id)"
]
for schema, name in [("public", t.name) for t in tables] + [
    ("app_private", "provider_credentials")
]:
    full = f"{schema}.{name}"
    sql += [
        f"REVOKE ALL ON {full} FROM PUBLIC",
        f"ALTER TABLE {full} ENABLE ROW LEVEL SECURITY",
        f"ALTER TABLE {full} FORCE ROW LEVEL SECURITY",
        f"GRANT SELECT,INSERT,UPDATE,DELETE ON {full} TO lattice_api,lattice_worker",
        f"CREATE POLICY tenant_scope ON {full} TO lattice_api USING(app_private.is_member(workspace_id)) WITH CHECK(app_private.is_member(workspace_id))",
        f"CREATE POLICY worker_scope ON {full} TO lattice_worker USING(true) WITH CHECK(true)",
        f"DO $$ BEGIN IF EXISTS(SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON {full} FROM anon; END IF; IF EXISTS(SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON {full} FROM authenticated; END IF; END $$",
    ]
sql += [
    "ALTER TABLE public.ai_tasks ADD CONSTRAINT ai_task_state CHECK(status IN ('queued','running','waiting','succeeded','failed','cancelled','unavailable'))",
    "ALTER TABLE public.ai_attempts ADD CONSTRAINT ai_no_spend CHECK(estimated_cost_microusd=0)",
    "ALTER TABLE public.ai_attempts ADD CONSTRAINT ai_nonnegative_reservations CHECK(reserved_input>=0 AND reserved_output>=0 AND (input_tokens IS NULL OR input_tokens>=0) AND (output_tokens IS NULL OR output_tokens>=0))",
    "ALTER TABLE public.ai_chunks ADD CONSTRAINT ai_chunk_sequence CHECK(sequence>0)",
]
target.write_text(json.dumps({"upgrade": sql}, indent=2) + "\n")
print(f"Froze {len(tables)} AI tables and {len(sql)} statements")
