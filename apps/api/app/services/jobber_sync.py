"""Sync confirmed Cal.com appointments into Jobber (client + request)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.branding import product_name
from app.core.config import Settings, get_settings
from app.db.models import (
    Appointment,
    Contact,
    ContactAddress,
    Lead,
    OutboxEvent,
    ProviderObjectMapping,
)
from app.integrations.jobber.client import JobberApiError, connected_client


def enqueue_jobber_appointment_sync(
    session: AsyncSession, *, organization_id: UUID, appointment_id: UUID
) -> None:
    session.add(
        OutboxEvent(
            organization_id=organization_id,
            topic="jobber.sync_appointment",
            payload={"appointment_id": str(appointment_id)},
            available_at=datetime.now(UTC),
        )
    )


def enqueue_jobber_lead_sync(
    session: AsyncSession, *, organization_id: UUID, lead_id: UUID
) -> None:
    session.add(
        OutboxEvent(
            organization_id=organization_id,
            topic="jobber.sync_lead",
            payload={"lead_id": str(lead_id)},
            available_at=datetime.now(UTC),
        )
    )


def _split_name(contact: Contact | None, fallback: str) -> tuple[str, str]:
    if contact is not None:
        first = (contact.first_name or "").strip()
        last = (contact.last_name or "").strip()
        if first or last:
            return first or "Caller", last or "Unknown"
        display = (contact.display_name or "").strip()
        if display:
            parts = display.split(None, 1)
            return parts[0], parts[1] if len(parts) > 1 else "Unknown"
    parts = (fallback or "Caller").strip().split(None, 1)
    return parts[0] or "Caller", parts[1] if len(parts) > 1 else "Unknown"


async def _existing_mapping(
    session: AsyncSession, organization_id: UUID, internal_type: str, internal_id: UUID
) -> ProviderObjectMapping | None:
    return await session.scalar(
        select(ProviderObjectMapping).where(
            ProviderObjectMapping.organization_id == organization_id,
            ProviderObjectMapping.provider == "jobber",
            ProviderObjectMapping.internal_type == internal_type,
            ProviderObjectMapping.internal_id == internal_id,
        )
    )


async def sync_confirmed_appointment(
    session: AsyncSession,
    appointment_id: UUID,
    settings: Settings | None = None,
) -> dict[str, Any]:
    settings = settings or get_settings()
    appointment = await session.get(Appointment, appointment_id)
    if appointment is None:
        return {"status": "skipped", "reason": "appointment_missing"}
    if appointment.status != "confirmed":
        return {"status": "skipped", "reason": "not_confirmed"}

    existing_request = await _existing_mapping(
        session, appointment.organization_id, "appointment", appointment.id
    )
    if existing_request is not None:
        appointment.crm_sync_status = "synced"
        return {
            "status": "already_synced",
            "jobber_request_id": existing_request.provider_id,
        }

    client = await connected_client(session, settings, appointment.organization_id)
    if client is None:
        appointment.crm_sync_status = "skipped"
        return {"status": "skipped", "reason": "jobber_not_connected"}

    contact: Contact | None = None
    if appointment.contact_id is not None:
        contact = await session.get(Contact, appointment.contact_id)

    address: ContactAddress | None = None
    if contact is not None:
        address = await session.scalar(
            select(ContactAddress).where(
                ContactAddress.organization_id == appointment.organization_id,
                ContactAddress.contact_id == contact.id,
                ContactAddress.is_service_address == True,  # noqa: E712
            )
        )
        if address is None:
            address = await session.scalar(
                select(ContactAddress).where(
                    ContactAddress.organization_id == appointment.organization_id,
                    ContactAddress.contact_id == contact.id,
                )
            )

    first_name, last_name = _split_name(contact, "Caller")
    phone = (contact.phone_e164 if contact else None) or None
    email = (contact.email if contact else None) or None

    jobber_client_id: str | None = None
    property_id: str | None = None

    if contact is not None:
        mapped_client = await _existing_mapping(
            session, appointment.organization_id, "contact", contact.id
        )
        if mapped_client is not None:
            jobber_client_id = mapped_client.provider_id

    try:
        if jobber_client_id is None and phone:
            found = await client.find_client_by_phone(phone)
            if found:
                jobber_client_id = str(found["id"])
                props = found.get("properties") or []
                if props:
                    property_id = str(props[0]["id"])
                if contact is not None:
                    session.add(
                        ProviderObjectMapping(
                            organization_id=appointment.organization_id,
                            provider="jobber",
                            internal_type="contact",
                            internal_id=contact.id,
                            provider_id=jobber_client_id,
                        )
                    )

        if jobber_client_id is None:
            created = await client.create_client(
                first_name=first_name,
                last_name=last_name,
                phone_e164=phone,
                email=email,
                street1=address.street1 if address else None,
                city=address.city if address else None,
                region=address.region if address else None,
                postal_code=address.postal_code if address else None,
                country_code=(address.country_code if address else None) or "US",
            )
            jobber_client_id = str(created["id"])
            props = created.get("properties") or []
            if props:
                property_id = str(props[0]["id"])
            if contact is not None:
                session.add(
                    ProviderObjectMapping(
                        organization_id=appointment.organization_id,
                        provider="jobber",
                        internal_type="contact",
                        internal_id=contact.id,
                        provider_id=jobber_client_id,
                    )
                )

        if not jobber_client_id:
            raise JobberApiError("Unable to resolve Jobber client")

        booking_ref = appointment.scheduler_booking_id or str(appointment.id)
        instructions = (
            f"Booked via {product_name()} phone receptionist. "
            f"Cal.com booking {booking_ref}. "
            f"Window {appointment.start_at.isoformat()} → {appointment.end_at.isoformat()} "
            f"({appointment.time_zone})."
        )
        request = await client.create_request(
            client_id=jobber_client_id,
            property_id=property_id,
            title=f"HVAC visit ({product_name()})",
            instructions=instructions,
            start_at=appointment.start_at,
            end_at=appointment.end_at,
            time_zone=appointment.time_zone or "America/Chicago",
        )
        request_id = str(request["id"])
        session.add(
            ProviderObjectMapping(
                organization_id=appointment.organization_id,
                provider="jobber",
                internal_type="appointment",
                internal_id=appointment.id,
                provider_id=request_id,
            )
        )
        appointment.crm_sync_status = "synced"
        await session.flush()
        return {
            "status": "synced",
            "jobber_client_id": jobber_client_id,
            "jobber_request_id": request_id,
            "jobber_property_id": property_id,
        }
    except Exception as exc:
        appointment.crm_sync_status = "failed"
        connection = getattr(client, "_connection", None)
        if connection is not None:
            connection.last_error = str(exc)[:500]
        await session.flush()
        raise


async def sync_lead_to_jobber(
    session: AsyncSession,
    lead_id: UUID,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Push a saved phone lead into Jobber as a client + unscheduled request."""
    settings = settings or get_settings()
    lead = await session.get(Lead, lead_id)
    if lead is None:
        return {"status": "skipped", "reason": "lead_missing"}

    existing_request = await _existing_mapping(
        session, lead.organization_id, "lead", lead.id
    )
    if existing_request is not None:
        lead.crm_sync_status = "synced"
        return {
            "status": "already_synced",
            "jobber_request_id": existing_request.provider_id,
        }

    client = await connected_client(session, settings, lead.organization_id)
    if client is None:
        lead.crm_sync_status = "skipped"
        return {"status": "skipped", "reason": "jobber_not_connected"}

    contact: Contact | None = None
    if lead.contact_id is not None:
        contact = await session.get(Contact, lead.contact_id)

    address: ContactAddress | None = None
    if contact is not None:
        address = await session.scalar(
            select(ContactAddress).where(
                ContactAddress.organization_id == lead.organization_id,
                ContactAddress.contact_id == contact.id,
                ContactAddress.is_service_address == True,  # noqa: E712
            )
        )
        if address is None:
            address = await session.scalar(
                select(ContactAddress).where(
                    ContactAddress.organization_id == lead.organization_id,
                    ContactAddress.contact_id == contact.id,
                )
            )

    first_name, last_name = _split_name(contact, "Caller")
    phone = (contact.phone_e164 if contact else None) or None
    email = (contact.email if contact else None) or None
    jobber_client_id: str | None = None
    property_id: str | None = None

    if contact is not None:
        mapped_client = await _existing_mapping(
            session, lead.organization_id, "contact", contact.id
        )
        if mapped_client is not None:
            jobber_client_id = mapped_client.provider_id

    try:
        if jobber_client_id is None and phone:
            found = await client.find_client_by_phone(phone)
            if found:
                jobber_client_id = str(found["id"])
                props = found.get("properties") or []
                if props:
                    property_id = str(props[0]["id"])
                if contact is not None:
                    session.add(
                        ProviderObjectMapping(
                            organization_id=lead.organization_id,
                            provider="jobber",
                            internal_type="contact",
                            internal_id=contact.id,
                            provider_id=jobber_client_id,
                        )
                    )

        if jobber_client_id is None:
            created = await client.create_client(
                first_name=first_name,
                last_name=last_name,
                phone_e164=phone,
                email=email,
                street1=address.street1 if address else None,
                city=address.city if address else None,
                region=address.region if address else None,
                postal_code=address.postal_code if address else None,
                country_code=(address.country_code if address else None) or "US",
            )
            jobber_client_id = str(created["id"])
            props = created.get("properties") or []
            if props:
                property_id = str(props[0]["id"])
            if contact is not None:
                session.add(
                    ProviderObjectMapping(
                        organization_id=lead.organization_id,
                        provider="jobber",
                        internal_type="contact",
                        internal_id=contact.id,
                        provider_id=jobber_client_id,
                    )
                )

        if not jobber_client_id:
            raise JobberApiError("Unable to resolve Jobber client")

        intent = (lead.intent or "callback").strip() or "callback"
        problem = (lead.problem_description or "").strip()
        instructions = (
            f"Lead via {product_name()} phone receptionist. "
            f"Intent: {intent}. "
            f"{('Problem: ' + problem + '. ') if problem else ''}"
            f"Status: {lead.status}. Please follow up."
        )
        request = await client.create_request(
            client_id=jobber_client_id,
            property_id=property_id,
            title=f"Callback — {intent} ({product_name()})",
            instructions=instructions,
        )
        request_id = str(request["id"])
        session.add(
            ProviderObjectMapping(
                organization_id=lead.organization_id,
                provider="jobber",
                internal_type="lead",
                internal_id=lead.id,
                provider_id=request_id,
            )
        )
        lead.crm_sync_status = "synced"
        await session.flush()
        return {
            "status": "synced",
            "jobber_client_id": jobber_client_id,
            "jobber_request_id": request_id,
            "jobber_property_id": property_id,
        }
    except Exception as exc:
        lead.crm_sync_status = "failed"
        connection = getattr(client, "_connection", None)
        if connection is not None:
            connection.last_error = str(exc)[:500]
        await session.flush()
        raise
