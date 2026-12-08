"""Maintainer-only initial snapshot generator. Never run as part of deployment."""

import json
from pathlib import Path

from lattice.models import Base
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

target = Path("services/api/migrations/versions/schema_v1.json")
if target.exists():
    raise SystemExit("Initial snapshot already exists; use a new migration instead")
dialect = postgresql.dialect()
tables = list(Base.metadata.sorted_tables)
roles = ["lattice_api", "lattice_auth", "lattice_worker"]
statements = ["CREATE SCHEMA IF NOT EXISTS app_private"]
for role in roles:
    statements.append(
        f"DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='{role}') THEN CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS; END IF; END $$"
    )
    statements.append(f"GRANT USAGE ON SCHEMA public, app_private TO {role}")
statements += [str(CreateTable(table).compile(dialect=dialect)) for table in tables]
for table in tables:
    statements += [
        str(CreateIndex(index).compile(dialect=dialect))
        for index in sorted(table.indexes, key=lambda i: i.name)
    ]
statements += [
    "CREATE FUNCTION app_private.user_id() RETURNS text LANGUAGE sql STABLE AS $$ SELECT COALESCE(NULLIF(current_setting('app.user_id',true),''), NULLIF(current_setting('request.jwt.claims',true),'')::jsonb->>'sub') $$",
    "CREATE FUNCTION app_private.is_member(target text) RETURNS boolean LANGUAGE sql STABLE SECURITY INVOKER SET search_path=pg_catalog,public AS $$ SELECT EXISTS(SELECT 1 FROM public.workspace_memberships WHERE workspace_id=target AND user_id=app_private.user_id()) $$",
    "REVOKE ALL ON FUNCTION app_private.user_id(), app_private.is_member(text) FROM PUBLIC",
    "GRANT EXECUTE ON FUNCTION app_private.user_id(), app_private.is_member(text) TO lattice_api, lattice_worker, lattice_auth",
]
auth_public = {"profiles", "workspaces", "workspace_memberships"}
for table in tables:
    name = table.name
    full = f'"{table.schema}"."{name}"'
    statements.append(f"REVOKE ALL ON {full} FROM PUBLIC")
    # Supabase default grants must not expose these tables through the public Data API.
    statements.append(
        f"DO $$ BEGIN IF EXISTS(SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON {full} FROM anon; END IF; IF EXISTS(SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON {full} FROM authenticated; END IF; END $$"
    )
    if table.schema == "app_private":
        if name != "provider_credentials":
            statements.append(
                f"GRANT SELECT,INSERT,UPDATE,DELETE ON {full} TO lattice_auth"
            )
        if name == "rate_buckets":
            statements.append(f"GRANT DELETE ON {full} TO lattice_worker")
        continue
    statements += [
        f"ALTER TABLE {full} ENABLE ROW LEVEL SECURITY",
        f"ALTER TABLE {full} FORCE ROW LEVEL SECURITY",
    ]
    if name in auth_public:
        statements += [
            f"GRANT SELECT,INSERT,UPDATE ON {full} TO lattice_auth",
            f"CREATE POLICY onboarding ON {full} TO lattice_auth USING(true) WITH CHECK(true)",
        ]
    if name == "profiles":
        statements += [
            f"GRANT SELECT,UPDATE ON {full} TO lattice_api",
            f"CREATE POLICY own_profile ON {full} TO lattice_api USING(id=app_private.user_id()) WITH CHECK(id=app_private.user_id())",
        ]
    elif name == "workspaces":
        statements += [
            f"GRANT SELECT ON {full} TO lattice_api",
            f"CREATE POLICY own_workspace ON {full} FOR SELECT TO lattice_api USING(app_private.is_member(id))",
        ]
    elif name == "workspace_memberships":
        statements += [
            f"GRANT SELECT ON {full} TO lattice_api",
            f"CREATE POLICY own_membership ON {full} FOR SELECT TO lattice_api USING(user_id=app_private.user_id())",
        ]
    else:
        rights = (
            "SELECT,INSERT" if name == "audit_logs" else "SELECT,INSERT,UPDATE,DELETE"
        )
        statements += [
            f"GRANT {rights} ON {full} TO lattice_api",
            f"CREATE POLICY tenant_scope ON {full} TO lattice_api USING(app_private.is_member(workspace_id)) WITH CHECK(app_private.is_member(workspace_id))",
            f"GRANT SELECT,INSERT,UPDATE,DELETE ON {full} TO lattice_worker",
            f"CREATE POLICY worker_scope ON {full} TO lattice_worker USING(true) WITH CHECK(true)",
        ]
statements += [
    "ALTER TABLE public.research_jobs ADD CONSTRAINT job_state_valid CHECK(status IN ('queued','planning','searching','extracting','processing','analyzing','generating_report','completed','partially_completed','failed','cancelled'))",
    "ALTER TABLE public.research_jobs ADD CONSTRAINT attempts_valid CHECK(attempts>=0 AND max_attempts BETWEEN 1 AND 5)",
    "ALTER TABLE public.research_events ADD CONSTRAINT sequence_positive CHECK(sequence>0)",
    "ALTER TABLE public.uploaded_files ADD CONSTRAINT upload_size_valid CHECK(size_bytes>0 AND size_bytes<=10485760)",
    "ALTER TABLE public.citations ADD CONSTRAINT passage_bounds CHECK(char_start>=0 AND char_end>char_start)",
    "ALTER TABLE public.provider_configurations ADD CONSTRAINT free_only CHECK(zero_cost=true AND enabled=false)",
    "ALTER TABLE public.provider_usage ADD CONSTRAINT no_paid_usage CHECK(cost_microusd=0)",
    "CREATE INDEX ix_evidence_fulltext ON public.evidence USING gin(to_tsvector('simple',content))",
    "CREATE INDEX ix_uploads_fulltext ON public.uploaded_files USING gin(to_tsvector('simple',coalesce(extracted_text,'')))",
    "CREATE INDEX ix_investigations_history ON public.investigations(workspace_id,created_at DESC,id)",
    "CREATE INDEX ix_events_resume ON public.research_events(workspace_id,job_id,sequence)",
]
downgrade = [
    f'DROP TABLE "{table.schema}"."{table.name}" CASCADE' for table in reversed(tables)
]
downgrade += [
    "DROP FUNCTION app_private.is_member(text)",
    "DROP FUNCTION app_private.user_id()",
]
target.write_text(
    json.dumps({"upgrade": statements, "downgrade": downgrade}, indent=2),
    encoding="utf-8",
)
print(f"Frozen {len(tables)} tables and {len(statements)} migration statements")
