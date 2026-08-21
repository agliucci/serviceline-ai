"""Email adapters: Resend in production-like configs; SMTP (Mailpit) in development/test."""

from __future__ import annotations

import asyncio
import smtplib
from email.message import EmailMessage

from app.core.config import Settings, get_settings


class EmailSendError(RuntimeError):
    pass


def email_ready(settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    if (settings.resend_api_key or "").strip():
        return True
    return settings.app_env in {"development", "test"} and bool(settings.smtp_dev_host)


async def send_email(
    *,
    to: str,
    subject: str,
    html: str,
    text: str,
    idempotency_key: str,
    settings: Settings | None = None,
) -> tuple[str, str]:
    """Return (provider, provider_message_id)."""
    settings = settings or get_settings()
    if (settings.resend_api_key or "").strip():
        return await _send_resend(
            to=to,
            subject=subject,
            html=html,
            text=text,
            idempotency_key=idempotency_key,
            settings=settings,
        )
    if settings.app_env in {"development", "test"}:
        return await _send_smtp(
            to=to,
            subject=subject,
            html=html,
            text=text,
            settings=settings,
        )
    raise EmailSendError("No email provider configured")


async def _send_resend(
    *,
    to: str,
    subject: str,
    html: str,
    text: str,
    idempotency_key: str,
    settings: Settings,
) -> tuple[str, str]:
    import resend

    resend.api_key = settings.resend_api_key

    def _call() -> dict:
        return resend.Emails.send(
            {
                "from": settings.email_from,
                "to": [to],
                "subject": subject,
                "html": html,
                "text": text,
                "headers": {"X-Entity-Ref-ID": idempotency_key},
            }
        )

    try:
        result = await asyncio.to_thread(_call)
    except Exception as exc:  # noqa: BLE001
        raise EmailSendError(str(exc)) from exc
    message_id = ""
    if isinstance(result, dict):
        message_id = str(result.get("id") or "")
    else:
        message_id = str(getattr(result, "id", "") or "")
    if not message_id:
        raise EmailSendError("Resend returned no message id")
    return "resend", message_id


async def _send_smtp(
    *,
    to: str,
    subject: str,
    html: str,
    text: str,
    settings: Settings,
) -> tuple[str, str]:
    msg = EmailMessage()
    msg["From"] = settings.email_from
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")

    def _call() -> str:
        with smtplib.SMTP(settings.smtp_dev_host, settings.smtp_dev_port, timeout=15) as smtp:
            smtp.send_message(msg)
        # Mailpit has no provider id; use a stable-ish local token from subject+to.
        return f"smtp:{to}:{subject[:40]}"

    try:
        provider_id = await asyncio.to_thread(_call)
    except Exception as exc:  # noqa: BLE001
        raise EmailSendError(str(exc)) from exc
    return "smtp", provider_id
