from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import ConfigDict, Field, SecretStr, field_validator, model_validator

from ..schemas import StrictModel

ProviderID = Literal[
    "gemini",
    "groq",
    "nvidia",
    "openrouter",
    "cerebras",
    "github",
    "huggingface",
    "cloudflare",
    "mistral",
    "deepseek",
]
Capability = Literal["text", "streaming", "structured_output", "tools", "reasoning", "vision", "embeddings"]
Task = Literal[
    "query_understanding",
    "search_queries",
    "research_plan",
    "keywords",
    "entities",
    "classification",
    "relevance",
    "summarization",
    "comparison",
    "contradictions",
    "image_analysis",
    "document_analysis",
    "reasoning",
    "report",
    "embedding",
]


class ModelInfo(StrictModel):
    id: str = Field(min_length=1, max_length=200)
    provider: ProviderID
    display_name: str
    family: str | None = None
    context_window: int | None = Field(default=None, gt=0)
    max_output_tokens: int | None = Field(default=None, gt=0)
    capabilities: dict[Capability, bool | None] = Field(default_factory=dict)
    pricing: dict[str, str | None] = Field(default_factory=dict)
    availability: str = "discovered_unverified"
    verified_at: datetime | None = None

    @field_validator("id")
    @classmethod
    def bounded_identifier(cls, value):
        import re

        if not re.fullmatch(r"[A-Za-z0-9@][A-Za-z0-9_./:@-]{0,199}", value) or any(
            p in {".", ".."} for p in value.split("/")
        ):
            raise ValueError("Invalid model identifier")
        return value


class FreeApproval(StrictModel):
    """Deployment-owner receipt. Never accepted from a user-controlled API request."""

    workspace_id: UUID
    provider: ProviderID
    model_id: str = Field(min_length=1, max_length=200)
    credential_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    quota_scope: str = Field(min_length=1, max_length=120)
    key_source: Literal["byok", "application"] = "byok"
    reviewed_at: datetime
    expires_at: datetime
    source_url: str = Field(pattern=r"^https://")
    account_free_only: Literal[True]
    no_overage: Literal[True]
    data_policy_reviewed: Literal[True]
    region: str = Field(min_length=2, max_length=80)
    production_allowed: bool = False
    commercial_allowed: bool = False
    context_window: int = Field(gt=0, le=2000000)
    max_output_tokens: int = Field(gt=0, le=16000)
    capabilities: list[Capability] = Field(min_length=1, max_length=7)
    requests_per_minute: int = Field(ge=1, le=60)
    requests_per_day: int = Field(ge=1, le=1000)
    requests_per_month: int = Field(ge=1, le=10000)
    tokens_per_minute: int = Field(ge=1, le=1000000)
    tokens_per_day: int = Field(ge=1, le=2000000)
    tokens_per_month: int = Field(ge=1, le=20000000)
    concurrency: int = Field(default=1, ge=1, le=2)

    @model_validator(mode="after")
    def bounded_receipt(self):
        if not self.reviewed_at.tzinfo or not self.expires_at.tzinfo:
            raise ValueError("Approval timestamps require timezones")
        if not 0 < (self.expires_at - self.reviewed_at).total_seconds() <= 86400:
            raise ValueError("Free-only approval expires within 24 hours")
        if self.reviewed_at > datetime.now(UTC):
            raise ValueError("Future verification is invalid")
        return self


class CredentialInput(StrictModel):
    api_key: SecretStr = Field(min_length=8, max_length=4096)
    account_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")

    @field_validator("api_key")
    @classmethod
    def header_safe(cls, value):
        if any(ord(c) < 33 or ord(c) > 126 for c in value.get_secret_value()):
            raise ValueError("API key must contain printable ASCII without whitespace")
        return value


class ProviderPreferences(StrictModel):
    enabled: bool = False
    priority: int = Field(default=0, ge=0, le=20)
    model_ids: list[str] = Field(default_factory=list, max_length=20)
    data_consent: bool = False
    key_source: Literal["byok", "application"] = "byok"
    zero_cost: Literal[True] = True


class BudgetInput(StrictModel):
    model_calls: int = Field(default=0, ge=0, le=24)
    total_tokens: int = Field(default=0, ge=0, le=136000)
    max_output_tokens: int = Field(default=1024, ge=1, le=16000)
    max_attempts: int = Field(default=3, ge=1, le=3)
    reasoning_iterations: int = Field(default=1, ge=1, le=2)
    timeout_seconds: int = Field(default=300, ge=10, le=900)
    fallback_enabled: bool = True
    cache_ttl_seconds: int = Field(default=3600, ge=0, le=86400)
    zero_cost: Literal[True] = True


