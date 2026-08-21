<script lang="ts">
  import { enhance } from '$app/forms';
  import type { ActionData, PageData } from './$types';

  let { data, form }: { data: PageData; form: ActionData } = $props();
  const status = $derived(data.status);
</script>

<svelte:head><title>Integrations · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold">Integrations</h1>
<p class="mt-2 text-sm text-slate-600">Connect providers. We will not buy a phone number until you explicitly allow it.</p>

{#if data.loadError}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}
{#if data.jobberFlash}
  <p
    class="mt-4 rounded border p-3 text-sm {data.jobberFlash.ok
      ? 'border-teal-300 bg-teal-50 text-teal-950'
      : 'border-red-300 bg-red-50 text-red-900'}"
  >
    {data.jobberFlash.message}
  </p>
{/if}
{#if form?.message}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{form.message}</p>
{/if}

<div class="mt-6 grid gap-4 md:grid-cols-2">
  <article class="rounded border bg-white p-4">
    <h2 class="font-semibold">Retell (voice AI)</h2>
    <p class="mt-1 text-sm text-slate-600">
      {#if status?.retell?.configured}
        API key present · number purchase {status.retell.allow_number_purchase ? 'ALLOWED' : 'blocked'}
      {:else}
        Not configured — add <code>RETELL_API_KEY</code> to <code>.env</code>
      {/if}
    </p>
    {#if form?.retellTest}
      <p class="mt-2 rounded border p-2 text-sm {form.retellTest.ok ? 'border-teal-300 bg-teal-50 text-teal-950' : 'border-amber-300 bg-amber-50 text-amber-950'}">
        {form.retellTest.message}
        {#if form.retellTest.voice_count != null}
          · voices available: {form.retellTest.voice_count}
        {/if}
      </p>
    {/if}
    <form method="post" action="?/testRetell" class="mt-3" use:enhance>
      <button class="rounded bg-teal-800 px-3 py-1.5 text-sm text-white" type="submit">Test Retell connection</button>
    </form>
  </article>

  <article class="rounded border bg-white p-4">
    <h2 class="font-semibold">Jobber (CRM)</h2>
    <p class="mt-1 text-sm text-slate-600">
      {#if status?.jobber?.connected}
        Connected{status.jobber.account_name ? ` · ${status.jobber.account_name}` : ''}
      {:else if status?.jobber?.configured}
        App credentials present — not connected yet
      {:else}
        Not configured — add Jobber client id/secret to <code>.env</code>
      {/if}
    </p>
    {#if status?.jobber?.configured && !status?.jobber?.connected}
      <form method="post" action="?/connectJobber" class="mt-3">
        <button class="rounded bg-teal-800 px-3 py-1.5 text-sm text-white" type="submit">Connect Jobber</button>
      </form>
    {/if}
  </article>

  {#each [
    ['Cal.com (booking)', status?.calcom?.configured],
    ['Stripe (billing)', status?.stripe?.configured],
    ['Twilio SMS', status?.twilio?.configured],
    ['Resend email', status?.resend?.configured]
  ] as [name, configured]}
    <article class="rounded border bg-white p-4">
      <h2 class="font-semibold">{name}</h2>
      <p class="text-sm text-slate-600">{configured ? 'Keys present in .env' : 'Not configured yet'}</p>
    </article>
  {/each}
</div>
