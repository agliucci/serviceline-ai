"""Appointment confirmation notifications (email + optional consented SMS)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.branding import product_name
from app.core.config import Settings, get_settings
from app.db.models import Appointment, Contact, NotificationDelivery, Organization, OutboxEvent
from app.integrations.email.client import EmailSendError, email_ready, send_email
from app.integrations.sms.client import SmsSendError, send_sms, sms_ready


def enqueue_appointment_confirmation(
    session: AsyncSession, *, organization_id: UUID, appointment_id: UUID
) -> None:
    session.add(
        OutboxEvent(
            organization_id=organization_id,
            topic="notification.appointment_confirmation",
            payload={"appointment_id": str(appointment_id)},
            available_at=datetime.now(UTC),
        )
    )


def _format_window(start: datetime, end: datetime, time_zone: str) -> str:
    try:
        tz = ZoneInfo(time_zone)
    except Exception:  # noqa: BLE001
        tz = ZoneInfo("UTC")
    local_start = start.astimezone(tz)
    local_end = end.astimezone(tz)
    start_s = local_start.strftime("%a %b %d, %Y %I:%M %p").replace(" 0", " ")
    end_s = local_end.strftime("%I:%M %p").lstrip("0")
    return f"{start_s} – {end_s} ({time_zone})"


def _email_bodies(*, company: str, when: str, name: str) -> tuple[str, str, str]:
    brand = product_name()
    subject = f"Appointment confirmed — {company}"
    text = (
        f"Hi {name},\n\n"
        f"Your appointment with {company} is confirmed for:\n{when}\n\n"
        f"If you need to change it, reply to this email or call the business.\n\n"
        f"— {brand}\n"
    )
    html = (
        f"<p>Hi {name},</p>"
        f"<p>Your appointment with <strong>{company}</strong> is confirmed for:</p>"
        f"<p><strong>{when}</strong></p>"
        f"<p>If you need to change it, reply to this email or call the business.</p>"
        f"<p>— {brand}</p>"
    )
    return subject, html, text


async def _existing_delivery(
    session: AsyncSession, organization_id: UUID, idempotency_key: str
) -> NotificationDelivery | None:
    return await session.scalar(
        select(NotificationDelivery).where(
            NotificationDelivery.organization_id == organization_id,
            NotificationDelivery.idempotency_key == idempotency_key,
        )
    )


async def send_appointment_confirmation(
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

    org = await session.get(Organization, appointment.organization_id)
    contact: Contact | None = None
    if appointment.contact_id is not None:
        contact = await session.get(Contact, appointment.contact_id)

    company = (org.name if org else None) or product_name()
    name = "there"
    if contact is not None:
        name = (contact.first_name or contact.display_name or "there").strip() or "there"
    when = _format_window(appointment.start_at, appointment.end_at, appointment.time_zone)
    subject, html, text = _email_bodies(company=company, when=when, name=name)
    results: dict[str, Any] = {"appointment_id": str(appointment_id), "email": None, "sms": None}

    email_to = (contact.email if contact else None) or None
    email_key = f"appt:{appointment_id}:email"
    if not email_to:
        results["email"] = {"status": "suppressed", "reason": "no_email"}
    elif not email_ready(settings):
        results["email"] = {"status": "suppressed", "reason": "email_not_configured"}
    else:
        existing = await _existing_delivery(session, appointment.organization_id, email_key)
        if existing is not None and existing.status in {"sent", "delivered"}:
            results["email"] = {
                "status": existing.status,
                "provider_message_id": existing.provider_message_id,
            }
        else:
            delivery = existing or NotificationDelivery(
                organization_id=appointment.organization_id,
                channel="email",
                template_key="appointment_confirmation",
                to_address=email_to,
                status="queued",
                provider="resend" if (settings.resend_api_key or "").strip() else "smtp",
                idempotency_key=email_key,
            )
            if existing is None:
                session.add(delivery)
                await session.flush()
            try:
                provider, message_id = await send_email(
                    to=email_to,
                    subject=subject,
                    html=html,
                    text=text,
                    idempotency_key=email_key,
                    settings=settings,
                )
                delivery.provider = provider
                delivery.provider_message_id = message_id
                delivery.status = "sent"
                delivery.error = None
                results["email"] = {
                    "status": "sent",
                    "provider": provider,
                    "provider_message_id": message_id,
                }
            except EmailSendError as exc:
                delivery.status = "failed"
                delivery.error = str(exc)[:500]
                results["email"] = {"status": "failed", "error": str(exc)[:200]}
                raise

    phone = (contact.phone_e164 if contact else None) or None
    sms_key = f"appt:{appointment_id}:sms"
    consent_ok = bool(contact and contact.sms_consent_status == "granted")
    if not phone:
        results["sms"] = {"status": "suppressed", "reason": "no_phone"}
    elif not consent_ok:
        results["sms"] = {"status": "suppressed", "reason": "sms_consent_required"}
    elif not sms_ready(settings):
        results["sms"] = {"status": "suppressed", "reason": "twilio_not_configured"}
    else:
        existing_sms = await _existing_delivery(session, appointment.organization_id, sms_key)
        if existing_sms is not None and existing_sms.status in {"sent", "delivered"}:
            results["sms"] = {
                "status": existing_sms.status,
                "provider_message_id": existing_sms.provider_message_id,
            }
        else:
            delivery = existing_sms or NotificationDelivery(
                organization_id=appointment.organization_id,
                channel="sms",
                template_key="appointment_confirmation",
                to_address=phone,
                status="queued",
                provider="twilio",
                idempotency_key=sms_key,
            )
            if existing_sms is None:
                session.add(delivery)
                await session.flush()
            body = (
                f"{company}: appointment confirmed for {when}. "
                f"Reply STOP to opt out. — {product_name()}"
            )
            try:
                provider, message_id = await send_sms(to=phone, body=body, settings=settings)
                delivery.provider = provider
                delivery.provider_message_id = message_id
                delivery.status = "sent"
                delivery.error = None
                results["sms"] = {
                    "status": "sent",
                    "provider": provider,
                    "provider_message_id": message_id,
                }
            except SmsSendError as exc:
                delivery.status = "failed"
                delivery.error = str(exc)[:500]
                results["sms"] = {"status": "failed", "error": str(exc)[:200]}
                raise

    await session.flush()
    results["status"] = "ok"
    return results
