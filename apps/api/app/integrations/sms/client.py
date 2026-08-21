"""Twilio transactional SMS adapter (ADR-0003)."""

from __future__ import annotations

import asyncio

from app.core.config import Settings, get_settings


class SmsSendError(RuntimeError):
    pass


def sms_ready(settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    return bool(
        (settings.twilio_account_sid or "").strip()
        and (settings.twilio_auth_token or "").strip()
        and (settings.twilio_from_number or "").strip()
    )


async def send_sms(
    *,
    to: str,
    body: str,
    settings: Settings | None = None,
) -> tuple[str, str]:
    """Return (provider, provider_message_id)."""
    settings = settings or get_settings()
    if not sms_ready(settings):
        raise SmsSendError("Twilio is not configured")

    from twilio.rest import Client

    def _call() -> str:
        client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        message = client.messages.create(
            to=to,
            from_=settings.twilio_from_number,
            body=body,
        )
        return str(message.sid)

    try:
        sid = await asyncio.to_thread(_call)
    except Exception as exc:  # noqa: BLE001
        raise SmsSendError(str(exc)) from exc
    if not sid:
        raise SmsSendError("Twilio returned no message sid")
    return "twilio", sid
