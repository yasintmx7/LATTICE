"""Connector SDK. Factories bind trusted workspace context, never credentials from research input."""

from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy import select, text

from .errors import AppError
from .models import Upload, new_id
from .schemas import EvidenceRecord
from .security import digest


@dataclass(frozen=True)
class Capabilities:
    id: str
    platforms: tuple[str, ...]
    operations: tuple[str, ...]
    authentication: str
    availability: str
    limitations: tuple[str, ...]
    timeout_seconds: int = 15
    requests_per_minute: int = 60
    result_schema: str = "EvidenceRecord"


@dataclass(frozen=True)
class SourceHit:
    reference: str
    title: str


@dataclass(frozen=True)
class ConnectorContext:
    db: object
    workspace_id: str
    request: dict


class Connector(Protocol):
    capabilities: Capabilities

    async def search(self, query: str, *, limit: int) -> list[SourceHit]: ...
    async def fetch_source(self, reference: str) -> EvidenceRecord: ...
    async def fetch_profile(self, reference: str) -> dict: ...
    async def fetch_metadata(self, reference: str) -> dict: ...
    async def health(self) -> dict: ...
    async def validate_authentication(self) -> bool: ...


class OwnedUploadsConnector:
    capabilities = Capabilities(
        "uploads",
        ("uploads",),
        ("search", "fetch_source", "fetch_metadata"),
        "workspace session",
        "available",
        (
            "Owned UTF-8 text, CSV and JSON only",
            "No OCR, PDF extraction, internet search, entity inference or AI synthesis",
        ),
    )

    def __init__(self, context: ConnectorContext):
        self.context = context

    async def search(self, query, *, limit):
        ctx = self.context
        if (
            ctx.request.get("date_from")
            or ctx.request.get("date_to")
            or ctx.request.get("include_domains")
            or ctx.request.get("exclude_domains")
        ):
            return []
        stmt = select(Upload).where(
            Upload.workspace_id == ctx.workspace_id,
            Upload.state == "ready",
            Upload.deleted_at.is_(None),
            Upload.expires_at > datetime.now(UTC),
        )
        ids = [item["file_id"] for item in ctx.request["inputs"] if item.get("file_id")]
        if ids:
            stmt = stmt.where(Upload.id.in_(ids))
        elif query:
            stmt = stmt.where(
                text(
                    "to_tsvector('simple', coalesce(extracted_text, '')) @@ plainto_tsquery('simple', :query)"
                ).bindparams(query=query)
            )
        else:
            return []
        return [
            SourceHit(f.id, f.filename)
            for f in await ctx.db.scalars(stmt.order_by(Upload.created_at.desc()).limit(limit))
        ]

    async def owned(self, reference):
        file = await self.context.db.scalar(
            select(Upload).where(
                Upload.id == reference,
                Upload.workspace_id == self.context.workspace_id,
                Upload.state == "ready",
                Upload.deleted_at.is_(None),
                Upload.expires_at > datetime.now(UTC),
            )
        )
        if not file:
            raise AppError("FILE_UNAVAILABLE", "Owned source is unavailable", 404)
        return file

    async def fetch_source(self, reference):
        file = await self.owned(reference)
        if file.extracted_text is None:
            raise AppError("EXTRACTION_UNAVAILABLE", "OCR/PDF extraction is unavailable", 422)
        return EvidenceRecord(
            evidence_id=new_id(),
            platform="uploads",
            source_url=f"urn:lattice:upload:{file.id}",
            source_title=file.filename,
            retrieval_timestamp=datetime.now(UTC),
            content=file.extracted_text,
            content_type=file.mime_type,
            original_source_reference=file.id,
            extraction_method="utf8_decode",
            provenance={
                "file_id": file.id,
                "file_sha256": file.content_hash,
                "trust": "untrusted_user_content",
            },
            content_hash=digest(file.extracted_text),
        )

    async def fetch_profile(self, reference):
        raise AppError("CAPABILITY_UNAVAILABLE", "Uploads have no public profile operation", 422)

    async def fetch_metadata(self, reference):
        file = await self.owned(reference)
        return {
            "id": file.id,
            "title": file.filename,
            "mime_type": file.mime_type,
            "size_bytes": file.size_bytes,
            "author": None,
            "published_at": None,
        }

    async def health(self):
        await self.context.db.execute(text("SELECT 1"))
        return {"status": "available"}

    async def validate_authentication(self):
        return bool(self.context.workspace_id)


class ConnectorRegistry:
    def __init__(self):
        self.factories: dict[str, Callable[[ConnectorContext], Connector]] = {}
        self.descriptors: dict[str, Capabilities] = {}

    def register(self, capabilities: Capabilities, factory: Callable[[ConnectorContext], Connector]):
        if capabilities.id in self.factories:
            raise ValueError("Duplicate connector identifier")
        self.factories[capabilities.id] = factory
        self.descriptors[capabilities.id] = capabilities

    def get(self, identifier: str, context: ConnectorContext):
        factory = self.factories.get(identifier)
        return factory(context) if factory else None


def default_registry():
    registry = ConnectorRegistry()
    registry.register(OwnedUploadsConnector.capabilities, OwnedUploadsConnector)
    return registry


def connector_catalog():
    enabled = [asdict(item) for item in default_registry().descriptors.values()]
    pending = [
        asdict(
            Capabilities(
                name,
                (name,),
                (),
                "not configured",
                "unavailable",
                ("Phase 4 or later; no collection executed",),
            )
        )
        for name in ("agent_reach", "crawl4ai", "searxng", "rsshub")
    ]
    return [*enabled, *pending]
