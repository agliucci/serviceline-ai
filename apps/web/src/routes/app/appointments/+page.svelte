<script lang="ts">
  import { displayPhone, formatWhen, titleCase } from '$lib/format';
  let { data } = $props();
</script>

<svelte:head><title>Appointments · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Appointments</h1>
<p class="mt-2 text-sm text-slate-600">
  Bookings confirmed on your calendar. Times are shown in the appointment’s time zone.
</p>

{#if data.loadError}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

{#if !data.loadError && data.items.length === 0}
  <div class="mt-6 rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
    <p class="font-medium text-slate-800">No appointments yet</p>
    <p class="mt-2 text-sm text-slate-600">
      Confirmed bookings from phone calls will list here after Cal.com accepts them.
    </p>
  </div>
{:else if data.items.length > 0}
  <div class="mt-6 overflow-x-auto rounded-xl border border-[var(--line)] bg-white shadow-sm">
    <table class="min-w-full text-left text-sm">
      <thead class="border-b border-[var(--line)] bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
        <tr>
          <th class="px-4 py-3 font-medium">When</th>
          <th class="px-4 py-3 font-medium">Customer</th>
          <th class="px-4 py-3 font-medium">Status</th>
          <th class="px-4 py-3 font-medium">CRM</th>
          <th class="px-4 py-3 font-medium">Booking ref</th>
        </tr>
      </thead>
      <tbody>
        {#each data.items as appt}
          <tr class="border-b border-[var(--line)] last:border-0 hover:bg-slate-50/80">
            <td class="px-4 py-3 whitespace-nowrap">
              <div class="font-medium text-slate-900">{formatWhen(appt.start_at, appt.time_zone)}</div>
              <div class="text-xs text-slate-500">{appt.time_zone}</div>
            </td>
            <td class="px-4 py-3">
              <div class="font-medium">{appt.contact_name || 'Caller'}</div>
              <div class="text-xs text-slate-500">
                {displayPhone(appt.phone)}
                {#if appt.email}
                  · {appt.email}
                {/if}
              </div>
            </td>
            <td class="px-4 py-3">{titleCase(appt.status)}</td>
            <td class="px-4 py-3 text-slate-600">{titleCase(appt.crm_sync_status)}</td>
            <td class="px-4 py-3 font-mono text-xs text-slate-600">
              {appt.provider_booking_id || '—'}
            </td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
{/if}
