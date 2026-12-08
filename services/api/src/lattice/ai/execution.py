"""Durable bounded AI attempts. No in-memory quota, proxy process or paid fallback."""

import asyncio
import logging
import time
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, or_, select, text

from ..errors import AppError
from ..models import (
    AIAttempt,
    AIBudget,
    AICache,
    AIChunk,
    AIModel,
    AITask,
    Job,
    ProviderConfig,
    ProviderCredential,
    ProviderUsage,
    new_id,
)
from ..security import digest
from .adapters import ProviderFailure
from .policy import SIMPLE, approval_for, cache_key, eligibility, messages_for, required_capabilities
from .schemas import (
    AIRequest,
    BudgetInput,
    Generation,
    IntelligenceOutput,
    ModelInfo,
    Usage,
    validate_intelligence,
)
from .tools import ToolRegistry

TERMINAL = {"succeeded", "failed", "cancelled", "unavailable"}


class Capacity(Exception):
    def __init__(self, code, retry_at=None):
        self.code, self.retry_at = code, retry_at


def charged(row):
    if row.total_tokens is not None:
        return row.total_tokens
    return max(row.reserved_input + row.reserved_output, (row.input_tokens or 0) + (row.output_tokens or 0))


class Executor:
    def __init__(self, service):
        self.service = service
        self.database, self.settings = service.database, service.settings

    async def reserve(self, db, task, model, key, approval, input_estimate, output_limit, budget):
        now = datetime.now(UTC)
        quota_scope = digest(approval.provider + ":" + approval.quota_scope)
        # Every caller holds the same transaction advisory lock. Check+insert is atomic
        # across users, models and processes, including shared application keys.
        active = list(
            await db.scalars(
                select(AIAttempt).where(
                    AIAttempt.status == "dispatching", AIAttempt.created_at > now - timedelta(seconds=45)
                )
            )
        )
        if (
            len(active) >= self.settings.ai_max_concurrency
            or sum(a.quota_scope_hash == quota_scope for a in active) >= approval.concurrency
        ):
            raise Capacity("CONCURRENCY_LIMIT", now + timedelta(seconds=5))
        model_state = await db.scalar(
            select(AIModel).where(
                AIModel.workspace_id == task.workspace_id,
                AIModel.provider_id == model.provider,
                AIModel.model_id == model.id,
            )
        )
        if (
            model_state
            and model_state.failures >= 3
            and any(a.quota_scope_hash == quota_scope and a.model_id == model.id for a in active)
        ):
            raise Capacity("CIRCUIT_PROBE_BUSY", now + timedelta(seconds=5))
        job_calls = list(await db.scalars(select(AIAttempt).where(AIAttempt.job_id == task.job_id)))
        if (
            len(job_calls) >= budget.model_calls
            or sum(charged(a) for a in job_calls) + input_estimate + output_limit > budget.total_tokens
        ):
            raise Capacity("RESEARCH_BUDGET_EXHAUSTED")
        user_calls = list(
            await db.scalars(
                select(AIAttempt).where(
                    AIAttempt.user_id == task.user_id,
                    AIAttempt.created_at
                    >= now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(minutes=1),
                )
            )
        )
        for start, calls, tokens, code in [
            (
                now.replace(hour=0, minute=0, second=0, microsecond=0),
                self.settings.ai_user_daily_calls,
                self.settings.ai_user_daily_tokens,
                "USER_DAILY_QUOTA",
            ),
            (
                now.replace(day=1, hour=0, minute=0, second=0, microsecond=0),
                self.settings.ai_user_monthly_calls,
                self.settings.ai_user_monthly_tokens,
                "USER_MONTHLY_QUOTA",
            ),
        ]:
            rows = [a for a in user_calls if a.created_at >= start]
            if len(rows) >= calls or sum(charged(a) for a in rows) + input_estimate + output_limit > tokens:
                raise Capacity(code)
        scope_calls = list(
            await db.scalars(
                select(AIAttempt).where(
                    or_(AIAttempt.scope_hash == key.scope, AIAttempt.quota_scope_hash == quota_scope),
                    AIAttempt.created_at
                    >= now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(minutes=1),
                )
            )
        )
        blocked = [
            a.retry_at
            for a in scope_calls
            if a.error_category == "rate_limit" and a.retry_at and a.retry_at > now
        ]
        if blocked:
            raise Capacity("PROVIDER_COOLDOWN", max(blocked))
        if any(
            a.error_category
            in {"authentication", "permission", "billing_required", "billing_policy_violation"}
            and (
                a.scope_hash == key.scope
                or a.error_category in {"billing_required", "billing_policy_violation"}
            )
            and a.created_at
            > (
                approval.reviewed_at
                if a.error_category in {"billing_required", "billing_policy_violation"}
                else key.tested_at or approval.reviewed_at
            )
            for a in scope_calls
        ):
            raise Capacity("CREDENTIAL_REJECTED")
        for start, calls, tokens, retry in [
            (
                now - timedelta(minutes=1),
                approval.requests_per_minute,
                approval.tokens_per_minute,
                now + timedelta(minutes=1),
            ),
            (
                now.replace(hour=0, minute=0, second=0, microsecond=0),
                approval.requests_per_day,
                approval.tokens_per_day,
                now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1),
            ),
            (
                now.replace(day=1, hour=0, minute=0, second=0, microsecond=0),
                approval.requests_per_month,
                approval.tokens_per_month,
                (now.replace(day=28, hour=0, minute=0, second=0, microsecond=0) + timedelta(days=4)).replace(
                    day=1
                ),
            ),
        ]:
            rows = [a for a in scope_calls if a.created_at >= start]
            if len(rows) >= calls or sum(charged(a) for a in rows) + input_estimate + output_limit > tokens:
                raise Capacity("FREE_CAPACITY_EXHAUSTED", retry)
        attempt = AIAttempt(
            id=new_id(),
            workspace_id=task.workspace_id,
            task_id=task.id,
            job_id=task.job_id,
            user_id=task.user_id,
            provider_id=model.provider,
            model_id=model.id,
            scope_hash=key.scope,
            quota_scope_hash=quota_scope,
            reserved_input=input_estimate,
            reserved_output=output_limit,
        )
        db.add(attempt)
        await db.flush()
        return attempt.id

    async def prepare(self, identifier, token):
        async with self.database.session("lattice_worker") as db:
            await db.execute(text("SELECT pg_advisory_xact_lock(410040)"))
            task = await db.scalar(select(AITask).where(AITask.id == identifier).with_for_update())
            if task.lease_token != token or task.status in TERMINAL:
                return None
            job = await db.get(Job, task.job_id)
            if not job or job.status == "cancelled":
                task.status = "cancelled"
                task.completed_at = datetime.now(UTC)
                return None
            request = AIRequest.model_validate(task.request)
            budget_row = await db.scalar(select(AIBudget).where(AIBudget.job_id == job.id))
            budget = BudgetInput.model_validate(budget_row.limits if budget_row else {})
            evidence = await self.service.evidence(db, task.workspace_id, request.evidence_ids)
            messages, input_estimate, truncated = messages_for(
                request,
                evidence,
                schema=IntelligenceOutput.model_json_schema()
                if request.structured and request.task != "embedding"
                else None,
            )
            output_limit = 0 if request.task == "embedding" else budget.max_output_tokens
            attempts = list(
                await db.scalars(
                    select(AIAttempt).where(AIAttempt.task_id == task.id).order_by(AIAttempt.created_at)
                )
            )
            if len(attempts) >= budget.max_attempts:
                task.status = "failed"
                task.error_code = "RETRY_LIMIT"
                task.completed_at = datetime.now(UTC)
                return None
            configs = list(
                await db.scalars(
                    select(ProviderConfig).where(
                        ProviderConfig.workspace_id == task.workspace_id,
                        ProviderConfig.enabled.is_(True),
                        ProviderConfig.data_consent.is_(True),
                    )
                )
            )
            candidates = []
            pauses = []
            rejected = []
            for config in configs:
                key = await self.service.key(db, task.workspace_id, config.provider_id, config.key_source)
                if not key:
                    continue
                if attempts and not budget.fallback_enabled and config.provider_id != attempts[0].provider_id:
                    continue
                models = list(
                    await db.scalars(
                        select(AIModel).where(
                            AIModel.workspace_id == task.workspace_id,
                            AIModel.provider_id == config.provider_id,
                            AIModel.model_id.in_(config.model_ids),
                        )
                    )
                )
                for row in models:
                    if row.credential_scope_hash != key.scope:
                        continue
                    info = ModelInfo.model_validate(row.metadata_json)
                    approval = approval_for(
                        self.settings,
                        task.workspace_id,
                        config.provider_id,
                        row.model_id,
                        key.scope,
                        key.source,
                    )
                    if (
                        datetime.now(UTC) - row.discovered_at > timedelta(hours=24)
                        or info.availability == "unavailable"
                    ):
                        continue
                    reason = eligibility(
                        self.settings,
                        approval,
                        info,
                        required_capabilities(request),
                        input_estimate,
                        output_limit,
                    )
                    if reason:
                        rejected.append(reason)
                        continue
                    previous = [
                        a for a in attempts if a.scope_hash == key.scope and a.model_id == row.model_id
                    ]
                    if len(previous) >= 2:
                        continue
                    if row.cooldown_until and row.cooldown_until > datetime.now(UTC):
                        pauses.append(Capacity("PROVIDER_COOLDOWN", row.cooldown_until))
                        continue
                    historical = list(
                        await db.scalars(
                            select(AIAttempt)
                            .where(
                                AIAttempt.workspace_id == task.workspace_id,
                                AIAttempt.provider_id == row.provider_id,
                                AIAttempt.model_id == row.model_id,
                            )
                            .order_by(AIAttempt.created_at.desc())
                            .limit(20)
                        )
                    )
                    observed = [
                        a.latency_ms
                        for a in historical
                        if a.latency_ms is not None and a.status == "succeeded"
                    ]
                    failure_rate = (
                        sum(a.status != "succeeded" for a in historical) / len(historical)
                        if historical
                        else 0
                    )
                    latency = sum(observed) / len(observed) if observed else float("inf")
                    complexity = (
                        approval.context_window
                        if request.task in SIMPLE
                        else -int("reasoning" in approval.capabilities)
                    )
                    priority = (
                        int(
                            request.preferred_provider is not None
                            and request.preferred_provider != row.provider_id
                        ),
                        config.priority,
                        failure_rate,
                        complexity,
                        latency,
                        row.model_id,
                    )
                    candidates.append((priority, row, info, key, approval, config))
            for _, row, info, key, approval, config in sorted(candidates, key=lambda c: c[0]):
                hashed = cache_key(
                    task.workspace_id,
                    info,
                    key.scope,
                    request,
                    messages,
                    approval,
                    {"models": config.model_ids, "consent": config.data_consent, "source": config.key_source},
                    budget.model_dump(),
                )
                cached = await db.scalar(
                    select(AICache).where(
                        AICache.workspace_id == task.workspace_id,
                        AICache.cache_key == hashed,
                        AICache.expires_at > datetime.now(UTC),
                    )
                )
                if cached and budget.cache_ttl_seconds:
                    task.result = {
                        **cached.response,
                        "usage": {
                            "source": "cache",
                            "input_tokens": 0,
                            "output_tokens": 0,
                            "total_tokens": 0,
                        },
                    }
                    task.cache_hit = True
                    task.status = "succeeded"
                    task.error_code = None
                    task.completed_at = datetime.now(UTC)
                    task.lease_token = None
                    task.leased_until = None
                    return None
                try:
                    attempt_id = await self.reserve(
                        db, task, info, key, approval, input_estimate, output_limit, budget
                    )
                except Capacity as exc:
                    pauses.append(exc)
                    continue
                return {
                    "id": identifier,
                    "token": token,
                    "attempt_id": attempt_id,
                    "workspace": task.workspace_id,
                    "model": info,
                    "key": key,
                    "approval": approval,
                    "request": request,
                    "messages": messages,
                    "output_limit": output_limit,
                    "cache_key": hashed,
                    "budget": budget,
                    "truncated": truncated,
                    "model_row_id": row.id,
                    "deadline_at": task.deadline_at,
                }
            hard_limit = next(
                (
                    p
                    for p in pauses
                    if p.code in {"RESEARCH_BUDGET_EXHAUSTED", "USER_DAILY_QUOTA", "USER_MONTHLY_QUOTA"}
                ),
                None,
            )
            if hard_limit:
                task.status = "unavailable"
                task.error_code = hard_limit.code
                task.completed_at = datetime.now(UTC)
                task.lease_token = None
                task.leased_until = None
                return None
            future = [p.retry_at for p in pauses if p.retry_at and p.retry_at < task.deadline_at]
            if future:
                task.status = "waiting"
                task.next_attempt_at = min(future)
                task.error_code = pauses[0].code
            else:
                task.status = "unavailable"
                task.error_code = (
                    pauses[0].code
                    if pauses
                    else "NO_MODEL_FITS_CONTEXT"
                    if "context_or_output_limit" in rejected
                    else "CAPABILITY_UNAVAILABLE"
                    if any(r.startswith("capability_") for r in rejected)
                    else "PAID_ROUTE_REJECTED"
                    if any(
                        r in {"paid_trial_or_retired", "paid_route_rejected", "unknown_price_rejected"}
                        for r in rejected
                    )
                    else "NO_VERIFIED_FREE_MODEL"
                )
                task.completed_at = datetime.now(UTC)
            task.lease_token = None
            task.leased_until = None
        return None

    async def persist_chunk(self, prepared, content):
        async with self.database.session("lattice_worker") as db:
            task = await db.scalar(select(AITask).where(AITask.id == prepared["id"]).with_for_update())
            if task.status == "cancelled" or task.lease_token != prepared["token"]:
                raise ProviderFailure("cancelled")
            key = await self.service.key(
                db, task.workspace_id, prepared["model"].provider, prepared["key"].source
            )
            if not key or key.scope != prepared["key"].scope:
                raise ProviderFailure("credential_revoked")
            sequence = (
                await db.scalar(select(func.max(AIChunk.sequence)).where(AIChunk.task_id == task.id)) or 0
            ) + 1
            db.add(
                AIChunk(workspace_id=task.workspace_id, task_id=task.id, sequence=sequence, content=content)
            )

    async def call(self, p):
        request, model, key = p["request"], p["model"], p["key"]
        async with self.database.session("lattice_worker") as db:
            task = await db.get(AITask, p["id"])
            current = await self.service.key(db, p["workspace"], model.provider, key.source)
            config = await db.scalar(
                select(ProviderConfig).where(
                    ProviderConfig.workspace_id == p["workspace"],
                    ProviderConfig.provider_id == model.provider,
                )
            )
            if (
                not task
                or task.status != "running"
                or task.lease_token != p["token"]
                or not current
                or current.scope != key.scope
                or not config
                or not config.enabled
                or not config.data_consent
                or config.key_source != key.source
                or model.id not in config.model_ids
            ):
                raise ProviderFailure("authorization_revoked")
            try:
                await self.service.evidence(db, p["workspace"], request.evidence_ids)
            except AppError:
                raise ProviderFailure("evidence_unavailable") from None
        adapter = self.service.adapter_factory(model.provider, key.key.get_secret_value(), key.account_id)
        if request.task == "embedding":
            return await adapter.embed(model.id, p["messages"][-1]["content"])
        if not request.stream:
            return await adapter.generate(
                model.id, p["messages"], p["output_limit"], structured=request.structured
            )
        parts = []
        buffer = ""
        usage = Usage()
        async for delta in adapter.stream(
            model.id, p["messages"], p["output_limit"], structured=request.structured
        ):
            parts.append(delta.text)
            buffer += delta.text
            if sum(len(s) for s in parts) > 100000:
                raise ProviderFailure("response_limit")
            if delta.usage:
                usage = delta.usage
            if len(buffer) >= 256:
                await self.persist_chunk(p, buffer)
                buffer = ""
        if buffer:
            await self.persist_chunk(p, buffer)
        return Generation(provider=model.provider, model=model.id, text="".join(parts), usage=usage)

    async def finish(self, p, generation, failure, latency):
        now = datetime.now(UTC)
        async with self.database.session("lattice_worker") as db:
            await db.execute(text("SELECT pg_advisory_xact_lock(410040)"))
            task = await db.scalar(select(AITask).where(AITask.id == p["id"]).with_for_update())
            attempt = await db.get(AIAttempt, p["attempt_id"])
            if attempt.completed_at:
                return
            usage = generation.usage if generation else Usage()
            attempt.input_tokens, attempt.output_tokens, attempt.total_tokens = (
                usage.input_tokens,
                usage.output_tokens,
                usage.total_tokens,
            )
            attempt.usage_source = "reported" if usage.source == "reported" else "uncertain"
            attempt.reported_cost_microusd = usage.reported_cost_microusd
            attempt.latency_ms, attempt.completed_at = latency, now
            attempt.status = "failed" if failure else "succeeded"
            attempt.error_category = failure.category if failure else None
            logging.getLogger("lattice.ai").info(
                "ai_attempt_finished",
                extra={
                    "ai_task_id": task.id,
                    "provider": p["model"].provider,
                    "model": p["model"].id,
                    "latency_ms": latency,
                    "error_category": attempt.error_category,
                    "usage_source": attempt.usage_source,
                },
            )
            db.add(
                ProviderUsage(
                    workspace_id=task.workspace_id,
                    provider_id=p["model"].provider,
                    model_id=p["model"].id,
                    input_tokens=usage.input_tokens,
                    output_tokens=usage.output_tokens,
                    cost_microusd=usage.reported_cost_microusd or 0,
                    cost_source="reported"
                    if usage.reported_cost_microusd is not None
                    else "approved_zero_estimate",
                )
            )
            # Observed usage is recorded even if cancellation/revocation raced the response.
            if task.lease_token != p["token"] or task.status == "cancelled":
                return
            key = await self.service.key(db, task.workspace_id, p["model"].provider, p["key"].source)
            if not key or key.scope != p["key"].scope:
                failure = ProviderFailure("credential_revoked")
            config = await db.scalar(
                select(ProviderConfig).where(
                    ProviderConfig.workspace_id == task.workspace_id,
                    ProviderConfig.provider_id == p["model"].provider,
                )
            )
            if (
                not config
                or not config.enabled
                or not config.data_consent
                or config.key_source != p["key"].source
            ):
                failure = ProviderFailure("authorization_revoked")
            try:
                await self.service.evidence(db, task.workspace_id, p["request"].evidence_ids)
            except AppError:
                failure = ProviderFailure("evidence_unavailable")
            model = await db.get(AIModel, p["model_row_id"])
            if failure:
                attempts = list(await db.scalars(select(AIAttempt).where(AIAttempt.task_id == task.id)))
                attempt.error_category = failure.category
                model.failures += 1
                if failure.category in {"model_unavailable", "unsupported_capability"}:
                    model.metadata_json = {**model.metadata_json, "availability": "unavailable"}
                delay = max(failure.retry_after, min(60, 2 ** len(attempts)))
                if failure.category == "rate_limit" or model.failures >= 3:
                    model.cooldown_until = now + timedelta(
                        seconds=max(delay, 60 if model.failures >= 3 else 0)
                    )
                attempt.retry_at = now + timedelta(seconds=delay)
                if (
                    failure.category
                    in {"authentication", "permission", "billing_required", "billing_policy_violation"}
                    and key
                    and key.source == "byok"
                ):
                    cred = await db.scalar(
                        select(ProviderCredential).where(
                            ProviderCredential.workspace_id == task.workspace_id,
                            ProviderCredential.provider_id == p["model"].provider,
                        )
                    )
                    if cred and cred.scope_hash == key.scope:
                        cred.test_status = failure.category
                if (
                    failure.retryable
                    and len(attempts) < p["budget"].max_attempts
                    and attempt.retry_at < task.deadline_at
                ):
                    task.status = "waiting"
                    task.next_attempt_at = now + timedelta(seconds=min(2, delay))
                    task.error_code = failure.category.upper()
                elif (
                    failure.category
                    in {"authentication", "permission", "billing_required", "model_unavailable"}
                    and p["budget"].fallback_enabled
                    and len(attempts) < p["budget"].max_attempts
                ):
                    task.status = "waiting"
                    task.next_attempt_at = now + timedelta(seconds=2)
                    task.error_code = failure.category.upper()
                else:
                    task.status = "failed"
                    task.error_code = failure.category.upper()
                    task.completed_at = now
            else:
                task.status = "succeeded"
                task.error_code = None
                task.completed_at = now
                task.result = {
                    "provider": generation.provider,
                    "model": generation.model,
                    "output": generation.model_dump(mode="json"),
                    "structured": p.get("validated"),
                    "usage": generation.usage.model_dump(),
                    "context_truncated": p["truncated"],
                    "validation": "reference_integrity_only_not_semantic_truth",
                }
                model.failures = 0
                model.cooldown_until = None
                model.metadata_json = {
                    **model.metadata_json,
                    "verified_at": now.isoformat(),
                    "availability": "inference_observed",
                }
                if p["budget"].cache_ttl_seconds:
                    cache = await db.scalar(
                        select(AICache).where(
                            AICache.workspace_id == task.workspace_id, AICache.cache_key == p["cache_key"]
                        )
                    )
                    if not cache:
                        cache = AICache(
                            workspace_id=task.workspace_id,
                            cache_key=p["cache_key"],
                            response=task.result,
                            expires_at=now + timedelta(seconds=p["budget"].cache_ttl_seconds),
                        )
                        db.add(cache)
                    else:
                        cache.response = task.result
                        cache.expires_at = now + timedelta(seconds=p["budget"].cache_ttl_seconds)
            task.lease_token = None
            task.leased_until = None

    async def tick(self):
        try:
            async with asyncio.timeout(30):
                return await self._tick()
        except TimeoutError:
            logging.getLogger("lattice.ai").warning("ai_invocation_time_limit")
            return False

    async def _tick(self):
        now = datetime.now(UTC)
        async with self.database.session("lattice_worker") as db:
            await db.execute(text("SELECT pg_advisory_xact_lock(410041)"))
            task = await db.scalar(
                select(AITask)
                .where(
                    AITask.status.not_in(TERMINAL),
                    AITask.next_attempt_at <= now,
                    or_(AITask.leased_until.is_(None), AITask.leased_until <= now),
                )
                .order_by(AITask.created_at)
                .with_for_update(skip_locked=True)
                .limit(1)
            )
            if not task:
                return False
            if task.deadline_at <= now:
                task.status = "failed"
                task.error_code = "DEADLINE_EXCEEDED"
                task.completed_at = now
                return True
            old = list(
                await db.scalars(
                    select(AIAttempt).where(AIAttempt.task_id == task.id, AIAttempt.completed_at.is_(None))
                )
            )
            for attempt in old:
                attempt.status = "uncertain"
                attempt.error_category = "worker_interrupted"
                attempt.completed_at = now
            task.lease_token = new_id()
            task.leased_until = now + timedelta(seconds=45)
            task.status = "running"
            identifier, token = task.id, task.lease_token
        try:
            prepared = await self.prepare(identifier, token)
        except AppError as exc:
            async with self.database.session("lattice_worker") as db:
                task = await db.get(AITask, identifier)
                if task.lease_token == token:
                    task.status = "unavailable"
                    task.error_code = exc.detail["code"]
                    task.lease_token = None
                    task.leased_until = None
                    task.completed_at = datetime.now(UTC)
            return True
        if not prepared:
            return True
        started = time.monotonic()
        generation = None
        failure = None
        try:
            async with asyncio.timeout(
                max(0.01, min(20, (prepared["deadline_at"] - datetime.now(UTC)).total_seconds()))
            ):
                generation = await self.call(prepared)
            if generation.usage.reported_cost_microusd and generation.usage.reported_cost_microusd > 0:
                raise ProviderFailure("billing_policy_violation")
            if prepared["request"].structured and prepared["request"].task != "embedding":
                prepared["validated"] = validate_intelligence(
                    generation.text, {str(i) for i in prepared["request"].evidence_ids}
                )
            elif not generation.text and not generation.embeddings and not generation.tools:
                raise ProviderFailure("empty_response", retryable=True)
            for tool in generation.tools:
                ToolRegistry().validate(tool.name, tool.arguments, {"workspace:read"})
        except TimeoutError:
            failure = ProviderFailure("timeout", retryable=True)
        except ProviderFailure as exc:
            failure = exc
        except (ValueError, AppError):
            failure = ProviderFailure("invalid_structured_output", retryable=True)
        await self.finish(prepared, generation, failure, int((time.monotonic() - started) * 1000))
        return True
