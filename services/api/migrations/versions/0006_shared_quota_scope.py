"""Account/project quota accounting survives API key rotation."""

from alembic import op

revision = "0006_ai_quota"
down_revision = "0005_ai_scope"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TABLE public.ai_attempts ADD COLUMN quota_scope_hash varchar(64) NOT NULL DEFAULT ''")
    op.execute("CREATE INDEX ix_ai_account_quota_time ON public.ai_attempts(quota_scope_hash,created_at)")


def downgrade():
    op.execute("DROP INDEX public.ix_ai_account_quota_time")
    op.execute("ALTER TABLE public.ai_attempts DROP COLUMN quota_scope_hash")
