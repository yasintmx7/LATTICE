from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request
from sqlalchemy import select

from ..errors import AppError
from ..models import AIAttempt, AIChunk, AITask
from .execution import TERMINAL
from .schemas import AIRequest, BudgetInput, CredentialInput, ProviderID, ProviderPreferences
from .tools import ToolRegistry


def router(service, auth):
    routes = APIRouter(prefix="/v1/ai", tags=["AI infrastructure"])

    @routes.get("/providers")
    async def providers(request: Request, workspace_id: UUID):
        principal = await auth.principal(request)
        return await service.catalog(principal.user_id, str(workspace_id))

    @routes.get("/usage")
    async def usage(
        request: Request, workspace_id: UUID, period: str = Query("day", pattern="^(day|month)$")
    ):
        principal = await auth.principal(request)
        return await service.usage_summary(principal.user_id, str(workspace_id), period)

    @routes.put("/providers/{provider}/credentials")
    async def credential(provider: ProviderID, workspace_id: UUID, data: CredentialInput, request: Request):
        principal = await auth.principal(request, mutation=True)
        return await service.store_credential(principal.user_id, str(workspace_id), provider, data)

    @routes.delete("/providers/{provider}/credentials")
    async def revoke(provider: ProviderID, workspace_id: UUID, request: Request):
        principal = await auth.principal(request, mutation=True)
        return await service.revoke(principal.user_id, str(workspace_id), provider)

    @routes.put("/providers/{provider}/configuration")
    async def preferences(
        provider: ProviderID, workspace_id: UUID, data: ProviderPreferences, request: Request
    ):
        principal = await auth.principal(request, mutation=True)
        return await service.configure(principal.user_id, str(workspace_id), provider, data)

    @routes.post("/providers/{provider}/test")
    async def discover(
        provider: ProviderID,
        workspace_id: UUID,
        request: Request,
        key_source: str = Query("byok", pattern="^(byok|application)$"),
    ):
        principal = await auth.principal(request, mutation=True)
        return await service.discover(principal.user_id, str(workspace_id), provider, key_source)

    @routes.get("/budgets/{job_id}")
    async def get_budget(job_id: UUID, request: Request):
        principal = await auth.principal(request)
        return await service.budget(principal.user_id, str(job_id))

    @routes.put("/budgets/{job_id}")
    async def set_budget(job_id: UUID, data: BudgetInput, request: Request):
        principal = await auth.principal(request, mutation=True)
        return await service.budget(principal.user_id, str(job_id), data)

    @routes.post("/requests", status_code=202)
    async def create(
        data: AIRequest, request: Request, idempotency_key: str = Header(min_length=8, max_length=100)
    ):
        principal = await auth.principal(request, mutation=True)
        return await service.create(principal.user_id, data, idempotency_key)

    async def own(db, identifier):
        row = await db.get(AITask, str(identifier))
        if not row:
            raise AppError("NOT_FOUND", "AI request unavailable", 404)
        return row

    @routes.get("/requests")
    async def requests(request: Request, workspace_id: UUID, limit: int = Query(40, ge=1, le=100)):
        principal = await auth.principal(request)
        async with service.database.session("lattice_api", principal.user_id) as db:
            await service.workspace(db, workspace_id)
            rows = await db.scalars(
                select(AITask)
                .where(AITask.workspace_id == str(workspace_id))
                .order_by(AITask.created_at.desc())
                .limit(limit)
            )
            return [{**service.task_view(row), "result": None} for row in rows]

    @routes.get("/requests/{identifier}")
    async def detail(identifier: UUID, request: Request):
        principal = await auth.principal(request)
        async with service.database.session("lattice_api", principal.user_id) as db:
            row = await own(db, identifier)
            attempts = await db.scalars(
                select(AIAttempt).where(AIAttempt.task_id == row.id).order_by(AIAttempt.created_at)
            )
            return {**service.task_view(row), "attempts": [service.attempt_view(a) for a in attempts]}

    @routes.get("/requests/{identifier}/events")
    async def chunks(
        identifier: UUID, request: Request, after: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=200)
    ):
        principal = await auth.principal(request)
        async with service.database.session("lattice_api", principal.user_id) as db:
            task = await own(db, identifier)
            rows = list(
                await db.scalars(
                    select(AIChunk)
                    .where(AIChunk.task_id == str(identifier), AIChunk.sequence > after)
                    .order_by(AIChunk.sequence)
                    .limit(limit)
                )
            )
            return {
                "chunks": [{"sequence": r.sequence, "text": r.content} for r in rows],
                "cursor": rows[-1].sequence if rows else after,
                "has_more": len(rows) == limit,
                "validated_final_available": task.status == "succeeded",
            }

    @routes.post("/requests/{identifier}/cancel")
    async def cancel(identifier: UUID, request: Request):
        principal = await auth.principal(request, mutation=True)
        async with service.database.session("lattice_api", principal.user_id) as db:
            task = await db.scalar(select(AITask).where(AITask.id == str(identifier)).with_for_update())
            if not task:
                raise AppError("NOT_FOUND", "AI request unavailable", 404)
            if task.status not in TERMINAL:
                task.status = "cancelled"
                task.completed_at = datetime.now(UTC)
                task.lease_token = None
                task.leased_until = None
            return service.task_view(task)

    @routes.get("/tools")
    async def tools(request: Request):
        await auth.principal(request)
        return ToolRegistry().catalog()

    @routes.post("/tools/{name}/execute")
    async def execute_tool(name: str, workspace_id: UUID, arguments: dict, request: Request):
        principal = await auth.principal(request, mutation=True)
        import asyncio

        async with service.database.session("lattice_api", principal.user_id) as db:
            await service.workspace(db, workspace_id)
            try:
                async with asyncio.timeout(5):
                    return await ToolRegistry().execute(
                        db, str(workspace_id), name, arguments, {"workspace:read"}
                    )
            except ValueError as exc:
                raise AppError("TOOL_ARGUMENTS_INVALID", "Tool arguments failed validation", 422) from exc

    return routes
