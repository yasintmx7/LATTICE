import asyncio
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select
from test_core import account, create

from lattice.ai.adapters import SPECS, Adapter, ProviderFailure
from lattice.ai.policy import eligibility
from lattice.ai.schemas import FreeApproval, ModelInfo, validate_intelligence
from lattice.ai.tools import ToolRegistry, image_dimensions
from lattice.models import AITask, ProviderCredential
from lattice.security import digest


def response_for(
    provider, model="test-model", *, text='{"information_gaps":["No verified evidence supplied"]}'
):
    if provider == "gemini":
        return {
            "candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 12, "candidatesTokenCount": 8, "totalTokenCount": 20},
        }
    if provider == "cloudflare":
        return {
            "success": True,
            "result": {
                "response": text,
                "usage": {"prompt_tokens": 12, "completion_tokens": 8, "total_tokens": 20},
            },
        }
    return {
        "choices": [{"message": {"content": text}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 8, "total_tokens": 20},
    }


@pytest.mark.parametrize("provider", [p for p in SPECS if p != "github"])
@pytest.mark.asyncio
async def test_official_adapter_contract(provider):
    seen = []

    async def handler(request):
        seen.append(request)
        if request.method == "GET":
            if provider == "gemini":
                return httpx.Response(
                    200,
                    json={
                        "models": [
                            {
                                "name": "models/test-model",
                                "inputTokenLimit": 100000,
                                "outputTokenLimit": 2048,
                                "supportedGenerationMethods": ["generateContent"],
                            }
                        ]
                    },
                )
            if provider == "cloudflare":
                return httpx.Response(
                    200, json={"result": [{"name": "@cf/test-model", "task": {"name": "Text Generation"}}]}
                )
            return httpx.Response(200, json={"data": [{"id": "test-model", "context_window": 100000}]})
        return httpx.Response(200, json=response_for(provider))

    adapter = Adapter(
        provider,
        "test-only-key-123456",
        "a" * 32 if provider == "cloudflare" else None,
        transport=httpx.MockTransport(handler),
    )
    models = await adapter.discover()
    assert models and models[0].availability == "discovered_unverified"
    result = await adapter.generate(
        models[0].id,
        [{"role": "system", "content": "safe instructions"}, {"role": "user", "content": "test"}],
        100,
        structured=True,
    )
    assert result.usage.total_tokens == 20
    assert result.usage.source == "reported"
    assert all(str(r.url).startswith(SPECS[provider].origin) for r in seen)
    assert "test-only-key-123456" not in result.model_dump_json()


@pytest.mark.asyncio
async def test_stream_embedding_and_retry_headers():
    async def handler(request):
        if request.url.path.endswith("/embeddings"):
            return httpx.Response(
                200,
                json={
                    "data": [{"embedding": [0.1, 0.2, 0.3]}],
                    "usage": {"prompt_tokens": 3, "total_tokens": 3},
                },
            )
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=b'data: {"choices":[{"delta":{"content":"hello "}}]}\n\ndata: {"choices":[{"delta":{"content":"world"}}],"usage":{"prompt_tokens":2,"completion_tokens":2,"total_tokens":4}}\n\ndata: [DONE]\n\n',
        )

    adapter = Adapter("openrouter", "test-only-key", transport=httpx.MockTransport(handler))
    chunks = [chunk async for chunk in adapter.stream("test:free", [{"role": "user", "content": "test"}], 10)]
    assert "".join(c.text for c in chunks) == "hello world"
    assert chunks[-1].usage.total_tokens == 4
    assert (await adapter.embed("test:free", "text")).embeddings == [[0.1, 0.2, 0.3]]

    async def limited(request):
        return httpx.Response(
            429, headers={"Retry-After": "42"}, json={"error": {"message": "must not echo key"}}
        )

    adapter = Adapter("groq", "test-only-key", transport=httpx.MockTransport(limited))
    with pytest.raises(ProviderFailure) as failure:
        await adapter.discover()
    assert failure.value.retry_after == 42 and failure.value.retryable
    assert "must not echo" not in str(failure.value)
    with pytest.raises(ProviderFailure):
        Adapter("github", "test-only-key")


def receipt(session, provider, key, model="test-model", **overrides):
    now = datetime.now(UTC)
    return FreeApproval(
        workspace_id=session["workspaces"][0]["id"],
        provider=provider,
        model_id=model,
        credential_sha256=digest(key),
        quota_scope="test-only-account-" + provider,
        reviewed_at=now - timedelta(seconds=1),
        expires_at=now + timedelta(hours=1),
        source_url="https://provider.example/verified-account-policy",
        account_free_only=True,
        no_overage=True,
        data_policy_reviewed=True,
        region="test-region",
        context_window=100000,
        max_output_tokens=2048,
        capabilities=["text", "structured_output", "streaming", "reasoning", "embeddings"],
        requests_per_minute=20,
        requests_per_day=50,
        requests_per_month=500,
        tokens_per_minute=100000,
        tokens_per_day=1000000,
        tokens_per_month=10000000,
        **overrides,
    )


