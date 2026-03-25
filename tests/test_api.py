"""Tests for FastAPI endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_health_check(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_get_review_not_found(client):
    resp = await client.get("/review/nonexistent-id")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_webhook_rejects_bad_signature(client):
    resp = await client.post(
        "/webhook/github",
        json={"action": "opened"},
        headers={"X-Hub-Signature-256": "sha256=invalid"},
    )
    assert resp.status_code == 403
