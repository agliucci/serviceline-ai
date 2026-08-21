<script lang="ts">
  import { displayPhone, statusTone, titleCase } from '$lib/format';
  let { data } = $props();
</script>

<svelte:head><title>Leads · ServiceLine AI</title></svelte:head>

<div>
  <h1 class="text-2xl font-bold tracking-tight">Leads</h1>
  <p class="mt-1 text-sm text-slate-600">Callers captured for follow-up or already booked.</p>
</div>

{#if data.loadError}
  <p class="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

{#if !data.loadError && data.items.length === 0}
  <div class="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
    <p class="text-lg font-semibold text-slate-900">No leads yet</p>
    <p class="mx-auto mt-2 max-w-md text-sm text-slate-600">
      When the receptionist saves a caller’s details, they will show up here.
    </p>
  </div>
{:else if data.items.length > 0}
  <ul class="mt-6 space-y-3">
    {#each data.items as lead}
      <li class="rounded-2xl border border-[var(--line)] bg-white p-4 shadow-sm">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p class="font-semibold text-slate-900">{lead.contact_name || 'Unknown caller'}</p>
            <p class="mt-1 text-sm text-slate-600">
              {displayPhone(lead.phone)}
              {#if lead.email}<span class="text-slate-400"> · </span>{lead.email}{/if}
            </p>
            {#if lead.problem}
              <p class="mt-2 text-sm text-slate-600">{lead.problem}</p>
            {/if}
          </div>
          <span class="rounded-full px-2.5 py-1 text-xs font-semibold {statusTone(lead.status)}">
            {titleCase(lead.status)}
          </span>
        </div>
        {#if lead.intent || lead.urgency}
          <p class="mt-3 text-sm text-slate-500">
            {#if lead.intent}{titleCase(lead.intent)}{/if}
            {#if lead.intent && lead.urgency} · {/if}
            {#if lead.urgency}{titleCase(lead.urgency)}{/if}
          </p>
        {/if}
      </li>
    {/each}
  </ul>
{/if}
