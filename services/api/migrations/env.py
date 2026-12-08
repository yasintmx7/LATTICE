import asyncio
import os

from alembic import context
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine

from lattice.models import Base

load_dotenv()
url = os.environ.get("LATTICE_DATABASE_ADMIN_URL") or os.environ.get("LATTICE_DATABASE_URL")
if not url:
    raise RuntimeError("Set LATTICE_DATABASE_ADMIN_URL for migration administration")


def run(connection):
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def online():
    engine = create_async_engine(url)
    async with engine.connect() as connection:
        await connection.run_sync(run)
    await engine.dispose()


if context.is_offline_mode():
    context.configure(url=url, literal_binds=True, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
else:
    asyncio.run(online())
