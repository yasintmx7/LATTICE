"""Bind model discovery to the credential/account that actually listed it."""

from alembic import op

revision = "0005_ai_scope"
down_revision = "0004_ai_cost"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "ALTER TABLE public.ai_models ADD COLUMN credential_scope_hash varchar(64) NOT NULL DEFAULT ''"
    )


def downgrade():
    op.execute("ALTER TABLE public.ai_models DROP COLUMN credential_scope_hash")
