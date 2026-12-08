import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from test_core import account, create

from lattice.auth import AuthService
from lattice.config import Settings
from lattice.connectors import ConnectorContext, default_registry
from lattice.models import AuthSession, Investigation, Job, Profile, Upload
from lattice.retention import maintenance
from lattice.security import digest, resolve_public_target
from lattice.storage import PrivateStorage


@pytest.mark.asyncio
async def test_direct_rls_and_constraints(app):
    a, sa = await account(app)
    b, sb = await account(app)
    try:
        response = await create(a, sa)
        iid = response.json()["investigation"]["id"]
        dbs = app.state.database
        async with dbs.session("lattice_api", sb["profile"]["id"]) as db:
            assert await db.get(Investigation, iid) is None
            assert await db.get(Profile, sa["profile"]["id"]) is None
        with pytest.raises(DBAPIError):
            async with dbs.session("lattice_api", sb["profile"]["id"]) as db:
                await db.execute(text("SELECT * FROM app_private.auth_sessions"))
        with pytest.raises(DBAPIError):
            async with dbs.session("lattice_api", sb["profile"]["id"]) as db:
                db.add(
                    Investigation(
                        workspace_id=sa["workspaces"][0]["id"],
                        created_by=sb["profile"]["id"],
                        title="Forbidden",
                        request={},
                        request_hash="0" * 64,
                        idempotency_key=uuid4().hex,
                    )
                )
                await db.flush()
        async with dbs.session("lattice_api", sa["profile"]["id"]) as db:
            rows = (
                await db.execute(
                    text(
                        "SELECT relname,relrowsecurity,relforcerowsecurity FROM pg_class JOIN pg_namespace ON pg_namespace.oid=relnamespace WHERE nspname='public' AND relkind='r' AND relname!='alembic_version'"
                    )
                )
            ).all()
            assert len(rows) == 29
            assert all(r.relrowsecurity and r.relforcerowsecurity for r in rows)
        assert (await b.get("/v1/providers")).json()["usage"] == []
        assert (
            await a.put(
                "/v1/providers/openai", json={"workspace_id": sa["workspaces"][0]["id"], "enabled": True}
            )
        ).status_code == 422
    finally:
        await a.aclose()
        await b.aclose()


@pytest.mark.asyncio
async def test_connector_contract_retention_and_missing_extractor(app):
    client, session = await account(app)
    try:
        workspace = session["workspaces"][0]["id"]
        response = await client.post(
            "/v1/files",
            data={"workspace_id": workspace},
            files={"file": ("source.json", b'{"observation":"bounded content"}', "application/json")},
        )
        assert response.status_code == 201
        identifier = response.json()["id"]
        async with app.state.database.session("lattice_api", session["profile"]["id"]) as db:
            connector = default_registry().get(
                "uploads", ConnectorContext(db, workspace, {"inputs": [{"file_id": identifier}]})
            )
            assert await connector.validate_authentication()
            assert (await connector.health())["status"] == "available"
            assert (await connector.search("ignored for explicit input", limit=1))[0].reference == identifier
            record = await connector.fetch_source(identifier)
            assert record.content_hash == digest(record.content)
            assert (
                record.author is None and record.publication_timestamp is None and record.engagement is None
            )
            assert (await connector.fetch_metadata(identifier))["author"] is None
            with pytest.raises(Exception):
                await connector.fetch_profile(identifier)
        async with app.state.database.session("lattice_worker") as db:
            row = await db.get(Upload, identifier)
            row.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        assert (await client.post(f"/v1/files/{identifier}/access")).status_code == 404
        assert await maintenance(app.state.database, PrivateStorage(app.state.settings)) == 1
        assert await maintenance(app.state.database, PrivateStorage(app.state.settings)) == 0
        pdf = await client.post(
            "/v1/files",
            data={"workspace_id": workspace},
            files={"file": ("paper.pdf", b"%PDF-1.7\nnot parsed or executed", "application/pdf")},
        )
        request = await create(client, session, pdf.json()["id"])
        for _ in range(6):
            await app.state.worker.tick()
        status = (await client.get(f"/v1/jobs/{request.json()['job']['id']}")).json()
        assert status["status"] == "partially_completed"
        assert "OCR/PDF extraction is unavailable" in status["limitations"]
        assert (await client.get("/v1/evidence")).json() == []
        bad = await client.post(
            "/v1/files",
            data={"workspace_id": workspace},
            files={"file": ("fake.png", b"<html>", "image/png")},
        )
        assert bad.status_code == 422
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_concurrent_claims_expired_lease_and_revoked_session(app):
    client, session = await account(app)
    try:
        response = await create(client, session)
        identifier = response.json()["job"]["id"]
        async with app.state.database.session("lattice_worker") as db:
            row = await db.get(Job, identifier)
            row.lease_token = str(uuid4())
            row.leased_until = datetime.now(UTC) - timedelta(seconds=1)
        await asyncio.gather(*(app.state.worker.tick() for _ in range(8)))
        for _ in range(6):
            await app.state.worker.tick()
        events = (await client.get(f"/v1/jobs/{identifier}/events")).json()["events"]
        assert len({e["sequence"] for e in events}) == len(events)
        assert sum(e["event_type"] == "research_completed" for e in events) == 1
        assert sum(e["event_type"] == "research_started" for e in events) == 1
        async with app.state.database.session("lattice_auth") as db:
            row = await db.scalar(select(AuthSession).where(AuthSession.user_id == session["profile"]["id"]))
            row.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        assert (await client.get("/v1/session")).status_code == 401
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_supabase_fixed_origin_contract_and_production_guard(app, monkeypatch):
    with pytest.raises(ValidationError):
        Settings(environment="production", auth_mode="local", storage_mode="local")
    settings = app.state.settings.model_copy(
        update={"auth_mode": "supabase", "supabase_url": "https://identity.example.com"}
    )
    auth = AuthService(settings, app.state.database)
    original = httpx.AsyncClient
    seen = []

    async def handler(request):
        seen.append((request.url.host, request.url.path))
        return httpx.Response(200, json={"id": str(uuid4()), "email": "person@example.com"})

    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs)
    )
    user = await auth.supabase("user", method="GET", token="test-only-token")
    assert user["email"] == "person@example.com"
    assert seen == [("identity.example.com", "/auth/v1/user")]
    with pytest.raises(Exception):
        await resolve_public_target("http://127.0.0.1")


