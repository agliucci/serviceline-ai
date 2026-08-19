"""Jobber webhook HMAC. Official header X-Jobber-Hmac-SHA256 is Base64(HMAC-SHA256(raw_body, client_secret))."""

from __future__ import annotations

import base64
import hashlib
import hmac


def verify_jobber_signature(raw_body: str | bytes, header: str | None, client_secret: str) -> bool:
    if not header or not client_secret:
        return False
    body = raw_body.encode("utf-8") if isinstance(raw_body, str) else raw_body
    digest = hmac.new(client_secret.encode("utf-8"), body, hashlib.sha256).digest()
    calculated = base64.b64encode(digest)
    try:
        provided = header.encode("utf-8")
        if len(calculated) != len(provided):
            return False
        return hmac.compare_digest(calculated, provided)
    except Exception:
        return False
