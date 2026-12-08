"""Permit bounded worker cleanup predicates on private rate windows."""

from alembic import op

revision = "0002"
down_revision = "0001_core"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("GRANT SELECT ON app_private.rate_buckets TO lattice_worker")


def downgrade():
    op.execute("REVOKE SELECT ON app_private.rate_buckets FROM lattice_worker")
