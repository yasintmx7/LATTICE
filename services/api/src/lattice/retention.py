"""Bounded, retryable private-object retention; called by managed worker invocations."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import cast, delete, or_, select, update
from sqlalchemy.dialects.postgresql import JSONB, array

from .models import AICache, AIChunk, AITask, Citation, RateBucket, Report, Source, Upload


async def invalidate_upload(db, upload):
    evidence_ids = select(Source.id).where(
        Source.workspace_id == upload.workspace_id,
        Source.platform == "uploads",
        Source.original_reference == upload.id,
    )
    from .models import Evidence

    removed_ids = list(await db.scalars(select(Evidence.id).where(Evidence.source_id.in_(evidence_ids))))
    await db.execute(delete(AICache).where(AICache.workspace_id == upload.workspace_id))
    if removed_ids:
        condition = (AITask.workspace_id == upload.workspace_id) & cast(AITask.request, JSONB)[
            "evidence_ids"
        ].op("?|")(array(removed_ids))
        tasks = select(AITask.id).where(condition)
        await db.execute(delete(AIChunk).where(AIChunk.task_id.in_(tasks)))
        await db.execute(
            update(AITask)
            .where(condition)
            .values(
                result=None,
                status="cancelled",
                error_code="EVIDENCE_DELETED",
                lease_token=None,
                leased_until=None,
                completed_at=datetime.now(UTC),
            )
        )

    affected = select(Citation.investigation_id).where(
        Citation.workspace_id == upload.workspace_id,
        Citation.evidence_id.in_(select(Evidence.id).where(Evidence.source_id.in_(evidence_ids))),
    )
    await db.execute(
        delete(Report).where(
            Report.workspace_id == upload.workspace_id, Report.investigation_id.in_(affected)
        )
    )
    await db.execute(
        delete(Source).where(
            Source.workspace_id == upload.workspace_id,
            Source.platform == "uploads",
            Source.original_reference == upload.id,
        )
    )
    upload.deleted_at = upload.deleted_at or datetime.now(UTC)
    upload.state = "deleted"
    upload.extracted_text = None


async def maintenance(database, storage, *, limit=20):
    now = datetime.now(UTC)
    async with database.session("lattice_worker") as db:
        files = list(
            await db.scalars(
                select(Upload)
                .where(
                    Upload.state != "purged",
                    or_(
                        Upload.expires_at <= now,
                        Upload.deleted_at.is_not(None),
                        (Upload.state == "pending") & (Upload.created_at < now - timedelta(hours=1)),
                    ),
                )
                .order_by(Upload.created_at)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
        )
        targets = []
        for file in files:
            await invalidate_upload(db, file)
            targets.append((file.id, file.object_key))
        await db.execute(delete(RateBucket).where(RateBucket.window < int(now.timestamp()) // 60 - 2))
        await db.execute(delete(AICache).where(AICache.expires_at <= now))
        expired = list(
            await db.scalars(
                select(AITask)
                .where(
                    AITask.created_at < now - timedelta(days=30),
                    AITask.request["prompt"].as_string() != "[expired]",
                )
                .order_by(AITask.created_at)
                .limit(limit)
            )
        )
        for task in expired:
            if task.request.get("prompt") == "[expired]":
                continue
            await db.execute(delete(AIChunk).where(AIChunk.task_id == task.id))
            task.result = None
            task.request = {**task.request, "prompt": "[expired]", "evidence_ids": []}
            if task.status not in {"succeeded", "failed", "cancelled", "unavailable"}:
                task.status = "failed"
                task.error_code = "RETENTION_EXPIRED"
                task.lease_token = None
                task.leased_until = None
    count = 0
    for identifier, key in targets:
        await storage.delete(key)
        async with database.session("lattice_worker") as db:
            file = await db.get(Upload, identifier)
            file.state = "purged"
        count += 1
    return count
