"""Jobber GraphQL client with OAuth token refresh rotation (API 2025-04-16)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.crypto import decrypt_secret, encrypt_secret
from app.core.locks import LockNotAcquired, redis_lock
from app.db.models import IntegrationConnection
from app.integrations.jobber.oauth import GRAPHQL_PATH, TOKEN_PATH

CLIENT_CREATE = """
mutation ClientCreate($input: ClientCreateInput!) {
  clientCreate(input: $input) {
    client {
      id
      firstName
      lastName
      phones { number }
      properties { id }
    }
    userErrors { message path }
  }
}
"""

REQUEST_CREATE = """
mutation RequestCreate($input: RequestCreateInput!) {
  requestCreate(input: $input) {
    request { id title requestStatus }
    userErrors { message path }
  }
}
"""

CLIENTS_SEARCH = """
query ClientsSearch($term: String!) {
  clients(searchTerm: $term, first: 5) {
    nodes {
      id
      firstName
      lastName
      phones { number }
      properties { id }
    }
  }
}
"""


class JobberApiError(RuntimeError):
    pass


@dataclass
class JobberTokens:
    access_token: str
    refresh_token: str


def _split_credentials(plain: str) -> JobberTokens:
    access, _, refresh = plain.partition("\n")
    if not access or not refresh:
        raise JobberApiError("Jobber credentials blob is malformed")
    return JobberTokens(access_token=access.strip(), refresh_token=refresh.strip())


async def load_connection(
    session: AsyncSession, organization_id: UUID
) -> IntegrationConnection | None:
    return await session.scalar(
        select(IntegrationConnection).where(
            IntegrationConnection.organization_id == organization_id,
            IntegrationConnection.provider == "jobber",
            IntegrationConnection.status == "connected",
        )
    )


async def refresh_access_token(settings: Settings, refresh_token: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            f"{settings.jobber_api_base.rstrip('/')}{TOKEN_PATH}",
            data={
                "client_id": settings.jobber_client_id,
                "client_secret": settings.jobber_client_secret,
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        response.raise_for_status()
        return response.json()


class JobberClient:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        connection: IntegrationConnection,
    ) -> None:
        self._session = session
        self._settings = settings
        self._connection = connection

    def _tokens(self) -> JobberTokens:
        if not self._connection.encrypted_credentials:
            raise JobberApiError("Jobber connection has no credentials")
        return _split_credentials(
            decrypt_secret(
                bytes(self._connection.encrypted_credentials),
                self._settings.credential_encryption_key,
            )
        )

    async def _persist_tokens(self, access: str, refresh: str) -> None:
        self._connection.encrypted_credentials = encrypt_secret(
            f"{access}\n{refresh}",
            self._settings.credential_encryption_key,
        )
        self._connection.last_error = None
        await self._session.flush()

    async def _rotate_tokens(self) -> str:
        lock_name = f"jobber:token:{self._connection.id}"
        async with redis_lock(lock_name, ttl_seconds=30):
            await self._session.refresh(self._connection)
            tokens = self._tokens()
            refreshed = await refresh_access_token(self._settings, tokens.refresh_token)
            access = str(refreshed["access_token"])
            refresh = str(refreshed.get("refresh_token") or tokens.refresh_token)
            await self._persist_tokens(access, refresh)
            return access

    async def _graphql_raw(
        self, access_token: str, query: str, variables: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self._settings.jobber_api_base.rstrip('/')}{GRAPHQL_PATH}",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                    "X-JOBBER-GRAPHQL-VERSION": self._settings.jobber_graphql_version,
                },
                json={"query": query, "variables": variables or {}},
            )
            response.raise_for_status()
            return response.json()

    async def graphql(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        access = self._tokens().access_token
        try:
            payload = await self._graphql_raw(access, query, variables)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code not in {401, 403}:
                raise
            try:
                access = await self._rotate_tokens()
            except LockNotAcquired:
                await self._session.refresh(self._connection)
                access = self._tokens().access_token
            payload = await self._graphql_raw(access, query, variables)

        top_errors = payload.get("errors") or []
        auth_fail = any(
            "unauthor" in str(err.get("message") or "").lower()
            or "authenticat" in str(err.get("message") or "").lower()
            for err in top_errors
        )
        if auth_fail:
            try:
                access = await self._rotate_tokens()
            except LockNotAcquired:
                await self._session.refresh(self._connection)
                access = self._tokens().access_token
            payload = await self._graphql_raw(access, query, variables)
            top_errors = payload.get("errors") or []

        if top_errors:
            messages = "; ".join(str(err.get("message") or err) for err in top_errors[:5])
            raise JobberApiError(messages)
        return payload

    async def find_client_by_phone(self, phone_e164: str) -> dict[str, Any] | None:
        digits = "".join(ch for ch in phone_e164 if ch.isdigit())
        terms = [phone_e164]
        if digits and digits != phone_e164:
            terms.append(digits)
        if len(digits) == 11 and digits.startswith("1"):
            terms.append(digits[1:])
        seen: set[str] = set()
        for term in terms:
            if not term or term in seen:
                continue
            seen.add(term)
            payload = await self.graphql(CLIENTS_SEARCH, {"term": term})
            nodes = (((payload.get("data") or {}).get("clients") or {}).get("nodes")) or []
            if nodes:
                return nodes[0]
        return None

    async def create_client(
        self,
        *,
        first_name: str,
        last_name: str,
        phone_e164: str | None,
        email: str | None,
        street1: str | None = None,
        city: str | None = None,
        region: str | None = None,
        postal_code: str | None = None,
        country_code: str = "US",
    ) -> dict[str, Any]:
        input_body: dict[str, Any] = {
            "firstName": first_name or "Caller",
            "lastName": last_name or "Unknown",
        }
        if phone_e164:
            input_body["phones"] = [
                {
                    "description": "MOBILE",
                    "number": phone_e164,
                    "primary": True,
                    "smsAllowed": True,
                }
            ]
        if email:
            input_body["emails"] = [
                {"description": "MAIN", "address": email, "primary": True}
            ]
        if street1 or city or postal_code:
            address: dict[str, str] = {"country": country_code or "US"}
            if street1:
                address["street1"] = street1
            if city:
                address["city"] = city
            if region:
                address["province"] = region
            if postal_code:
                address["postalCode"] = postal_code
            input_body["properties"] = [{"address": address}]

        payload = await self.graphql(CLIENT_CREATE, {"input": input_body})
        result = ((payload.get("data") or {}).get("clientCreate")) or {}
        errors = result.get("userErrors") or []
        if errors:
            raise JobberApiError("; ".join(str(e.get("message") or e) for e in errors))
        client = result.get("client")
        if not client or not client.get("id"):
            raise JobberApiError("clientCreate returned no client")
        return client

    async def create_request(
        self,
        *,
        client_id: str,
        property_id: str | None,
        title: str,
        instructions: str,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        time_zone: str = "America/New_York",
    ) -> dict[str, Any]:
        from zoneinfo import ZoneInfo

        assessment: dict[str, Any] = {"instructions": instructions}
        if start_at is not None and end_at is not None:
            tz = ZoneInfo(time_zone)
            start_local = start_at.astimezone(tz)
            end_local = end_at.astimezone(tz)
            assessment["schedule"] = {
                "startAt": {
                    "date": start_local.date().isoformat(),
                    "time": start_local.strftime("%H:%M:%S"),
                    "timezone": time_zone,
                },
                "endAt": {
                    "date": end_local.date().isoformat(),
                    "time": end_local.strftime("%H:%M:%S"),
                    "timezone": time_zone,
                },
            }
        input_body: dict[str, Any] = {
            "clientId": client_id,
            "title": title,
            "assessment": assessment,
        }
        if property_id:
            input_body["propertyId"] = property_id

        payload = await self.graphql(REQUEST_CREATE, {"input": input_body})
        result = ((payload.get("data") or {}).get("requestCreate")) or {}
        errors = result.get("userErrors") or []
        if errors:
            raise JobberApiError("; ".join(str(e.get("message") or e) for e in errors))
        request = result.get("request")
        if not request or not request.get("id"):
            raise JobberApiError("requestCreate returned no request")
        return request


async def connected_client(
    session: AsyncSession, settings: Settings, organization_id: UUID
) -> JobberClient | None:
    connection = await load_connection(session, organization_id)
    if connection is None:
        return None
    connection.last_sync_at = datetime.now(UTC)
    return JobberClient(session, settings, connection)
