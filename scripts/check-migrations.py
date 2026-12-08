"""Destructive round-trip verification restricted to an explicitly named disposable test DB."""

import os
from types import SimpleNamespace

from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()
url = make_url(os.environ["LATTICE_DATABASE_ADMIN_URL"])
name = os.environ.get("LATTICE_TEST_DATABASE", "lattice_test")
if not name.endswith("_test"):
    raise SystemExit("Migration check requires a disposable _test database")
os.environ["LATTICE_DATABASE_ADMIN_URL"] = url.set(database=name).render_as_string(
    hide_password=False
)
config = Config("services/api/alembic.ini")
config.cmd_opts = SimpleNamespace(x=["allow_destructive=true"])
command.upgrade(config, "head")
command.downgrade(config, "base")
command.upgrade(config, "head")
command.upgrade(config, "head")
print(
    "Disposable test database: upgrade, downgrade, fresh upgrade and repeated upgrade passed"
)
