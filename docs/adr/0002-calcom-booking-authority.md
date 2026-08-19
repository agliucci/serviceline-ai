# ADR-0002: Cal.com is the booking authority; Jobber is CRM sync

- Status: Accepted
- Date: 2026-08-18
- Docs consulted: Cal.com API v2 slots/reservations/bookings (`cal-api-version: 2024-09-04`); Jobber GraphQL `2025-04-16` changelog and query/mutation docs.

## Context

Exclusive-slot integrity requires availability, temporary hold, confirm, idempotent retry, and reconcile. Cal.com documents `GET /v2/slots`, `POST /v2/slots/reservations`, and `POST /v2/bookings`.

Jobber documents `clientCreate`, request/job/visit mutations including `visitCreate`, and `visits` queries. Official docs do **not** provide a hold + availability + idempotent booking protocol. Third-party “availability” is computed by listing visits locally — that is not an official atomic reservation API and is unsafe for two simultaneous callers.

## Decision

- **Scheduler protocol** is implemented first by Cal.com.
- Jobber maps contacts → clients, leads → requests, confirmed appointments → jobs/visits **after** Cal.com confirms.
- If a tenant has Jobber only, the agent may collect a callback / create a Jobber request but **must not** claim a confirmed exclusive appointment.
- Never invent a Jobber availability mutation.

## Consequences

Onboarding encourages connecting Cal.com for booking. Jobber capability matrix marks exclusive-slot booking as **performed by another provider**.
