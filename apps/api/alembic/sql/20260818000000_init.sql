-- ServiceLine AI initial schema
-- Reference date: 2026-08-18
BEGIN;

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;

CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION public.prevent_organization_id_change()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
  IF NEW.organization_id IS DISTINCT FROM OLD.organization_id THEN
    RAISE EXCEPTION 'organization_id is immutable';
  END IF;
  RETURN NEW;
END;
$$;

-- Tenant helper functions are created after organization_memberships exists.

-- ---------------------------------------------------------------------------
-- Tenancy
-- ---------------------------------------------------------------------------

CREATE TABLE public.organizations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name text NOT NULL,
    slug citext NOT NULL UNIQUE,
    status text NOT NULL DEFAULT 'incomplete'
      CHECK (status IN ('incomplete', 'test', 'paused', 'active', 'degraded', 'suspended')),
    onboarding_step integer NOT NULL DEFAULT 1 CHECK (onboarding_step BETWEEN 1 AND 20),
    onboarding_state jsonb NOT NULL DEFAULT '{}'::jsonb,
    time_zone text NOT NULL DEFAULT 'America/New_York',
    public_phone text,
    website text,
    email citext,
    activation_attested_at timestamptz,
    demo_tenant boolean NOT NULL DEFAULT false,
    launched_at timestamptz,
    suspended_reason text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    version integer NOT NULL DEFAULT 1
);

CREATE TABLE public.organization_memberships (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    role text NOT NULL CHECK (role IN ('owner', 'admin', 'dispatcher', 'viewer')),
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('invited', 'active', 'removed')),
    invited_by uuid REFERENCES auth.users(id),
    removed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (organization_id, user_id)
);

CREATE UNIQUE INDEX organization_one_active_membership
  ON public.organization_memberships (organization_id, user_id)
  WHERE removed_at IS NULL;

