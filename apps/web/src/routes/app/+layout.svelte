<script lang="ts">
  import { page } from '$app/stores';
  import { branding } from '$lib/branding';
  let { children, data } = $props();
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

  function isActive(href: string, pathname: string): boolean {
    if (href === '/app') return pathname === '/app' || pathname === '/app/';
    return pathname === href || pathname.startsWith(href + '/');
  }
</script>

<div class="app-shell">
  <div class="mx-auto grid max-w-7xl gap-6 px-4 py-6 md:grid-cols-[15rem_1fr] md:px-6">
    <nav class="h-fit rounded-2xl border border-[var(--line)] bg-white p-4 shadow-sm" aria-label="Dashboard">
      <p class="text-base font-semibold tracking-tight">{branding.productName}</p>
      {#if data.organization}
        <p class="mt-1 text-xs font-medium text-slate-700">{data.organization.name}</p>
        <p class="mt-1 text-xs text-slate-500">
          Status: <span class="font-semibold text-teal-800">{data.organization.status}</span>
        </p>
      {:else if data.userEmail}
        <p class="mt-1 text-xs text-slate-500">{data.userEmail}</p>
      {/if}
      {#if data.apiError}
        <p class="mt-3 rounded-lg bg-red-50 p-2 text-xs text-red-800">{data.apiError}</p>
      {/if}
      <ul class="mt-5 space-y-1 text-sm">
        {#each links as [label, href]}
          <li>
            <a
              class="block rounded-lg px-2 py-1.5 {isActive(href, $page.url.pathname)
                ? 'bg-teal-50 font-semibold text-teal-900'
                : 'text-slate-700 hover:bg-slate-50'}"
              {href}>{label}</a
            >
          </li>
        {/each}
      </ul>
    </nav>
    <section class="min-w-0">{@render children()}</section>
  </div>
</div>
