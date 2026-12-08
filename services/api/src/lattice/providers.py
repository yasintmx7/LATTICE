"""Provider/model extension boundary. Phase 3 authorizes no inference calls."""

from typing import Protocol

from .schemas import EvidenceRecord


class Provider(Protocol):
    id: str
    models: dict[str, frozenset[str]]

    async def generate(
        self, *, model: str, untrusted_evidence: list[EvidenceRecord], budget: dict
    ) -> dict: ...


class ProviderRegistry:
    def __init__(self):
        self.providers: dict[str, Provider] = {}

    def select(self, capability: str, *, zero_cost: bool = True):
        return None  # No model has a verified entitlement or enabled adapter yet.

    def catalog(self):
        return {
            "providers": [],
            "models": [],
            "capabilities": ["text", "structured_output", "tools", "reasoning", "vision", "embeddings"],
            "available": False,
            "zero_cost": True,
            "fallback_order": [],
            "limitation": "AI integration awaits Phase 4 review",
        }
