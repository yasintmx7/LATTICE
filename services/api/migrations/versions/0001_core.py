"""Frozen core schema, runtime roles, row isolation and evidence constraints."""

import json
from pathlib import Path

from alembic import context, op

revision = "0001_core"
down_revision = None
branch_labels = None
depends_on = None


def snapshot():
    return json.loads((Path(__file__).parent / "schema_v1.json").read_text(encoding="utf-8"))


def upgrade():
    for statement in snapshot()["upgrade"]:
        op.execute(statement)


def downgrade():
    if context.get_x_argument(as_dictionary=True).get("allow_destructive") != "true":
        raise RuntimeError("Destructive downgrade requires -x allow_destructive=true and a verified backup")
    for statement in snapshot()["downgrade"]:
        op.execute(statement)
