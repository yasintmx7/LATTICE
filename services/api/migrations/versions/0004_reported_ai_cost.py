"""Keep upstream-observed cost distinct from an approved zero-cost estimate."""

from alembic import context, op

revision = "0004_ai_cost"
down_revision = "0003_ai"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "ALTER TABLE public.ai_attempts ADD COLUMN reported_cost_microusd bigint CHECK(reported_cost_microusd IS NULL OR reported_cost_microusd>=0)"
    )
    op.execute(
        "ALTER TABLE public.provider_usage ADD COLUMN cost_source varchar(40) NOT NULL DEFAULT 'unknown'"
    )
    op.execute("ALTER TABLE public.provider_usage DROP CONSTRAINT no_paid_usage")
    op.execute(
        "ALTER TABLE public.provider_usage ADD CONSTRAINT usage_cost_nonnegative CHECK(cost_microusd>=0)"
    )


def downgrade():
    if context.get_x_argument(as_dictionary=True).get("allow_destructive") != "true":
        raise RuntimeError("Cost audit downgrade requires explicit consent and a verified backup")
    op.execute("ALTER TABLE public.provider_usage ADD CONSTRAINT no_paid_usage CHECK(cost_microusd=0)")
    op.execute("ALTER TABLE public.provider_usage DROP CONSTRAINT usage_cost_nonnegative")
    op.execute("ALTER TABLE public.provider_usage DROP COLUMN cost_source")
    op.execute("ALTER TABLE public.ai_attempts DROP COLUMN reported_cost_microusd")
