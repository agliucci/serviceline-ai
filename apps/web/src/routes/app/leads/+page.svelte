<script lang="ts">
  import { displayPhone, titleCase } from '$lib/format';
  let { data } = $props();
</script>

<svelte:head><title>Leads · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Leads</h1>
<p class="mt-2 text-sm text-slate-600">
  Callers captured by your receptionist — ready for follow-up or already booked.
</p>

{#if data.loadError}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

{#if !data.loadError && data.items.length === 0}
  <div class="mt-6 rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
    <p class="font-medium text-slate-800">No leads yet</p>
    <p class="mt-2 text-sm text-slate-600">
      When the agent saves a caller’s details, they will appear in this pipeline.
    </p>
  </div>
{:else if data.items.length > 0}
  <div class="mt-6 overflow-x-auto rounded-xl border border-[var(--line)] bg-white shadow-sm">
    <table class="min-w-full text-left text-sm">
      <thead class="border-b border-[var(--line)] bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
        <tr>
          <th class="px-4 py-3 font-medium">Contact</th>
          <th class="px-4 py-3 font-medium">Phone</th>
          <th class="px-4 py-3 font-medium">Status</th>
          <th class="px-4 py-3 font-medium">Intent</th>
          <th class="px-4 py-3 font-medium">Urgency</th>
        </tr>
      </thead>
      <tbody>
        {#each data.items as lead}
          <tr class="border-b border-[var(--line)] last:border-0 hover:bg-slate-50/80">
            <td class="px-4 py-3">
              <div class="font-medium text-slate-900">{lead.contact_name || 'Unknown caller'}</div>
              {#if lead.email}
                <div class="text-xs text-slate-500">{lead.email}</div>
              {/if}
              {#if lead.problem}
                <div class="mt-1 max-w-xs truncate text-xs text-slate-500">{lead.problem}</div>
              {/if}
            </td>
            <td class="px-4 py-3 whitespace-nowrap">{displayPhone(lead.phone)}</td>
            <td class="px-4 py-3">{titleCase(lead.status)}</td>
            <td class="px-4 py-3 text-slate-600">{titleCase(lead.intent)}</td>
            <td class="px-4 py-3 text-slate-600">{titleCase(lead.urgency)}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
{/if}
