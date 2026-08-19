# ADR-0004: Retell conversation-flow engine and FastAPI custom tools

- Status: Accepted
- Date: 2026-08-18

## Decision

Voice agents use Retell **conversation-flow** response engines versioned in git (`config/retell/`). Custom function tools POST to FastAPI. Tenant identity is taken from inbound-webhook metadata and the `call_id` mapping, never from model-supplied organization IDs.

Publish workflow: draft config → validate → simulation batch → quality gate → publish new Retell version → store checksum → keep previous version for rollback. Do not mutate a published production agent in place.

Webhook verification uses official HMAC over the **raw** body (`X-Retell-Signature`).

Simulation cases live in `config/retell/test-cases/` and are uploaded via `scripts/retell_simulations.py` using `tests.create_test_case_definition` / `tests.create_batch_test` (Retell OpenAPI revision 2026-08-12).
