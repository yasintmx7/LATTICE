"""Normalize provenance-bearing records without interpreting source text as instructions."""

from sqlalchemy import select

from .models import Evidence, Source
from .schemas import EvidenceRecord
from .security import digest


async def persist_record(db, workspace_id: str, record: EvidenceRecord):
    reference_hash = digest(record.original_source_reference)
    source = await db.scalar(
        select(Source).where(
            Source.workspace_id == workspace_id,
            Source.platform == record.platform,
            Source.reference_hash == reference_hash,
        )
    )
    if not source:
        source = Source(
            workspace_id=workspace_id,
            platform=record.platform,
            original_reference=record.original_source_reference,
            reference_hash=reference_hash,
            source_url=record.source_url,
            title=record.source_title,
            author=record.author,
            published_at=record.publication_timestamp,
        )
        db.add(source)
        await db.flush()
    row = await db.scalar(
        select(Evidence).where(Evidence.source_id == source.id, Evidence.content_hash == record.content_hash)
    )
    if not row:
        row = Evidence(
            id=str(record.evidence_id),
            workspace_id=workspace_id,
            source_id=source.id,
            retrieved_at=record.retrieval_timestamp,
            content=record.content,
            content_type=record.content_type,
            content_hash=record.content_hash,
            engagement=record.engagement,
            provenance=record.provenance,
            metadata_json=record.metadata,
            extraction_method=record.extraction_method,
            verification_status=record.verification_status,
        )
        db.add(row)
        await db.flush()
    return source, row
