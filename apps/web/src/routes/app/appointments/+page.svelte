<script lang="ts">
  import { displayPhone, formatWhen, statusTone, titleCase } from '$lib/format';
  let { data } = $props();
</script>

<svelte:head><title>Appointments · ServiceLine AI</title></svelte:head>

<div>
  <h1 class="text-2xl font-bold tracking-tight">Appointments</h1>
  <p class="mt-1 text-sm text-slate-600">Confirmed bookings from your phone receptionist.</p>
</div>

{#if data.loadError}
  <p class="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

{#if !data.loadError && data.items.length === 0}
  <div class="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
    <p class="text-lg font-semibold text-slate-900">No bookings yet</p>
    <p class="mx-auto mt-2 max-w-md text-sm text-slate-600">
      When a caller books a visit, it will appear here with the time and customer details.
    </p>
  </div>
{:else if data.items.length > 0}
  <ul class="mt-6 space-y-3">
    {#each data.items as appt}
      <li class="rounded-2xl border border-[var(--line)] bg-white p-4 shadow-sm">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p class="text-base font-semibold text-slate-900">{appt.contact_name || 'Caller'}</p>
            <p class="mt-1 text-sm text-slate-600">
              {displayPhone(appt.phone)}
              {#if appt.email}
                <span class="text-slate-400"> · </span>{appt.email}
              {/if}
            </p>
            <p class="mt-3 text-sm font-medium text-slate-800">
              {formatWhen(appt.start_at, appt.time_zone)}
            </p>
          </div>
          <span class="rounded-full px-2.5 py-1 text-xs font-semibold {statusTone(appt.status)}">
            {titleCase(appt.status)}
          </span>
        </div>
      </li>
    {/each}
  </ul>
{/if}
