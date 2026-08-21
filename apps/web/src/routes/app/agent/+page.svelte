<script lang="ts">
  import { enhance } from '$app/forms';
  import { displayPhone, titleCase } from '$lib/format';
  import {
    ANSWER_MODES,
    PHONE_PROVIDERS,
    forwardingSteps,
    type AnswerMode,
    type PhoneProvider
  } from '$lib/forwardingInstructions';
  import type { ActionData, PageData } from './$types';

  let { data, form }: { data: PageData; form: ActionData } = $props();
  const agent = $derived(data.agent);

  let answerMode = $state<AnswerMode>('missed_busy');
  let provider = $state<PhoneProvider | ''>('');
  let businessPhone = $state('');
  let areaCode = $state('');

  $effect(() => {
    const c = agent?.number_connection;
    if (!c) return;
    answerMode = (c.answer_mode as AnswerMode) || 'missed_busy';
    provider = (c.provider as PhoneProvider) || '';
    businessPhone = c.business_e164 || '';
    areaCode = c.preferred_area_code || '';
  });

  const serviceline = $derived(agent?.serviceline_number?.e164 || '');
  const guide = $derived(
    serviceline
      ? forwardingSteps(answerMode, provider, serviceline)
      : { title: '', steps: [] as string[], note: undefined as string | undefined }
  );
</script>

<svelte:head><title>Agent · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Agent</h1>
<p class="mt-2 text-sm text-slate-600">
  Your AI receptionist, ServiceLine number, and how to connect your existing business line.
</p>

