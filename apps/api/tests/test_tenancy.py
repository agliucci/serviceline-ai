from uuid import uuid4

import pytest
from sqlalchemy import text

from app.db.models import Organization, OrganizationMembership
from tests.conftest import mint_token


async def _user(db, email: str | None = None):
    user_id = uuid4()
    await db.execute(
        text("INSERT INTO auth.users (id, email, email_confirmed_at) VALUES (:id, :email, now())"),
        {"id": str(user_id), "email": email or f"{user_id}@example.com"},
    )
    await db.commit()
    return user_id


@pytest.mark.asyncio
async def test_cross_tenant_call_list_is_404_or_empty(client, db) -> None:
    a = await _user(db)
    b = await _user(db)
    org_a = Organization(name="A HVAC", slug=f"a-{uuid4().hex[:6]}", status="active")
    org_b = Organization(name="B HVAC", slug=f"b-{uuid4().hex[:6]}", status="active")
    db.add_all([org_a, org_b])
    await db.flush()
    db.add_all(
        [
            OrganizationMembership(organization_id=org_a.id, user_id=a, role="owner"),
            OrganizationMembership(organization_id=org_b.id, user_id=b, role="owner"),
        ]
    )
    await db.commit()

    resp = await client.get(
        f"/api/v1/organizations/{org_b.id}/calls",
        headers={"Authorization": f"Bearer {mint_token(a)}"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_viewer_cannot_invite(client, db) -> None:
    owner = await _user(db)
    viewer = await _user(db)
    org = Organization(name="View Co", slug=f"v-{uuid4().hex[:6]}", status="active")
    db.add(org)
    await db.flush()
    db.add_all(
        [
            OrganizationMembership(organization_id=org.id, user_id=owner, role="owner"),
            OrganizationMembership(organization_id=org.id, user_id=viewer, role="viewer"),
        ]
    )
    await db.commit()
    resp = await client.post(
        f"/api/v1/organizations/{org.id}/invitations",
        json={"email": "new@example.com", "role": "dispatcher"},
        headers={"Authorization": f"Bearer {mint_token(viewer)}"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_last_owner_cannot_be_removed(client, db) -> None:
    owner = await _user(db)
    org = Organization(name="Solo", slug=f"s-{uuid4().hex[:6]}", status="active")
    db.add(org)
    await db.flush()
    db.add(OrganizationMembership(organization_id=org.id, user_id=owner, role="owner"))
    await db.commit()
    resp = await client.delete(
        f"/api/v1/organizations/{org.id}/members/{owner}",
        headers={"Authorization": f"Bearer {mint_token(owner)}"},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_dispatcher_cannot_hit_platform_admin(client, db) -> None:
    user = await _user(db)
    org = Organization(name="Disp", slug=f"d-{uuid4().hex[:6]}", status="active")
    db.add(org)
    await db.flush()
    db.add(OrganizationMembership(organization_id=org.id, user_id=user, role="dispatcher"))
    await db.commit()
    resp = await client.get(
        "/api/v1/platform/organizations",
        headers={"Authorization": f"Bearer {mint_token(user)}"},
    )
    assert resp.status_code == 404
