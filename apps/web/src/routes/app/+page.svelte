<script lang="ts">
  import { branding } from '$lib/branding';
  let { data } = $props();
</script>
<h1 class="text-2xl font-bold">Overview</h1>
<p class="mt-2 text-slate-600">Metrics below are empty until your organization has calls. Nothing here is invented.</p>
<dl class="mt-6 grid grid-cols-2 gap-4 md:grid-cols-4">
  {#each data.cards as card}
    <div class="rounded border bg-white p-4">
      <dt class="text-sm text-slate-600">{card.label}</dt>
      <dd class="text-2xl font-semibold">{card.value}</dd>
    </div>
  {/each}
</dl>
