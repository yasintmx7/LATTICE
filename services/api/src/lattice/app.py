import asyncio
import hashlib
import hmac
import json
import logging
import secrets
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import FastAPI, File, Form, Header, Query, Request, Response, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

from .ai.api import router as ai_router
from .ai.execution import Executor
from .ai.service import AIService
from .auth import AuthService
from .config import get_settings
from .connectors import connector_catalog
from .db import Database
from .errors import AppError
from .models import (
    AuditLog,
    Collection,
    Dispatch,
    Entity,
    Evidence,
    Investigation,
    Job,
    Profile,
    ProviderConfig,
    RateBucket,
    Report,
    ResearchEvent,
    SearchResult,
    Source,
    Upload,
    Workspace,
    new_id,
)
from .retention import invalidate_upload, maintenance
from .schemas import (
    AuthInput,
    CollectionCreate,
    EventPage,
    HistoryRecord,
    InvestigationCreate,
    InvestigationResult,
    InvestigationUpdate,
    JobView,
    Preferences,
    ProfileUpdate,
    ProviderConfiguration,
)
from .security import csrf_token, digest
from .storage import PrivateStorage, validate_file
from .workflows import TERMINAL, Worker, event


def serialize(row):
    hidden = {"lease_token", "leased_until", "checkpoint", "request_hash", "idempotency_key"}
    return jsonable_encoder(
        {column.key: getattr(row, column.key) for column in row.__table__.columns if column.key not in hidden}
    )


