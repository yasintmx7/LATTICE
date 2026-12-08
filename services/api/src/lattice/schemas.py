import hashlib
import ipaddress
import re
from datetime import UTC, datetime
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class AuthInput(StrictModel):
    email: EmailStr
    password: SecretStr = Field(min_length=12, max_length=128)
    display_name: str = Field(default="Researcher", min_length=1, max_length=100)


class Preferences(StrictModel):
    theme: Literal["dark", "light"] = "dark"
    density: Literal["Comfortable", "Compact"] = "Comfortable"
    reduced_motion: bool = False
    language: str = Field(default="en", pattern=r"^[a-z]{2,3}(-[A-Z]{2})?$")


class ProfileUpdate(StrictModel):
    display_name: str = Field(min_length=1, max_length=100)


InputKind = Literal[
    "text", "keyword", "name", "username", "url", "image", "document", "company", "wallet", "contract"
]


def validate_public_url(value: str) -> str:
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Only HTTP(S) URLs without credentials are supported")
    try:
        if parsed.port not in {None, 80, 443}:
            raise ValueError("Nonstandard ports are unavailable")
    except ValueError as exc:
        raise ValueError("Invalid URL port") from exc
    hostname = parsed.hostname.encode("idna").decode().lower().rstrip(".")
    if hostname in {"localhost", "metadata.google.internal"} or hostname.endswith(
        (".local", ".internal", ".localhost")
    ):
        raise ValueError("Private network targets are not permitted")
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        if re.fullmatch(r"[0-9a-fA-FxX.]+", hostname) and (
            hostname.startswith("0x") or hostname.replace(".", "").isdigit()
        ):
            raise ValueError("Ambiguous numeric hosts are not permitted") from None
    else:
        if not address.is_global:
            raise ValueError("Private or reserved addresses are not permitted")
    return value


class ResearchInput(StrictModel):
    kind: InputKind
    value: str | None = Field(default=None, min_length=1, max_length=4000)
    file_id: UUID | None = None
    network: str | None = Field(default=None, max_length=60)

    @model_validator(mode="after")
    def validate_kind(self):
        if self.kind in {"image", "document"}:
            if not self.file_id or self.value is not None:
                raise ValueError("File inputs require an owned file_id and no inline value")
        elif self.file_id is not None or not self.value:
            raise ValueError("Textual inputs require value and no file_id")
        if self.kind == "url":
            validate_public_url(self.value or "")
        if self.kind == "username" and not re.fullmatch(r"@?[\w.\-]{1,100}", self.value or ""):
            raise ValueError("Invalid public username")
        if self.kind in {"wallet", "contract"}:
            if self.network == "ethereum" and not re.fullmatch(r"0x[a-fA-F0-9]{40}", self.value or ""):
                raise ValueError("Invalid Ethereum address")
            if not self.network or not re.fullmatch(r"[A-Za-z0-9:_\-]{16,150}", self.value or ""):
                raise ValueError(
                    "Specify a network and syntactically valid address; chain validation is unavailable"
                )
        return self


class Budget(StrictModel):
    model_calls: int = Field(default=0, ge=0, le=24)
    input_tokens: int = Field(default=0, ge=0, le=120000)
    output_tokens: int = Field(default=0, ge=0, le=16000)
    max_pages: int = Field(default=30, ge=1, le=30)
    cost_usd: Literal[0] = 0
    zero_cost: Literal[True] = True


