"""AI registry, private credentials, durable requests, cache and quota ledger."""

import json
from pathlib import Path

from alembic import context, op

revision = "0003_ai"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    for statement in json.loads((Path(__file__).parent / "schema_v4.json").read_text())["upgrade"]:
        op.execute(statement)


def downgrade():
    if context.get_x_argument(as_dictionary=True).get("allow_destructive") != "true":
        raise RuntimeError("AI downgrade requires explicit destructive consent and verified backup")
    for name in ["ai_chunks", "ai_cache", "ai_attempts", "ai_tasks", "ai_budgets", "ai_models"]:
        op.execute(f"DROP TABLE public.{name} CASCADE")
    op.execute("UPDATE public.provider_configurations SET enabled=false")
    op.execute("ALTER TABLE public.provider_configurations DROP CONSTRAINT free_only")
    op.execute(
        "ALTER TABLE public.provider_configurations ADD CONSTRAINT free_only CHECK(zero_cost=true AND enabled=false)"
    )
    for column in ["data_consent", "key_source"]:
        op.execute(f"ALTER TABLE public.provider_configurations DROP COLUMN {column}")
    op.execute("ALTER TABLE app_private.provider_credentials DROP CONSTRAINT credential_workspace_provider")
    for column in ["suffix", "account_id", "scope_hash", "revoked_at", "tested_at", "test_status"]:
        op.execute(f"ALTER TABLE app_private.provider_credentials DROP COLUMN {column}")
    op.execute("DROP POLICY tenant_scope ON app_private.provider_credentials")
    op.execute("DROP POLICY worker_scope ON app_private.provider_credentials")
    op.execute("REVOKE ALL ON app_private.provider_credentials FROM lattice_api,lattice_worker")
    op.execute("ALTER TABLE app_private.provider_credentials DISABLE ROW LEVEL SECURITY")
