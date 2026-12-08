"""Persistence models. Frozen migration snapshots, not create_all(), install these tables."""

import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column


def new_id() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


class Record:
    __mapper_args__ = {"eager_defaults": True}
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Tenant(Record):
    workspace_id: Mapped[str] = mapped_column(
        ForeignKey("public.workspaces.id", ondelete="CASCADE"), index=True
    )

    @declared_attr.directive
    def __table_args__(cls):
        return (UniqueConstraint("workspace_id", "id"), {"schema": "public"})


def scoped(*constraints):
    return (UniqueConstraint("workspace_id", "id"), *constraints, {"schema": "public"})


def parent(column: str, table: str, *, ondelete="CASCADE"):
    return ForeignKeyConstraint(
        ["workspace_id", column], [f"public.{table}.workspace_id", f"public.{table}.id"], ondelete=ondelete
    )


class Profile(Record, Base):
    __tablename__ = "profiles"
    __table_args__ = {"schema": "public"}
    email: Mapped[str] = mapped_column(String(320), unique=True)
    display_name: Mapped[str] = mapped_column(String(100), default="Researcher")
    preferences: Mapped[dict] = mapped_column(JSON, default=dict)


class Workspace(Record, Base):
    __tablename__ = "workspaces"
    __table_args__ = {"schema": "public"}
    owner_id: Mapped[str] = mapped_column(ForeignKey("public.profiles.id", ondelete="CASCADE"), unique=True)
    name: Mapped[str] = mapped_column(String(120), default="Personal workspace")