@pytest.mark.asyncio
async def test_rate_limit_and_password_redaction(app):
    app.state.settings.auth_limit_per_minute = 1
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://127.0.0.1:8000",
        headers={"origin": "http://127.0.0.1:3000", "x-lattice-client": "web"},
    ) as client:
        first = await client.post(
            "/v1/auth/login", json={"email": "test@example.com", "password": "do-not-echo"}
        )
        assert first.status_code == 422
        assert "do-not-echo" not in first.text
        second = await client.post(
            "/v1/auth/login", json={"email": "test@example.com", "password": "another-test-password"}
        )
        assert second.status_code == 429


@pytest.mark.asyncio
async def test_login_settings_and_bounded_upload(app):
    client, session = await account(app)
    email = session["profile"]["email"]
    try:
        assert (await client.post("/v1/auth/logout")).status_code == 200
        wrong = await client.post(
            "/v1/auth/login", json={"email": email, "password": "incorrect long password"}
        )
        assert wrong.status_code == 401
        login = await client.post(
            "/v1/auth/login", json={"email": email, "password": "correct horse battery staple"}
        )
        assert login.status_code == 200
        assert "HttpOnly" in login.headers["set-cookie"]
        restored = (await client.get("/v1/session")).json()
        client.headers["x-csrf-token"] = restored["csrf_token"]
        changed = await client.put(
            "/v1/settings",
            json={"theme": "light", "density": "Compact", "reduced_motion": True, "language": "en"},
        )
        assert changed.status_code == 200
        assert (await client.get("/v1/session")).json()["profile"]["preferences"]["theme"] == "light"
        app.state.settings.max_upload_bytes = 1024
        oversized = await client.post(
            "/v1/files",
            data={"workspace_id": restored["workspaces"][0]["id"]},
            files={"file": ("large.txt", b"a" * 2048, "text/plain")},
        )
        assert oversized.status_code == 413
        denied = await client.post(
            "/v1/auth/login",
            headers={"origin": "https://untrusted.example"},
            json={"email": email, "password": "correct horse battery staple"},
        )
        assert denied.status_code == 403
        assert (await client.get("/v1/missing-route")).json()["error"]["code"] == "HTTP_ERROR"
    finally:
        await client.aclose()
