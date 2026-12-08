from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest

from lattice.models import Job
from lattice.schemas import ResearchRequest
from lattice.security import SecretBox, password_hash, password_matches
from lattice.storage import validate_file


async def account(app):
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://127.0.0.1:8000",
        headers={"origin": "http://127.0.0.1:3000", "x-lattice-client": "web"},
    )
    response = await client.post(
        "/v1/auth/signup",
        json={"email": f"test-{uuid4().hex}@example.com", "password": "correct horse battery staple"},
    )
    assert response.status_code == 200, response.text
    session = await client.get("/v1/session")
    assert session.status_code == 200, session.text
    data = session.json()
    client.headers["x-csrf-token"] = data["csrf_token"]
    return client, data


async def create(client, session, file_id=None):
    inputs = (
        [{"kind": "document", "file_id": file_id}]
        if file_id
        else [{"kind": "text", "value": "test research"}]
    )
    return await client.post(
        "/v1/investigations",
        headers={"idempotency-key": uuid4().hex},
        json={
            "workspace_id": session["workspaces"][0]["id"],
            "title": "Owned evidence",
            "request": {"inputs": inputs},
        },
    )


def test_validation_and_security():
    for target in [
        "http://127.0.0.1",
        "http://169.254.169.254",
        "http://0x7f000001",
        "http://localhost",
        "file:///etc/passwd",
    ]:
        with pytest.raises(ValueError):
            ResearchRequest(inputs=[{"kind": "url", "value": target}])
    with pytest.raises(ValueError):
        ResearchRequest(inputs=[{"kind": "text", "value": "x"}], budget={"cost_usd": 1})
    with pytest.raises(Exception):
        validate_file("image.png", "image/png", b"<script>alert(1)</script>")
    with pytest.raises(Exception):
        validate_file("bad.json", "application/json", b"{broken")
    assert validate_file("data.csv", "text/csv", b"a,b\n1,2")[1]
    hashed = password_hash("long enough password")
    assert password_matches("long enough password", hashed)
    assert not password_matches("wrong password", hashed)
    box = SecretBox("a" * 64)
    encrypted = box.encrypt({"token": "secret"}, "session")
    assert box.decrypt(encrypted, "session") == {"token": "secret"}
    with pytest.raises(Exception):
        box.decrypt(encrypted, "other-session")


@pytest.mark.asyncio
async def test_auth_upload_lifecycle_isolation(app):
    a, sa = await account(app)
    b, sb = await account(app)
    try:
        uploaded = await a.post(
            "/v1/files",
            data={"workspace_id": sa["workspaces"][0]["id"]},
            files={"file": ("evidence.txt", b"A real owned research observation.", "text/plain")},
        )
        assert uploaded.status_code == 201, uploaded.text
        fid = uploaded.json()["id"]
        response = await create(a, sa, fid)
        assert response.status_code == 201, response.text
        jid = response.json()["job"]["id"]
        iid = response.json()["investigation"]["id"]
        assert (await b.get(f"/v1/jobs/{jid}")).status_code == 404
        assert (await b.post(f"/v1/files/{fid}/access")).status_code == 404
        assert (await b.get("/v1/evidence")).json() == []
        for _ in range(6):
            assert await app.state.worker.tick()
        status = await a.get(f"/v1/jobs/{jid}")
        assert status.json()["status"] == "partially_completed", status.text
        events = (await a.get(f"/v1/jobs/{jid}/events")).json()
        assert events["events"][-1]["event_type"] == "research_completed"
        assert (await a.get(f"/v1/jobs/{jid}/events?after={events['cursor']}")).json()["events"] == []
        evidence = (await a.get("/v1/evidence")).json()
        assert evidence[0]["content"] == "A real owned research observation."
        assert evidence[0]["verification_status"] == "unverified"
        assert (await b.get(f"/v1/evidence/{evidence[0]['id']}")).status_code == 404
        assert (await a.patch(f"/v1/investigations/{iid}", json={"saved": True})).status_code == 200
        assert len((await a.get("/v1/investigations?saved=true")).json()) == 1
        access = (await a.post(f"/v1/files/{fid}/access")).json()
        assert (await a.get(access["url"])).content == b"A real owned research observation."
        assert (await b.get(access["url"])).status_code == 403
        assert (await a.delete(f"/v1/files/{fid}")).status_code == 200
        assert (await a.get(access["url"])).status_code == 404
        assert (await a.get("/v1/evidence")).json() == []
        a.headers.pop("x-csrf-token")
        assert (await a.put("/v1/settings", json={})).status_code == 403
    finally:
        await a.aclose()
        await b.aclose()


@pytest.mark.asyncio
async def test_cancellation_retry_timeout_idempotency(app):
    client, session = await account(app)
    try:
        response = await create(client, session)
        assert response.status_code == 201, response.text
        jid = response.json()["job"]["id"]
        async with app.state.database.session("lattice_worker") as db:
            job = await db.get(Job, jid)
            job.checkpoint = {"fail_once": True}
        await app.state.worker.tick()
        async with app.state.database.session("lattice_worker") as db:
            job = await db.get(Job, jid)
            assert job.attempts == 1
            assert job.checkpoint["failure_seen"]
            job.next_attempt_at = datetime.now(UTC)
        for _ in range(6):
            await app.state.worker.tick()
        assert (await client.get(f"/v1/jobs/{jid}")).json()["status"] == "partially_completed"
        second = (await create(client, session)).json()["job"]["id"]
        assert (await client.post(f"/v1/jobs/{second}/cancel")).json()["status"] == "cancelled"
        third = (await create(client, session)).json()["job"]["id"]
        async with app.state.database.session("lattice_worker") as db:
            job = await db.get(Job, third)
            job.deadline_at = datetime.now(UTC) - timedelta(seconds=1)
        await app.state.worker.tick()
        assert (await client.get(f"/v1/jobs/{third}")).json()["error_code"] == "DEADLINE_EXCEEDED"
        assert (await client.post(f"/v1/jobs/{third}/retry")).status_code == 200
        assert (await client.post(f"/v1/jobs/{third}/cancel")).status_code == 200
        key = uuid4().hex
        payload = {
            "workspace_id": session["workspaces"][0]["id"],
            "title": "Idempotent",
            "request": {"inputs": [{"kind": "text", "value": "query"}]},
        }
        first = await client.post("/v1/investigations", json=payload, headers={"idempotency-key": key})
        repeat = await client.post("/v1/investigations", json=payload, headers={"idempotency-key": key})
        assert first.json()["job"]["id"] == repeat.json()["job"]["id"]
        payload["title"] = "Changed"
        assert (
            await client.post("/v1/investigations", json=payload, headers={"idempotency-key": key})
        ).status_code == 409
        await client.post(f"/v1/jobs/{first.json()['job']['id']}/cancel")
        assert (await client.post("/v1/auth/logout")).status_code == 200
        assert (await client.get("/v1/session")).status_code == 401
    finally:
        await client.aclose()
