<script lang="ts">
  import type { ActionData, PageData } from './$types';
  import { enhance } from '$app/forms';
  import { invalidateAll } from '$app/navigation';
  import { displayPhone } from '$lib/format';
  import {
    ANSWER_MODES,
    PHONE_PROVIDERS,
    forwardingSteps,
    type AnswerMode,
    type PhoneProvider
  } from '$lib/forwardingInstructions';
  import { markStripeCheckoutReturn, trackStripeSignUpOnce } from '$lib/analytics';

  let { data, form }: { data: PageData; form: ActionData } = $props();

  const onboarding = $derived(data.onboarding);
  const currentStep = $derived(
    form?.ok && form.step ? form.step : (onboarding?.step ?? 1)
  );
  const steps = $derived(onboarding?.steps ?? []);
  const totalSteps = $derived(onboarding?.total_steps ?? steps.length ?? 8);
  const wizardState = $derived((onboarding?.state ?? {}) as Record<string, Record<string, unknown>>);
  const stepMeta = $derived(steps.find((s: { number: number }) => s.number === currentStep));
  const stepId = $derived(stepMeta?.id ?? 'business');

  $effect(() => {
    if (data.checkoutSuccess) {
      markStripeCheckoutReturn(data.checkoutSessionId);
    }
    const orgId = onboarding?.organization_id as string | undefined;
    if (!orgId) return;
    trackStripeSignUpOnce({
      organizationId: orgId,
      billingReady: Boolean(onboarding?.billing_ready),
      plan: onboarding?.planned_plan,
      sessionId: data.checkoutSessionId
    });
  });

  /** Merge legacy step blobs into the condensed steps for returning users. */
  const saved = $derived.by(() => {
    const s = wizardState[stepId] ?? {};
    if (stepId === 'business') {
      return {
        ...wizardState.organization,
        ...wizardState.company_profile,
        ...wizardState.hours,
        ...wizardState.services,
        ...wizardState.service_area,
        ...wizardState.fees,
        ...wizardState.phone_number,
        ...s
      };
    }
    if (stepId === 'agent') {
      return {
        ...wizardState.emergency,
        ...wizardState.transfers,
        ...wizardState.voice,
        ...wizardState.ai_disclosure,
        ...wizardState.retention,
        ...s
      };
    }
    if (stepId === 'plan') {
      return { ...wizardState.subscription, ...wizardState.plan, ...s };
    }
    if (stepId === 'phone_connect') {
      return {
        ...wizardState.phone_number,
        ...wizardState.number_connection,
        ...(onboarding?.number_connection ?? {}),
        ...s
      };
    }
    return s;
  });

  let message = $state('');
  let busy = $state(false);
  let answerMode = $state<AnswerMode>('missed_busy');
  let provider = $state<PhoneProvider | ''>('');
  let selectedPlan = $state('base');

  $effect(() => {
    const mode = saved.answer_mode as AnswerMode | undefined;
    if (mode) answerMode = mode;
    const p = saved.provider as PhoneProvider | undefined;
    if (p) provider = p;
    const plan = String(
      saved.planned_plan ?? onboarding?.planned_plan ?? 'base'
    );
    selectedPlan = plan === 'pro' ? 'pro' : 'base';
  });

  const serviceline = $derived(onboarding?.serviceline_number?.e164 || '');
  const guide = $derived(
    serviceline
      ? forwardingSteps(answerMode, provider, serviceline)
      : { title: '', steps: [] as string[], note: undefined as string | undefined }
  );

  function boolVal(v: unknown, fallback = false): boolean {
    if (typeof v === 'boolean') return v;
    if (v === 'true' || v === 'on' || v === '1') return true;
    return fallback;
  }

  function buildPayload(fd: FormData): Record<string, unknown> {
    const out: Record<string, unknown> = {};
    for (const [k, v] of fd.entries()) {
      if (k === 'step' || k === 'advance' || k === 'payload') continue;
      if (typeof v !== 'string') continue;
      if (k.startsWith('check_')) {
        out.checklist = out.checklist && typeof out.checklist === 'object' ? out.checklist : {};
        (out.checklist as Record<string, boolean>)[k.slice(6)] = v === 'on' || v === 'true' || v === '1';
        continue;
      }
      if (v === 'true' || v === 'false') out[k] = v === 'true';
      else if (k === 'retention_days') out[k] = Number(v);
      else if (k === 'zip_codes' || k === 'services') {
        out[k] = v
          .split(/[\n,]+/)
          .map((s) => s.trim())
          .filter(Boolean);
      } else out[k] = v;
    }
    if (stepId === 'complete') {
      const checked = (name: string) => {
        const v = fd.get(name);
        return v === 'on' || v === 'true' || v === '1';
      };
      out.checklist = {
        reviewed_emergency: checked('check_reviewed_emergency'),
        reviewed_disclosure: checked('check_reviewed_disclosure'),
        reviewed_service_area: checked('check_reviewed_service_area')
      };
    }
    if (stepId === 'phone_connect') {
      out.answer_mode = answerMode;
      out.provider = provider;
      out.forwarding_confirmed =
        fd.get('forwarding_confirmed') === 'on' || fd.get('forwarding_confirmed') === 'true';
    }
    return out;
  }

  $effect(() => {
    if (stepId !== 'billing' && stepId !== 'phone_connect') return;
    const id = setInterval(() => {
      void invalidateAll();
    }, 4000);
    return () => clearInterval(id);
  });