CREATE OR REPLACE FUNCTION public.user_in_org(org uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
  SELECT EXISTS (
    SELECT 1
    FROM public.organization_memberships m
    WHERE m.organization_id = org
      AND m.user_id = auth.uid()
      AND m.status = 'active'
      AND m.removed_at IS NULL
  );
$$;

CREATE OR REPLACE FUNCTION public.user_org_role(org uuid)
RETURNS text
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
  SELECT m.role
  FROM public.organization_memberships m
  WHERE m.organization_id = org
    AND m.user_id = auth.uid()
    AND m.status = 'active'
    AND m.removed_at IS NULL
  LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.user_has_role(org uuid, roles text[])
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
  SELECT public.user_org_role(org) = ANY (roles);
$$;

REVOKE ALL ON FUNCTION public.user_in_org(uuid) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.user_org_role(uuid) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.user_has_role(uuid, text[]) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.user_in_org(uuid) TO authenticated;
GRANT EXECUTE ON FUNCTION public.user_org_role(uuid) TO authenticated;
GRANT EXECUTE ON FUNCTION public.user_has_role(uuid, text[]) TO authenticated;

CREATE TABLE public.organization_invitations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    email citext NOT NULL,
    role text NOT NULL CHECK (role IN ('owner', 'admin', 'dispatcher', 'viewer')),
    token_hash text NOT NULL UNIQUE,
    expires_at timestamptz NOT NULL,
    accepted_at timestamptz,
    accepted_by uuid REFERENCES auth.users(id),
    revoked_at timestamptz,
    invited_by uuid NOT NULL REFERENCES auth.users(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX organization_invitations_single_open
  ON public.organization_invitations (organization_id, email)
  WHERE accepted_at IS NULL AND revoked_at IS NULL;

CREATE TABLE public.business_locations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    name text NOT NULL,
    is_primary boolean NOT NULL DEFAULT false,
    time_zone text NOT NULL,
    street1 text,
    street2 text,
    city text,
    region text,
    postal_code text,
    country_code text NOT NULL DEFAULT 'US' CHECK (country_code = 'US'),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX business_locations_one_primary
  ON public.business_locations (organization_id)
  WHERE is_primary;

CREATE TABLE public.business_profiles (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL UNIQUE REFERENCES public.organizations(id) ON DELETE CASCADE,
    legal_name text,
    dba_name text,
    greeting text,
    speaking_style text NOT NULL DEFAULT 'warm_professional',
    voice_id text,
    ai_disclosure_enabled boolean NOT NULL DEFAULT true,
    ai_disclosure_text text NOT NULL DEFAULT 'I am an automated assistant.',
    recording_enabled boolean NOT NULL DEFAULT false,
    recording_disclosure_text text,
    transcript_storage_enabled boolean NOT NULL DEFAULT true,
    retention_days integer NOT NULL DEFAULT 90 CHECK (retention_days BETWEEN 1 AND 2555),
    jurisdiction_attested_at timestamptz,
    pricing_language text,
    financing_language text,
    after_hours_mode text NOT NULL DEFAULT 'voicemail_callback'
      CHECK (after_hours_mode IN ('voicemail_callback', 'transfer', 'urgent_only')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    version integer NOT NULL DEFAULT 1
);

CREATE TABLE public.business_hours (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    location_id uuid REFERENCES public.business_locations(id) ON DELETE CASCADE,
    weekday smallint NOT NULL CHECK (weekday BETWEEN 0 AND 6),
    open_time time NOT NULL,
    close_time time NOT NULL,
    is_closed boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (is_closed OR close_time > open_time),
    UNIQUE (organization_id, location_id, weekday)
);

CREATE TABLE public.business_holidays (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    location_id uuid REFERENCES public.business_locations(id) ON DELETE CASCADE,
    name text NOT NULL,
    observed_on date NOT NULL,
    is_closed boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (organization_id, location_id, observed_on)
);

CREATE TABLE public.services (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    slug text NOT NULL,
    name text NOT NULL,
    category text NOT NULL CHECK (category IN (
      'repair', 'maintenance', 'replacement_estimate', 'installation',
      'inspection', 'warranty', 'sales', 'other'
    )),
    description text,
    offered boolean NOT NULL DEFAULT true,
    duration_minutes integer NOT NULL DEFAULT 60 CHECK (duration_minutes > 0),
    service_call_fee numeric(10,2),
    fee_currency text NOT NULL DEFAULT 'USD',
    approved_price_range_low numeric(10,2),
    approved_price_range_high numeric(10,2),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (organization_id, slug)
);

CREATE TABLE public.service_areas (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    location_id uuid REFERENCES public.business_locations(id) ON DELETE CASCADE,
    name text NOT NULL,
    geo_model text NOT NULL DEFAULT 'zip' CHECK (geo_model IN ('zip', 'geojson', 'radius')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.service_area_rules (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    service_area_id uuid NOT NULL REFERENCES public.service_areas(id) ON DELETE CASCADE,
    rule_type text NOT NULL CHECK (rule_type IN ('include_zip', 'exclude_zip', 'geojson', 'radius_miles')),
    zip_code text,
    geojson jsonb,
    center_lat double precision,
    center_lng double precision,
    radius_miles numeric(8,2),
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (
      (rule_type IN ('include_zip', 'exclude_zip') AND zip_code ~ '^[0-9]{5}$')
      OR (rule_type = 'geojson' AND geojson IS NOT NULL)
      OR (rule_type = 'radius_miles' AND center_lat IS NOT NULL AND center_lng IS NOT NULL AND radius_miles IS NOT NULL)
    )
);

CREATE UNIQUE INDEX service_area_rules_zip_unique
  ON public.service_area_rules (organization_id, service_area_id, rule_type, zip_code)
  WHERE zip_code IS NOT NULL;

CREATE TABLE public.emergency_rules (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    name text NOT NULL,
    trigger_keywords text[] NOT NULL,
    script text NOT NULL,
    transfer_911_language text NOT NULL DEFAULT
      'If this is a fire, gas leak, carbon monoxide alarm, or medical emergency, hang up and call 911 immediately.',
    allow_ai_diagnosis boolean NOT NULL DEFAULT false,
    tenant_reviewed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.routing_rules (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    location_id uuid REFERENCES public.business_locations(id) ON DELETE CASCADE,
    intent text NOT NULL,
    urgency text NOT NULL CHECK (urgency IN ('routine', 'urgent', 'emergency')),
    time_window text NOT NULL CHECK (time_window IN ('open', 'after_hours', 'holiday', 'any')),
    action text NOT NULL CHECK (action IN ('book', 'callback', 'transfer', 'emergency_script', 'take_message')),
    priority integer NOT NULL DEFAULT 100,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.staff_transfer_destinations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    location_id uuid REFERENCES public.business_locations(id) ON DELETE CASCADE,
    name text NOT NULL,
    destination_e164 text NOT NULL,
    fallback_order integer NOT NULL DEFAULT 1,
    active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX transfer_destinations_order
  ON public.staff_transfer_destinations (organization_id, location_id, fallback_order)
  WHERE active;

-- ---------------------------------------------------------------------------
-- Voice
-- ---------------------------------------------------------------------------

CREATE TABLE public.phone_numbers (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    location_id uuid REFERENCES public.business_locations(id) ON DELETE SET NULL,
    e164 text NOT NULL UNIQUE,
    provider text NOT NULL DEFAULT 'retell',
    provider_number_id text,
    status text NOT NULL DEFAULT 'pending'
      CHECK (status IN ('pending', 'active', 'paused', 'released', 'disabled')),
    sms_enabled boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.voice_agents (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    location_id uuid REFERENCES public.business_locations(id) ON DELETE SET NULL,
    name text NOT NULL,
    provider text NOT NULL DEFAULT 'retell',
    provider_agent_id text,
    provider_flow_id text,
    provider_knowledge_base_id text,
    status text NOT NULL DEFAULT 'draft'
      CHECK (status IN ('draft', 'test', 'published', 'paused', 'disabled')),
    published_version_id uuid,
    previous_version_id uuid,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.agent_config_versions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    voice_agent_id uuid NOT NULL REFERENCES public.voice_agents(id) ON DELETE CASCADE,
    version_number integer NOT NULL,
    state text NOT NULL CHECK (state IN ('draft', 'validated', 'published', 'rolled_back', 'rejected')),
    config jsonb NOT NULL,
    config_checksum text NOT NULL,
    provider_agent_version text,
    simulation_pass_rate numeric(5,2),
    quality_gate_passed boolean,
    published_at timestamptz,
    created_by uuid REFERENCES auth.users(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (voice_agent_id, version_number)
);

ALTER TABLE public.voice_agents
  ADD CONSTRAINT voice_agents_published_version_fk
  FOREIGN KEY (published_version_id) REFERENCES public.agent_config_versions(id);
ALTER TABLE public.voice_agents
  ADD CONSTRAINT voice_agents_previous_version_fk
  FOREIGN KEY (previous_version_id) REFERENCES public.agent_config_versions(id);

CREATE TABLE public.knowledge_base_documents (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    title text NOT NULL,
    content text NOT NULL,
    source text NOT NULL DEFAULT 'generated',
    content_type text NOT NULL DEFAULT 'text/plain',
    byte_size integer NOT NULL CHECK (byte_size > 0 AND byte_size <= 5242880),
    provider_document_id text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- CRM domain
-- ---------------------------------------------------------------------------

CREATE TABLE public.contacts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    display_name text,
    first_name text,
    last_name text,
    phone_e164 text,
    email citext,
    preferred_contact_method text CHECK (preferred_contact_method IN ('phone', 'sms', 'email')),
    sms_consent_status text NOT NULL DEFAULT 'unknown'
      CHECK (sms_consent_status IN ('unknown', 'granted', 'denied', 'revoked')),
    sms_consent_at timestamptz,
    returning_customer boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX contacts_phone_per_org
  ON public.contacts (organization_id, phone_e164)
  WHERE phone_e164 IS NOT NULL;

CREATE TABLE public.contact_addresses (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    contact_id uuid NOT NULL REFERENCES public.contacts(id) ON DELETE CASCADE,
    street1 text,
    street2 text,
    city text,
    region text,
    postal_code text,
    country_code text NOT NULL DEFAULT 'US',
    is_service_address boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.leads (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    contact_id uuid REFERENCES public.contacts(id),
    source_call_id uuid,
    status text NOT NULL DEFAULT 'new'
      CHECK (status IN ('new', 'contacted', 'booked', 'closed', 'lost', 'spam', 'callback')),
    intent text,
    urgency text CHECK (urgency IN ('routine', 'urgent', 'emergency')),
    problem_description text,
    assigned_user_id uuid REFERENCES auth.users(id),
    duplicate_of_id uuid REFERENCES public.leads(id),
    crm_sync_status text NOT NULL DEFAULT 'pending'
      CHECK (crm_sync_status IN ('pending', 'synced', 'failed', 'skipped')),
    notes text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.lead_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    lead_id uuid NOT NULL REFERENCES public.leads(id) ON DELETE CASCADE,
    event_type text NOT NULL,
    payload jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.calls (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    location_id uuid REFERENCES public.business_locations(id),
    phone_number_id uuid REFERENCES public.phone_numbers(id),
    voice_agent_id uuid REFERENCES public.voice_agents(id),
    contact_id uuid REFERENCES public.contacts(id),
    lead_id uuid REFERENCES public.leads(id),
    provider text NOT NULL DEFAULT 'retell',
    provider_call_id text NOT NULL,
    direction text NOT NULL DEFAULT 'inbound' CHECK (direction IN ('inbound', 'outbound')),
    status text NOT NULL DEFAULT 'started'
      CHECK (status IN ('started', 'in_progress', 'ended', 'failed', 'rejected', 'analyzed')),
    from_e164 text,
    to_e164 text,
    started_at timestamptz,
    ended_at timestamptz,
    duration_seconds integer,
    billable_seconds integer,
    outcome text,
    intent text,
    urgency text,
    transfer_result text,
    appointment_id uuid,
    integration_state text,
    recording_enabled boolean NOT NULL DEFAULT false,
    transcript_permitted boolean NOT NULL DEFAULT true,
    correlation_id text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (provider, provider_call_id)
);

CREATE INDEX calls_org_started_idx ON public.calls (organization_id, started_at DESC);

ALTER TABLE public.leads
  ADD CONSTRAINT leads_source_call_fk
  FOREIGN KEY (source_call_id) REFERENCES public.calls(id);

CREATE TABLE public.call_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    call_id uuid NOT NULL REFERENCES public.calls(id) ON DELETE CASCADE,
    event_type text NOT NULL,
    occurred_at timestamptz NOT NULL DEFAULT now(),
    payload_redacted jsonb NOT NULL DEFAULT '{}'::jsonb,
    provider_event_id text,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX call_events_provider_event
  ON public.call_events (provider_event_id)
  WHERE provider_event_id IS NOT NULL;

CREATE TABLE public.call_analysis (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    call_id uuid NOT NULL UNIQUE REFERENCES public.calls(id) ON DELETE CASCADE,
    summary text,
    intent text,
    urgency text,
    sentiment text,
    structured jsonb NOT NULL DEFAULT '{}'::jsonb,
    transcript_stored boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.appointments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    location_id uuid REFERENCES public.business_locations(id),
    contact_id uuid REFERENCES public.contacts(id),
    lead_id uuid REFERENCES public.leads(id),
    call_id uuid REFERENCES public.calls(id),
    service_id uuid REFERENCES public.services(id),
    status text NOT NULL DEFAULT 'pending'
      CHECK (status IN ('pending', 'held', 'confirmed', 'rescheduled', 'canceled', 'failed', 'ambiguous')),
    start_at timestamptz NOT NULL,
    end_at timestamptz NOT NULL,
    time_zone text NOT NULL,
    scheduler_provider text NOT NULL DEFAULT 'calcom',
    scheduler_booking_id text,
    scheduler_resource_key text NOT NULL,
    crm_sync_status text NOT NULL DEFAULT 'pending',
    idempotency_key text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    version integer NOT NULL DEFAULT 1,
    CHECK (end_at > start_at)
);

CREATE UNIQUE INDEX appointments_idempotency
  ON public.appointments (organization_id, idempotency_key)
  WHERE idempotency_key IS NOT NULL;

CREATE UNIQUE INDEX appointments_scheduler_booking
  ON public.appointments (scheduler_provider, scheduler_booking_id)
  WHERE scheduler_booking_id IS NOT NULL;

CREATE TABLE public.appointment_holds (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    appointment_id uuid REFERENCES public.appointments(id) ON DELETE SET NULL,
    scheduler_resource_key text NOT NULL,
    start_at timestamptz NOT NULL,
    end_at timestamptz NOT NULL,
    provider_reservation_id text,
    expires_at timestamptz NOT NULL,
    released_at timestamptz,
    call_id uuid REFERENCES public.calls(id),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX appointment_holds_active
  ON public.appointment_holds (organization_id, scheduler_resource_key, start_at)
  WHERE released_at IS NULL;

ALTER TABLE public.calls
  ADD CONSTRAINT calls_appointment_fk
  FOREIGN KEY (appointment_id) REFERENCES public.appointments(id);

-- ---------------------------------------------------------------------------
-- Integrations, billing, privacy, platform
-- ---------------------------------------------------------------------------

CREATE TABLE public.integration_connections (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    provider text NOT NULL,
    status text NOT NULL DEFAULT 'disconnected'
      CHECK (status IN ('disconnected', 'pending', 'connected', 'degraded', 'revoked')),
    encrypted_credentials bytea,
    encryption_key_version integer,
    scopes text[],
    provider_account_id text,
    provider_account_name text,
    last_sync_at timestamptz,
    last_error text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (organization_id, provider)
);

CREATE TABLE public.provider_object_mappings (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    provider text NOT NULL,
    internal_type text NOT NULL,
    internal_id uuid NOT NULL,
    provider_id text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (organization_id, provider, internal_type, internal_id),
    UNIQUE (organization_id, provider, internal_type, provider_id)
);

CREATE TABLE public.oauth_states (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    user_id uuid NOT NULL REFERENCES auth.users(id),
    provider text NOT NULL,
    state text NOT NULL UNIQUE,
    code_verifier text,
    redirect_to text,
    expires_at timestamptz NOT NULL,
    consumed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.webhook_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid,
    provider text NOT NULL,
    provider_event_id text,
    event_hash text NOT NULL,
    event_type text NOT NULL,
    payload_encrypted bytea,
    encryption_key_version integer,
    processed_at timestamptz,
    process_status text NOT NULL DEFAULT 'received'
      CHECK (process_status IN ('received', 'processed', 'failed', 'ignored')),
    error text,
    received_at timestamptz NOT NULL DEFAULT now(),
    retain_until timestamptz NOT NULL DEFAULT (now() + interval '30 days'),
    UNIQUE (provider, event_hash)
);

CREATE UNIQUE INDEX webhook_events_provider_event_id
  ON public.webhook_events (provider, provider_event_id)
  WHERE provider_event_id IS NOT NULL;

CREATE TABLE public.outbox_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    topic text NOT NULL,
    payload jsonb NOT NULL,
    status text NOT NULL DEFAULT 'pending'
      CHECK (status IN ('pending', 'processing', 'done', 'dead')),
    attempts integer NOT NULL DEFAULT 0,
    available_at timestamptz NOT NULL DEFAULT now(),
    last_error text,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX outbox_events_poll
  ON public.outbox_events (status, available_at)
  WHERE status IN ('pending', 'processing');

CREATE TABLE public.notification_deliveries (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    channel text NOT NULL CHECK (channel IN ('sms', 'email')),
    template_key text NOT NULL,
    to_address text NOT NULL,
    status text NOT NULL DEFAULT 'queued'
      CHECK (status IN ('queued', 'sent', 'delivered', 'failed', 'suppressed')),
    provider text NOT NULL,
    provider_message_id text,
    idempotency_key text NOT NULL,
    error text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (organization_id, idempotency_key)
);

CREATE TABLE public.usage_records (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    call_id uuid NOT NULL REFERENCES public.calls(id),
    provider_event_id text,
    billing_period_start date NOT NULL,
    billing_period_end date NOT NULL,
    billable_seconds integer NOT NULL CHECK (billable_seconds >= 0),
    stripe_meter_identifier text NOT NULL UNIQUE,
    submitted_to_stripe_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (call_id)
);

CREATE TABLE public.billing_accounts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL UNIQUE REFERENCES public.organizations(id) ON DELETE CASCADE,
    stripe_customer_id text UNIQUE,
    stripe_subscription_id text,
    status text NOT NULL DEFAULT 'incomplete'
      CHECK (status IN (
        'incomplete', 'incomplete_expired', 'trialing', 'active',
        'past_due', 'unpaid', 'paused', 'canceled'
      )),
    current_period_start timestamptz,
    current_period_end timestamptz,
    included_seconds integer NOT NULL DEFAULT 0,
    cancel_at_period_end boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.subscription_snapshots (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    stripe_event_id text NOT NULL UNIQUE,
    status text NOT NULL,
    payload jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.idempotency_keys (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL,
    scope text NOT NULL,
    key text NOT NULL,
    response jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    UNIQUE (organization_id, scope, key)
);

CREATE TABLE public.audit_logs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid,
    actor_user_id uuid,
    actor_type text NOT NULL DEFAULT 'user',
    action text NOT NULL,
    target_type text,
    target_id uuid,
    ip inet,
    user_agent text,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX audit_logs_org_created ON public.audit_logs (organization_id, created_at DESC);

CREATE TABLE public.data_deletion_requests (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    requested_by uuid NOT NULL REFERENCES auth.users(id),
    scope text NOT NULL,
    status text NOT NULL DEFAULT 'pending'
      CHECK (status IN ('pending', 'scheduled', 'completed', 'failed', 'canceled')),
    scheduled_for timestamptz,
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.data_export_requests (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    requested_by uuid NOT NULL REFERENCES auth.users(id),
    status text NOT NULL DEFAULT 'pending'
      CHECK (status IN ('pending', 'processing', 'ready', 'failed', 'expired')),
    storage_path text,
    expires_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.encryption_keys (
    version integer PRIMARY KEY,
    wrapped_data_key bytea NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    retired_at timestamptz
);

-- ---------------------------------------------------------------------------
-- Triggers for updated_at and immutable org id
-- ---------------------------------------------------------------------------

DO $$
DECLARE
  t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'organizations','organization_memberships','organization_invitations','business_locations',
    'business_profiles','business_hours','services','service_areas','emergency_rules','routing_rules',
    'staff_transfer_destinations','phone_numbers','voice_agents','knowledge_base_documents','contacts',
    'leads','calls','appointments','integration_connections','notification_deliveries','billing_accounts',
    'data_deletion_requests','data_export_requests'
  ]
  LOOP
    EXECUTE 'CREATE TRIGGER set_updated_at BEFORE UPDATE ON public.'
      || quote_ident(t)
      || ' FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()';
  END LOOP;
END $$;

DO $$
DECLARE
  t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'organization_memberships','organization_invitations','business_locations','business_profiles',
    'business_hours','business_holidays','services','service_areas','service_area_rules','emergency_rules',
    'routing_rules','staff_transfer_destinations','phone_numbers','voice_agents','agent_config_versions',
    'knowledge_base_documents','contacts','contact_addresses','leads','lead_events','calls','call_events',
    'call_analysis','appointments','appointment_holds','integration_connections','provider_object_mappings',
    'oauth_states','outbox_events','notification_deliveries','usage_records','billing_accounts',
    'subscription_snapshots','data_deletion_requests','data_export_requests'
  ]
  LOOP
    EXECUTE 'CREATE TRIGGER freeze_organization_id BEFORE UPDATE ON public.'
      || quote_ident(t)
      || ' FOR EACH ROW EXECUTE FUNCTION public.prevent_organization_id_change()';
  END LOOP;
END $$;

-- ---------------------------------------------------------------------------
-- RLS default deny
-- ---------------------------------------------------------------------------

DO $$
DECLARE
  t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'organizations','organization_memberships','organization_invitations','business_locations',
    'business_profiles','business_hours','business_holidays','services','service_areas','service_area_rules',
    'emergency_rules','routing_rules','staff_transfer_destinations','phone_numbers','voice_agents',
    'agent_config_versions','knowledge_base_documents','contacts','contact_addresses','leads','lead_events',
    'calls','call_events','call_analysis','appointments','appointment_holds','integration_connections',
    'provider_object_mappings','oauth_states','outbox_events','notification_deliveries','usage_records',
    'billing_accounts','subscription_snapshots','idempotency_keys','audit_logs','data_deletion_requests',
    'data_export_requests','webhook_events','encryption_keys'
  ]
  LOOP
    EXECUTE 'ALTER TABLE public.' || quote_ident(t) || ' ENABLE ROW LEVEL SECURITY';
    EXECUTE 'REVOKE ALL ON public.' || quote_ident(t) || ' FROM PUBLIC';
  END LOOP;
END $$;

-- Tenant-owned tables: members can SELECT; write roles vary.

CREATE POLICY organizations_select ON public.organizations
  FOR SELECT TO authenticated
  USING (public.user_in_org(id));

CREATE POLICY organizations_update ON public.organizations
  FOR UPDATE TO authenticated
  USING (public.user_has_role(id, ARRAY['owner','admin']))
  WITH CHECK (public.user_has_role(id, ARRAY['owner','admin']));

-- Helper to apply standard org policies
-- Memberships visible to members; mutating memberships restricted in API + triggers.

CREATE POLICY memberships_select ON public.organization_memberships
  FOR SELECT TO authenticated
  USING (public.user_in_org(organization_id));

CREATE POLICY invitations_select ON public.organization_invitations
  FOR SELECT TO authenticated
  USING (public.user_in_org(organization_id));

CREATE POLICY invitations_write ON public.organization_invitations
  FOR ALL TO authenticated
  USING (public.user_has_role(organization_id, ARRAY['owner','admin']))
  WITH CHECK (public.user_has_role(organization_id, ARRAY['owner','admin']));

DO $$
DECLARE
  t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'business_locations','business_profiles','business_hours','business_holidays','services',
    'service_areas','service_area_rules','emergency_rules','routing_rules','staff_transfer_destinations',
    'phone_numbers','voice_agents','agent_config_versions','knowledge_base_documents','contacts',
    'contact_addresses','leads','lead_events','calls','call_events','call_analysis','appointments',
    'appointment_holds','integration_connections','provider_object_mappings','notification_deliveries',
    'usage_records','billing_accounts','subscription_snapshots','data_deletion_requests','data_export_requests'
  ]
  LOOP
    EXECUTE 'CREATE POLICY ' || quote_ident(t || '_select')
      || ' ON public.' || quote_ident(t)
      || ' FOR SELECT TO authenticated USING (public.user_in_org(organization_id))';
  END LOOP;
END $$;

-- Config writes: owner/admin
DO $$
DECLARE
  t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'business_locations','business_profiles','business_hours','business_holidays','services',
    'service_areas','service_area_rules','emergency_rules','routing_rules','staff_transfer_destinations',
    'phone_numbers','voice_agents','agent_config_versions','knowledge_base_documents','integration_connections'
  ]
  LOOP
    EXECUTE 'CREATE POLICY ' || quote_ident(t || '_write')
      || ' ON public.' || quote_ident(t)
      || ' FOR ALL TO authenticated USING (public.user_has_role(organization_id, ARRAY[''owner'',''admin''])) WITH CHECK (public.user_has_role(organization_id, ARRAY[''owner'',''admin'']))';
  END LOOP;
END $$;

-- Dispatcher operational writes
DO $$
DECLARE
  t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['contacts','contact_addresses','leads','lead_events','appointments','appointment_holds']
  LOOP
    EXECUTE 'CREATE POLICY ' || quote_ident(t || '_write')
      || ' ON public.' || quote_ident(t)
      || ' FOR ALL TO authenticated USING (public.user_has_role(organization_id, ARRAY[''owner'',''admin'',''dispatcher''])) WITH CHECK (public.user_has_role(organization_id, ARRAY[''owner'',''admin'',''dispatcher'']))';
  END LOOP;
END $$;

CREATE POLICY billing_write ON public.billing_accounts
  FOR ALL TO authenticated
  USING (public.user_has_role(organization_id, ARRAY['owner']))
  WITH CHECK (public.user_has_role(organization_id, ARRAY['owner']));

-- Platform/internal tables: no authenticated access (service role / table owner only)
-- webhook_events, outbox_events, oauth_states, idempotency_keys, encryption_keys
-- remain force-RLS with zero policies for authenticated → default deny.

CREATE POLICY audit_select ON public.audit_logs
  FOR SELECT TO authenticated
  USING (organization_id IS NOT NULL AND public.user_has_role(organization_id, ARRAY['owner','admin']));

CREATE POLICY oauth_states_none ON public.oauth_states
  FOR ALL TO authenticated
  USING (false)
  WITH CHECK (false);

COMMIT;
