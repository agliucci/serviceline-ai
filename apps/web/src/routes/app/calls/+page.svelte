<script lang="ts">
  import { displayPhone, formatDuration, formatWhen, statusTone, titleCase } from '$lib/format';
  let { data } = $props();
</script>

<svelte:head><title>Calls · ServiceLine AI</title></svelte:head>

<div class="flex flex-wrap items-end justify-between gap-3">
  <div>
    <h1 class="text-2xl font-bold tracking-tight">Calls</h1>
    <p class="mt-1 text-sm text-slate-600">Conversations on your ServiceLine number.</p>
  </div>
</div>

{#if data.loadError}
  <p class="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

{#if !data.loadError && data.items.length === 0}
  <div class="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
    <p class="text-lg font-semibold text-slate-900">Waiting for your first call</p>
    <p class="mx-auto mt-2 max-w-md text-sm text-slate-600">
      When someone dials your number, the conversation will show up here with the caller and outcome.
    </p>
  </div>
{:else if data.items.length > 0}
  <ul class="mt-6 space-y-3">
    {#each data.items as call}
      <li>
        <a
          class="block rounded-2xl border border-[var(--line)] bg-white p-4 shadow-sm transition hover:border-teal-300 hover:shadow-md"
          href={`/app/calls/${call.id}`}
        >
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p class="text-base font-semibold text-slate-900">
                {call.contact_name || displayPhone(call.from)}
              </p>
              {#if call.contact_name}
                <p class="mt-0.5 text-sm text-slate-500">{displayPhone(call.from)}</p>
              {/if}
              <p class="mt-2 text-sm text-slate-600">{formatWhen(call.started_at)}</p>
            </div>
            <div class="flex flex-col items-end gap-2">
              <span class="rounded-full px-2.5 py-1 text-xs font-semibold {statusTone(call.status)}">
                {titleCase(call.status)}
              </span>
              <p class="text-sm text-slate-500">{formatDuration(call.duration_seconds)}</p>
            </div>
          </div>
          {#if call.intent || call.urgency}
            <p class="mt-3 text-sm text-slate-600">
              {#if call.intent}{titleCase(call.intent)}{/if}
              {#if call.intent && call.urgency} · {/if}
              {#if call.urgency}{titleCase(call.urgency)}{/if}
            </p>
          {/if}
        </a>
      </li>
    {/each}
  </ul>
{/if}
