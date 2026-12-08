import asyncio
import os
import re
from pathlib import Path

from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

load_dotenv()
admin = os.environ["LATTICE_DATABASE_ADMIN_URL"]
runtime = make_url(os.environ["LATTICE_DATABASE_URL"]).username
if not runtime or not re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*", runtime):
    raise SystemExit("Runtime database username must be an ordinary SQL identifier")
config = Config(str(Path(__file__).parents[1] / "services/api/alembic.ini"))
command.upgrade(config, "head")


async def grants():
    engine = create_async_engine(admin)
    async with engine.begin() as connection:
        await connection.execute(
            text(f'GRANT lattice_api, lattice_auth, lattice_worker TO "{runtime}"')
        )
    await engine.dispose()


asyncio.run(grants())
print("Migrations applied; restricted runtime privilege boundaries granted")
