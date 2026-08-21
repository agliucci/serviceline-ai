<script lang="ts">
  let { data } = $props();
</script>

<svelte:head><title>Overview · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Overview</h1>
<p class="mt-1 text-sm text-slate-600">How your receptionist is performing.</p>

{#if data.loadError}
  <p class="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

<dl class="mt-6 grid grid-cols-2 gap-3 md:grid-cols-3">
  {#each data.cards as card}
    <div class="rounded-2xl border border-[var(--line)] bg-white p-5 shadow-sm">
      <dt class="text-sm text-slate-500">{card.label}</dt>
      <dd class="mt-1 text-3xl font-semibold tracking-tight text-slate-900">{card.value}</dd>
    </div>
  {/each}
</dl>
