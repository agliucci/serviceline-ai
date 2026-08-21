<script lang="ts">
  import { enhance } from '$app/forms';
  import type { ActionData, PageData } from './$types';

  let { data, form }: { data: PageData; form: ActionData } = $props();
  const billing = $derived(data.billing);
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
      <dd class="font-medium">{billing.configured ? 'Yes' : 'No — add test keys to .env'}</dd>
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

  <div class="mt-6 flex flex-wrap gap-3">
    {#if billing.configured && billing.status !== 'active' && billing.status !== 'trialing'}
      <form method="post" action="?/checkout" use:enhance>
        <button class="rounded bg-teal-800 px-4 py-2 text-sm text-white" type="submit">
          Subscribe with Stripe
        </button>
      </form>
    {/if}
    {#if billing.configured && (billing.status === 'active' || billing.status === 'trialing')}
      <form method="post" action="?/checkout" use:enhance>
        <button class="rounded border border-teal-800 px-4 py-2 text-sm text-teal-900" type="submit">
          Update payment method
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
