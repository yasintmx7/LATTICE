"""Deployment-owner helper; prints a binding hash, never an API key or ciphertext."""

import argparse
import asyncio
from uuid import UUID

from lattice.ai.service import AIService
from lattice.config import get_settings
from lattice.db import Database

parser = argparse.ArgumentParser()
parser.add_argument("--workspace", type=UUID, required=True)
parser.add_argument(
    "--provider",
    choices=[
        "gemini",
        "groq",
        "nvidia",
        "openrouter",
        "cerebras",
        "huggingface",
        "cloudflare",
        "mistral",
        "deepseek",
    ],
    required=True,
)
parser.add_argument("--key-source", choices=["byok", "application"], default="byok")
args = parser.parse_args()


async def run():
    settings = get_settings()
    database = Database(settings)
    try:
        service = AIService(settings, database)
        async with database.session("lattice_worker") as db:
            key = await service.key(
                db, str(args.workspace), args.provider, args.key_source
            )
        if not key:
            raise SystemExit(
                "No usable credential in this workspace/source; configure and test it first"
            )
        print(key.scope)
    finally:
        await database.close()


asyncio.run(run())
