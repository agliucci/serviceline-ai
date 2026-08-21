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
                    "data": {
                        "name": "Northside Heating",
                        "time_zone": "America/New_York",
                        "email": "owner@northside.test",
                    },
                "advance": True,
            },
        )
        assert saved.status_code == 200, saved.text
        body = saved.json()
        assert body["step"] == 2

        got = await client.get("/api/v1/onboarding", headers=headers)
        assert got.status_code == 200
        assert got.json()["organization_name"] == "Northside Heating"
        assert got.json()["onboarding_completed"] is False
        assert "business" in got.json()["state"]


@pytest.mark.asyncio
async def test_bootstrap_joins_pending_invite_instead_of_new_org() -> None:
    owner_email = f"owner-{uuid4().hex[:8]}@example.com"
    invitee_email = f"invitee-{uuid4().hex[:8]}@example.com"
    owner_headers = {"Authorization": f"Bearer {_token(email=owner_email)}"}
    invitee_headers = {"Authorization": f"Bearer {_token(email=invitee_email)}"}
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        owner_boot = await client.post("/api/v1/onboarding/bootstrap", headers=owner_headers)
        assert owner_boot.status_code == 200, owner_boot.text
        org_id = owner_boot.json()["organization_id"]

        invited = await client.post(
            f"/api/v1/organizations/{org_id}/invitations",
            headers=owner_headers,
            json={"email": invitee_email, "role": "dispatcher"},
        )
        assert invited.status_code == 200, invited.text

        invitee_boot = await client.post("/api/v1/onboarding/bootstrap", headers=invitee_headers)
        assert invitee_boot.status_code == 200, invitee_boot.text
        body = invitee_boot.json()
        assert body["created"] is False
        assert body.get("joined_via_invite") is True
        assert body["organization_id"] == org_id


@pytest.mark.asyncio
async def test_bootstrap_recovers_invite_after_accidental_new_org() -> None:
    owner_email = f"owner2-{uuid4().hex[:8]}@example.com"
    invitee_email = f"invitee2-{uuid4().hex[:8]}@example.com"
    owner_headers = {"Authorization": f"Bearer {_token(email=owner_email)}"}
    invitee_headers = {"Authorization": f"Bearer {_token(email=invitee_email)}"}
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        owner_boot = await client.post("/api/v1/onboarding/bootstrap", headers=owner_headers)
        org_id = owner_boot.json()["organization_id"]

        # Accidental new company before invite exists (old bug path).
        wrong = await client.post("/api/v1/onboarding/bootstrap", headers=invitee_headers)
        assert wrong.json()["created"] is True
        wrong_id = wrong.json()["organization_id"]
        assert wrong_id != org_id

        invited = await client.post(
            f"/api/v1/organizations/{org_id}/invitations",
            headers=owner_headers,
            json={"email": invitee_email, "role": "dispatcher"},
        )
        assert invited.status_code == 200, invited.text

        # New JWT so memberships include the wrong org (same user id needed).
        # Re-use same token: principal loads memberships from DB each request.
        recovered = await client.post("/api/v1/onboarding/bootstrap", headers=invitee_headers)
        assert recovered.status_code == 200, recovered.text
        body = recovered.json()
        assert body.get("joined_via_invite") is True
        assert body["organization_id"] == org_id
