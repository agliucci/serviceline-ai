"""Retell webhook signature verification.

Official method (docs.retellai.com/features/secure-webhook, 20 Aug 2026):
X-Retell-Signature header format v={timestamp},d={hex_digest}
v is Unix time in milliseconds.
HMAC-SHA256(raw_body + timestamp_string, api_key)
Timestamp must be within 5 minutes.
Must use the raw body string, not re-serialized JSON.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import time

SIGNATURE_RE = re.compile(r"v=(\d+),d=(.+)")
MAX_SKEW_MS = 5 * 60 * 1000


def verify_retell_signature(raw_body: str | bytes, signature: str | None, api_key: str) -> bool:
    if not signature or not api_key:
        return False
    match = SIGNATURE_RE.search(signature)
    if not match:
        return False
    timestamp, digest = match.group(1), match.group(2)
    try:
        ts_int = int(timestamp)
    except ValueError:
        return False
    now_ms = int(time.time() * 1000)
    if abs(now_ms - ts_int) > MAX_SKEW_MS:
        return False
    body = raw_body.decode("utf-8") if isinstance(raw_body, bytes) else raw_body
    expected = hmac.new(
        api_key.encode("utf-8"),
        (body + timestamp).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, digest)


def sign_retell_body(raw_body: str, api_key: str, timestamp: int | None = None) -> str:
    ts = int(time.time() * 1000 if timestamp is None else timestamp)
    digest = hmac.new(
        api_key.encode("utf-8"),
        (raw_body + str(ts)).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"v={ts},d={digest}"
