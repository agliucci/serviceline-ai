"""Unit tests for Jobber GraphQL helpers (no live Jobber calls)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.integrations.jobber.client import JobberClient
from app.services.jobber_sync import _split_name, enqueue_jobber_appointment_sync


def test_split_name_from_contact_fields() -> None:
    contact = MagicMock(first_name="Ada", last_name="Lovelace", display_name=None)
    assert _split_name(contact, "Ignored") == ("Ada", "Lovelace")


def test_split_name_from_display() -> None:
    contact = MagicMock(first_name=None, last_name=None, display_name="Grace Hopper")
    assert _split_name(contact, "x") == ("Grace", "Hopper")


def test_enqueue_jobber_appointment_sync_adds_outbox() -> None:
    session = MagicMock()
    org_id = uuid4()
    appt_id = uuid4()
    enqueue_jobber_appointment_sync(session, organization_id=org_id, appointment_id=appt_id)
    assert session.add.called
    event = session.add.call_args[0][0]
    assert event.topic == "jobber.sync_appointment"
    assert event.payload == {"appointment_id": str(appt_id)}
    assert event.organization_id == org_id


@pytest.mark.asyncio
async def test_create_request_builds_local_schedule(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = MagicMock(
        jobber_api_base="https://api.getjobber.com",
        jobber_graphql_version="2025-04-16",
        credential_encryption_key="master-secret-value-for-tests",
    )
    connection = MagicMock(id=uuid4(), encrypted_credentials=b"x")
    session = MagicMock()
    client = JobberClient(session, settings, connection)
    monkeypatch.setattr(
        client,
        "graphql",
        AsyncMock(
            return_value={
                "data": {
                    "requestCreate": {
                        "request": {"id": "req_1", "title": "t", "requestStatus": "upcoming"},
                        "userErrors": [],
                    }
                }
            }
        ),
    )
    start = datetime(2026, 8, 25, 14, 30, tzinfo=UTC)
    end = start + timedelta(minutes=30)
    result = await client.create_request(
        client_id="client_1",
        property_id="prop_1",
        title="HVAC visit",
        instructions="note",
        start_at=start,
        end_at=end,
        time_zone="America/Chicago",
    )
    assert result["id"] == "req_1"
    variables = client.graphql.await_args.args[1]
    schedule = variables["input"]["assessment"]["schedule"]
    assert schedule["startAt"]["date"] == "2026-08-25"
    assert schedule["startAt"]["time"] == "09:30:00"
    assert schedule["startAt"]["timezone"] == "America/Chicago"
    assert variables["input"]["propertyId"] == "prop_1"
