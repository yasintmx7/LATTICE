import os

import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from lattice.app import create_app
from lattice.config import Settings
from lattice.storage import PrivateStorage


@pytest_asyncio.fixture
async def app():
    settings = Settings(enable_test_failures=True, rate_limit_per_minute=10000, auth_limit_per_minute=10000)
    assert settings.environment == "test" and settings.auth_mode == "local"
    result = create_app(settings)
    yield result
    await result.state.database.close()


@pytest_asyncio.fixture(autouse=True)
async def isolated_database():
    url = os.environ.get("LATTICE_DATABASE_ADMIN_URL", "")
    if not make_url(url).database.endswith("_test"):
        raise RuntimeError("Run scripts/test-api.py; tests only accept a database ending _test")
    engine = create_async_engine(url)
    settings = Settings()
    if settings.environment != "test" or settings.storage_mode != "local":
        raise RuntimeError("Fixtures require the isolated local test adapter")
    storage = PrivateStorage(settings)

    async def clean():
        async with engine.begin() as connection:
            keys = list(await connection.scalars(text("SELECT object_key FROM public.uploaded_files")))
            for key in keys:
                await storage.delete(key)
            await connection.execute(text("TRUNCATE public.profiles CASCADE"))
            await connection.execute(text("TRUNCATE app_private.rate_buckets"))

    await clean()
    yield
    await clean()
    await engine.dispose()
