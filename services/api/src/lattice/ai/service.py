import asyncio
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from cryptography.exceptions import InvalidTag
from pydantic import SecretStr
from sqlalchemy import delete, select, text

from ..errors import AppError
from ..models import (
    AIAttempt,
    AIBudget,
    AICache,
    AIModel,
    AITask,
    AuditLog,
    Evidence,
    Job,
    ProviderConfig,
    ProviderCredential,
    Upload,
    Workspace,
    new_id,
)
from ..providers import ProviderRegistry
from ..security import SecretBox, digest
from .adapters import SPECS, ProviderFailure
from .policy import approval_for, eligibility
from .schemas import AIRequest, BudgetInput, CredentialInput, ModelInfo, ProviderPreferences


@dataclass(frozen=True)
class KeyMaterial:
    key: SecretStr
    account_id: str | None
    scope: str
    source: str
    tested_at: datetime | None = None


class AIService:
    def __init__(self, settings, database):
        self.settings, self.database = settings, database
        self.box = SecretBox(settings.secret_key.get_secret_value())
        self.adapter_factory = ProviderRegistry().create
        try:
            self.application_keys = json.loads(settings.ai_application_credentials.get_secret_value())
            if not isinstance(self.application_keys, dict):
                raise ValueError()
            for provider, value in self.application_keys.items():
                if provider not in SPECS or not isinstance(value, dict) or SPECS[provider].wire == "retired":
                    raise ValueError()
                CredentialInput.model_validate(
                    {"api_key": value.get("api_key"), "account_id": value.get("account_id")}
                )
                for workspace in value.get("workspace_ids", []):
                    from uuid import UUID

                    UUID(workspace)
        except (ValueError, TypeError, AttributeError):
            raise ValueError("Invalid application credential configuration") from None

    @staticmethod
    def context(workspace, provider, identifier):
        return f"provider:v2:{workspace}:{provider}:{identifier}"

    async def workspace(self, db, identifier):
        row = await db.get(Workspace, str(identifier))
        if not row:
            raise AppError("NOT_FOUND", "Workspace is unavailable", 404)
        return row

    @staticmethod
    def spec(provider):
        if provider not in SPECS:
            raise AppError("PROVIDER_UNKNOWN", "Unknown provider", 422)
        return SPECS[provider]

    async def key(self, db, workspace, provider, source="byok"):
        self.spec(provider)
        if source == "application":
            value = self.application_keys.get(provider, {})
            if workspace not in value.get("workspace_ids", []) or not value.get("api_key"):
                return None
            key = value["api_key"]
            return KeyMaterial(SecretStr(key), value.get("account_id"), digest(key), source)
        row = await db.scalar(
            select(ProviderCredential).where(
                ProviderCredential.workspace_id == workspace, ProviderCredential.provider_id == provider
            )
        )
        if (
            not row
            or row.revoked_at
            or row.test_status
            in {"authentication", "permission", "billing_required", "billing_policy_violation"}
        ):
            return None
        if row.key_version != 2:
            return None
        try:
            value = self.box.decrypt(row.encrypted_value, self.context(workspace, provider, row.id))
        except (InvalidTag, ValueError, KeyError):
            return None
        return KeyMaterial(SecretStr(value["api_key"]), row.account_id, row.scope_hash, "byok", row.tested_at)

    async def store_credential(self, user, workspace, provider, data: CredentialInput):
        spec = self.spec(provider)
        if spec.wire == "retired":
            raise AppError("PROVIDER_RETIRED", spec.limitation, 422)
        if provider == "cloudflare" and not data.account_id:
            raise AppError("ACCOUNT_ID_REQUIRED", "Cloudflare account ID is required", 422)
        async with self.database.session("lattice_api", user) as db:
            await self.workspace(db, workspace)
            row = await db.scalar(
                select(ProviderCredential)
                .where(
                    ProviderCredential.workspace_id == workspace, ProviderCredential.provider_id == provider
                )
                .with_for_update()
            )
            if not row:
                row = ProviderCredential(
                    id=new_id(), workspace_id=workspace, provider_id=provider, encrypted_value=b""
                )
                db.add(row)
            key = data.api_key.get_secret_value()
            row.encrypted_value = self.box.encrypt(
                {"api_key": key}, self.context(workspace, provider, row.id)
            )
            row.key_version, row.scope_hash, row.suffix = 2, digest(key), key[-4:]
            row.account_id, row.revoked_at, row.tested_at, row.test_status = (
                data.account_id,
                None,
                None,
                "untested",
            )
            await db.execute(delete(AICache).where(AICache.workspace_id == workspace))
            db.add(
                AuditLog(
                    workspace_id=workspace,
                    actor_id=user,
                    action="provider_credential_saved",
                    object_id=row.id,
                    safe_metadata={"provider": provider},
                )
            )
        return {"configured": True, "suffix": key[-4:], "test_status": "untested"}

    async def revoke(self, user, workspace, provider):
        self.spec(provider)
        async with self.database.session("lattice_api", user) as db:
            await self.workspace(db, workspace)
            row = await db.scalar(
                select(ProviderCredential)
                .where(
                    ProviderCredential.workspace_id == workspace, ProviderCredential.provider_id == provider
                )
                .with_for_update()
            )
            if row:
                row.revoked_at = datetime.now(UTC)
                row.encrypted_value = b""
                row.scope_hash = ""
                row.suffix = ""
                row.test_status = "revoked"
            config = await db.scalar(
                select(ProviderConfig).where(
                    ProviderConfig.workspace_id == workspace, ProviderConfig.provider_id == provider
                )
            )
            if config and config.key_source == "byok":
                config.enabled = False
            await db.execute(delete(AICache).where(AICache.workspace_id == workspace))
            db.add(
                AuditLog(
                    workspace_id=workspace,
                    actor_id=user,
                    action="provider_credential_revoked",
                    safe_metadata={"provider": provider},
                )
            )
        return {"configured": False}

    async def configure(self, user, workspace, provider, data: ProviderPreferences):
        self.spec(provider)
        async with self.database.session("lattice_api", user) as db:
            await self.workspace(db, workspace)
            if data.enabled and (
                not data.data_consent or not await self.key(db, workspace, provider, data.key_source)
            ):
                raise AppError(
                    "PROVIDER_NOT_READY", "Configure credentials and approve provider data sharing first", 422
                )
            row = await db.scalar(
                select(ProviderConfig)
                .where(ProviderConfig.workspace_id == workspace, ProviderConfig.provider_id == provider)
                .with_for_update()
            )
            if not row:
                row = ProviderConfig(workspace_id=workspace, provider_id=provider)
                db.add(row)
            for name, value in data.model_dump().items():
                setattr(row, name, value)
            await db.execute(delete(AICache).where(AICache.workspace_id == workspace))
        return {"saved": True}

    async def discover(self, user, workspace, provider, source="byok"):
        spec = self.spec(provider)
        if spec.wire == "retired":
            raise AppError("PROVIDER_RETIRED", spec.limitation, 422)
        async with self.database.session("lattice_api", user) as db:
            await self.workspace(db, workspace)
            # Connection tests may recover a previously rejected key without enabling inference.
            row = await db.scalar(
                select(ProviderCredential).where(
                    ProviderCredential.workspace_id == workspace, ProviderCredential.provider_id == provider
                )
            )
            if source == "byok" and row and not row.revoked_at and row.key_version == 2:
                data = self.box.decrypt(row.encrypted_value, self.context(workspace, provider, row.id))
                key = KeyMaterial(SecretStr(data["api_key"]), row.account_id, row.scope_hash, "byok")
            else:
                key = await self.key(db, workspace, provider, source)
        if not key:
            raise AppError(
                "CREDENTIAL_REQUIRED", "Configure this workspace's provider credentials first", 422
            )
        failure = None
        try:
            async with asyncio.timeout(20):
                models = await self.adapter_factory(
                    provider, key.key.get_secret_value(), key.account_id
                ).discover()
        except TimeoutError:
            failure = "timeout"
            models = []
        except ProviderFailure as exc:
            failure = exc.category
            models = []
        now = datetime.now(UTC)
        async with self.database.session("lattice_api", user) as db:
            credential = await db.scalar(
                select(ProviderCredential).where(
                    ProviderCredential.workspace_id == workspace, ProviderCredential.provider_id == provider
                )
            )
            if source == "byok":
                if not credential or credential.revoked_at or credential.scope_hash != key.scope:
                    raise AppError(
                        "CREDENTIAL_CHANGED", "Credentials changed during verification; test again", 409
                    )
                credential.test_status = failure or "catalog_verified"
                credential.tested_at = now
            previous = list(
                await db.scalars(
                    select(AIModel).where(AIModel.workspace_id == workspace, AIModel.provider_id == provider)
                )
            )
            by_id = {m.model_id: m for m in previous}
            for old in previous:
                old.metadata_json = {**old.metadata_json, "availability": "unavailable"}
            for info in models:
                row = by_id.get(info.id)
                if not row:
                    row = AIModel(
                        workspace_id=workspace,
                        provider_id=provider,
                        model_id=info.id,
                        metadata_json={},
                        discovered_at=now,
                    )
                    db.add(row)
                row.metadata_json = info.model_dump(mode="json")
                row.discovered_at = now
                row.credential_scope_hash = key.scope
            db.add(
                AuditLog(
                    workspace_id=workspace,
                    actor_id=user,
                    action="provider_catalog_tested",
                    safe_metadata={
                        "provider": provider,
                        "outcome": failure or "catalog_verified",
                        "model_count": len(models),
                    },
                )
            )
        if failure:
            raise AppError(
                "PROVIDER_" + failure.upper(),
                "Provider metadata test failed: " + failure,
                503,
                retryable=failure in {"timeout", "network", "service_failure", "rate_limit"},
            )
        return {
            "authentication": "verified",
            "inference": "untested",
            "model_count": len(models),
            "quota_remaining": None,
            "tested_at": now,
        }

    async def catalog(self, user, workspace):
        now = datetime.now(UTC)
        async with self.database.session("lattice_api", user) as db:
            await self.workspace(db, workspace)
            configs = {
                c.provider_id: c
                for c in await db.scalars(
                    select(ProviderConfig).where(ProviderConfig.workspace_id == workspace)
                )
            }
            credentials = {
                c.provider_id: c
                for c in await db.scalars(
                    select(ProviderCredential).where(ProviderCredential.workspace_id == workspace)
                )
            }
            rows = list(
                await db.scalars(
                    select(AIModel)
                    .where(AIModel.workspace_id == workspace)
                    .order_by(AIModel.provider_id, AIModel.model_id)
                )
            )
            models = []
            catalog_keys = {}
            for row in rows:
                # Reuse one decrypted credential per provider during catalog rendering.
                info = ModelInfo.model_validate(row.metadata_json)
                config = configs.get(row.provider_id)
                if row.provider_id not in catalog_keys:
                    catalog_keys[row.provider_id] = await self.key(
                        db, workspace, row.provider_id, config.key_source if config else "byok"
                    )
                key = catalog_keys[row.provider_id]
                approval = (
                    approval_for(
                        self.settings, workspace, row.provider_id, row.model_id, key.scope, key.source
                    )
                    if key
                    else None
                )
                reason = eligibility(self.settings, approval, info, set(), 0, 0)
                if now - row.discovered_at > timedelta(hours=24):
                    reason = "catalog_stale"
                if not key or row.credential_scope_hash != key.scope:
                    reason = "credential_catalog_unverified"
                models.append(
                    {
                        **info.model_dump(mode="json"),
                        "capabilities": {
                            cap: info.capabilities.get(cap)
                            if info.capabilities.get(cap) is not None
                            else True
                            if approval and cap in approval.capabilities
                            else None
                            for cap in (
                                "text",
                                "streaming",
                                "structured_output",
                                "tools",
                                "reasoning",
                                "vision",
                                "embeddings",
                            )
                        },
                        "context_window": min(
                            info.context_window or approval.context_window, approval.context_window
                        )
                        if approval
                        else info.context_window,
                        "max_output_tokens": min(
                            info.max_output_tokens or approval.max_output_tokens, approval.max_output_tokens
                        )
                        if approval
                        else info.max_output_tokens,
                        "registry_id": row.id,
                        "discovered_at": row.discovered_at,
                        "free_status": "approved"
                        if not reason
                        else "unverified"
                        if SPECS[row.provider_id].cost_status in {"free_candidates", "development_only"}
                        else SPECS[row.provider_id].cost_status,
                        "blocked_reason": reason,
                        "last_verification_at": approval.reviewed_at if approval else None,
                        "remote_quota_remaining": None,
                    }
                )
            providers = []
            for spec in SPECS.values():
                credential = credentials.get(spec.id)
                config = configs.get(spec.id)
                appkey = (
                    await self.key(db, workspace, spec.id, "application") if spec.wire != "retired" else None
                )
                providers.append(
                    {
                        "id": spec.id,
                        "name": spec.name,
                        "cost_status": spec.cost_status,
                        "limitation": spec.limitation,
                        "configured": bool(credential and not credential.revoked_at),
                        "suffix": credential.suffix if credential and not credential.revoked_at else None,
                        "application_capacity_configured": bool(appkey),
                        "status": "retired"
                        if spec.wire == "retired"
                        else credential.test_status
                        if credential
                        else "unconfigured",
                        "tested_at": credential.tested_at if credential else None,
                        "inference_status": "unknown",
                        "quota_remaining": None,
                        "configuration": {
                            "enabled": config.enabled if config else False,
                            "priority": config.priority if config else 0,
                            "model_ids": config.model_ids if config else [],
                            "data_consent": config.data_consent if config else False,
                            "key_source": config.key_source if config else "byok",
                            "zero_cost": True,
                        },
                    }
                )
            attempts = list(
                await db.scalars(
                    select(AIAttempt)
                    .where(AIAttempt.workspace_id == workspace)
                    .order_by(AIAttempt.created_at.desc())
                    .limit(100)
                )
            )
            usage = [self.attempt_view(a) for a in attempts]
            for provider in providers:
                observed = next(
                    (a for a in attempts if a.provider_id == provider["id"] and a.status == "succeeded"), None
                )
                provider["inference_status"] = "observed_success" if observed else "unknown"
                provider["last_success_at"] = observed.completed_at if observed else None
        return {
            "providers": providers,
            "models": models,
            "usage": usage,
            "zero_cost": True,
            "inference_observed": any(p["inference_status"] == "observed_success" for p in providers),
            "upstream_quota_remaining": None,
        }

    @staticmethod
    def attempt_view(row):
        return {
            "id": row.id,
            "task_id": row.task_id,
            "job_id": row.job_id,
            "provider": row.provider_id,
            "model": row.model_id,
            "status": row.status,
            "input_tokens": row.input_tokens,
            "output_tokens": row.output_tokens,
            "total_tokens": row.total_tokens,
            "usage_source": row.usage_source,
            "reserved_input_estimate": row.reserved_input,
            "reserved_output_limit": row.reserved_output,
            "latency_ms": row.latency_ms,
            "error_category": row.error_category,
            "retry_at": row.retry_at,
            "estimated_cost_usd": 0,
            "reported_cost_microusd": row.reported_cost_microusd,
            "created_at": row.created_at,
        }

    async def usage_summary(self, user, workspace, period):
        from .execution import charged

        now = datetime.now(UTC)
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        if period == "month":
            start = start.replace(day=1)
        async with self.database.session("lattice_api", user) as db:
            await self.workspace(db, workspace)
            rows = list(
                await db.scalars(
                    select(AIAttempt)
                    .where(AIAttempt.workspace_id == workspace, AIAttempt.created_at >= start)
                    .order_by(AIAttempt.created_at)
                )
            )
            caches = list(
                await db.scalars(
                    select(AITask.id).where(
                        AITask.workspace_id == workspace,
                        AITask.created_at >= start,
                        AITask.cache_hit.is_(True),
                    )
                )
            )

        def aggregate(records):
            def reported(field):
                values = [getattr(r, field) for r in records if getattr(r, field) is not None]
                return sum(values) if values else None

            return {
                "calls": len(records),
                "reported_input_tokens": reported("input_tokens"),
                "reported_output_tokens": reported("output_tokens"),
                "reported_total_tokens": reported("total_tokens"),
                "conservative_tokens_charged": sum(charged(r) for r in records),
                "unknown_usage_attempts": sum(r.usage_source != "reported" for r in records),
                "rate_limit_events": sum(r.error_category == "rate_limit" for r in records),
                "validation_failures": sum(r.error_category == "invalid_structured_output" for r in records),
                "estimated_cost_usd": 0,
            }

        return {
            "period": period,
            "since": start,
            "totals": {**aggregate(rows), "cache_hits": len(caches)},
            "by_provider": {
                p: aggregate([r for r in rows if r.provider_id == p])
                for p in sorted({r.provider_id for r in rows})
            },
            "by_model": {
                f"{p}/{m}": aggregate([r for r in rows if r.provider_id == p and r.model_id == m])
                for p, m in sorted({(r.provider_id, r.model_id) for r in rows})
            },
            "by_user": {
                u: aggregate([r for r in rows if r.user_id == u]) for u in sorted({r.user_id for r in rows})
            },
            "by_investigation_job": {
                j: aggregate([r for r in rows if r.job_id == j]) for j in sorted({r.job_id for r in rows})
            },
            "upstream_remaining_quota": None,
        }

    async def evidence(self, db, workspace, identifiers):
        rows = []
        for identifier in dict.fromkeys(str(i) for i in identifiers):
            row = await db.get(Evidence, identifier)
            if not row or row.workspace_id != workspace:
                raise AppError("EVIDENCE_UNAVAILABLE", "Selected evidence is unavailable", 422)
            file_id = row.provenance.get("file_id")
            if file_id:
                file = await db.get(Upload, file_id)
                if (
                    not file
                    or file.workspace_id != workspace
                    or file.deleted_at
                    or file.state != "ready"
                    or file.expires_at <= datetime.now(UTC)
                ):
                    raise AppError("EVIDENCE_UNAVAILABLE", "Selected evidence expired or was deleted", 422)
            rows.append(row)
        return rows

    async def budget(self, user, job_id, data: BudgetInput | None = None):
        async with self.database.session("lattice_api", user) as db:
            job = await db.get(Job, job_id)
            if not job:
                raise AppError("NOT_FOUND", "Research job unavailable", 404)
            row = await db.scalar(select(AIBudget).where(AIBudget.job_id == job_id).with_for_update())
            if data:
                await db.execute(text("SELECT pg_advisory_xact_lock(410040)"))
                if not row:
                    row = AIBudget(workspace_id=job.workspace_id, job_id=job_id, limits=data.model_dump())
                    db.add(row)
                else:
                    row.limits = data.model_dump()
            return row.limits if row else BudgetInput().model_dump()

    async def create(self, user, data: AIRequest, idempotency):
        if data.image_id or data.task == "image_analysis":
            raise AppError(
                "VISION_WORKFLOW_UNAVAILABLE",
                "Vision transports and image bounds are prepared; full image analysis is a later phase",
                422,
            )
        if data.stream and data.task == "embedding":
            raise AppError("CAPABILITY_UNAVAILABLE", "Embeddings are not streamed text", 422)
        workspace = str(data.workspace_id)
        payload = data.model_dump(mode="json")
        hashed = digest(json.dumps(payload, sort_keys=True))
        async with self.database.session("lattice_api", user) as db:
            await self.workspace(db, workspace)
            job = await db.get(Job, str(data.job_id))
            if not job or job.workspace_id != workspace:
                raise AppError("NOT_FOUND", "Research job is unavailable", 404)
            if job.status == "cancelled":
                raise AppError("JOB_CANCELLED", "Cannot add AI work to cancelled research", 409)
            await self.evidence(db, workspace, data.evidence_ids)
            await db.execute(
                text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": workspace + idempotency}
            )
            existing = await db.scalar(
                select(AITask).where(AITask.workspace_id == workspace, AITask.idempotency_key == idempotency)
            )
            if existing:
                if existing.request_hash != hashed:
                    raise AppError("IDEMPOTENCY_CONFLICT", "Request key has different input", 409)
                return self.task_view(existing)
            await db.execute(
                text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": workspace + hashed}
            )
            duplicate = await db.scalar(
                select(AITask)
                .where(
                    AITask.workspace_id == workspace,
                    AITask.request_hash == hashed,
                    AITask.status.in_(["queued", "running", "waiting"]),
                )
                .order_by(AITask.created_at)
                .limit(1)
            )
            if duplicate:
                return self.task_view(duplicate)
            budget = await db.scalar(select(AIBudget).where(AIBudget.job_id == job.id))
            limits = BudgetInput.model_validate(budget.limits if budget else {})
            if not limits.model_calls or not limits.total_tokens:
                raise AppError(
                    "AI_BUDGET_DISABLED", "Set a bounded AI budget for this investigation first", 422
                )
            task = AITask(
                id=new_id(),
                workspace_id=workspace,
                user_id=user,
                job_id=job.id,
                request=payload,
                request_hash=hashed,
                idempotency_key=idempotency,
                deadline_at=datetime.now(UTC) + timedelta(seconds=limits.timeout_seconds),
            )
            db.add(task)
            await db.flush()
            return self.task_view(task)

    @staticmethod
    def task_view(row):
        return {
            "id": row.id,
            "workspace_id": row.workspace_id,
            "job_id": row.job_id,
            "task": row.request["task"],
            "status": row.status,
            "result": row.result,
            "error_code": row.error_code,
            "cache_hit": row.cache_hit,
            "created_at": row.created_at,
            "next_attempt_at": row.next_attempt_at,
            "completed_at": row.completed_at,
        }
