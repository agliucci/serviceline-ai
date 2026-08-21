<script lang="ts">
  import { displayPhone, formatDuration, formatWhen, titleCase } from '$lib/format';
  let { data } = $props();
</script>

<svelte:head><title>Calls · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Calls</h1>
<p class="mt-2 text-sm text-slate-600">
  Inbound and outbound conversations handled by your AI receptionist.
</p>

{#if data.loadError}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

{#if !data.loadError && data.items.length === 0}
  <div class="mt-6 rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
    <p class="font-medium text-slate-800">No calls yet</p>
    <p class="mt-2 text-sm text-slate-600">
      When someone dials your ServiceLine number, the conversation will show up here.
    </p>
  </div>
{:else if data.items.length > 0}
  <div class="mt-6 overflow-x-auto rounded-xl border border-[var(--line)] bg-white shadow-sm">
    <table class="min-w-full text-left text-sm">
      <thead class="border-b border-[var(--line)] bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
        <tr>
          <th class="px-4 py-3 font-medium">When</th>
          <th class="px-4 py-3 font-medium">From</th>
          <th class="px-4 py-3 font-medium">Status</th>
          <th class="px-4 py-3 font-medium">Duration</th>
          <th class="px-4 py-3 font-medium">Intent</th>
          <th class="px-4 py-3 font-medium"></th>
        </tr>
      </thead>
      <tbody>
        {#each data.items as call}
          <tr class="border-b border-[var(--line)] last:border-0 hover:bg-slate-50/80">
            <td class="px-4 py-3 whitespace-nowrap text-slate-700">{formatWhen(call.started_at)}</td>
            <td class="px-4 py-3 font-medium text-slate-900">{displayPhone(call.from)}</td>
            <td class="px-4 py-3">{titleCase(call.status)}</td>
            <td class="px-4 py-3">{formatDuration(call.duration_seconds)}</td>
            <td class="px-4 py-3 text-slate-600">{titleCase(call.intent)}</td>
            <td class="px-4 py-3 text-right">
              <a class="font-medium text-teal-800 hover:underline" href={`/app/calls/${call.id}`}>
                View
              </a>
            </td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
{/if}
