from app.core.redaction import last4_phone, redact_obj, redact_text
from app.integrations.jobber.signatures import verify_jobber_signature
from app.integrations.retell.signatures import sign_retell_body, verify_retell_signature


def test_retell_signature_accepts_valid() -> None:
    body = '{"event":"call_ended"}'
    sig = sign_retell_body(body, "test_retell_key")
    assert verify_retell_signature(body, sig, "test_retell_key")


def test_retell_signature_uses_millisecond_timestamps() -> None:
    body = '{"event":"call_started"}'
    # Retell docs: v is Unix milliseconds (13+ digits for current time).
    sig = sign_retell_body(body, "test_retell_key", timestamp=1_700_000_000_000)
    assert sig.startswith("v=1700000000000,d=")
    # Stale by construction — must fail skew check.
    assert not verify_retell_signature(body, sig, "test_retell_key")


def test_retell_signature_rejects_tamper() -> None:
    body = '{"event":"call_ended"}'
    sig = sign_retell_body(body, "test_retell_key")
    assert not verify_retell_signature('{"event":"forged"}', sig, "test_retell_key")


def test_jobber_hmac() -> None:
    body = b'{"data":{"webHookEvent":{"topic":"APP_DISCONNECT"}}}'
    import base64
    import hashlib
    import hmac

    digest = hmac.new(b"jobber-secret", body, hashlib.sha256).digest()
    header = base64.b64encode(digest).decode()
    assert verify_jobber_signature(body, header, "jobber-secret")
    assert not verify_jobber_signature(body, header, "other")


def test_redaction() -> None:
    assert last4_phone("+15555550123") == "***0123"
    assert "[REDACTED_EMAIL]" in redact_text("reach me at pat@example.com please")
    redacted = redact_obj({"access_token": "secret", "phone": "+15555550123"})
    assert redacted["access_token"] == "[REDACTED]"
    assert redacted["phone"] == "***0123"