async def setup_ai(app, client, session, providers=("groq",), *, handler=None):
    keys = {p: "test-only-" + p + "-123456789" for p in providers}
    app.state.settings.ai_region = "test-region"
    app.state.settings.ai_free_approvals = [receipt(session, p, k) for p, k in keys.items()]

    async def default_handler(request):
        if request.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "test-model", "context_window": 100000}]})
        return httpx.Response(200, json=response_for("groq"))

    app.state.ai.adapter_factory = lambda provider, key, account=None: Adapter(
        provider, key, account, transport=httpx.MockTransport(handler or default_handler)
    )
    workspace = session["workspaces"][0]["id"]
    for priority, (provider, key) in enumerate(keys.items()):
        saved = await client.put(
            f"/v1/ai/providers/{provider}/credentials?workspace_id={workspace}", json={"api_key": key}
        )
        assert saved.status_code == 200, saved.text
        assert key not in saved.text
        tested = await client.post(f"/v1/ai/providers/{provider}/test?workspace_id={workspace}")
        assert tested.status_code == 200, tested.text
        enabled = await client.put(
            f"/v1/ai/providers/{provider}/configuration?workspace_id={workspace}",
            json={"enabled": True, "priority": priority, "model_ids": ["test-model"], "data_consent": True},
        )
        assert enabled.status_code == 200, enabled.text
    research = await create(client, session)
    assert research.status_code == 201, research.text
    job_id = research.json()["job"]["id"]
    budget = await client.put(
        f"/v1/ai/budgets/{job_id}", json={"model_calls": 8, "total_tokens": 120000, "max_output_tokens": 128}
    )
    assert budget.status_code == 200, budget.text
    return workspace, job_id, keys


async def ai_request(client, workspace, job, **changes):
    data = {
        "workspace_id": workspace,
        "job_id": job,
        "task": "summarization",
        "prompt": "Summarize the selected evidence",
        "structured": True,
        **changes,
    }
    result = await client.post("/v1/ai/requests", headers={"idempotency-key": uuid4().hex}, json=data)
    assert result.status_code == 202, result.text
    return result.json()["id"]


@pytest.mark.asyncio
async def test_ai_execution_cache_and_credential_isolation(app):
    a, sa = await account(app)
    b, sb = await account(app)
    try:
        workspace, job, keys = await setup_ai(app, a, sa)
        identifier = await ai_request(a, workspace, job)
        assert await app.state.ai_executor.tick()
        result = await a.get(f"/v1/ai/requests/{identifier}")
        assert result.json()["status"] == "succeeded", result.text
        assert result.json()["attempts"][0]["total_tokens"] == 20
        assert (await b.get(f"/v1/ai/requests/{identifier}")).status_code == 404
        assert (await b.get(f"/v1/ai/providers?workspace_id={workspace}")).status_code == 404
        cached = await ai_request(a, workspace, job)
        await app.state.ai_executor.tick()
        response = await a.get(f"/v1/ai/requests/{cached}")
        assert response.json()["cache_hit"] is True, response.text
        assert response.json()["attempts"] == []
        assert response.json()["result"]["usage"]["source"] == "cache"
        async with app.state.database.session("lattice_api", sa["profile"]["id"]) as db:
            credential = await db.scalar(
                select(ProviderCredential).where(ProviderCredential.workspace_id == workspace)
            )
            assert keys["groq"].encode() not in credential.encrypted_value
        catalog = await a.get(f"/v1/ai/providers?workspace_id={workspace}")
        assert catalog.status_code == 200, catalog.text
        assert catalog.json()["models"][0]["free_status"] == "approved"
        assert keys["groq"] not in catalog.text
        assert (
            await a.delete(f"/v1/ai/providers/groq/credentials?workspace_id={workspace}")
        ).status_code == 200
        request = await ai_request(a, workspace, job, prompt="different uncached question")
        await app.state.ai_executor.tick()
        assert (await a.get(f"/v1/ai/requests/{request}")).json()["status"] == "unavailable"
    finally:
        await a.aclose()
        await b.aclose()