class ResearchRequest(StrictModel):
    inputs: Annotated[list[ResearchInput], Field(min_length=1, max_length=20)]
    mode: Literal["universal", "deep", "social", "image", "market", "blockchain", "academic", "news"] = (
        "universal"
    )
    platforms: list[str] = Field(default=["uploads"], min_length=1, max_length=18)
    date_from: datetime | None = None
    date_to: datetime | None = None
    depth: Literal["quick", "balanced", "deep"] = "balanced"
    languages: list[str] = Field(default=["en"], min_length=1, max_length=5)
    include_domains: list[str] = Field(default_factory=list, max_length=20)
    exclude_domains: list[str] = Field(default_factory=list, max_length=20)
    max_results: int = Field(default=20, ge=1, le=80)
    budget: Budget = Field(default_factory=Budget)
    timeout_seconds: int = Field(default=300, ge=5, le=900)
    connector_timeout_seconds: int = Field(default=15, ge=1, le=30)

    @field_validator("platforms")
    @classmethod
    def validate_platforms(cls, values):
        if any(not re.fullmatch(r"[a-z][a-z0-9_-]{0,39}", v) for v in values) or len(values) != len(
            set(values)
        ):
            raise ValueError("Platform IDs must be unique lowercase identifiers")
        return values

    @field_validator("languages")
    @classmethod
    def validate_languages(cls, values):
        if any(not re.fullmatch(r"[a-z]{2,3}(-[A-Z]{2})?", v) for v in values):
            raise ValueError("Use supported language-tag syntax")
        return values

    @field_validator("include_domains", "exclude_domains")
    @classmethod
    def validate_domains(cls, values):
        if any(
            not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.\-]{0,251}[A-Za-z0-9]", v) or "." not in v
            for v in values
        ):
            raise ValueError("Domain restrictions require plain hostnames")
        return values

    @model_validator(mode="after")
    def validate_dates(self):
        for date in [self.date_from, self.date_to]:
            if date and date.tzinfo is None:
                raise ValueError("Date boundaries must include a timezone")
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("Date range is reversed")
        if set(self.include_domains) & set(self.exclude_domains):
            raise ValueError("Domain allow/deny restrictions conflict")
        return self


class InvestigationCreate(StrictModel):
    workspace_id: UUID
    title: str = Field(min_length=1, max_length=200)
    request: ResearchRequest


class InvestigationUpdate(StrictModel):
    saved: bool


class CollectionCreate(StrictModel):
    workspace_id: UUID
    name: str = Field(min_length=1, max_length=120)


class ProviderConfiguration(StrictModel):
    workspace_id: UUID
    enabled: Literal[False] = False
    zero_cost: Literal[True] = True
    priority: int = Field(default=0, ge=0, le=8)
    model_ids: list[str] = Field(default_factory=list, max_length=0)


class EvidenceRecord(StrictModel):
    evidence_id: UUID
    platform: str
    source_url: str
    source_title: str
    author: str | None = None
    publication_timestamp: datetime | None = None
    retrieval_timestamp: datetime
    content: str = Field(max_length=500000)
    content_type: str
    engagement: dict[str, int | None] | None = None
    metadata: dict = Field(default_factory=dict)
    original_source_reference: str
    extraction_method: str
    provenance: dict
    verification_status: Literal["unverified", "source_verified", "disputed"] = "unverified"
    content_hash: str = Field(pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def verify_provenance(self):
        if hashlib.sha256(self.content.encode()).hexdigest() != self.content_hash:
            raise ValueError("Content hash must match the actual extracted content")
        if not self.source_url.startswith("urn:lattice:upload:"):
            validate_public_url(self.source_url)
        if self.retrieval_timestamp.tzinfo is None:
            raise ValueError("Retrieval time requires timezone")
        if self.retrieval_timestamp > datetime.now(UTC):
            raise ValueError("Retrieval time cannot be invented in the future")
        return self


class JobView(StrictModel):
    id: UUID
    workspace_id: UUID
    investigation_id: UUID
    status: Literal[
        "queued",
        "planning",
        "searching",
        "extracting",
        "processing",
        "analyzing",
        "generating_report",
        "completed",
        "partially_completed",
        "failed",
        "cancelled",
    ]
    stage: str
    attempts: int
    max_attempts: int
    deadline_at: datetime
    next_attempt_at: datetime
    completed_at: datetime | None
    cancelled_at: datetime | None
    error_code: str | None
    limitations: list[str]
    event_sequence: int
    created_at: datetime
    updated_at: datetime


class InvestigationRecord(StrictModel):
    id: UUID
    workspace_id: UUID
    created_by: UUID
    title: str
    request: ResearchRequest
    saved: bool
    created_at: datetime
    updated_at: datetime


class InvestigationResult(StrictModel):
    investigation: InvestigationRecord
    job: JobView


class HistoryRecord(InvestigationRecord):
    job: JobView | None


class EventView(StrictModel):
    id: UUID
    workspace_id: UUID
    job_id: UUID
    sequence: int
    event_type: str
    payload: dict
    created_at: datetime
    updated_at: datetime


class EventPage(StrictModel):
    events: list[EventView]
    cursor: int
    has_more: bool
