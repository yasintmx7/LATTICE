"""Test-runner-only controlled failure; no HTTP injection surface or production database access."""

import asyncio
import os
import sys
from datetime import UTC, datetime
from uuid import UUID

from dotenv import load_dotenv
from lattice.config import Settings
from lattice.db import Database
from lattice.models import Job
from sqlalchemy import select
from sqlalchemy.engine import make_url

load_dotenv()
url = make_url(os.environ["LATTICE_DATABASE_URL"])
settings = Settings(
    database_url=url.set(database="lattice_test").render_as_string(hide_password=False),
    environment="test",
    auth_mode="local",
    storage_mode="local",
)
identifier = str(UUID(sys.argv[1]))


async def inject():
    database = Database(settings)
    try:
        async with database.session("lattice_worker") as db:
            job = await db.scalar(
                select(Job).where(Job.id == identifier).with_for_update()
            )
            if not job or job.status != "queued":
                raise RuntimeError(
                    "Injection accepts only a queued job in lattice_test"
                )
            job.checkpoint = {"fail_once": True}
            job.next_attempt_at = datetime.now(UTC)
    finally:
        await database.close()


asyncio.run(inject())
print("Armed one controlled failure in disposable test database")
