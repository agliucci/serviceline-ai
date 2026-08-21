#!/usr/bin/env bash
# Apply staging secrets to Railway services after the project is linked.
# Usage:
#   1. Copy .env → staging.env and set APP_ENV=staging, PUBLIC_* to Railway domains
#   2. railway link  (serviceline-ai-staging)
#   3. ./scripts/railway_set_staging_env.sh staging.env
#
# Never commit staging.env.

set -euo pipefail

ENV_FILE="${1:-staging.env}"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "Missing $ENV_FILE — copy from .env and edit public URLs / APP_ENV=staging" >&2
  exit 1
fi

KEYS=(
  APP_ENV
  DEMO_MODE
  ALLOW_DEMO_SEED
  LOG_LEVEL
  CREDENTIAL_ENCRYPTION_KEY
  PLATFORM_ADMIN_USER_IDS
  ALLOWED_ORIGINS
  DATABASE_URL
  DATABASE_URL_SYNC
  REDIS_URL
  SUPABASE_URL
  SUPABASE_ANON_KEY
  SUPABASE_SERVICE_ROLE_KEY
  SUPABASE_JWT_SECRET
  PUBLIC_API_URL
  PUBLIC_WEB_URL
  RETELL_API_KEY
  RETELL_API_BASE
  RETELL_ALLOW_NUMBER_PURCHASE
  RETELL_TEMPLATE_AGENT_ID
  CALCOM_API_KEY
  CALCOM_API_BASE
  CALCOM_API_VERSION
  CALCOM_DEFAULT_EVENT_TYPE_ID
  JOBBER_CLIENT_ID
  JOBBER_CLIENT_SECRET
  JOBBER_REDIRECT_URI
  JOBBER_GRAPHQL_VERSION
  STRIPE_SECRET_KEY
  STRIPE_PUBLISHABLE_KEY
  STRIPE_WEBHOOK_SECRET
  STRIPE_PRICE_BASE_MONTHLY
  STRIPE_API_VERSION
  STRIPE_CUSTOMER_PORTAL_CONFIGURATION_ID
  RESEND_API_KEY
  EMAIL_FROM
  TWILIO_ACCOUNT_SID
  TWILIO_AUTH_TOKEN
  TWILIO_FROM_NUMBER
)

get_val() {
  local key="$1"
  # shellcheck disable=SC2002
  grep -E "^${key}=" "$ENV_FILE" | tail -n1 | cut -d= -f2- | sed -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//"
}

set_for_service() {
  local service="$1"
  shift
  local pairs=()
  local key val
  for key in "$@"; do
    val="$(get_val "$key" || true)"
    if [[ -n "${val:-}" ]]; then
      pairs+=("${key}=${val}")
    fi
  done
  if ((${#pairs[@]} == 0)); then
    echo "No variables to set for $service"
    return
  fi
  echo "Setting ${#pairs[@]} vars on $service (skip redeploy)…"
  railway variable set --service "$service" --skip-deploys "${pairs[@]}"
}

# Shared app config for api + worker
APP_KEYS=("${KEYS[@]}")
set_for_service api "${APP_KEYS[@]}"
railway variable set --service api --skip-deploys "PROCESS_ROLE=api"

set_for_service worker "${APP_KEYS[@]}"
railway variable set --service worker --skip-deploys "PROCESS_ROLE=worker"

# Web (SvelteKit) — public + origin only
WEB_KEYS=(
  ORIGIN
  PUBLIC_API_URL
  PUBLIC_WEB_URL
  PUBLIC_SUPABASE_URL
  PUBLIC_SUPABASE_ANON_KEY
  PUBLIC_PRODUCT_NAME
)
# Map PUBLIC_WEB_URL → ORIGIN if ORIGIN missing
if ! grep -qE '^ORIGIN=' "$ENV_FILE"; then
  web="$(get_val PUBLIC_WEB_URL || true)"
  if [[ -n "$web" ]]; then
    echo "ORIGIN=$web" >>"$ENV_FILE.tmp_origin"
  fi
fi
set_for_service web PUBLIC_API_URL PUBLIC_WEB_URL PUBLIC_SUPABASE_URL PUBLIC_SUPABASE_ANON_KEY PUBLIC_PRODUCT_NAME
if [[ -f "$ENV_FILE.tmp_origin" ]]; then
  railway variable set --service web --skip-deploys "$(cat "$ENV_FILE.tmp_origin")"
  rm -f "$ENV_FILE.tmp_origin"
fi

echo "Done. Redeploy: railway up -s api && railway up -s worker && railway up -s web"
