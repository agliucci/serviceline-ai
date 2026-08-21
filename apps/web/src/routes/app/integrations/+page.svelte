<script lang="ts">
  import { enhance } from '$app/forms';
  import type { ActionData, PageData } from './$types';

  let { data, form }: { data: PageData; form: ActionData } = $props();
  const status = $derived(data.status);

  type Card = {
    name: string;
    blurb: string;
    state: 'connected' | 'ready' | 'setup';
    detail: string;
    externalHref?: string;
    externalLabel?: string;
  };

  const cards = $derived.by((): Card[] => {
    const s = status;
    return [
      {
        name: 'Voice AI',
        blurb: 'Answers your phone and books jobs.',
        state: s?.retell?.configured ? 'connected' : 'setup',
        detail: s?.retell?.configured ? 'Connected' : 'Needs setup by ServiceLine'
      },
      {
        name: 'Jobber',
        blurb: 'Creates clients and requests after bookings.',
        state: s?.jobber?.connected ? 'connected' : s?.jobber?.configured ? 'ready' : 'setup',
        detail: s?.jobber?.connected
          ? s.jobber.account_name
            ? `Connected as “${s.jobber.account_name}”`
            : 'Connected'
          : s?.jobber?.configured
            ? 'Ready to connect'
            : 'Needs setup by ServiceLine',
        externalHref: s?.jobber?.connected ? 'https://secure.getjobber.com/' : undefined,
        externalLabel: s?.jobber?.connected ? 'Open Jobber' : undefined
      },
      {
        name: 'Calendar',
        blurb: 'Holds and confirms appointment times.',
        // Platform Cal.com key ≠ your own Cal.com account. Only claim "connected" when booking is enabled.
        state: s?.calcom?.booking_enabled ? 'connected' : s?.calcom?.configured ? 'ready' : 'setup',
        detail: s?.calcom?.booking_enabled
          ? 'Booking calendar is active'
          : s?.calcom?.configured
            ? 'Calendar API ready — event type still needs attaching'
            : 'Not connected yet'
      },
      {
        name: 'Billing',
        blurb: 'Subscription and invoices via Stripe.',
        state: s?.stripe?.configured ? 'connected' : 'setup',
        detail: s?.stripe?.configured ? 'Connected' : 'Needs setup by ServiceLine',
        externalHref: s?.stripe?.configured ? '/app/billing' : undefined,
        externalLabel: s?.stripe?.configured ? 'Manage billing' : undefined
      },
      {
        name: 'Text messages',
        blurb: 'Optional SMS confirmations with caller consent.',
        state: s?.twilio?.configured ? 'connected' : 'setup',
        detail: s?.twilio?.configured ? 'Connected' : 'Not enabled yet'
      },
      {
        name: 'Email',
        blurb: 'Appointment confirmation emails to callers.',
        state: s?.resend?.configured ? 'connected' : 'setup',
        detail: s?.resend?.configured ? 'Connected' : 'Not enabled yet'
      }
    ];
  });
</script>

<svelte:head><title>Integrations · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Integrations</h1>
<p class="mt-1 text-sm text-slate-600">
  Tools connected to your receptionist.
</p>

{#if data.loadError}
  <p class="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}
{#if data.jobberFlash}
  <p
    class="mt-4 rounded-xl border p-3 text-sm {data.jobberFlash.ok
      ? 'border-teal-200 bg-teal-50 text-teal-950'
      : 'border-red-200 bg-red-50 text-red-900'}"
  >
    {data.jobberFlash.message}
  </p>
{/if}
{#if form?.message}
  <p class="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-900">{form.message}</p>
{/if}

<div class="mt-6 grid gap-4 md:grid-cols-2">
  {#each cards as card}
    <article class="rounded-2xl border border-[var(--line)] bg-white p-5 shadow-sm">
      <div class="flex items-start justify-between gap-3">
        <div>
          <h2 class="font-semibold text-slate-900">{card.name}</h2>
          <p class="mt-1 text-sm text-slate-600">{card.blurb}</p>
        </div>
        <span
          class="shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold {card.state === 'connected'
            ? 'bg-teal-50 text-teal-900'
            : card.state === 'ready'
              ? 'bg-amber-50 text-amber-900'
              : 'bg-slate-100 text-slate-600'}"
        >
          {card.state === 'connected' ? 'Connected' : card.state === 'ready' ? 'Ready' : 'Setup'}
        </span>
      </div>
      <p class="mt-3 text-sm text-slate-700">{card.detail}</p>

      <div class="mt-4 flex flex-wrap gap-2">
        {#if card.externalHref && card.externalLabel}
          <a
            class="inline-flex rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-800 hover:bg-slate-50"
            href={card.externalHref}
            target={card.externalHref.startsWith('http') ? '_blank' : undefined}
            rel={card.externalHref.startsWith('http') ? 'noopener noreferrer' : undefined}
          >
            {card.externalLabel}
          </a>
        {/if}

        {#if card.name === 'Voice AI' && status?.retell?.configured}
          <form method="post" action="?/testRetell" use:enhance>
            <button class="rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-800" type="submit"
              >Check connection</button
            >
          </form>
        {/if}

        {#if card.name === 'Jobber' && status?.jobber?.configured && !status?.jobber?.connected}
          <form method="post" action="?/connectJobber">
            <button class="rounded-lg bg-teal-800 px-3 py-1.5 text-sm text-white" type="submit"
              >Connect Jobber</button
            >
          </form>
        {/if}
      </div>

      {#if card.name === 'Voice AI' && form?.retellTest}
        <p class="mt-2 text-sm {form.retellTest.ok ? 'text-teal-800' : 'text-amber-800'}">
          {form.retellTest.message}
        </p>
      {/if}
    </article>
  {/each}
</div>
