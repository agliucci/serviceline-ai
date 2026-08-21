<script lang="ts">
  import type { ActionData, PageData } from './$types';
  import { enhance } from '$app/forms';

  let { data, form }: { data: PageData; form: ActionData } = $props();

  const onboarding = $derived(data.onboarding);
  const currentStep = $derived(
    form?.ok && form.step ? form.step : (onboarding?.step ?? data.organization?.step ?? 1)
  );
  const steps = $derived(onboarding?.steps ?? []);
  const wizardState = $derived((onboarding?.state ?? {}) as Record<string, Record<string, unknown>>);
  const stepMeta = $derived(steps.find((s: { number: number }) => s.number === currentStep));
  const stepId = $derived(stepMeta?.id ?? 'organization');
  const saved = $derived(wizardState[stepId] ?? {});

  let message = $state('');
  let busy = $state(false);

  function boolVal(v: unknown, fallback = false): boolean {
    if (typeof v === 'boolean') return v;
    if (v === 'true' || v === 'on' || v === '1') return true;
    return fallback;
  }

  function buildPayload(fd: FormData): Record<string, unknown> {
    const out: Record<string, unknown> = {};
    const stepNum = Number(fd.get('step') || 0);
    for (const [k, v] of fd.entries()) {
      if (k === 'step' || k === 'advance' || k === 'payload') continue;
      if (typeof v !== 'string') continue;
      if (k.startsWith('check_')) {
        out.checklist = out.checklist && typeof out.checklist === 'object' ? out.checklist : {};
        (out.checklist as Record<string, boolean>)[k.slice(6)] = v === 'on' || v === 'true' || v === '1';
        continue;
      }
      if (v === 'true' || v === 'false') out[k] = v === 'true';
      else if (k === 'retention_days' || k === 'service_fee_cents') out[k] = Number(v);
      else if (k === 'zip_codes' || k === 'services') {
        out[k] = v
          .split(/[\n,]+/)
          .map((s) => s.trim())
          .filter(Boolean);
      } else out[k] = v;
    }
    if (stepNum === 20 || stepId === 'activate') {
      const checked = (name: string) => {
        const v = fd.get(name);
        return v === 'on' || v === 'true' || v === '1';
      };
      out.activate = true;
      out.checklist = {
        reviewed_emergency: checked('check_reviewed_emergency'),
        reviewed_disclosure: checked('check_reviewed_disclosure'),
        reviewed_service_area: checked('check_reviewed_service_area')
      };
    }
    return out;
  }
</script>

<svelte:head><title>Onboarding · ServiceLine AI</title></svelte:head>

<div class="mb-6">
  <h1 class="text-2xl font-bold tracking-tight">Get set up</h1>
  <p class="mt-1 text-sm text-slate-600">
    Tell us about your HVAC company. Progress saves automatically — leave anytime and come back.
  </p>
  <div class="mt-4 h-2 overflow-hidden rounded-full bg-slate-200">
    <div
      class="h-full rounded-full bg-teal-700 transition-all"
      style={`width: ${(Math.min(currentStep, 20) / 20) * 100}%`}
    ></div>
  </div>
  <p class="mt-2 text-xs text-slate-500">
    Step {currentStep} of 20 ·
    <span class="font-semibold text-teal-900">{onboarding?.status ?? data.organization?.status ?? 'incomplete'}</span>
  </p>
</div>

