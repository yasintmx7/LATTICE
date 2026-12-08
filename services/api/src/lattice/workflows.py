"""Bounded durable worker: one committed checkpoint per tick, no process-local task state."""

import asyncio
import hashlib
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, or_, select, text

from .models import (
    Citation,
    Dispatch,
    Investigation,
    Job,
    Report,
    ResearchEvent,
    ResearchQuery,
    SearchResult,
    new_id,
)
from .schemas import EvidenceRecord

TERMINAL = {"completed", "partially_completed", "failed", "cancelled"}
STAGES = ["planning", "searching", "extracting", "processing", "analyzing", "generating_report"]


def event(db, job, kind, **payload):
    job.event_sequence += 1
    db.add(
        ResearchEvent(
            workspace_id=job.workspace_id,
            job_id=job.id,
            sequence=job.event_sequence,
            event_type=kind,
            payload={"status": job.status, "stage": job.stage, **payload},
        )
    )


class Worker:
    def __init__(self, database, settings, storage):
        self.database, self.settings, self.storage = database, settings, storage

    async def tick(self):
        now = datetime.now(UTC)
        # Serialize claims briefly across all invocations. Work holds a row lock only during a bounded stage.
        async with self.database.session("lattice_worker") as db:
            await db.execute(text("SELECT pg_advisory_xact_lock(731045)"))
            active = await db.scalar(
                select(func.count())
                .select_from(Job)
                .where(Job.status.not_in(TERMINAL), Job.leased_until > now)
            )
            if active >= self.settings.global_job_concurrency:
                return False
            job = await db.scalar(
                select(Job)
                .where(
                    Job.status.not_in(TERMINAL),
                    Job.next_attempt_at <= now,
                    or_(Job.leased_until.is_(None), Job.leased_until <= now),
                )
                .order_by(Job.created_at)
                .with_for_update(skip_locked=True)
                .limit(1)
            )
            if not job:
                return False
            if job.cancelled_at:
                job.status = "cancelled"
                job.completed_at = now
                event(db, job, "research_cancelled")
                return True
            if job.deadline_at <= now:
                job.status = "failed"
                job.error_code = "DEADLINE_EXCEEDED"
                job.completed_at = now
                event(db, job, "research_failed", code=job.error_code)
                return True
            job.lease_token = new_id()
            job.leased_until = now + timedelta(seconds=self.settings.worker_lease_seconds)
            token, job_id = job.lease_token, job.id
        try:
            async with self.database.session("lattice_worker") as db:
                job = await db.scalar(select(Job).where(Job.id == job_id).with_for_update())
                if job.lease_token != token or job.status in TERMINAL:
                    return True
                if job.cancelled_at:
                    job.status = "cancelled"
                    job.completed_at = datetime.now(UTC)
                    event(db, job, "research_cancelled")
                    return True
                inv = await db.get(Investigation, job.investigation_id)
                if (
                    self.settings.enable_test_failures
                    and job.checkpoint.get("fail_once")
                    and not job.checkpoint.get("failure_seen")
                ):
                    raise ConnectionError("controlled retry test")
                remaining = (job.deadline_at - datetime.now(UTC)).total_seconds()
                await asyncio.wait_for(self.stage(db, job, inv), timeout=max(0.01, min(25, remaining)))
                job.error_code = None
                job.lease_token = None
                job.leased_until = None
                dispatch = await db.scalar(select(Dispatch).where(Dispatch.job_id == job.id))
                if dispatch:
                    dispatch.state = "done" if job.status in TERMINAL else "pending"
                    dispatch.attempts += 1
            return True
        except Exception:
            # Never expose upstream exceptions/content. Durable exponential backoff, fenced against newer claims.
            async with self.database.session("lattice_worker") as db:
                job = await db.scalar(select(Job).where(Job.id == job_id).with_for_update())
                if job.lease_token != token:
                    return True
                job.attempts += 1
                job.checkpoint = {**job.checkpoint, "failure_seen": True}
                job.lease_token = None
                job.leased_until = None
                job.error_code = "STAGE_FAILED"
                if job.attempts >= job.max_attempts:
                    job.status = "failed"
                    job.completed_at = datetime.now(UTC)
                    event(db, job, "research_failed", code=job.error_code)
                else:
                    job.next_attempt_at = datetime.now(UTC) + timedelta(seconds=min(60, 2**job.attempts))
                    event(
                        db,
                        job,
                        "retry_scheduled",
                        attempt=job.attempts,
                        retry_at=job.next_attempt_at.isoformat(),
                    )
            return True

    async def stage(self, db, job, inv):
        from .connectors import ConnectorContext, default_registry
        from .errors import AppError
        from .evidence import persist_record

        req, stage = inv.request, job.stage
        registry = default_registry()
        context = ConnectorContext(db, job.workspace_id, req)
        selected = [(p, registry.get(p, context)) for p in req["platforms"]]
        job.status = stage
        if stage == "planning":
            event(db, job, "research_started")
            limitations = [f"Connector {p} unavailable" for p, c in selected if not c]
            limitations.append(
                "This upload workflow does not run automatic synthesis; optional bounded AI tasks are available through AI infrastructure"
            )
            if any(i["kind"] not in {"text", "keyword", "document", "image"} for i in req["inputs"]):
                limitations.append("Public identity, URL, company and blockchain collection is unavailable")
            if req.get("date_from") or req.get("date_to") or req["include_domains"] or req["exclude_domains"]:
                limitations.append(
                    "Uploads lack verified publication domains/timestamps; restricted searches exclude them"
                )
            job.limitations = limitations
            event(
                db,
                job,
                "research_plan_created",
                operations=["connector_search", "content_hash", "evidence_manifest"],
                limitations=limitations,
            )
            for platform, connector in selected:
                event(db, job, "connector_selected", connector=platform, available=bool(connector))
        elif stage == "searching":
            query = " ".join(
                i["value"] for i in req["inputs"] if i.get("value") and i["kind"] in {"text", "keyword"}
            )
            hits = []
            remaining = min(req["max_results"], req["budget"]["max_pages"])
            for platform, connector in selected:
                if not connector or remaining <= 0:
                    continue
                event(db, job, "search_started", connector=platform)
                db.add(
                    ResearchQuery(
                        workspace_id=job.workspace_id,
                        job_id=job.id,
                        text=query,
                        query_hash=hashlib.sha256((platform + query).encode()).hexdigest(),
                        platform=platform,
                    )
                )
                found = await asyncio.wait_for(
                    connector.search(query, limit=remaining), timeout=req["connector_timeout_seconds"]
                )
                for hit in found[:remaining]:
                    hits.append({"platform": platform, "reference": hit.reference, "title": hit.title})
                    event(
                        db,
                        job,
                        "source_discovered",
                        reference=hit.reference,
                        title=hit.title,
                        connector=platform,
                    )
                remaining -= len(found)
            job.checkpoint = {**job.checkpoint, "hits": hits}
            if not hits:
                job.limitations = [
                    *job.limitations,
                    "No matching owned uploads; no public search connector is enabled",
                ]
        elif stage == "extracting":
            seen = set()
            for hit in job.checkpoint.get("hits", []):
                connector = registry.get(hit["platform"], context)
                if not connector:
                    continue
                try:
                    record = await asyncio.wait_for(
                        connector.fetch_source(hit["reference"]), timeout=req["connector_timeout_seconds"]
                    )
                except AppError as exc:
                    if exc.detail["retryable"]:
                        raise
                    job.limitations = [*job.limitations, exc.detail["message"]]
                    event(db, job, "connector_failed", connector=hit["platform"], code=exc.detail["code"])
                    continue
                # Bound trust and output before persistence, even for future adapter implementations.
                record = EvidenceRecord.model_validate(record.model_dump())
                source, evidence = await persist_record(db, job.workspace_id, record)
                if evidence.id in seen:
                    continue
                seen.add(evidence.id)
                db.add(
                    SearchResult(
                        workspace_id=job.workspace_id,
                        job_id=job.id,
                        source_id=source.id,
                        evidence_id=evidence.id,
                        rank=len(seen),
                    )
                )
                db.add(
                    Citation(
                        workspace_id=job.workspace_id,
                        investigation_id=inv.id,
                        evidence_id=evidence.id,
                        label=f"E{len(seen)}",
                        char_start=0,
                        char_end=len(evidence.content),
                    )
                )
                event(db, job, "source_extracted", evidence_id=evidence.id, source_id=source.id)
                event(db, job, "partial_result_available", evidence_id=evidence.id)
        elif stage == "processing":
            event(db, job, "evidence_processed", operation="sha256_and_provenance_validation")
        elif stage == "analyzing":
            event(
                db,
                job,
                "analysis_unavailable",
                reason="Automatic analysis is disabled for this deterministic upload workflow",
            )
        elif stage == "generating_report":
            ids = list(
                await db.scalars(select(SearchResult.evidence_id).where(SearchResult.job_id == job.id))
            )
            db.add(
                Report(
                    workspace_id=job.workspace_id,
                    investigation_id=inv.id,
                    version=1,
                    body={
                        "type": "evidence_manifest",
                        "evidence_ids": ids,
                        "limitations": job.limitations,
                        "synthesis": None,
                        "claims": [],
                    },
                )
            )
            job.status = "partially_completed"
            job.completed_at = datetime.now(UTC)
            event(db, job, "research_completed", evidence_count=len(ids), limitations=job.limitations)
            return
        job.checkpoint = {**job.checkpoint, "last_committed_stage": stage}
        job.stage = STAGES[STAGES.index(stage) + 1]


async def run_once():
    from .ai.execution import Executor
    from .ai.service import AIService
    from .config import get_settings
    from .db import Database
    from .retention import maintenance
    from .storage import PrivateStorage

    settings = get_settings()
    database = Database(settings)
    worker = Worker(database, settings, PrivateStorage(settings))
    ai = Executor(AIService(settings, database))
    count = 0
    try:
        for _ in range(settings.worker_batch_size):
            research_tick = await worker.tick()
            ai_tick = await ai.tick()
            if not research_tick and not ai_tick:
                break
            count += 1
        await maintenance(database, PrivateStorage(settings))
    finally:
        await database.close()
    print(f"Committed {count} bounded worker ticks")


if __name__ == "__main__":
    asyncio.run(run_once())
