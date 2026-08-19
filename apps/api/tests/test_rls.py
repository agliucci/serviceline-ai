from uuid import uuid4

import pytest
from sqlalchemy import text

from app.db.models import Organization, OrganizationMembership


@pytest.mark.asyncio
async def test_rls_hides_other_org(db) -> None:
    user_a = uuid4()
    user_b = uuid4()
    await db.execute(
        text("INSERT INTO auth.users (id, email) VALUES (:a, :ae), (:b, :be)"),
        {"a": str(user_a), "b": str(user_b), "ae": f"{user_a}@ex.com", "be": f"{user_b}@ex.com"},
    )
    org_a = Organization(name="RLS A", slug=f"rls-a-{uuid4().hex[:6]}")
    org_b = Organization(name="RLS B", slug=f"rls-b-{uuid4().hex[:6]}")
    db.add_all([org_a, org_b])
    await db.flush()
    db.add_all(
        [
            OrganizationMembership(organization_id=org_a.id, user_id=user_a, role="owner"),
            OrganizationMembership(organization_id=org_b.id, user_id=user_b, role="owner"),
        ]
    )
    await db.commit()

    await db.execute(text("SET LOCAL ROLE authenticated"))
    await db.execute(text("SELECT set_config('request.jwt.claim.sub', :sub, true)"), {"sub": str(user_a)})
    visible = (
        await db.execute(text("SELECT id FROM organizations"))
    ).fetchall()
    ids = {str(row[0]) for row in visible}
    # Local docker uses table owner which bypasses RLS unless we SET ROLE.
    # If ROLE authenticated does not exist, skip with explicit note.
    role_exists = (
        await db.execute(text("SELECT 1 FROM pg_roles WHERE rolname = 'authenticated'"))
    ).scalar()
    if not role_exists:
        pytest.skip("authenticated role not present on local Postgres; Supabase RLS policies still ship in migrations")
    assert str(org_a.id) in ids
    assert str(org_b.id) not in ids