class AIRequest(StrictModel):
    workspace_id: UUID
    job_id: UUID
    task: Task
    prompt: str = Field(min_length=1, max_length=8000)
    evidence_ids: list[UUID] = Field(default_factory=list, max_length=20)
    structured: bool = True
    stream: bool = False
    preferred_provider: ProviderID | None = None
    image_id: UUID | None = None


class Usage(StrictModel):
    input_tokens: int | None = Field(default=None, ge=0, le=2000000)
    output_tokens: int | None = Field(default=None, ge=0, le=2000000)
    total_tokens: int | None = Field(default=None, ge=0, le=4000000)
    reasoning_tokens: int | None = Field(default=None, ge=0)
    reported_cost_microusd: int | None = Field(default=None, ge=0)
    source: Literal["reported", "unknown"] = "unknown"

    @model_validator(mode="after")
    def consistent(self):
        if (
            self.total_tokens is not None
            and self.input_tokens is not None
            and self.output_tokens is not None
            and self.total_tokens < self.input_tokens + self.output_tokens
        ):
            raise ValueError("Provider usage total is inconsistent")
        return self


class ToolCall(StrictModel):
    id: str = Field(max_length=200)
    name: str = Field(max_length=80)
    arguments: dict


class Generation(StrictModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    provider: ProviderID
    model: str
    text: str = Field(default="", max_length=100000)
    tools: list[ToolCall] = Field(default_factory=list, max_length=4)
    embeddings: list[list[float]] | None = None
    usage: Usage = Field(default_factory=Usage)
    finish_reason: str | None = None


class StreamDelta(StrictModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    text: str = ""
    usage: Usage | None = None


class Claim(StrictModel):
    kind: Literal["fact", "interpretation", "hypothesis"]
    text: str = Field(min_length=1, max_length=2000)
    evidence_refs: list[UUID] = Field(default_factory=list, max_length=20)
    uncertainty: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def grounded(self):
        if self.kind == "fact" and not self.evidence_refs:
            raise ValueError("Factual claims require existing evidence references")
        if self.kind != "fact" and not self.uncertainty:
            raise ValueError("Interpretations/hypotheses require explicit uncertainty")
        return self


class ExtractedEntity(StrictModel):
    label: str = Field(max_length=200)
    kind: str = Field(max_length=60)
    evidence_refs: list[UUID] = Field(min_length=1, max_length=20)


class ReportSection(StrictModel):
    title: str = Field(max_length=160)
    claims: list[Claim] = Field(default_factory=list, max_length=30)


class RelevanceScore(StrictModel):
    evidence_id: UUID
    score: float = Field(ge=0, le=1)
    rationale: str = Field(max_length=500)


class IntelligenceOutput(StrictModel):
    keywords: list[str] = Field(default_factory=list, max_length=50)
    classifications: list[Claim] = Field(default_factory=list, max_length=20)
    relevance: list[RelevanceScore] = Field(default_factory=list, max_length=30)
    research_plan: list[str] = Field(default_factory=list, max_length=20)
    search_queries: list[str] = Field(default_factory=list, max_length=20)
    entities: list[ExtractedEntity] = Field(default_factory=list, max_length=30)
    findings: list[Claim] = Field(default_factory=list, max_length=30)
    conflicting_claims: list[Claim] = Field(default_factory=list, max_length=20)
    information_gaps: list[str] = Field(default_factory=list, max_length=20)
    follow_up_questions: list[str] = Field(default_factory=list, max_length=20)
    summary: list[Claim] = Field(default_factory=list, max_length=20)
    report_sections: list[ReportSection] = Field(default_factory=list, max_length=20)


def validate_intelligence(value: str, allowed: set[str]):
    output = IntelligenceOutput.model_validate_json(value)
    claims = [
        *output.findings,
        *output.classifications,
        *output.conflicting_claims,
        *output.summary,
        *(c for s in output.report_sections for c in s.claims),
    ]
    references = [str(r) for item in [*claims, *output.entities] for r in item.evidence_refs]
    references.extend(str(item.evidence_id) for item in output.relevance)
    if set(references) - allowed:
        raise ValueError("Generated evidence reference is unknown or outside the selected context")
    if any(len(keyword) > 100 for keyword in output.keywords):
        raise ValueError("Keyword length exceeded")
    output.relevance.sort(key=lambda item: (-item.score, str(item.evidence_id)))
    if any(
        len(s) > 2000
        for s in [
            *output.research_plan,
            *output.search_queries,
            *output.information_gaps,
            *output.follow_up_questions,
        ]
    ):
        raise ValueError("Generated research fields exceed their bounds")
    return output.model_dump(mode="json")
