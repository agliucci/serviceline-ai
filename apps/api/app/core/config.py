"""Application settings. Production fails closed if demo mode or missing secrets."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.branding import product_name

# Prefer repo-root .env locally; in Docker the app lives at /app with no parents[4].
_REPO_ROOT = Path(__file__).resolve().parents[4] if len(Path(__file__).resolve().parents) > 4 else Path("/app")
for _candidate in (_REPO_ROOT / ".env", Path("/app/.env"), Path.cwd() / ".env"):
    if _candidate.is_file():
        load_dotenv(_candidate, override=True)
        break
load_dotenv(Path.cwd() / ".env", override=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../../.env"), extra="ignore")

    app_env: Literal["development", "test", "staging", "production"] = "development"
    demo_mode: bool = False
    allow_demo_seed: bool = False
    log_level: str = "INFO"
    release_version: str = "dev"
    process_role: Literal["api", "worker"] = "api"
    public_api_url: str = "http://localhost:8000"
    public_web_url: str = "http://localhost:5173"
    allowed_origins: str = "http://localhost:5173"

    credential_encryption_key: str = Field(min_length=16)
    platform_admin_user_ids: str = ""
    permitted_caller_country_codes: str = "US"

    database_url: str
    database_url_sync: str
    redis_url: str = "redis://localhost:6379/0"

    supabase_url: str = "http://localhost:54321"
    supabase_anon_key: str = "replace-me"
    supabase_service_role_key: str = "replace-me-server-only"
    supabase_jwt_secret: str = "replace-me-super-secret-jwt"

    retell_api_key: str = ""
    retell_api_base: str = "https://api.retellai.com"
    retell_tool_timeout_seconds: float = 8.0
    retell_allow_number_purchase: bool = False
    # Platform Retell agent to clone when onboarding activates (conversation-flow + tools).
    retell_template_agent_id: str = ""
    # Company name baked into the template flow greeting/prompt; replaced per tenant on clone.
    retell_template_company_name: str = "Test HVAC"

    calcom_api_base: str = "https://api.cal.com/v2"
    calcom_api_key: str = ""
    calcom_api_version: str = "2024-09-04"
    calcom_webhook_secret: str = ""
    # Numeric Cal.com event type id used when voice tools omit resource_key.
    calcom_default_event_type_id: str = ""

    jobber_client_id: str = ""
    jobber_client_secret: str = ""
    # Must be HTTPS for Jobber. Local http://localhost is rejected — use PUBLIC_API_BASE tunnel.
    jobber_redirect_uri: str = "https://localhost/api/v1/integrations/jobber/callback"
    jobber_api_base: str = "https://api.getjobber.com"
    jobber_graphql_version: str = "2025-04-16"

    stripe_secret_key: str = ""
    stripe_publishable_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_api_version: str = "2025-10-29.clover"
    stripe_price_base_monthly: str = ""
    stripe_price_pro_monthly: str = ""
    stripe_meter_event_name: str = "billable_voice_seconds"
    stripe_customer_portal_configuration_id: str = ""
    stripe_billing_grace_days: int = 3
    # Free trial days applied on Checkout subscription create (0 = no trial).
    stripe_trial_period_days: int = 30

    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""

    resend_api_key: str = ""
    email_from: str = "ServiceLine AI <noreply@example.com>"
    smtp_dev_host: str = "localhost"
    smtp_dev_port: int = 1025

    sentry_dsn: str = ""
    sentry_traces_sample_rate: float = 0.0

    default_recording_enabled: bool = False
    default_transcript_storage_enabled: bool = True
    default_retention_days: int = 90
    canceled_account_retention_days: int = 90
    appointment_hold_seconds: int = 120
    tool_idempotency_ttl_seconds: int = 86400

    public_product_name: str = "ServiceLine AI"

    @field_validator("retell_allow_number_purchase")
    @classmethod
    def no_accidental_purchases(cls, value: bool) -> bool:
        return value

    @model_validator(mode="after")
    def fail_closed_production(self) -> Settings:
        if self.app_env == "production" and self.demo_mode:
            raise ValueError("DEMO_MODE cannot be enabled when APP_ENV=production")
        if self.app_env == "production" and self.allow_demo_seed:
            raise ValueError("ALLOW_DEMO_SEED cannot be enabled when APP_ENV=production")
        if self.app_env in {"staging", "production"}:
            missing: list[str] = []
            if self.credential_encryption_key.startswith("replace-"):
                missing.append("CREDENTIAL_ENCRYPTION_KEY")
            if self.supabase_jwt_secret.startswith("replace-"):
                missing.append("SUPABASE_JWT_SECRET")
            if missing:
                raise ValueError(f"Missing production secrets: {', '.join(missing)}")
        return self

    @property
    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.allowed_origins.split(",") if item.strip()]

    @property
    def platform_admin_ids(self) -> set[str]:
        return {item.strip() for item in self.platform_admin_user_ids.split(",") if item.strip()}

    @property
    def product_name(self) -> str:
        return self.public_product_name or product_name()


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


def reset_settings_cache() -> None:
    get_settings.cache_clear()