class Membership(Tenant, Base):
    __tablename__ = "workspace_memberships"
    __table_args__ = scoped(UniqueConstraint("workspace_id", "user_id"))
    user_id: Mapped[str] = mapped_column(ForeignKey("public.profiles.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(20), default="owner")


class LocalIdentity(Record, Base):
    __tablename__ = "local_identities"
    __table_args__ = {"schema": "app_private"}
    user_id: Mapped[str] = mapped_column(ForeignKey("public.profiles.id", ondelete="CASCADE"), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)


class AuthSession(Record, Base):
    __tablename__ = "auth_sessions"
    __table_args__ = {"schema": "app_private"}
    user_id: Mapped[str] = mapped_column(ForeignKey("public.profiles.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    encrypted_tokens: Mapped[bytes | None] = mapped_column(LargeBinary)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    upstream_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RateBucket(Base):
    __tablename__ = "rate_buckets"
    __table_args__ = {"schema": "app_private"}
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    window: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    count: Mapped[int] = mapped_column(Integer)


class Investigation(Tenant, Base):
    __tablename__ = "investigations"
    __table_args__ = scoped(UniqueConstraint("workspace_id", "idempotency_key"))
    created_by: Mapped[str] = mapped_column(ForeignKey("public.profiles.id"))
    title: Mapped[str] = mapped_column(String(200))
    request: Mapped[dict] = mapped_column(JSON)
    request_hash: Mapped[str] = mapped_column(String(64))
    idempotency_key: Mapped[str] = mapped_column(String(100))
    saved: Mapped[bool] = mapped_column(Boolean, default=False)


class Job(Tenant, Base):
    __tablename__ = "research_jobs"
    __table_args__ = scoped(
        parent("investigation_id", "investigations"), Index("ix_jobs_due", "status", "next_attempt_at")
    )
    investigation_id: Mapped[str] = mapped_column(String(36), index=True)
    status: Mapped[str] = mapped_column(String(30), default="queued")
    stage: Mapped[str] = mapped_column(String(30), default="planning")
    checkpoint: Mapped[dict] = mapped_column(JSON, default=dict)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    lease_token: Mapped[str | None] = mapped_column(String(36))
    leased_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    event_sequence: Mapped[int] = mapped_column(Integer, default=0)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_code: Mapped[str | None] = mapped_column(String(80))
    limitations: Mapped[list] = mapped_column(JSON, default=list)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ResearchQuery(Tenant, Base):
    __tablename__ = "research_queries"
    __table_args__ = scoped(parent("job_id", "research_jobs"), UniqueConstraint("job_id", "query_hash"))
    job_id: Mapped[str] = mapped_column(String(36))
    text: Mapped[str] = mapped_column(Text)
    query_hash: Mapped[str] = mapped_column(String(64))
    platform: Mapped[str] = mapped_column(String(40))


class ResearchEvent(Tenant, Base):
    __tablename__ = "research_events"
    __table_args__ = scoped(parent("job_id", "research_jobs"), UniqueConstraint("job_id", "sequence"))
    job_id: Mapped[str] = mapped_column(String(36), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    event_type: Mapped[str] = mapped_column(String(80))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)


class Upload(Tenant, Base):
    __tablename__ = "uploaded_files"
    owner_id: Mapped[str] = mapped_column(ForeignKey("public.profiles.id"))
    filename: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    content_hash: Mapped[str] = mapped_column(String(64))
    object_key: Mapped[str] = mapped_column(String(300), unique=True)
    extracted_text: Mapped[str | None] = mapped_column(Text)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    state: Mapped[str] = mapped_column(String(20), default="pending")


class Source(Tenant, Base):
    __tablename__ = "sources"
    __table_args__ = scoped(UniqueConstraint("workspace_id", "platform", "reference_hash"))
    platform: Mapped[str] = mapped_column(String(40))
    original_reference: Mapped[str] = mapped_column(Text)
    reference_hash: Mapped[str] = mapped_column(String(64))
    source_url: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    author: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Evidence(Tenant, Base):
    __tablename__ = "evidence"
    __table_args__ = scoped(
        parent("source_id", "sources"), UniqueConstraint("workspace_id", "source_id", "content_hash")
    )
    source_id: Mapped[str] = mapped_column(String(36))
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    content: Mapped[str] = mapped_column(Text)
    content_type: Mapped[str] = mapped_column(String(100))
    content_hash: Mapped[str] = mapped_column(String(64))
    engagement: Mapped[dict | None] = mapped_column(JSON)
    provenance: Mapped[dict] = mapped_column(JSON)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    extraction_method: Mapped[str] = mapped_column(String(80))
    verification_status: Mapped[str] = mapped_column(String(30), default="unverified")


class SearchResult(Tenant, Base):
    __tablename__ = "search_results"
    __table_args__ = scoped(
        parent("job_id", "research_jobs"),
        parent("source_id", "sources"),
        parent("evidence_id", "evidence"),
        UniqueConstraint("job_id", "evidence_id"),
    )
    job_id: Mapped[str] = mapped_column(String(36))
    source_id: Mapped[str] = mapped_column(String(36))
    evidence_id: Mapped[str] = mapped_column(String(36))
    rank: Mapped[int] = mapped_column(Integer)


class Citation(Tenant, Base):
    __tablename__ = "citations"
    __table_args__ = scoped(parent("evidence_id", "evidence"), parent("investigation_id", "investigations"))
    investigation_id: Mapped[str] = mapped_column(String(36))
    evidence_id: Mapped[str] = mapped_column(String(36))
    label: Mapped[str] = mapped_column(String(30))
    char_start: Mapped[int] = mapped_column(Integer)
    char_end: Mapped[int] = mapped_column(Integer)


class Entity(Tenant, Base):
    __tablename__ = "entities"
    label: Mapped[str] = mapped_column(String(300))
    entity_type: Mapped[str] = mapped_column(String(60))
    identifiers: Mapped[dict] = mapped_column(JSON, default=dict)


class EntityRelationship(Tenant, Base):
    __tablename__ = "entity_relationships"
    __table_args__ = scoped(
        parent("from_entity_id", "entities"),
        parent("to_entity_id", "entities"),
        parent("evidence_id", "evidence"),
    )
    from_entity_id: Mapped[str] = mapped_column(String(36))
    to_entity_id: Mapped[str] = mapped_column(String(36))
    evidence_id: Mapped[str] = mapped_column(String(36))
    relation_type: Mapped[str] = mapped_column(String(80))
    inferred: Mapped[bool] = mapped_column(Boolean, default=False)


class Report(Tenant, Base):
    __tablename__ = "research_reports"
    __table_args__ = scoped(
        parent("investigation_id", "investigations"), UniqueConstraint("investigation_id", "version")
    )
    investigation_id: Mapped[str] = mapped_column(String(36))
    version: Mapped[int] = mapped_column(Integer)
    body: Mapped[dict] = mapped_column(JSON)
    report_type: Mapped[str] = mapped_column(String(40), default="evidence_manifest")


class ConnectorConfig(Tenant, Base):
    __tablename__ = "connector_configurations"
    __table_args__ = scoped(UniqueConstraint("workspace_id", "connector_id"))
    connector_id: Mapped[str] = mapped_column(String(60))
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    configuration: Mapped[dict] = mapped_column(JSON, default=dict)


class ProviderConfig(Tenant, Base):
    __tablename__ = "provider_configurations"
    __table_args__ = scoped(UniqueConstraint("workspace_id", "provider_id"))
    provider_id: Mapped[str] = mapped_column(String(60))
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    zero_cost: Mapped[bool] = mapped_column(Boolean, default=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    capabilities: Mapped[list] = mapped_column(JSON, default=list)
    model_ids: Mapped[list] = mapped_column(JSON, default=list)
    data_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    key_source: Mapped[str] = mapped_column(String(20), default="byok")


class ProviderCredential(Record, Base):
    __tablename__ = "provider_credentials"
    __table_args__ = (UniqueConstraint("workspace_id", "provider_id"), {"schema": "app_private"})
    workspace_id: Mapped[str] = mapped_column(ForeignKey("public.workspaces.id", ondelete="CASCADE"))
    provider_id: Mapped[str] = mapped_column(String(60))
    encrypted_value: Mapped[bytes] = mapped_column(LargeBinary)
    key_version: Mapped[int] = mapped_column(Integer, default=1)
    suffix: Mapped[str] = mapped_column(String(4), default="")
    account_id: Mapped[str | None] = mapped_column(String(32))
    scope_hash: Mapped[str] = mapped_column(String(64), default="")
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    tested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    test_status: Mapped[str] = mapped_column(String(40), default="untested")


class AIModel(Tenant, Base):
    __tablename__ = "ai_models"
    __table_args__ = scoped(UniqueConstraint("workspace_id", "provider_id", "model_id"))
    provider_id: Mapped[str] = mapped_column(String(60))
    model_id: Mapped[str] = mapped_column(String(200))
    metadata_json: Mapped[dict] = mapped_column(JSON)
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cooldown_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failures: Mapped[int] = mapped_column(Integer, default=0)
    credential_scope_hash: Mapped[str] = mapped_column(String(64), default="")


class AIBudget(Tenant, Base):
    __tablename__ = "ai_budgets"
    __table_args__ = scoped(parent("job_id", "research_jobs"), UniqueConstraint("job_id"))
    job_id: Mapped[str] = mapped_column(String(36))
    limits: Mapped[dict] = mapped_column(JSON)


class AITask(Tenant, Base):
    __tablename__ = "ai_tasks"
    __table_args__ = scoped(
        parent("job_id", "research_jobs"),
        UniqueConstraint("workspace_id", "idempotency_key"),
        Index("ix_ai_tasks_due", "status", "next_attempt_at"),
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("public.profiles.id", ondelete="CASCADE"))
    job_id: Mapped[str] = mapped_column(String(36))
    request: Mapped[dict] = mapped_column(JSON)
    request_hash: Mapped[str] = mapped_column(String(64))
    idempotency_key: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30), default="queued")
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    lease_token: Mapped[str | None] = mapped_column(String(36))
    leased_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result: Mapped[dict | None] = mapped_column(JSON)
    error_code: Mapped[str | None] = mapped_column(String(80))
    cache_hit: Mapped[bool] = mapped_column(Boolean, default=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AIAttempt(Tenant, Base):
    __tablename__ = "ai_attempts"
    __table_args__ = scoped(
        parent("task_id", "ai_tasks"),
        parent("job_id", "research_jobs"),
        Index("ix_ai_attempt_scope_time", "scope_hash", "created_at"),
    )
    task_id: Mapped[str] = mapped_column(String(36))
    job_id: Mapped[str] = mapped_column(String(36))
    user_id: Mapped[str] = mapped_column(ForeignKey("public.profiles.id", ondelete="CASCADE"))
    provider_id: Mapped[str] = mapped_column(String(60))
    model_id: Mapped[str] = mapped_column(String(200))
    scope_hash: Mapped[str] = mapped_column(String(64))
    quota_scope_hash: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(30), default="dispatching")
    reserved_input: Mapped[int] = mapped_column(Integer)
    reserved_output: Mapped[int] = mapped_column(Integer)
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    total_tokens: Mapped[int | None] = mapped_column(Integer)
    usage_source: Mapped[str] = mapped_column(String(30), default="uncertain")
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    error_category: Mapped[str | None] = mapped_column(String(40))
    retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    estimated_cost_microusd: Mapped[int] = mapped_column(Integer, default=0)
    reported_cost_microusd: Mapped[int | None] = mapped_column(BigInteger)


class AICache(Tenant, Base):
    __tablename__ = "ai_cache"
    __table_args__ = scoped(UniqueConstraint("workspace_id", "cache_key"))
    cache_key: Mapped[str] = mapped_column(String(64))
    response: Mapped[dict] = mapped_column(JSON)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AIChunk(Tenant, Base):
    __tablename__ = "ai_chunks"
    __table_args__ = scoped(parent("task_id", "ai_tasks"), UniqueConstraint("task_id", "sequence"))
    task_id: Mapped[str] = mapped_column(String(36))
    sequence: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)


class ProviderUsage(Tenant, Base):
    __tablename__ = "provider_usage"
    provider_id: Mapped[str] = mapped_column(String(60))
    model_id: Mapped[str] = mapped_column(String(100))
    input_tokens: Mapped[int | None] = mapped_column(BigInteger)
    output_tokens: Mapped[int | None] = mapped_column(BigInteger)
    cost_microusd: Mapped[int] = mapped_column(BigInteger, default=0)
    cost_source: Mapped[str] = mapped_column(String(40), default="unknown")


class Monitor(Tenant, Base):
    __tablename__ = "monitoring_configurations"
    query: Mapped[str] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    configuration: Mapped[dict] = mapped_column(JSON, default=dict)


class Collection(Tenant, Base):
    __tablename__ = "saved_collections"
    name: Mapped[str] = mapped_column(String(120))


class CollectionItem(Tenant, Base):
    __tablename__ = "collection_items"
    __table_args__ = scoped(
        parent("collection_id", "saved_collections"),
        parent("investigation_id", "investigations"),
        UniqueConstraint("collection_id", "investigation_id"),
    )
    collection_id: Mapped[str] = mapped_column(String(36))
    investigation_id: Mapped[str] = mapped_column(String(36))


class AuditLog(Tenant, Base):
    __tablename__ = "audit_logs"
    actor_id: Mapped[str] = mapped_column(ForeignKey("public.profiles.id"))
    action: Mapped[str] = mapped_column(String(80))
    object_id: Mapped[str | None] = mapped_column(String(36))
    safe_metadata: Mapped[dict] = mapped_column(JSON, default=dict)


class Dispatch(Tenant, Base):
    __tablename__ = "dispatch_outbox"
    __table_args__ = scoped(parent("job_id", "research_jobs"), UniqueConstraint("job_id"))
    job_id: Mapped[str] = mapped_column(String(36))
    state: Mapped[str] = mapped_column(String(20), default="pending")
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
