<script lang="ts">
  import { branding } from '$lib/branding';
  let { children } = $props();
  const links = [
    ['Overview', '/app'],
    ['Calls', '/app/calls'],
    ['Leads', '/app/leads'],
    ['Appointments', '/app/appointments'],
    ['Agent', '/app/agent'],
    ['Integrations', '/app/integrations'],
    ['Team', '/app/team'],
    ['Billing', '/app/billing'],
    ['Onboarding', '/app/onboarding'],
    ['Settings', '/app/settings']
  ];
</script>

<div class="grid gap-6 md:grid-cols-[14rem_1fr]">
  <nav class="rounded border border-slate-200 bg-white p-4" aria-label="Dashboard">
    <p class="mb-3 font-semibold">{branding.productName}</p>
    <ul class="space-y-2 text-sm">
      {#each links as [label, href]}
        <li><a class="block rounded px-2 py-1 hover:bg-slate-100" {href}>{label}</a></li>
      {/each}
    </ul>
  </nav>
  <section>{@render children()}</section>
</div>
