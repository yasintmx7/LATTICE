from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .config import Settings


class Database:
    def __init__(self, settings: Settings):
        self.engine = create_async_engine(
            settings.database_url.get_secret_value(),
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=0,
            connect_args={"statement_cache_size": 0, "command_timeout": 20},
        )
        self.factory = async_sessionmaker(self.engine, expire_on_commit=False)

    @asynccontextmanager
    async def session(self, role: str, user_id: str | None = None) -> AsyncIterator[AsyncSession]:
        if role not in {"lattice_api", "lattice_auth", "lattice_worker"}:
            raise ValueError("Unknown database privilege boundary")
        async with self.factory() as session, session.begin():
            await session.execute(text(f"SET LOCAL ROLE {role}"))
            if user_id:
                await session.execute(
                    text("SELECT set_config('app.user_id', :user_id, true)"), {"user_id": user_id}
                )
            yield session

    async def close(self):
        await self.engine.dispose()