@pytest.mark.asyncio
async def test_ai_fallback_and_quota_concurrency(app):
    client, session = await account(app)
    sent = []

    async def handler(request):
        if request.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "test-model", "context_window": 100000}]})
        sent.append(request.url.host)
        if request.url.host == "api.groq.com":
            return httpx.Response(429, headers={"Retry-After": "60"}, json={"error": "rate limited"})
        return httpx.Response(200, json=response_for("nvidia"))

    try:
        workspace, job, keys = await setup_ai(app, client, session, ("groq", "nvidia"), handler=handler)
        identifier = await ai_request(client, workspace, job)
        await app.state.ai_executor.tick()
        async with app.state.database.session("lattice_worker") as db:
            task = await db.get(AITask, identifier)
            assert task.status == "waiting"
            task.next_attempt_at = datetime.now(UTC)
        await app.state.ai_executor.tick()
        response = await client.get(f"/v1/ai/requests/{identifier}")
        assert response.json()["status"] == "succeeded", response.text
        assert sent == ["api.groq.com", "integrate.api.nvidia.com"]
        assert response.json()["attempts"][0]["usage_source"] == "uncertain"
        await client.put(
            f"/v1/ai/budgets/{job}", json={"model_calls": 2, "total_tokens": 120000, "max_output_tokens": 128}
        )
        one = await ai_request(client, workspace, job, prompt="quota one")
        two = await ai_request(client, workspace, job, prompt="quota two")
        await asyncio.gather(app.state.ai_executor.tick(), app.state.ai_executor.tick())
        assert (await client.get(f"/v1/ai/requests/{one}")).json()["status"] == "unavailable"
        assert (await client.get(f"/v1/ai/requests/{two}")).json()["status"] == "unavailable"
        assert len(sent) == 2
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_zero_cost_without_approval_and_tool_boundaries(app):
    client, session = await account(app)
    try:
        workspace, job, _ = await setup_ai(app, client, session)
        app.state.settings.ai_free_approvals = []
        identifier = await ai_request(client, workspace, job)
        await app.state.ai_executor.tick()
        response = await client.get(f"/v1/ai/requests/{identifier}")
        assert response.json()["error_code"] == "NO_VERIFIED_FREE_MODEL"
        assert response.json()["attempts"] == []
        denied = await client.post(
            f"/v1/ai/tools/shell/execute?workspace_id={workspace}", json={"command": "read secrets"}
        )
        assert denied.status_code == 403
        invalid = await client.post(
            f"/v1/ai/tools/database_search/execute?workspace_id={workspace}",
            json={"query": "research", "limit": 999, "sql": "select secrets"},
        )
        assert invalid.status_code == 422
        output = await client.post(
            f"/v1/ai/tools/database_search/execute?workspace_id={workspace}",
            json={"query": "research", "limit": 5},
        )
        assert output.status_code == 200
        await client.put(f"/v1/ai/budgets/{job}", json={"zero_cost": False})
        assert (await client.put(f"/v1/ai/budgets/{job}", json={"zero_cost": False})).status_code == 422
    finally:
        await client.aclose()


def test_structured_and_multimodal_boundaries():
    identifier = str(uuid4())
    with pytest.raises(ValueError):
        validate_intelligence(
            json.dumps({"findings": [{"kind": "fact", "text": "unsupported", "evidence_refs": []}]}), set()
        )
    with pytest.raises(ValueError):
        validate_intelligence(
            json.dumps(
                {"findings": [{"kind": "fact", "text": "invented ID", "evidence_refs": [identifier]}]}
            ),
            set(),
        )
    result = validate_intelligence(
        json.dumps(
            {"findings": [{"kind": "fact", "text": "A source asserts this", "evidence_refs": [identifier]}]}
        ),
        {identifier},
    )
    assert result["findings"][0]["evidence_refs"] == [identifier]
    with pytest.raises(Exception):
        ToolRegistry().validate("database_search", {"query": "x", "filesystem": "/"}, {"workspace:read"})
    png = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + (100).to_bytes(4, "big") + (100).to_bytes(4, "big")
    assert image_dimensions(png, "image/png") == (100, 100)
    with pytest.raises(Exception):
        image_dimensions(png[:16] + (99999).to_bytes(4, "big") + png[20:], "image/png")


def test_paid_and_unknown_routes_rejected(app):
    session = {"workspaces": [{"id": str(uuid4())}]}
    key = "test-only-key"
    model = ModelInfo(id="paid-model", provider="deepseek", display_name="Paid model")
    assert eligibility(app.state.settings, None, model, {"text"}, 1, 1) == "free_entitlement_unverified"
    approved = receipt(session, "deepseek", key, model="paid-model")
    assert eligibility(app.state.settings, approved, model, {"text"}, 1, 1) == "paid_trial_or_retired"
