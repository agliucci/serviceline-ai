"""Access gating from billing_accounts.status — never from the browser."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BillingAccount, Organization

LIVE_OK = {"trialing", "active"}
DASHBOARD_OK = {
    "trialing",
    "active",
    "past_due",
    "unpaid",
    "paused",
    "canceled",
    "incomplete",
}


async def live_telephony_allowed(session: AsyncSession, organization_id: UUID) -> bool:
    org = await session.get(Organization, organization_id)
    if org is None or org.status not in {"active", "test"}:
        return False
    billing = await session.scalar(
        select(BillingAccount).where(BillingAccount.organization_id == organization_id)
    )
    if org.status == "test":
        return True
    if billing is None:
        return False
    return billing.status in LIVE_OK


async def apply_billing_status(
    session: AsyncSession, organization_id: UUID, stripe_status: str
) -> None:
    billing = await session.scalar(
        select(BillingAccount).where(BillingAccount.organization_id == organization_id)
    )
    if billing is None:
        billing = BillingAccount(organization_id=organization_id, status=stripe_status)
        session.add(billing)
    else:
        billing.status = stripe_status
    org = await session.get(Organization, organization_id)
    if org is None:
        return
    if stripe_status in LIVE_OK and org.status == "suspended" and org.suspended_reason == "billing":
        org.status = "paused"
        org.suspended_reason = None
    if stripe_status in {"unpaid", "paused", "canceled", "incomplete_expired"}:
        if org.status == "active":
            org.status = "suspended"
            org.suspended_reason = "billing"
