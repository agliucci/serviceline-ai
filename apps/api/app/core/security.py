"""JWT verification and role helpers. Never trust a client-supplied role."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import httpx
import jwt as pyjwt
from fastapi import Header, HTTPException, status
from jose import JWTError, jwt as jose_jwt
from jwt import PyJWK

from app.core.config import Settings, get_settings

ROLE_RANK = {
    "viewer": 10,
    "dispatcher": 20,
    "admin": 30,
    "owner": 40,
    "platform_admin": 100,
}

# Cache JWKS payloads briefly so Auth stays fast without hammering Supabase.
_JWKS_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_JWKS_TTL_SECONDS = 600.0


@dataclass(frozen=True)
class Principal:
    user_id: UUID
    email: str | None
    memberships: dict[UUID, str]
    is_platform_admin: bool

    def role_for(self, organization_id: UUID) -> str | None:
        return self.memberships.get(organization_id)

    def require_role(self, organization_id: UUID, *roles: str) -> str:
        role = self.role_for(organization_id)
        if role is None or role not in roles:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
        return role


def _token_header(token: str) -> dict[str, Any]:
    try:
        return pyjwt.get_unverified_header(token)
    except pyjwt.PyJWTError:
        return {}


def _token_claims_unverified(token: str) -> dict[str, Any]:
    try:
        return pyjwt.decode(
            token,
            options={"verify_signature": False, "verify_aud": False, "verify_exp": False},
        )
    except pyjwt.PyJWTError:
        return {}


def _jwks_url_for_token(token: str, settings: Settings) -> str | None:
    """Prefer issuer from the token so a poisoned local SUPABASE_URL cannot break auth."""
    claims = _token_claims_unverified(token)
    iss = str(claims.get("iss") or "").rstrip("/")
    if iss.startswith("https://") and "supabase.co" in iss:
        if iss.endswith("/auth/v1"):
            return f"{iss}/.well-known/jwks.json"
        return f"{iss}/auth/v1/.well-known/jwks.json"
    url = settings.supabase_url.rstrip("/")
    if url.startswith("https://"):
        return f"{url}/auth/v1/.well-known/jwks.json"
    return None


def _fetch_jwks(jwks_url: str) -> dict[str, Any]:
    now = time.monotonic()
    cached = _JWKS_CACHE.get(jwks_url)
    if cached and cached[0] > now:
        return cached[1]
    # httpx+certifi avoids macOS Python urllib SSL CERTIFICATE_VERIFY_FAILED
    response = httpx.get(jwks_url, timeout=10.0)
    response.raise_for_status()
    payload = response.json()
    _JWKS_CACHE[jwks_url] = (now + _JWKS_TTL_SECONDS, payload)
    return payload


def _decode_with_jwks(token: str, jwks_url: str, alg: str) -> dict[str, Any]:
    header = _token_header(token)
    kid = header.get("kid")
    jwks = _fetch_jwks(jwks_url)
    keys = jwks.get("keys") or []
    matching = [k for k in keys if not kid or k.get("kid") == kid]
    if not matching:
        matching = keys
    last_error: Exception | None = None
    for key_data in matching:
        try:
            key = PyJWK.from_dict(key_data)
            return pyjwt.decode(
                token,
                key.key,
                algorithms=[alg],
                options={"verify_aud": False},
            )
        except Exception as exc:  # try next key
            last_error = exc
            continue
    raise last_error or RuntimeError("No JWKS keys available")


def _decode_via_supabase_user(token: str, settings: Settings) -> dict[str, Any] | None:
    """Fallback: ask Supabase Auth if the access token is valid."""
    claims = _token_claims_unverified(token)
    iss = str(claims.get("iss") or "").rstrip("/")
    base = iss if iss.startswith("https://") else settings.supabase_url.rstrip("/")
    if base.endswith("/auth/v1"):
        user_url = f"{base}/user"
        api_base = base[: -len("/auth/v1")]
    else:
        user_url = f"{base}/auth/v1/user"
        api_base = base
    if not api_base.startswith("https://"):
        return None
    anon = settings.supabase_anon_key
    try:
        response = httpx.get(
            user_url,
            headers={"Authorization": f"Bearer {token}", "apikey": anon},
            timeout=10.0,
        )
    except httpx.HTTPError:
        return None
    if response.status_code != 200:
        return None
    # Prefer JWT claims (role, etc.); ensure sub matches Auth user.
    user = response.json()
    if claims.get("sub") and user.get("id") and str(claims["sub"]) != str(user["id"]):
        return None
    if not claims.get("sub") and user.get("id"):
        claims = {**claims, "sub": user["id"], "email": user.get("email"), "role": "authenticated"}
    return claims


def decode_access_token(token: str, settings: Settings | None = None) -> dict[str, Any]:
    """Verify Supabase Auth access tokens (ES256/RS256 via JWKS, or HS256 legacy/tests)."""
    settings = settings or get_settings()
    header = _token_header(token)
    alg = str(header.get("alg") or "")

    if alg in {"ES256", "RS256", "EdDSA"}:
        jwks_url = _jwks_url_for_token(token, settings)
        if jwks_url:
            try:
                return _decode_with_jwks(token, jwks_url, alg)
            except Exception:
                via_user = _decode_via_supabase_user(token, settings)
                if via_user is not None:
                    return via_user
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
                ) from None

    try:
        return jose_jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            options={"verify_aud": False},
        )
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        ) from exc


def bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return authorization.split(" ", 1)[1].strip()


def parse_bearer(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    return decode_access_token(bearer_token(authorization))