def create_app(settings=None):
    settings = settings or get_settings()
    database = Database(settings)
    auth = AuthService(settings, database)
    storage = PrivateStorage(settings)
    worker = Worker(database, settings, storage)
    ai = AIService(settings, database)
    ai_executor = Executor(ai)

    @asynccontextmanager
    async def lifespan(app):
        yield
        await database.close()

    app = FastAPI(
        title="Lattice Core",
        version="0.3.0",
        openapi_url="/v1/openapi.json",
        docs_url="/v1/docs",
        lifespan=lifespan,
    )
    app.state.database, app.state.worker, app.state.settings = database, worker, settings
    app.state.ai, app.state.ai_executor = ai, ai_executor
    app.include_router(ai_router(ai, auth))
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Lattice-Client", "Idempotency-Key"],
        expose_headers=["X-Request-ID"],
    )

    @app.exception_handler(AppError)
    async def app_error(request, exc):
        return JSONResponse({"error": exc.detail}, status_code=exc.status_code)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, exc):
        return JSONResponse(
            {
                "error": {
                    "code": "HTTP_ERROR",
                    "message": "Request is unavailable or invalid",
                    "retryable": False,
                }
            },
            status_code=exc.status_code,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return JSONResponse(
            {
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Request validation failed",
                    "retryable": False,
                    "fields": [{"path": list(e["loc"]), "message": e["msg"]} for e in exc.errors()],
                }
            },
            status_code=422,
        )

    @app.exception_handler(IntegrityError)
    async def conflict(request, exc):
        return JSONResponse(
            {
                "error": {
                    "code": "CONFLICT",
                    "message": "Operation conflicts with existing data",
                    "retryable": False,
                }
            },
            status_code=409,
        )

    @app.middleware("http")
    async def safeguards(request, call_next):
        request_id = secrets.token_hex(12)
        receive = request._receive
        received_bytes = 0

        async def bounded_receive():
            nonlocal received_bytes
            message = await receive()
            received_bytes += len(message.get("body", b""))
            if received_bytes > settings.max_upload_bytes + 65536:
                raise AppError("REQUEST_TOO_LARGE", "Request exceeds the upload limit", 413)
            return message

        request._receive = bounded_receive
        try:
            if (
                request.headers.get("content-length", "0").isdigit()
                and int(request.headers.get("content-length", "0")) > settings.max_upload_bytes + 65536
            ):
                raise AppError("REQUEST_TOO_LARGE", "Request exceeds the upload limit", 413)
            if request.method != "OPTIONS" and request.url.path.startswith("/v1"):
                host = request.client.host if request.client else "unknown"
                key = digest(f"{host}:{'auth' if '/auth/' in request.url.path else 'api'}")
                window = int(time.time()) // 60
                limit = (
                    settings.auth_limit_per_minute
                    if "/auth/" in request.url.path
                    else settings.rate_limit_per_minute
                )
                async with database.session("lattice_auth") as db:
                    stmt = (
                        insert(RateBucket)
                        .values(key=key, window=window, count=1)
                        .on_conflict_do_update(
                            index_elements=[RateBucket.key, RateBucket.window],
                            set_={"count": RateBucket.count + 1},
                        )
                        .returning(RateBucket.count)
                    )
                    count = await db.scalar(stmt)
                if count > limit:
                    raise AppError(
                        "RATE_LIMITED", "Request limit reached; retry next minute", 429, retryable=True
                    )
            response = await call_next(request)
        except AppError as exc:
            response = JSONResponse({"error": exc.detail}, status_code=exc.status_code)
        except Exception as exc:
            if settings.enable_test_failures:
                import traceback

                logging.getLogger("lattice").error(
                    "test_failure type=%s frames=%s",
                    type(exc).__name__,
                    [(f.name, f.lineno) for f in traceback.extract_tb(exc.__traceback__)],
                )
            logging.getLogger("lattice").error("request_failed id=%s", request_id)
            response = JSONResponse(
                {
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": "Request could not be completed",
                        "retryable": True,
                    }
                },
                status_code=500,
            )
        response.headers.update(
            {
                "X-Request-ID": request_id,
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Cache-Control": "no-store",
            }
        )
        return response

    async def owned(db, model, identifier):
        obj = await db.get(model, str(identifier))
        if not obj:
            raise AppError("NOT_FOUND", "Resource is unavailable", 404)
        return obj

    @app.get("/v1/health")
    async def health():
        async with database.session("lattice_auth") as db:
            await db.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "version": "0.3.0",
            "auth_mode": settings.auth_mode,
            "storage_mode": settings.storage_mode,
            "ai_available": None,
            "ai_gateway_status": "ready",
            "worker": "requires bounded invocation",
        }

    @app.post("/v1/auth/signup")
    async def signup(data: AuthInput, request: Request, response: Response):
        auth.origin(request)
        return await auth.sign_in(data, response, signup=True)

    @app.post("/v1/auth/login")
    async def login(data: AuthInput, request: Request, response: Response):
        auth.origin(request)
        return await auth.sign_in(data, response, signup=False)

    @app.post("/v1/auth/logout")
    async def logout(request: Request, response: Response):
        principal = await auth.principal(request, mutation=True)
        await auth.logout(principal, response)
        return {"authenticated": False}

    @app.get("/v1/session")
    async def session(request: Request):
        p = await auth.principal(request)
        async with database.session("lattice_api", p.user_id) as db:
            profile = await owned(db, Profile, p.user_id)
            workspaces = list(await db.scalars(select(Workspace)))
            return {
                "profile": serialize(profile),
                "workspaces": [serialize(w) for w in workspaces],
                "csrf_token": csrf_token(settings.secret_key.get_secret_value(), p.token),
            }

    @app.patch("/v1/profile")
    async def profile(data: ProfileUpdate, request: Request):
        p = await auth.principal(request, mutation=True)
        async with database.session("lattice_api", p.user_id) as db:
            obj = await owned(db, Profile, p.user_id)
            obj.display_name = data.display_name
            await db.flush()
            return serialize(obj)

    @app.put("/v1/settings")
    async def preferences(data: Preferences, request: Request):
        p = await auth.principal(request, mutation=True)
        async with database.session("lattice_api", p.user_id) as db:
            obj = await owned(db, Profile, p.user_id)
            obj.preferences = data.model_dump()
        return data

    @app.get("/v1/investigations", response_model=list[HistoryRecord])
    async def history(
        request: Request,
        saved: bool | None = None,
        limit: int = Query(40, ge=1, le=100),
        offset: int = Query(0, ge=0, le=10000),
    ):
        p = await auth.principal(request)
        async with database.session("lattice_api", p.user_id) as db:
            stmt = select(Investigation).order_by(Investigation.created_at.desc()).limit(limit).offset(offset)
            if saved is not None:
                stmt = stmt.where(Investigation.saved == saved)
            rows = list(await db.scalars(stmt))
            result = []
            for row in rows:
                job = await db.scalar(select(Job).where(Job.investigation_id == row.id))
                result.append({**serialize(row), "job": serialize(job) if job else None})
            return result

    @app.post("/v1/investigations", status_code=201, response_model=InvestigationResult)
    async def create_investigation(
        data: InvestigationCreate,
        request: Request,
        idempotency_key: str = Header(min_length=8, max_length=100),
    ):
        p = await auth.principal(request, mutation=True)
        payload = data.request.model_dump(mode="json")
        request_hash = digest(json.dumps({"title": data.title, "request": payload}, sort_keys=True))
        async with database.session("lattice_api", p.user_id) as db:
            await owned(db, Workspace, data.workspace_id)
            await db.execute(
                text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
                {"key": f"{data.workspace_id}:{idempotency_key}"},
            )
            existing = await db.scalar(
                select(Investigation).where(
                    Investigation.workspace_id == str(data.workspace_id),
                    Investigation.idempotency_key == idempotency_key,
                )
            )
            if existing:
                if existing.request_hash != request_hash:
                    raise AppError(
                        "IDEMPOTENCY_CONFLICT", "This key was already used with different input", 409
                    )
                job = await db.scalar(select(Job).where(Job.investigation_id == existing.id))
                return {"investigation": serialize(existing), "job": serialize(job)}
            for item in data.request.inputs:
                if item.file_id:
                    upload = await owned(db, Upload, item.file_id)
                    if (
                        upload.workspace_id != str(data.workspace_id)
                        or upload.state != "ready"
                        or upload.deleted_at
                        or upload.expires_at <= datetime.now(UTC)
                    ):
                        raise AppError("FILE_UNAVAILABLE", "An input file is unavailable", 422)
            inv = Investigation(
                id=new_id(),
                workspace_id=str(data.workspace_id),
                created_by=p.user_id,
                title=data.title,
                request=payload,
                request_hash=request_hash,
                idempotency_key=idempotency_key,
            )
            db.add(inv)
            await db.flush()
            job = Job(
                id=new_id(),
                workspace_id=inv.workspace_id,
                investigation_id=inv.id,
                deadline_at=datetime.now(UTC) + timedelta(seconds=data.request.timeout_seconds),
            )
            db.add(job)
            await db.flush()
            event(db, job, "research_queued")
            db.add(Dispatch(workspace_id=inv.workspace_id, job_id=job.id))
            db.add(
                AuditLog(
                    workspace_id=inv.workspace_id,
                    actor_id=p.user_id,
                    action="research_created",
                    object_id=inv.id,
                )
            )
            return {"investigation": serialize(inv), "job": serialize(job)}

    @app.patch("/v1/investigations/{identifier}")
    async def save(identifier: UUID, data: InvestigationUpdate, request: Request):
        p = await auth.principal(request, mutation=True)
        async with database.session("lattice_api", p.user_id) as db:
            row = await owned(db, Investigation, identifier)
            row.saved = data.saved
            await db.flush()
            return serialize(row)

    @app.get("/v1/jobs/{identifier}", response_model=JobView)
    async def job_status(identifier: UUID, request: Request):
        p = await auth.principal(request)
        async with database.session("lattice_api", p.user_id) as db:
            return serialize(await owned(db, Job, identifier))

    @app.get("/v1/jobs/{identifier}/events", response_model=EventPage)
    async def events(
        identifier: UUID, request: Request, after: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=200)
    ):
        p = await auth.principal(request)
        async with database.session("lattice_api", p.user_id) as db:
            await owned(db, Job, identifier)
            rows = list(
                await db.scalars(
                    select(ResearchEvent)
                    .where(ResearchEvent.job_id == str(identifier), ResearchEvent.sequence > after)
                    .order_by(ResearchEvent.sequence)
                    .limit(limit)
                )
            )
            return {
                "events": [serialize(e) for e in rows],
                "cursor": rows[-1].sequence if rows else after,
                "has_more": len(rows) == limit,
            }

    @app.post("/v1/jobs/{identifier}/cancel", response_model=JobView)
    async def cancel(identifier: UUID, request: Request):
        p = await auth.principal(request, mutation=True)
        async with database.session("lattice_api", p.user_id) as db:
            row = await db.scalar(select(Job).where(Job.id == str(identifier)).with_for_update())
            if not row:
                raise AppError("NOT_FOUND", "Resource is unavailable", 404)
            if row.status not in TERMINAL:
                row.cancelled_at = datetime.now(UTC)
                row.status = "cancelled"
                row.completed_at = row.cancelled_at
                row.lease_token = None
                event(db, row, "research_cancelled")
            return serialize(row)

    @app.post("/v1/jobs/{identifier}/retry", response_model=JobView)
    async def retry(identifier: UUID, request: Request):
        p = await auth.principal(request, mutation=True)
        async with database.session("lattice_api", p.user_id) as db:
            row = await db.scalar(select(Job).where(Job.id == str(identifier)).with_for_update())
            if not row:
                raise AppError("NOT_FOUND", "Resource is unavailable", 404)
            if row.status != "failed" or row.attempts >= row.max_attempts:
                raise AppError(
                    "RETRY_UNAVAILABLE", "Only failed jobs with remaining attempts may resume", 409
                )
            row.status = "queued"
            row.error_code = None
            row.completed_at = None
            row.next_attempt_at = datetime.now(UTC)
            row.deadline_at = datetime.now(UTC) + timedelta(seconds=300)
            event(db, row, "retry_requested")
            return serialize(row)

    @app.get("/v1/connectors")
    async def connectors(request: Request):
        await auth.principal(request)
        return connector_catalog()

    @app.get("/v1/providers")
    async def providers(request: Request):
        p = await auth.principal(request)
        async with database.session("lattice_api", p.user_id) as db:
            workspace = await db.scalar(select(Workspace).order_by(Workspace.created_at).limit(1))
            if not workspace:
                raise AppError("NOT_FOUND", "Workspace unavailable", 404)
            identifier = workspace.id
        return await ai.catalog(p.user_id, identifier)

    @app.put("/v1/providers/{provider_id}")
    async def provider_config(provider_id: str, data: ProviderConfiguration, request: Request):
        p = await auth.principal(request, mutation=True)
        if provider_id not in {"openai", "anthropic", "gemini", "openrouter", "custom"}:
            raise AppError("PROVIDER_UNKNOWN", "Unknown provider configuration identifier", 422)
        async with database.session("lattice_api", p.user_id) as db:
            await owned(db, Workspace, data.workspace_id)
            row = await db.scalar(
                select(ProviderConfig).where(
                    ProviderConfig.workspace_id == str(data.workspace_id),
                    ProviderConfig.provider_id == provider_id,
                )
            )
            if not row:
                row = ProviderConfig(workspace_id=str(data.workspace_id), provider_id=provider_id)
                db.add(row)
            row.enabled, row.zero_cost, row.priority, row.model_ids = False, True, data.priority, []
            await db.flush()
            return serialize(row)

    @app.post("/v1/collections", status_code=201)
    async def collection(data: CollectionCreate, request: Request):
        p = await auth.principal(request, mutation=True)
        async with database.session("lattice_api", p.user_id) as db:
            await owned(db, Workspace, data.workspace_id)
            row = Collection(workspace_id=str(data.workspace_id), name=data.name)
            db.add(row)
            await db.flush()
            return serialize(row)

    # Same RLS-enforced read contract for normalized resources. No client-side ownership filtering.
    def resource_routes(path, model):
        async def listing(
            request: Request,
            limit: int = Query(40, ge=1, le=100),
            investigation_id: UUID | None = None,
            job_id: UUID | None = None,
        ):
            p = await auth.principal(request)
            async with database.session("lattice_api", p.user_id) as db:
                stmt = select(model).order_by(model.created_at.desc()).limit(limit)
                if investigation_id and hasattr(model, "investigation_id"):
                    stmt = stmt.where(model.investigation_id == str(investigation_id))
                if job_id and model == Evidence:
                    await owned(db, Job, job_id)
                    stmt = stmt.where(
                        Evidence.id.in_(
                            select(SearchResult.evidence_id).where(SearchResult.job_id == str(job_id))
                        )
                    )
                return [serialize(x) for x in await db.scalars(stmt)]

        async def detail(identifier: UUID, request: Request):
            p = await auth.principal(request)
            async with database.session("lattice_api", p.user_id) as db:
                return serialize(await owned(db, model, identifier))

        app.add_api_route(f"/v1/{path}", listing, methods=["GET"], name=f"list_{path}")
        app.add_api_route(f"/v1/{path}/{{identifier}}", detail, methods=["GET"], name=f"get_{path}")

    for path, model in [
        ("sources", Source),
        ("evidence", Evidence),
        ("entities", Entity),
        ("reports", Report),
        ("collections", Collection),
    ]:
        resource_routes(path, model)

    @app.get("/v1/files")
    async def files(request: Request):
        p = await auth.principal(request)
        async with database.session("lattice_api", p.user_id) as db:
            return [
                {k: v for k, v in serialize(f).items() if k not in {"object_key", "extracted_text"}}
                for f in await db.scalars(
                    select(Upload)
                    .where(Upload.deleted_at.is_(None), Upload.expires_at > datetime.now(UTC))
                    .order_by(Upload.created_at.desc())
                    .limit(100)
                )
            ]

    @app.post("/v1/files", status_code=201)
    async def upload(request: Request, workspace_id: UUID = Form(), file: UploadFile = File()):
        p = await auth.principal(request, mutation=True)
        async with database.session("lattice_api", p.user_id) as db:
            await owned(db, Workspace, workspace_id)
        data = await file.read(settings.max_upload_bytes + 1)
        await file.close()
        if len(data) > settings.max_upload_bytes:
            raise AppError("UPLOAD_SIZE", "Maximum upload size is 10 MiB", 413)
        filename = (file.filename or "").replace("\\", "/").split("/")[-1][:255]
        mime, content = validate_file(filename, file.content_type or "", data)
        file_id = new_id()
        key = f"{workspace_id}/{file_id}"
        # Durable pending record permits cleanup after process death between object write and ready commit.
        async with database.session("lattice_api", p.user_id) as db:
            db.add(
                Upload(
                    id=file_id,
                    workspace_id=str(workspace_id),
                    owner_id=p.user_id,
                    filename=filename,
                    mime_type=mime,
                    size_bytes=len(data),
                    content_hash=digest(data),
                    object_key=key,
                    extracted_text=content,
                    expires_at=datetime.now(UTC) + timedelta(days=settings.upload_retention_days),
                )
            )
        await storage.put(key, data, mime)
        async with database.session("lattice_api", p.user_id) as db:
            row = await owned(db, Upload, file_id)
            row.state = "ready"
            await db.flush()
            return {k: v for k, v in serialize(row).items() if k not in {"object_key", "extracted_text"}}

    def signature(file_id, session_id, expires):
        return hmac.new(
            settings.secret_key.get_secret_value().encode(),
            f"download:{file_id}:{session_id}:{expires}".encode(),
            hashlib.sha256,
        ).hexdigest()

    @app.post("/v1/files/{identifier}/access")
    async def file_access(identifier: UUID, request: Request):
        p = await auth.principal(request, mutation=True)
        async with database.session("lattice_api", p.user_id) as db:
            row = await owned(db, Upload, identifier)
            if row.deleted_at or row.state != "ready" or row.expires_at <= datetime.now(UTC):
                raise AppError("FILE_UNAVAILABLE", "File is unavailable", 404)
        expires = int(time.time()) + 60
        return {
            "url": f"{settings.public_api_url}/v1/files/{identifier}/content?expires={expires}&signature={signature(identifier, p.session_id, expires)}",
            "expires_in": 60,
        }

    @app.get("/v1/files/{identifier}/content")
    async def file_content(
        identifier: UUID, request: Request, expires: int, signature: str = Query(max_length=64)
    ):
        p = await auth.principal(request)
        expected = hmac.new(
            settings.secret_key.get_secret_value().encode(),
            f"download:{identifier}:{p.session_id}:{expires}".encode(),
            hashlib.sha256,
        ).hexdigest()
        if (
            expires < time.time()
            or expires > time.time() + 61
            or not hmac.compare_digest(signature, expected)
        ):
            raise AppError("ACCESS_EXPIRED", "File access link is invalid or expired", 403)
        async with database.session("lattice_api", p.user_id) as db:
            row = await owned(db, Upload, identifier)
            if row.deleted_at or row.state != "ready" or row.expires_at <= datetime.now(UTC):
                raise AppError("FILE_UNAVAILABLE", "File is unavailable", 404)
            content = await storage.get(row.object_key)
        return Response(
            content,
            media_type="application/octet-stream",
            headers={"Content-Disposition": 'attachment; filename="download"'},
        )

    @app.delete("/v1/files/{identifier}")
    async def delete_file(identifier: UUID, request: Request):
        p = await auth.principal(request, mutation=True)
        async with database.session("lattice_api", p.user_id) as db:
            row = await owned(db, Upload, identifier)
            await invalidate_upload(db, row)
            key = row.object_key
        await storage.delete(key)
        return {"deleted": True}

    @app.post("/internal/worker/tick", include_in_schema=False)
    async def tick(authorization: str = Header(default="")):
        token = settings.worker_token.get_secret_value()
        if not token or not hmac.compare_digest(authorization, f"Bearer {token}"):
            raise AppError("FORBIDDEN", "Worker authorization required", 403)
        count = 0
        started = time.monotonic()
        for _ in range(settings.worker_batch_size):
            if time.monotonic() - started >= 10:
                break
            if not await worker.tick():
                break
            count += 1
        ai_ticks = int(await ai_executor.tick()) if time.monotonic() - started < 10 else 0
        try:
            purged = await asyncio.wait_for(
                maintenance(database, storage), timeout=max(0.1, 40 - (time.monotonic() - started))
            )
        except TimeoutError:
            return {
                "committed_ticks": count,
                "ai_ticks": ai_ticks,
                "purged_files": None,
                "maintenance_pending": True,
            }
        return {
            "committed_ticks": count,
            "ai_ticks": ai_ticks,
            "purged_files": purged,
            "maintenance_pending": False,
        }

    original_openapi = app.openapi

    def documented_openapi():
        schema = original_openapi()
        schema.setdefault("components", {}).setdefault("securitySchemes", {})["SessionCookie"] = {
            "type": "apiKey",
            "in": "cookie",
            "name": "lattice_session",
        }
        for path, methods in schema["paths"].items():
            if path not in {"/v1/health", "/v1/auth/signup", "/v1/auth/login"}:
                for operation in methods.values():
                    if isinstance(operation, dict):
                        operation["security"] = [{"SessionCookie": []}]
        return schema

    app.openapi = documented_openapi
    return app
