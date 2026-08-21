from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import billing, dashboard, health, integrations, onboarding, tenancy, voice_tools, webhooks
from app.core.branding import product_name
from app.core.config import get_settings
from app.core.logging import configure_logging, new_request_id


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level, settings.app_env)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=product_name(),
        version=settings.release_version,
        lifespan=lifespan,
        docs_url=None if settings.app_env == "production" else "/docs",
        redoc_url=None if settings.app_env == "production" else "/redoc",
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Request-Id", "Idempotency-Key"],
    )

    @application.middleware("http")
    async def correlation(request, call_next):
        new_request_id()
        try:
            return await call_next(request)
        except Exception:
            if settings.app_env == "production":
                return JSONResponse({"detail": "Internal server error"}, status_code=500)
            raise

    application.include_router(health.router)
    application.include_router(voice_tools.router)
    application.include_router(webhooks.router)
    application.include_router(tenancy.router)
    application.include_router(onboarding.router)
    application.include_router(integrations.router)
    application.include_router(dashboard.router)
    application.include_router(billing.router)

    @application.get("/")
    async def root() -> dict:
        return {
            "status": "ok",
            "product": product_name(),
            "health": "/health",
            "docs": None if settings.app_env == "production" else "/docs",
        }

    @application.get("/api/v1/meta")
    async def meta() -> dict:
        return {
            "product": product_name(),
            "env": settings.app_env,
            "demo_mode": settings.demo_mode,
            "version": settings.release_version,
        }

    return application


app = create_app()
