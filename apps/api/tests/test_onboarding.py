"""Onboarding bootstrap + save persistence."""

from __future__ import annotations

from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from jose import jwt

from app.core.config import get_settings
from app.main import app


def _token(email: str | None = None) -> str:
    settings = get_settings()
    payload = {"sub": str(uuid4()), "role": "authenticated"}
    if email:
        payload["email"] = email
    return jwt.encode(payload, settings.supabase_jwt_secret, algorithm="HS256")


@pytest.mark.asyncio
async def test_onboarding_bootstrap_and_save() -> None:
    token = _token(email=f"ob-{uuid4().hex[:8]}@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        boot = await client.post("/api/v1/onboarding/bootstrap", headers=headers)
        assert boot.status_code == 200, boot.text
        assert boot.json()["created"] is True

        again = await client.post("/api/v1/onboarding/bootstrap", headers=headers)
        assert again.status_code == 200
        assert again.json()["created"] is False

        saved = await client.put(
            "/api/v1/onboarding",
            headers=headers,
            json={
                "step": 1,
                "data": {"name": "Northside Heating", "time_zone": "America/New_York"},
                "advance": True,
            },
        )
        assert saved.status_code == 200, saved.text
        body = saved.json()
        assert body["step"] == 2

        got = await client.get("/api/v1/onboarding", headers=headers)
        assert got.status_code == 200
        assert got.json()["organization_name"] == "Northside Heating"
        assert "organization" in got.json()["state"]
