"""PII redaction for logs and tool traces."""

from __future__ import annotations

import re
from typing import Any

PHONE_RE = re.compile(r"\+?\d[\d\-\s\(\)]{7,}\d")
EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
TOKEN_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.I)

REDACT_KEYS = {
    "authorization",
    "access_token",
    "refresh_token",
    "id_token",
    "client_secret",
    "webhook_secret",
    "api_key",
    "password",
    "ssn",
    "transcript",
    "recording_url",
    "street1",
    "street2",
    "card_number",
}


def last4_phone(value: str | None) -> str | None:
    if not value:
        return None
    digits = re.sub(r"\D", "", value)
    if len(digits) < 4:
        return "****"
    return f"***{digits[-4:]}"


def redact_text(text: str) -> str:
    text = TOKEN_RE.sub(r"\1[REDACTED]", text)
    text = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = SSN_RE.sub("[REDACTED_SSN]", text)
    text = PHONE_RE.sub("[REDACTED_PHONE]", text)
    return text


def redact_obj(value: Any) -> Any:
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in value.items():
            if key.lower() in REDACT_KEYS:
                out[key] = "[REDACTED]"
            elif key.lower() in {"phone", "from_number", "to_number", "from_e164", "to_e164"}:
                out[key] = last4_phone(str(item) if item is not None else None)
            else:
                out[key] = redact_obj(item)
        return out
    if isinstance(value, list):
        return [redact_obj(item) for item in value]
    if isinstance(value, str):
        return redact_text(value)
    return value
