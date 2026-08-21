<script lang="ts">
  let { data } = $props();
</script>

<svelte:head><title>Overview · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Overview</h1>
<p class="mt-2 text-sm text-slate-600">
  Live activity for your receptionist — calls, leads, and bookings from your phone line.
</p>

{#if data.loadError}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

<dl class="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4">
  {#each data.cards as card}
    <div class="rounded-xl border border-[var(--line)] bg-white p-4 shadow-sm">
      <dt class="text-xs font-medium uppercase tracking-wide text-slate-500">{card.label}</dt>
      <dd class="mt-1 text-2xl font-semibold text-slate-900">{card.value}</dd>
    </div>
  {/each}
</dl>