{#if data.loadError}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}
{#if form?.message}
  <p
    class="mt-4 rounded border p-3 text-sm {'ok' in (form ?? {}) && form?.ok
      ? 'border-teal-300 bg-teal-50 text-teal-950'
      : 'border-red-300 bg-red-50 text-red-900'}"
  >
    {form.message}
  </p>
{/if}

{#if agent}
  <div class="mt-6 grid gap-4 md:grid-cols-2">
    <section class="rounded-xl border border-[var(--line)] bg-white p-5 shadow-sm">
      <h2 class="font-semibold">Voice agent</h2>
      {#if agent.agent}
        <dl class="mt-3 space-y-2 text-sm">
          <div class="flex justify-between gap-4">
            <dt class="text-slate-500">Name</dt>
            <dd class="font-medium">{agent.agent.name}</dd>
          </div>
          <div class="flex justify-between gap-4">
            <dt class="text-slate-500">Status</dt>
            <dd class="font-medium">{titleCase(agent.agent.status)}</dd>
          </div>
        </dl>
      {:else}
        <p class="mt-3 text-sm text-slate-600">
          No voice agent yet. Finish onboarding setup to create one.
        </p>
      {/if}
    </section>

    <section class="rounded-xl border border-[var(--line)] bg-white p-5 shadow-sm">
      <h2 class="font-semibold">ServiceLine number</h2>
      {#if serviceline}
        <p class="mt-3 text-3xl font-semibold tracking-tight">{displayPhone(serviceline)}</p>
        <p class="mt-1 text-xs text-slate-500">Status: {titleCase(agent.serviceline_number.status)}</p>
        <a
          class="mt-4 inline-flex rounded-lg bg-teal-800 px-4 py-2 text-sm font-medium text-white"
          href="tel:{serviceline}"
        >
          Call / test AI
        </a>
      {:else if agent.billing_ready_for_number}
        <p class="mt-3 text-sm text-slate-600">
          Your trial is active. We’re provisioning your ServiceLine number — refresh in a minute. If it
          doesn’t appear, contact support.
        </p>
      {:else}
        <p class="mt-3 text-sm text-slate-600">
          After you start a Stripe trial under
          <a class="text-teal-800 underline" href="/app/billing">Billing</a>, we automatically buy and
          assign a ServiceLine number for this company.
        </p>
      {/if}
      {#if agent.time_zone}
        <p class="mt-4 text-xs text-slate-500">Business time zone: {agent.time_zone}</p>
      {/if}
    </section>
  </div>

  <section class="mt-8 rounded-xl border border-[var(--line)] bg-white p-5 shadow-sm md:p-6">
    <h2 class="text-lg font-semibold tracking-tight">Connect your business number</h2>
    <p class="mt-2 max-w-2xl text-sm text-slate-600">
      Keep your existing business number. Forward calls to your ServiceLine number so customers don’t have
      to learn a new line. We recommend answering only missed or busy calls so your staff phones still ring.
    </p>

    <form method="post" action="?/connection" use:enhance class="mt-6 space-y-6">
      <label class="block max-w-md text-sm font-medium">
        Existing business number (customers keep dialing this)
        <input
          class="mt-1 w-full rounded-lg border border-slate-300 p-2.5"
          name="business_e164"
          bind:value={businessPhone}
          placeholder="(413) 555-0100"
        />
      </label>

      <label class="block max-w-xs text-sm font-medium">
        Preferred area code for ServiceLine number (optional)
        <input
          class="mt-1 w-full rounded-lg border border-slate-300 p-2.5"
          name="preferred_area_code"
          bind:value={areaCode}
          maxlength="3"
          placeholder="413"
        />
        <span class="mt-1 block text-xs font-normal text-slate-500">
          Used when we buy your number after trial. We also try your business phone and service ZIPs.
        </span>
      </label>

      <fieldset>
        <legend class="text-sm font-medium">When should ServiceLine answer?</legend>
        <div class="mt-3 grid gap-3 md:grid-cols-3">
          {#each ANSWER_MODES as mode}
            <label
              class="flex cursor-pointer flex-col rounded-lg border p-3 text-sm {answerMode === mode.id
                ? 'border-teal-700 bg-teal-50'
                : 'border-slate-200'}"
            >
              <span class="flex items-center gap-2 font-medium">
                <input
                  type="radio"
                  name="answer_mode"
                  value={mode.id}
                  bind:group={answerMode}
                  class="accent-teal-800"
                />
                {mode.label}
              </span>
              {#if mode.recommended}
                <span class="mt-1 text-xs font-semibold text-teal-800">Recommended</span>
              {/if}
              <span class="mt-2 text-xs text-slate-600">{mode.blurb}</span>
            </label>
          {/each}
        </div>
      </fieldset>

      <label class="block max-w-md text-sm font-medium">
        What do you use for business calls?
        <select class="mt-1 w-full rounded-lg border border-slate-300 p-2.5" name="provider" bind:value={provider}>
          <option value="">Select…</option>
          {#each PHONE_PROVIDERS as p}
            <option value={p.id}>{p.label}</option>
          {/each}
        </select>
      </label>

      {#if serviceline && provider}
        <div class="rounded-lg border border-slate-200 bg-slate-50 p-4">
          <h3 class="font-semibold text-slate-900">{guide.title}</h3>
          <p class="mt-1 text-sm text-slate-600">
            Forward to <span class="font-semibold">{displayPhone(serviceline)}</span>
          </p>
          <ol class="mt-3 list-decimal space-y-2 pl-5 text-sm text-slate-700">
            {#each guide.steps as step}
              <li>{step}</li>
            {/each}
          </ol>
          {#if guide.note}
            <p class="mt-3 text-xs text-slate-500">{guide.note}</p>
          {/if}
        </div>
      {:else if !serviceline}
        <p class="text-sm text-slate-600">
          Forwarding instructions appear here once your ServiceLine number is provisioned (after Billing
          trial).
        </p>
      {/if}

      <label class="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          name="forwarding_confirmed"
          checked={Boolean(agent.number_connection?.forwarding_confirmed)}
        />
        I’ve set up forwarding (or I’ll do it next)
      </label>

      <button class="rounded-lg bg-teal-800 px-4 py-2.5 text-sm font-medium text-white" type="submit">
        Save connection settings
      </button>
    </form>
  </section>
{/if}