</script>

<svelte:head><title>Setup · ServiceLine AI</title></svelte:head>

<div class="mb-6">
  <p class="mkt-eyebrow">First-run setup</p>
  <h1 class="mt-3 text-3xl font-semibold tracking-tight md:text-4xl">Set up your AI receptionist</h1>
  <p class="mt-3 text-sm text-[var(--text-muted)] md:text-base">
    Complete these steps to go live. You’ll start a free trial, get a ServiceLine number, and connect your
    business line before opening the dashboard.
  </p>
  <div class="mt-5 h-1.5 overflow-hidden rounded-full bg-white/10">
    <div
      class="h-full rounded-full bg-[var(--blue)] transition-all"
      style={`width: ${(Math.min(currentStep, totalSteps) / totalSteps) * 100}%`}
    ></div>
  </div>
  <p class="mt-2 text-xs text-[var(--text-muted)]">
    Step {currentStep} of {totalSteps}
    {#if onboarding?.organization_name}
      · {onboarding.organization_name}
    {/if}
  </p>
</div>

{#if data.apiError || data.loadError}
  <p class="mb-4 rounded-xl border border-[rgba(255,114,114,0.35)] bg-[rgba(255,114,114,0.08)] p-3 text-sm text-[var(--critical)]">
    {data.apiError || data.loadError}
  </p>
{/if}

{#if data.flash}
  <p
    class="mb-4 rounded-xl border p-3 text-sm {data.flash.ok
      ? 'border-[rgba(87,217,154,0.35)] bg-[rgba(87,217,154,0.08)] text-[var(--green)]'
      : 'border-[rgba(255,191,105,0.35)] bg-[rgba(255,191,105,0.08)] text-[var(--warm)]'}"
  >
    {data.flash.message}
  </p>
{/if}

{#if form?.message}
  <p class="mb-4 rounded-xl border border-[rgba(255,114,114,0.35)] bg-[rgba(255,114,114,0.08)] p-3 text-sm text-[var(--critical)]">{form.message}</p>
{/if}
{#if message}
  <p class="mb-4 rounded-xl border border-[rgba(255,114,114,0.35)] bg-[rgba(255,114,114,0.08)] p-3 text-sm text-[var(--critical)]">{message}</p>
{/if}

<nav class="mb-6 flex flex-wrap gap-2" aria-label="Setup steps">
  {#each steps as s}
    <form method="post" action="?/goto" use:enhance={() => { busy = true; return async ({ update }) => { busy = false; await update({ invalidateAll: true }); }; }}>
      <input type="hidden" name="step" value={s.number} />
      <button
        type="submit"
        class="rounded-full px-3 py-1.5 text-xs font-medium {s.number === currentStep
          ? 'bg-[var(--blue)] text-white'
          : s.number < currentStep
            ? 'bg-[rgba(76,167,255,0.14)] text-[var(--text)]'
            : 'bg-white/5 text-[var(--text-muted)]'}"
        disabled={busy || s.number > currentStep}
      >
        {s.number}. {s.title}
      </button>
    </form>
  {/each}
</nav>

<section class="surface p-6 md:p-8">
  <h2 class="text-xl font-semibold tracking-tight">{stepMeta?.title ?? 'Setup'}</h2>

  {#if stepId === 'billing'}
    <p class="mt-2 text-sm text-[var(--text-muted)]">
      Start your free trial with a card on file. We provision your AI agent and phone number only after Stripe
      confirms the trial — you won’t enter the dashboard until this is done.
    </p>
    {#if onboarding?.billing_ready}
      <p class="mt-4 rounded-xl border border-[rgba(87,217,154,0.35)] bg-[rgba(87,217,154,0.08)] p-3 text-sm text-[var(--green)]">
        Trial active ({onboarding.billing_status}). Continue to connect your number.
      </p>
      <form
        class="mt-6"
        method="post"
        action="?/save"
        use:enhance={({ formData }) => {
          formData.set('payload', JSON.stringify({}));
          formData.set('advance', '1');
          busy = true;
          return async ({ result, update }) => {
            busy = false;
            if (result.type === 'failure') message = String(result.data?.message ?? 'Could not continue');
            await update({ invalidateAll: true });
          };
        }}
      >
        <input type="hidden" name="step" value={currentStep} />
        <input type="hidden" name="advance" value="1" />
        <button class="btn btn-primary" type="submit" disabled={busy}>Continue</button>
      </form>
    {:else}
      <div class="mt-6 grid gap-3 sm:grid-cols-2">
        {#each [['base', 'Base', '$149/mo'], ['pro', 'Pro', '$299/mo']] as [id, label, price]}
          <label
            class="cursor-pointer rounded-xl border p-4 {selectedPlan === id
              ? 'border-[var(--blue)] bg-[rgba(76,167,255,0.12)]'
              : 'border-[var(--border)]'}"
          >
            <input type="radio" class="sr-only" name="plan_pick" value={id} bind:group={selectedPlan} />
            <p class="font-semibold">{label}</p>
            <p class="text-sm text-[var(--text-muted)]">{price} after free month</p>
          </label>
        {/each}
      </div>
      <form method="post" action="?/checkout" use:enhance class="mt-6">
        <input type="hidden" name="plan" value={selectedPlan} />
        <button class="btn btn-primary" type="submit">Start free trial with Stripe</button>
      </form>
      <p class="mt-3 text-xs text-[var(--text-muted)]">First month free, then your plan rate. Cancel anytime in Billing later.</p>
    {/if}
  {:else}
    <form
      class="mt-6 max-w-xl space-y-4"
      method="post"
      action="?/save"
      use:enhance={({ formData }) => {
        const payload = buildPayload(formData);
        formData.set('payload', JSON.stringify(payload));
        if (!formData.get('advance')) formData.set('advance', '1');
        busy = true;
        message = '';
        return async ({ result, update }) => {
          busy = false;
          const adv = document.querySelector('input[name=advance]') as HTMLInputElement | null;
          if (adv) adv.value = '1';
          if (result.type === 'failure') {
            message = String(result.data?.message ?? 'Save failed');
          }
          await update({ invalidateAll: true });
        };
      }}
    >
      <input type="hidden" name="step" value={currentStep} />
      <input type="hidden" name="advance" value="1" />

      {#if stepId === 'business'}
        <label class="block text-sm font-medium">Company name
          <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="name" required value={String(saved.name ?? onboarding?.organization_name ?? '')} />
        </label>
        <label class="block text-sm font-medium">Time zone
          <select class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="time_zone">
            {#each ['America/New_York','America/Chicago','America/Denver','America/Los_Angeles','America/Phoenix'] as tz}
              <option value={tz} selected={tz === (saved.time_zone ?? onboarding?.time_zone)}>{tz}</option>
            {/each}
          </select>
        </label>
        <label class="block text-sm font-medium">Public / business phone
          <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="public_phone" value={String(saved.public_phone ?? onboarding?.public_phone ?? '')} placeholder="(413) 555-0100" />
        </label>
        <label class="block text-sm font-medium">Website
          <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="website" value={String(saved.website ?? onboarding?.website ?? '')} />
        </label>
        <label class="block text-sm font-medium">Business email
          <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" type="email" name="email" required value={String(saved.email ?? onboarding?.email ?? '')} />
        </label>
        <label class="block text-sm font-medium">Weekday hours
          <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="weekday_hours" value={String(saved.weekday_hours ?? 'Mon-Fri 8:00-17:00')} />
        </label>
        <label class="block text-sm font-medium">Services (one per line)
          <textarea class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="services" rows="4">{Array.isArray(saved.services) ? saved.services.join('\n') : 'Repair\nMaintenance\nInstallation'}</textarea>
        </label>
        <label class="block text-sm font-medium">Service ZIP codes
          <textarea class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="zip_codes" rows="3">{Array.isArray(saved.zip_codes) ? saved.zip_codes.join('\n') : ''}</textarea>
        </label>
        <label class="block text-sm font-medium">Diagnostic fee language
          <textarea class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="pricing_language" rows="2">{String(saved.pricing_language ?? 'Our standard diagnostic fee is quoted at booking.')}</textarea>
        </label>
        <label class="block text-sm font-medium">Preferred area code for your ServiceLine number
          <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="preferred_area_code" maxlength="3" value={String(saved.preferred_area_code ?? '')} placeholder="413" />
        </label>
      {:else if stepId === 'agent'}
        <label class="block text-sm font-medium">Greeting
          <textarea class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="greeting" rows="2">{String(saved.greeting ?? `Thanks for calling ${onboarding?.organization_name ?? 'us'}.`)}</textarea>
        </label>
        <label class="block text-sm font-medium">Emergency script
          <textarea class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="emergency_script" rows="4">{String(saved.emergency_script ?? 'If you smell gas, hear a carbon monoxide alarm, see fire, or anyone is in immediate danger, hang up and call 911 now.')}</textarea>
        </label>
        <label class="block text-sm font-medium">Primary transfer number
          <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="transfer_primary" value={String(saved.transfer_primary ?? '')} />
        </label>
        <label class="block text-sm font-medium">Fallback transfer number
          <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="transfer_fallback" value={String(saved.transfer_fallback ?? '')} />
        </label>
        <label class="flex items-center gap-2 text-sm text-[var(--text-muted)]">
          <input type="checkbox" name="ai_disclosure_enabled" value="true" checked={boolVal(saved.ai_disclosure_enabled, true)} />
          Disclose that the assistant is automated
        </label>
        <label class="block text-sm font-medium">Disclosure text
          <textarea class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="ai_disclosure_text" rows="2">{String(saved.ai_disclosure_text ?? 'I am an automated assistant for this HVAC company.')}</textarea>
        </label>
      {:else if stepId === 'integrations'}
        <p class="text-sm text-[var(--text-muted)]">
          After you finish setup you’ll connect Jobber and Cal.com under Integrations. Tell us what you plan to use.
        </p>
        <label class="mt-4 block text-sm font-medium">Jobber
          <select class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="jobber_plan">
            <option value="later" selected={saved.jobber_plan !== 'now'}>Connect after setup</option>
            <option value="now" selected={saved.jobber_plan === 'now'}>I’ll connect Jobber right after go-live</option>
          </select>
        </label>
        <label class="block text-sm font-medium">Cal.com
          <select class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="calcom_plan">
            <option value="later" selected={saved.calcom_plan !== 'now'}>Connect after setup</option>
            <option value="now" selected={saved.calcom_plan === 'now'}>I’ll connect Cal.com after go-live</option>
          </select>
        </label>
      {:else if stepId === 'plan'}
        <p class="text-sm text-[var(--text-muted)]">Choose your plan. You’ll add a card and start the free trial on the next step.</p>
        <div class="mt-4 space-y-3">
          {#each [['base', 'Base — $149/mo'], ['pro', 'Pro — $299/mo']] as [id, label]}
            <label class="flex items-center gap-2 rounded-xl border border-[var(--border)] p-3 text-sm">
              <input type="radio" name="planned_plan" value={id} checked={(saved.planned_plan ?? 'base') === id} />
              {label}
            </label>
          {/each}
        </div>
      {:else if stepId === 'phone_connect'}
        {#if serviceline}
          <p class="text-sm text-[var(--text-muted)]">Your ServiceLine number is ready. Keep your existing business number and forward calls to this line.</p>
          <p class="mt-3 text-3xl font-semibold tracking-tight">{displayPhone(serviceline)}</p>
          <a class="btn btn-primary mt-3" href="tel:{serviceline}">Call / test AI</a>
        {:else}
          <p class="text-sm text-[var(--text-muted)]">
            Waiting for your ServiceLine number (auto-bought after Stripe confirms your trial). This page refreshes
            automatically.
          </p>
        {/if}
        <label class="mt-6 block text-sm font-medium">Existing business number (customers keep dialing this)
          <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="business_e164" value={String(saved.business_e164 ?? saved.existing_number ?? onboarding?.public_phone ?? '')} />
        </label>
        <fieldset class="mt-4">
          <legend class="text-sm font-medium">When should ServiceLine answer?</legend>
          <div class="mt-2 space-y-2">
            {#each ANSWER_MODES as mode}
              <label class="flex cursor-pointer gap-2 rounded-xl border border-[var(--border)] p-3 text-sm">
                <input type="radio" name="answer_mode" value={mode.id} bind:group={answerMode} class="mt-0.5" />
                <span>
                  <span class="font-medium">{mode.label}</span>
                  {#if mode.recommended}<span class="text-[var(--green)]"> · Recommended</span>{/if}
                  <span class="mt-1 block text-xs text-[var(--text-muted)]">{mode.blurb}</span>
                </span>
              </label>
            {/each}
          </div>
        </fieldset>
        <label class="block text-sm font-medium">Phone / carrier
          <select class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="provider" bind:value={provider}>
            <option value="">Select…</option>
            {#each PHONE_PROVIDERS as p}
              <option value={p.id}>{p.label}</option>
            {/each}
          </select>
        </label>
        {#if serviceline && provider}
          <div class="rounded-xl border border-[var(--border)] bg-[var(--bg-secondary)] p-4 text-sm">
            <p class="font-semibold">{guide.title}</p>
            <ol class="mt-2 list-decimal space-y-1 pl-5 text-[var(--text-muted)]">
              {#each guide.steps as step}
                <li>{step}</li>
              {/each}
            </ol>
          </div>
        {/if}
        <label class="flex items-center gap-2 text-sm text-[var(--text-muted)]">
          <input type="checkbox" name="forwarding_confirmed" value="true" checked={boolVal(saved.forwarding_confirmed)} />
          I’ve set up forwarding (or I’ll do it right after this)
        </label>
      {:else if stepId === 'test_ai'}
        <p class="text-sm text-[var(--text-muted)]">
          Call your ServiceLine number and try a normal booking request. Note anything to fix later under Agent.
        </p>
        {#if serviceline}
          <p class="mt-2 font-semibold">{displayPhone(serviceline)}</p>
          <a class="mt-2 inline-flex text-sm text-[var(--blue)] underline underline-offset-2" href="tel:{serviceline}">Dial now</a>
        {/if}
        <label class="mt-4 block text-sm font-medium">Test call notes
          <textarea class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" name="test_call_notes" rows="3">{String(saved.test_call_notes ?? '')}</textarea>
        </label>
      {:else if stepId === 'complete'}
        <p class="text-sm text-[var(--text-muted)]">Confirm these reviews, then enter your dashboard.</p>
        <label class="flex items-center gap-2 text-sm text-[var(--text-muted)]"><input type="checkbox" name="check_reviewed_emergency" value="true" required /> I reviewed the emergency script</label>
        <label class="flex items-center gap-2 text-sm text-[var(--text-muted)]"><input type="checkbox" name="check_reviewed_disclosure" value="true" required /> I reviewed AI / recording disclosure</label>
        <label class="flex items-center gap-2 text-sm text-[var(--text-muted)]"><input type="checkbox" name="check_reviewed_service_area" value="true" required /> I reviewed service area rules</label>
      {/if}

      <div class="flex flex-wrap gap-3 pt-2">
        <button class="btn btn-primary disabled:opacity-50" type="submit" disabled={busy || (stepId === 'phone_connect' && !serviceline)}>
          {stepId === 'complete' ? 'Finish and open dashboard' : 'Save and continue'}
        </button>
        {#if stepId !== 'complete'}
          <button
            class="btn btn-secondary"
            type="submit"
            disabled={busy}
            onclick={(e) => {
              const formEl = (e.currentTarget as HTMLButtonElement).form;
              const advance = formEl?.querySelector('input[name=advance]') as HTMLInputElement | null;
              if (advance) advance.value = '0';
            }}
          >
            Save for later
          </button>
        {/if}
      </div>
    </form>
  {/if}
</section>
