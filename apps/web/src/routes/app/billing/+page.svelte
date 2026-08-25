<script lang="ts">
  import { enhance } from '$app/forms';
  import { invalidateAll } from '$app/navigation';
  import type { ActionData, PageData } from './$types';
  import { markStripeCheckoutReturn, trackStripeSignUpOnce } from '$lib/analytics';

  let { data, form }: { data: PageData; form: ActionData } = $props();
  const billing = $derived(data.billing);

  $effect(() => {
    if (data.checkoutSuccess) {
      markStripeCheckoutReturn(data.checkoutSessionId);
    }
    const orgId = billing?.organization_id as string | undefined;
    if (!orgId) return;
    const status = String(billing?.status || '');
    const billingReady = status === 'trialing' || status === 'active';
    trackStripeSignUpOnce({
      organizationId: orgId,
      billingReady,
      plan: null,
      sessionId: data.checkoutSessionId
    });
  });

  $effect(() => {
    if (!data.checkoutSuccess) return;
    const status = String(billing?.status || '');
    if (status === 'trialing' || status === 'active') return;
    const id = setInterval(() => {
      void invalidateAll();
    }, 3000);
    return () => clearInterval(id);
  });
</script>

<svelte:head><title>Billing · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold">Billing</h1>
<p class="mt-2 text-sm text-slate-600">
  Subscription status comes from Stripe webhooks stored in the database, not the browser. Canceling
  pauses live answering and does not delete your data.
</p>

{#if data.loadError}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}
{#if data.flash}
  <p
    class="mt-4 rounded border p-3 text-sm {data.flash.ok
      ? 'border-teal-300 bg-teal-50 text-teal-950'
      : 'border-amber-300 bg-amber-50 text-amber-950'}"
  >
    {data.flash.message}
  </p>
{/if}
{#if form?.message}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{form.message}</p>
{/if}

{#if billing}
  <dl class="mt-6 grid max-w-lg gap-3 text-sm">
    <div class="flex justify-between gap-4 border-b border-slate-200 py-2">
      <dt class="text-slate-600">Status</dt>
      <dd class="font-medium">{billing.status}</dd>
    </div>
    <div class="flex justify-between gap-4 border-b border-slate-200 py-2">
      <dt class="text-slate-600">Stripe configured</dt>
      <dd class="font-medium">{billing.configured ? 'Yes' : 'No — billing is not configured yet'}</dd>
    </div>
    <div class="flex justify-between gap-4 border-b border-slate-200 py-2">
      <dt class="text-slate-600">Period end</dt>
      <dd class="font-medium">{billing.current_period_end ?? '—'}</dd>
    </div>
    <div class="flex justify-between gap-4 border-b border-slate-200 py-2">
      <dt class="text-slate-600">Cancel at period end</dt>
      <dd class="font-medium">{billing.cancel_at_period_end ? 'Yes' : 'No'}</dd>
    </div>
  </dl>

  {#if billing.configured && billing.status !== 'active' && billing.status !== 'trialing'}
    <div class="mt-8 grid max-w-2xl gap-4 sm:grid-cols-2">
      {#if billing.plans?.base?.available}
        <form
          method="post"
          action="?/checkout"
          use:enhance
          class="rounded-lg border border-slate-200 p-4"
        >
          <input type="hidden" name="plan" value="base" />
          <p class="text-sm font-semibold text-slate-900">Base</p>
          <p class="mt-1 text-2xl font-bold tracking-tight">{billing.plans.base.amount_display}<span
              class="text-sm font-medium text-slate-500">/mo</span
            ></p>
          <p class="mt-2 text-xs text-slate-600">First month free</p>
          <button class="mt-4 w-full rounded bg-teal-800 px-4 py-2 text-sm text-white" type="submit">
            Subscribe to Base
          </button>
        </form>
      {/if}
      {#if billing.plans?.pro?.available}
        <form
          method="post"
          action="?/checkout"
          use:enhance
          class="rounded-lg border border-slate-200 p-4"
        >
          <input type="hidden" name="plan" value="pro" />
          <p class="text-sm font-semibold text-slate-900">Pro</p>
          <p class="mt-1 text-2xl font-bold tracking-tight">{billing.plans.pro.amount_display}<span
              class="text-sm font-medium text-slate-500">/mo</span
            ></p>
          <p class="mt-2 text-xs text-slate-600">More volume · priority support</p>
          <button class="mt-4 w-full rounded bg-teal-800 px-4 py-2 text-sm text-white" type="submit">
            Subscribe to Pro
          </button>
        </form>
      {/if}
    </div>
  {/if}

  <div class="mt-6 flex flex-wrap gap-3">
    {#if billing.configured && (billing.status === 'active' || billing.status === 'trialing')}
      <form method="post" action="?/portal" use:enhance>
        <button class="rounded border border-teal-800 px-4 py-2 text-sm text-teal-900" type="submit">
          Manage subscription
        </button>
      </form>
    {/if}
    {#if billing.has_customer}
      <form method="post" action="?/portal" use:enhance>
        <button class="rounded border border-slate-400 px-4 py-2 text-sm" type="submit">
          Open customer portal
        </button>
      </form>
    {/if}
  </div>
{/if}
