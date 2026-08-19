"""Structured JSON logging with automatic PII redaction."""

from __future__ import annotations

import logging
import sys
import uuid
from contextvars import ContextVar

import structlog

from app.core.redaction import redact_obj

request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)
org_id_ctx: ContextVar[str | None] = ContextVar("org_id", default=None)
call_id_ctx: ContextVar[str | None] = ContextVar("call_id", default=None)


def _add_context(
    _logger: logging.Logger, _method: str, event_dict: dict[str, object]
) -> dict[str, object]:
    if request_id_ctx.get():
        event_dict["request_id"] = request_id_ctx.get()
    if org_id_ctx.get():
        event_dict["organization_id"] = org_id_ctx.get()
    if call_id_ctx.get():
        event_dict["call_id"] = call_id_ctx.get()
    return redact_obj(event_dict)


def configure_logging(level: str = "INFO", env: str = "development") -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _add_context,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(getattr(logging, level.upper(), 20)),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
    )
    logging.basicConfig(level=level.upper(), stream=sys.stdout)


def new_request_id() -> str:
    value = str(uuid.uuid4())
    request_id_ctx.set(value)
    return value
