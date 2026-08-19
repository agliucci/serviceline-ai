# ADR-0001: Dramatiq over Celery for background jobs

- Status: Accepted
- Date: 2026-08-18

## Context

The product requires durable background work: webhook processing, transactional outbox, CRM sync, Stripe meter submission, hold expiry, retention, OAuth refresh, notifications. Redis is already required. Railway should stay operationally small.

Celery 5.x is the ecosystem default (Beat, canvas, Flower). Dramatiq offers ack-after-completion, middleware for retries/time/age limits, and a native dead-letter story with less configuration.

## Decision

Use **Dramatiq** with the Redis broker, **periodiq** for periodic actors, and explicit middleware (retries with jitter, time limits, age limits, callbacks). Do not run background work inside the API process after returning HTTP.

## Consequences

- Workers are a first-class Railway service sharing the API image.
- Periodic tasks are code, not a separate Beat deployment.
- Smaller community than Celery; we document runbooks rather than relying on Flower.
- License: Dramatiq is LGPL; we dynamically link via PyPI and do not modify Dramatiq (acceptable for typical SaaS; owner legal can re-review).