{#if data.apiError || data.loadError}
  <p class="mb-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-900">
    {data.apiError || data.loadError}
  </p>
{/if}

{#if form?.message}
  <p class="mb-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-900">{form.message}</p>
{/if}

{#if form?.ok}
  <p class="mb-4 rounded-xl border border-teal-200 bg-teal-50 p-3 text-sm text-teal-950">
    {#if form.status === 'test'}
      Setup finished — your AI receptionist agent is ready. Next: Billing, then attach a phone number.
    {:else}
      Saved. You can leave and come back anytime.
    {/if}
  </p>
{/if}

{#if message}
  <p class="mb-4 rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm">{message}</p>
{/if}

<div class="grid gap-6 lg:grid-cols-[15rem_1fr]">
  <aside class="h-fit rounded-2xl border border-[var(--line)] bg-white p-3 shadow-sm">
    <p class="mb-2 px-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Steps</p>
    <ol class="max-h-[28rem] space-y-0.5 overflow-y-auto text-sm">
      {#each steps as s}
        <li>
          <form method="post" action="?/goto" use:enhance={() => { busy = true; return async ({ update }) => { busy = false; await update({ invalidateAll: true }); }; }}>
            <input type="hidden" name="step" value={s.number} />
            <button
              type="submit"
              class="w-full rounded-lg px-2 py-1.5 text-left {s.number === currentStep
                ? 'bg-teal-800 text-white'
                : s.number < currentStep
                  ? 'text-teal-900 hover:bg-teal-50'
                  : 'text-slate-600 hover:bg-slate-50'}"
              disabled={busy}
            >
              <span class="mr-1 tabular-nums opacity-70">{s.number}</span>
              {s.title}
              {#if wizardState[s.id]}
                <span class="float-right text-xs opacity-70">✓</span>
              {/if}
            </button>
          </form>
        </li>
      {/each}
    </ol>
  </aside>

  <section class="rounded-2xl border border-[var(--line)] bg-white p-6 shadow-sm">
    <h2 class="text-xl font-semibold tracking-tight">{stepMeta?.title ?? 'Onboarding'}</h2>
    <p class="mt-1 text-sm text-slate-600">Fill in what you can now. You can edit later.</p>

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

      {#if stepId === 'organization'}
        <label class="block text-sm font-medium">Company name
          <input class="mt-1 w-full rounded border p-2" name="name" required value={String(saved.name ?? onboarding?.organization_name ?? '')} />
        </label>
        <label class="block text-sm font-medium">Time zone
          <select class="mt-1 w-full rounded border p-2" name="time_zone">
            {#each ['America/New_York','America/Chicago','America/Denver','America/Los_Angeles','America/Phoenix'] as tz}
              <option value={tz} selected={tz === (saved.time_zone ?? onboarding?.time_zone)}>{tz}</option>
            {/each}
          </select>
        </label>
      {:else if stepId === 'company_profile'}
        <label class="block text-sm font-medium">Public phone
          <input class="mt-1 w-full rounded border p-2" name="public_phone" value={String(saved.public_phone ?? onboarding?.public_phone ?? '')} placeholder="+1 555 010 0100" />
        </label>
        <label class="block text-sm font-medium">Website
          <input class="mt-1 w-full rounded border p-2" name="website" value={String(saved.website ?? onboarding?.website ?? '')} />
        </label>
        <label class="block text-sm font-medium">Business email
          <input class="mt-1 w-full rounded border p-2" type="email" name="email" value={String(saved.email ?? onboarding?.email ?? '')} />
        </label>
        <label class="block text-sm font-medium">City / region notes
          <input class="mt-1 w-full rounded border p-2" name="location_notes" value={String(saved.location_notes ?? '')} />
        </label>
      {:else if stepId === 'hours'}
        <label class="block text-sm font-medium">Weekday hours (example: Mon–Fri 8am–5pm)
          <input class="mt-1 w-full rounded border p-2" name="weekday_hours" value={String(saved.weekday_hours ?? 'Mon-Fri 8:00-17:00')} />
        </label>
        <label class="block text-sm font-medium">Saturday
          <input class="mt-1 w-full rounded border p-2" name="saturday_hours" value={String(saved.saturday_hours ?? 'Closed')} />
        </label>
        <label class="block text-sm font-medium">Sunday
          <input class="mt-1 w-full rounded border p-2" name="sunday_hours" value={String(saved.sunday_hours ?? 'Closed')} />
        </label>
        <label class="block text-sm font-medium">Holiday notes
          <textarea class="mt-1 w-full rounded border p-2" name="holiday_notes" rows="2">{String(saved.holiday_notes ?? '')}</textarea>
        </label>
      {:else if stepId === 'services'}
        <label class="block text-sm font-medium">Services offered (one per line)
          <textarea class="mt-1 w-full rounded border p-2" name="services" rows="5">{Array.isArray(saved.services) ? saved.services.join('\n') : 'Repair\nMaintenance\nReplacement estimate\nInstallation'}</textarea>
        </label>
      {:else if stepId === 'service_area'}
        <label class="block text-sm font-medium">ZIP codes you serve (comma or newline)
          <textarea class="mt-1 w-full rounded border p-2" name="zip_codes" rows="4">{Array.isArray(saved.zip_codes) ? saved.zip_codes.join('\n') : ''}</textarea>
        </label>
      {:else if stepId === 'fees'}
        <label class="block text-sm font-medium">Diagnostic / service-call fee (USD)
          <input class="mt-1 w-full rounded border p-2" name="service_fee" value={String(saved.service_fee ?? '')} placeholder="89" />
        </label>
        <label class="block text-sm font-medium">Approved pricing language (what the agent may say)
          <textarea class="mt-1 w-full rounded border p-2" name="pricing_language" rows="3">{String(saved.pricing_language ?? 'Our standard diagnostic fee is quoted at booking. Exact repair pricing requires an on-site visit.')}</textarea>
        </label>
      {:else if stepId === 'emergency'}
        <label class="block text-sm font-medium">Emergency script notes (gas, CO, fire → call 911)
          <textarea class="mt-1 w-full rounded border p-2" name="emergency_script" rows="4">{String(saved.emergency_script ?? 'If you smell gas, hear a carbon monoxide alarm, see fire, or anyone is in immediate danger, hang up and call 911 now. I cannot diagnose emergencies.')}</textarea>
        </label>
        <p class="text-xs text-slate-500">Your business must review this script for the areas you serve. This is not legal advice.</p>
      {:else if stepId === 'transfers'}
        <label class="block text-sm font-medium">Primary transfer number
          <input class="mt-1 w-full rounded border p-2" name="transfer_primary" value={String(saved.transfer_primary ?? '')} />
        </label>
        <label class="block text-sm font-medium">Fallback transfer number
          <input class="mt-1 w-full rounded border p-2" name="transfer_fallback" value={String(saved.transfer_fallback ?? '')} />
        </label>
        <label class="block text-sm font-medium">After-hours mode
          <select class="mt-1 w-full rounded border p-2" name="after_hours_mode">
            {#each [['voicemail_callback','Take a callback'],['transfer','Try transfer'],['urgent_only','Urgent only']] as [val, label]}
              <option value={val} selected={val === (saved.after_hours_mode ?? 'voicemail_callback')}>{label}</option>
            {/each}
          </select>
        </label>
      {:else if stepId === 'integrations'}
        <p class="text-sm text-slate-600">Connect providers later under Integrations. For now, note which you plan to use.</p>
        <label class="block text-sm font-medium">Cal.com
          <select class="mt-1 w-full rounded border p-2" name="calcom_plan">
            <option value="later" selected={saved.calcom_plan !== 'now'}>Connect later</option>
            <option value="now" selected={saved.calcom_plan === 'now'}>I will connect Cal.com next</option>
          </select>
        </label>
        <label class="block text-sm font-medium">Jobber
          <select class="mt-1 w-full rounded border p-2" name="jobber_plan">
            <option value="later" selected={saved.jobber_plan !== 'now'}>Connect later</option>
            <option value="now" selected={saved.jobber_plan === 'now'}>I will connect Jobber next</option>
          </select>
        </label>
      {:else if stepId === 'notifications'}
        <label class="flex items-center gap-2 text-sm">
          <input type="checkbox" name="sms_confirmations" value="true" checked={boolVal(saved.sms_confirmations, true)} />
          SMS appointment confirmations (requires consent + Twilio later)
        </label>
        <label class="flex items-center gap-2 text-sm">
          <input type="checkbox" name="email_confirmations" value="true" checked={boolVal(saved.email_confirmations, true)} />
          Email appointment confirmations
        </label>
        <label class="block text-sm font-medium">Staff notify email
          <input class="mt-1 w-full rounded border p-2" type="email" name="staff_notify_email" value={String(saved.staff_notify_email ?? '')} />
        </label>
      {:else if stepId === 'voice'}
        <label class="block text-sm font-medium">Greeting
          <textarea class="mt-1 w-full rounded border p-2" name="greeting" rows="2">{String(saved.greeting ?? `Thanks for calling ${onboarding?.organization_name ?? 'us'}.`)}</textarea>
        </label>
        <label class="block text-sm font-medium">Speaking style
          <select class="mt-1 w-full rounded border p-2" name="speaking_style">
            {#each [['warm_professional','Warm professional'],['brisk','Brisk'],['calm','Calm']] as [val, label]}
              <option value={val} selected={val === (saved.speaking_style ?? 'warm_professional')}>{label}</option>
            {/each}
          </select>
        </label>
        <label class="block text-sm font-medium">Preferred voice
          <input class="mt-1 w-full rounded-lg border border-slate-300 p-2.5" name="voice_id" value={String(saved.voice_id ?? '')} placeholder="Leave blank to use the default" />
        </label>
      {:else if stepId === 'ai_disclosure'}
        <label class="flex items-center gap-2 text-sm">
          <input type="checkbox" name="ai_disclosure_enabled" value="true" checked={boolVal(saved.ai_disclosure_enabled, true)} />
          Disclose that the assistant is automated (recommended)
        </label>
        <label class="block text-sm font-medium">Disclosure text
          <textarea class="mt-1 w-full rounded border p-2" name="ai_disclosure_text" rows="2">{String(saved.ai_disclosure_text ?? 'I am an automated assistant for this HVAC company.')}</textarea>
        </label>
      {:else if stepId === 'retention'}
        <label class="flex items-center gap-2 text-sm">
          <input type="checkbox" name="recording_enabled" value="true" checked={boolVal(saved.recording_enabled, false)} />
          Enable call recording storage (off by default)
        </label>
        <label class="flex items-center gap-2 text-sm">
          <input type="checkbox" name="transcript_storage_enabled" value="true" checked={boolVal(saved.transcript_storage_enabled, true)} />
          Store transcripts
        </label>
        <label class="block text-sm font-medium">Retention days
          <input class="mt-1 w-full rounded border p-2" type="number" min="1" max="2555" name="retention_days" value={String(saved.retention_days ?? 90)} />
        </label>
      {:else if stepId === 'knowledge_base'}
        <label class="block text-sm font-medium">Key business facts the agent may use
          <textarea class="mt-1 w-full rounded border p-2" name="knowledge_notes" rows="6">{String(saved.knowledge_notes ?? '')}</textarea>
        </label>
      {:else if stepId === 'simulations'}
        <p class="text-sm text-slate-600">
          Before going live we run safety checks on the agent (emergencies, service area, no fake bookings).
        </p>
        <label class="flex items-center gap-2 text-sm">
          <input type="checkbox" name="simulations_acknowledged" value="true" checked={boolVal(saved.simulations_acknowledged)} />
          I understand quality checks run before publishing a live agent
        </label>
      {:else if stepId === 'test_call'}
        <p class="text-sm text-slate-600">
          Call your ServiceLine number when it’s ready and note anything that should change.
        </p>
        <label class="block text-sm font-medium">Notes from your test call
          <textarea class="mt-1 w-full rounded-lg border border-slate-300 p-2.5" name="test_call_notes" rows="3">{String(saved.test_call_notes ?? '')}</textarea>
        </label>
      {:else if stepId === 'subscription'}
        <p class="text-sm text-slate-600">
          Billing is managed under Billing. Pick the plan you expect to use so we can set you up correctly.
        </p>
        <label class="block text-sm font-medium">Planned plan
          <select class="mt-1 w-full rounded-lg border border-slate-300 p-2.5" name="planned_plan">
            {#each [['base','Base — $149.99/mo'],['pro','Pro — $299.99/mo']] as [plan, label]}
              <option value={plan} selected={plan === (saved.planned_plan ?? 'base')}>{label}</option>
            {/each}
          </select>
        </label>
      {:else if stepId === 'phone_number'}
        <p class="text-sm text-slate-600">
          Finishing setup creates your AI voice agent. Your ServiceLine phone number is purchased automatically
          after you start a Stripe trial — not before. Optional: enter the business number customers already
          dial (you’ll forward it later) and a preferred area code.
        </p>
        <label class="block text-sm font-medium">Existing business number (optional)
          <input class="mt-1 w-full rounded-lg border border-slate-300 p-2.5" name="existing_number" value={String(saved.existing_number ?? '')} placeholder="(413) 555-0100" />
        </label>
        <label class="mt-3 block text-sm font-medium">Preferred area code for ServiceLine number (optional)
          <input class="mt-1 w-full rounded-lg border border-slate-300 p-2.5" name="preferred_area_code" value={String(saved.preferred_area_code ?? '')} maxlength="3" placeholder="413" />
        </label>
      {:else if stepId === 'launch_checklist'}
        <label class="flex items-center gap-2 text-sm"><input type="checkbox" name="check_hours" checked={boolVal(saved.check_hours)} /> Hours look correct</label>
        <label class="flex items-center gap-2 text-sm"><input type="checkbox" name="check_zips" checked={boolVal(saved.check_zips)} /> Service ZIPs look correct</label>
        <label class="flex items-center gap-2 text-sm"><input type="checkbox" name="check_transfers" checked={boolVal(saved.check_transfers)} /> Transfer numbers reviewed</label>
        <label class="flex items-center gap-2 text-sm"><input type="checkbox" name="check_pricing" checked={boolVal(saved.check_pricing)} /> Pricing language reviewed</label>
      {:else if stepId === 'activate'}
        <p class="text-sm text-slate-600">
          Finish setup to create your company’s AI receptionist (cloned from our production template, webhooks on your
          account). This does not purchase a phone number. After this, subscribe under Billing and attach a number so
          callers can reach you.
        </p>
        <input type="hidden" name="activate" value="true" />
        <label class="flex items-center gap-2 text-sm"><input type="checkbox" name="check_reviewed_emergency" value="true" required /> I reviewed the emergency script</label>
        <label class="flex items-center gap-2 text-sm"><input type="checkbox" name="check_reviewed_disclosure" value="true" required /> I reviewed AI / recording disclosure</label>
        <label class="flex items-center gap-2 text-sm"><input type="checkbox" name="check_reviewed_service_area" value="true" required /> I reviewed service area rules</label>
      {:else}
        <p class="text-sm">Save to continue.</p>
      {/if}

      <div class="flex flex-wrap gap-3 pt-2">
        <button class="rounded-lg bg-teal-800 px-4 py-2.5 text-sm font-medium text-white disabled:opacity-50" type="submit" disabled={busy}>
          {currentStep >= 20 ? 'Finish setup' : 'Save and continue'}
        </button>
        {#if currentStep < 20}
          <button
            class="rounded-lg border border-slate-300 px-4 py-2.5 text-sm text-slate-800"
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
  </section>
</div>
