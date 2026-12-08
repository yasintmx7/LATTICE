"""Replaceable provider factory; eligibility and quotas live outside transport."""

from collections.abc import AsyncIterator
from typing import Protocol

from .ai.adapters import SPECS, Adapter
from .ai.schemas import Generation, ModelInfo, StreamDelta


class Provider(Protocol):
    async def discover(self) -> list[ModelInfo]: ...
    async def health(self) -> dict: ...
    async def generate(
        self,
        model: str,
        messages: list[dict],
        max_output: int,
        *,
        structured: bool = False,
        tools: list | None = None,
    ) -> Generation: ...
    def stream(
        self, model: str, messages: list[dict], max_output: int, *, structured: bool = False
    ) -> AsyncIterator[StreamDelta]: ...
    async def embed(self, model: str, text: str) -> Generation: ...


class ProviderRegistry:
    def __init__(self):
        self.factories = {identifier: Adapter for identifier in SPECS if SPECS[identifier].wire != "retired"}

    def create(self, provider, key, account_id=None, **options) -> Provider:
        return self.factories[provider](provider, key, account_id, **options)
